from .base import BaseAgent


class RecentDevelopmentsAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name
        news_items = self.provider.news()

        developments = []
        for item in news_items[:8]:
            developments.append({
                "title": item.get("title", ""),
                "publisher": item.get("publisher", ""),
                "related": item.get("relatedTickers", ""),
                "link": item.get("link", ""),
            })

        sentiment = self._assess_sentiment(developments)

        return {
            "agent": "Recent Developments",
            "summary": f"Latest news and developments for {name} ({self.stock_name})",
            "developments": developments,
            "sentiment": sentiment,
        }

    def _assess_sentiment(self, devs):
        positive_kw = ["beat", "growth", "launch", "partner", "upgrade", "positive",
                        "surge", "rally", "profit", "dividend", "buyback", "record", "bullish"]
        negative_kw = ["miss", "decline", "drop", "cut", "downgrade", "loss",
                        "lawsuit", "investigation", "fine", "recall", "layoff", "bearish"]
        pos = sum(1 for d in devs if any(k in (d.get("title", "") or "").lower() for k in positive_kw))
        neg = sum(1 for d in devs if any(k in (d.get("title", "") or "").lower() for k in negative_kw))
        if pos > neg:
            return "positive"
        if neg > pos:
            return "negative"
        return "neutral"
