from .base import BaseAgent


class FundamentalAnalysisAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        pe = info.get("trailingPE")
        fwd_pe = info.get("forwardPE")
        eps = info.get("trailingEps")
        roe = info.get("returnOnEquity")
        de = info.get("debtToEquity")
        rev_growth = info.get("revenueGrowth")
        profit_margin = info.get("profitMargins")
        gross_margin = info.get("grossMargins")
        op_margin = info.get("operatingMargins")
        pb = info.get("priceToBook")
        market_cap = info.get("marketCap")
        earnings_growth = info.get("earningsGrowth")
        name = info.get("shortName") or self.stock_name

        def pct(v):
            return f"{v * 100:.1f}%" if v is not None else "N/A"

        def fmt_b(v):
            if v is None:
                return "N/A"
            return f"${v / 1e9:.2f}B"

        positives = []
        negatives = []
        if rev_growth and rev_growth > 0.05:
            positives.append(f"strong revenue growth of {pct(rev_growth)}")
        elif rev_growth and rev_growth < 0:
            negatives.append(f"revenue declining at {pct(rev_growth)}")
        if profit_margin and profit_margin > 0.15:
            positives.append(f"healthy profit margin of {pct(profit_margin)}")
        elif profit_margin and profit_margin < 0.05:
            negatives.append(f"thin profit margin of {pct(profit_margin)}")
        if de is not None and de < 50:
            positives.append(f"low debt-to-equity of {de:.1f}%")
        elif de is not None and de > 100:
            negatives.append(f"high leverage with D/E of {de:.1f}%")
        if pe and pe < 20:
            positives.append(f"attractive valuation (P/E {pe:.1f})")
        elif pe and pe > 30:
            negatives.append(f"elevated valuation (P/E {pe:.1f})")
        if roe and roe > 0.15:
            positives.append(f"strong ROE of {pct(roe)}")
        if earnings_growth and earnings_growth > 0.10:
            positives.append(f"earnings growing at {pct(earnings_growth)}")

        verdict_parts = [f"{name} shows"]
        if positives:
            verdict_parts.append("; ".join(positives))
        if negatives:
            verdict_parts.append(f"concerns include {'; '.join(negatives)}")
        if not positives and not negatives:
            verdict_parts.append("mixed fundamentals with no clear standout metrics")

        return {
            "agent": "Fundamental Analysis",
            "summary": f"Key fundamentals for {name} ({self.stock_name})",
            "metrics": {
                "current_price": f"${self._fmt(price)}",
                "market_cap": fmt_b(market_cap),
                "pe_ratio": self._fmt(pe),
                "forward_pe": self._fmt(fwd_pe),
                "eps": f"${self._fmt(eps)}",
                "forward_eps": f"${self._fmt(info.get('forwardEps'))}",
                "revenue_growth": pct(rev_growth),
                "profit_margin": pct(profit_margin),
                "gross_margin": pct(gross_margin),
                "operating_margin": pct(op_margin),
                "roe": pct(roe),
                "debt_to_equity": f"{self._fmt(de)}%" if de else "N/A",
                "price_to_book": self._fmt(pb),
                "earnings_growth": pct(earnings_growth),
            },
            "verdict": " ".join(verdict_parts) + "."
        }
