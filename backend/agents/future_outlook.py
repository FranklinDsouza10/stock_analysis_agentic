from .base import BaseAgent


class FutureOutlookAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name
        price = info.get("currentPrice") or info.get("regularMarketPrice")

        target_data = self._get_price_targets(info)
        rec_data = await self._run_in_thread(self._get_recommendations)
        earnings_growth = info.get("earningsGrowth")
        rev_growth = info.get("revenueGrowth")
        fwd_pe = info.get("forwardPE")
        fwd_eps = info.get("forwardEps")

        catalysts, risks, recommendation, conviction = self._assess(
            name, info, earnings_growth, rev_growth, target_data, rec_data
        )

        return {
            "agent": "Future Outlook",
            "summary": f"Forward-looking assessment for {name} ({self.stock_name})",
            "projections": {
                "current_price": f"${self._fmt(price)}",
                "target_high": f"${self._fmt(target_data.get('high'))}" if target_data.get("high") else "N/A",
                "target_low": f"${self._fmt(target_data.get('low'))}" if target_data.get("low") else "N/A",
                "target_mean": f"${self._fmt(target_data.get('mean'))}" if target_data.get("mean") else "N/A",
                "forward_pe": self._fmt(fwd_pe),
                "forward_eps": f"${self._fmt(fwd_eps)}",
                "earnings_growth": f"{earnings_growth * 100:.1f}%" if earnings_growth else "N/A",
                "revenue_growth": f"{rev_growth * 100:.1f}%" if rev_growth else "N/A",
            },
            "analyst_ratings": rec_data,
            "catalysts": catalysts,
            "risks": risks,
            "recommendation": recommendation,
            "conviction": conviction,
        }

    def _get_price_targets(self, info):
        targets = self.provider.price_targets()
        if targets:
            return {
                "high": targets.get("high"),
                "low": targets.get("low"),
                "mean": targets.get("mean"),
                "median": targets.get("median"),
            }
        return {
            "high": info.get("targetHighPrice"),
            "low": info.get("targetLowPrice"),
            "mean": info.get("targetMeanPrice"),
        }

    def _get_recommendations(self):
        try:
            recs = self.provider.recommendations()
            if recs is not None and not recs.empty:
                latest = recs.iloc[-1]
                return {
                    "strong_buy": int(latest.get("strongBuy", 0)),
                    "buy": int(latest.get("buy", 0)),
                    "hold": int(latest.get("hold", 0)),
                    "sell": int(latest.get("sell", 0)),
                    "strong_sell": int(latest.get("strongSell", 0)),
                }
        except Exception:
            pass
        return {}

    def _assess(self, name, info, earnings_growth, rev_growth, target_data, rec_data):
        catalysts = []
        risks = []
        if rev_growth and rev_growth > 0.10:
            catalysts.append(f"Strong revenue growth of {rev_growth * 100:.1f}% driving momentum")
        if earnings_growth and earnings_growth > 0.10:
            catalysts.append(f"Earnings growing at {earnings_growth * 100:.1f}% YoY")
        target = target_data.get("mean")
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if target and price and target > price:
            upside = (target - price) / price * 100
            catalysts.append(f"Analyst price target of ${target:.2f} implies {upside:.1f}% upside")
        if rec_data:
            total = sum(rec_data.values())
            bulls = rec_data.get("strong_buy", 0) + rec_data.get("buy", 0)
            if total > 0 and bulls / total > 0.5:
                catalysts.append(f"{bulls}/{total} analysts rate it Buy/Strong Buy")
        pe = info.get("trailingPE")
        if pe and pe > 35:
            risks.append(f"Elevated valuation (P/E {pe:.1f}) leaves little room for error")
        de = info.get("debtToEquity")
        if de and de > 100:
            risks.append(f"High leverage (D/E {de:.1f}%) increases financial risk")
        if not catalysts:
            catalysts.append("Awaiting upcoming quarterly results for near-term direction")
        risks.append("Broad macroeconomic uncertainty may impact sector sentiment")
        risks.append("Competitive pressures from both incumbents and entrants")
        if target and price and target > price * 1.15:
            rec = "BUY"
            conviction = "High" if (target / price - 1) > 0.25 else "Medium"
        elif target and price and target < price:
            rec = "SELL"
            conviction = "Medium"
        else:
            rec = "HOLD"
            conviction = "Medium"
        return catalysts, risks, rec, conviction
