from .base import BaseAgent


class MarginSafetyRiskAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name
        price = info.get("currentPrice") or info.get("regularMarketPrice")

        fs = await self._run_in_thread(self.provider.financials, 5)
        bs = await self._run_in_thread(self.provider.balance_sheet, 5)
        cf = await self._run_in_thread(self.provider.cashflow, 5)

        downside_metrics = self._downside_metrics(info, fs, bs, cf, price)
        worst_case = self._worst_case_estimate(info, price)
        risk_factors = self._risk_factors(info)
        overall_risk = self._overall_risk(name, downside_metrics, risk_factors)

        return {
            "agent": "Margin of Safety & Risk",
            "summary": f"Downside risk and worst-case valuation for {name} ({self.stock_name})",
            "downside_metrics": downside_metrics,
            "worst_case_value": worst_case,
            "risk_factors": risk_factors,
            "verdict": overall_risk,
        }

    def _downside_metrics(self, info, fs, bs, cf, price):
        pe = info.get("trailingPE")
        pb = info.get("priceToBook")
        bvps = info.get("bookValue")
        eps = info.get("trailingEps")

        # 52-week range
        high_52 = info.get("fiftyTwoWeekHigh")
        low_52 = info.get("fiftyTwoWeekLow")

        # Historical low P/E scenario
        low_pe_value = None
        if eps and eps > 0 and pe:
            historical_low_pe = max(pe * 0.5, 8)
            low_pe_value = historical_low_pe * eps

        # Book value floor (only if meaningful relative to price)
        book_floor = bvps if bvps and price and bvps > price * 0.15 else None

        # No-growth scenario using P/E = 10
        no_growth_value = eps * 10 if eps and eps > 0 else None

        candidates = [v for v in [low_pe_value, no_growth_value] if v is not None]
        if book_floor:
            candidates.append(book_floor)
        worst_case_price = sorted(candidates)[len(candidates) // 2] if candidates else None

        downside = None
        if worst_case_price and price:
            downside = (worst_case_price - price) / price * 100

        return {
            "current_price": f"${self._fmt(price)}",
            "52_week_high": f"${self._fmt(high_52)}" if high_52 else "N/A",
            "52_week_low": f"${self._fmt(low_52)}" if low_52 else "N/A",
            "position_in_range": f"{(price - low_52) / (high_52 - low_52) * 100:.0f}%" if high_52 and low_52 and high_52 != low_52 else "N/A",
            "book_value_per_share": f"${self._fmt(bvps)}" if bvps else "N/A",
            "low_pe_scenario_value": f"${self._fmt(low_pe_value)}" if low_pe_value else "N/A",
            "no_growth_value": f"${self._fmt(no_growth_value)}" if no_growth_value else "N/A",
            "worst_case_estimate": f"${self._fmt(worst_case_price)}" if worst_case_price else "N/A",
            "max_downside_from_current": f"{downside:.1f}%" if downside is not None else "N/A",
        }

    def _worst_case_estimate(self, info, price):
        pe = info.get("trailingPE")
        eps = info.get("trailingEps")
        bvps = info.get("bookValue")
        de = info.get("debtToEquity")
        fcf = info.get("freeCashflow")
        shares = info.get("sharesOutstanding")

        values = []
        if eps and eps > 0:
            values.append(eps * 10)
        if bvps and bvps > 0 and price and bvps > price * 0.15:
            values.append(bvps)
        if fcf and shares and fcf > 0:
            values.append(abs(fcf) / shares * 8)

        if not values:
            return {"estimate": "N/A", "downside": "N/A"}
        # Use conservative (lower quartile) not absolute minimum
        vals = sorted(values)
        worst = vals[len(vals) // 3] if len(vals) >= 3 else vals[0]
        downside = (worst - price) / price * 100 if price else None

        # Confidence: lower if high debt
        if de is not None and de > 80:
            confidence = "Low"
        elif de is not None and de > 50:
            confidence = "Medium"
        elif price and pe and pe > 30:
            confidence = "Medium"
        else:
            confidence = "Robust"

        return {
            "worst_case_value": f"${self._fmt(worst)}",
            "potential_downside": f"{downside:.1f}%" if downside is not None else "N/A",
            "confidence": confidence,
        }

    def _risk_factors(self, info):
        risks = []
        de = info.get("debtToEquity")
        if de and de > 100:
            risks.append(f"High debt-to-equity of {de:.1f}%")
        pe = info.get("trailingPE")
        if pe and pe > 40:
            risks.append(f"Elevated P/E multiple ({pe:.1f}) leaves limited margin of safety")
        cr = info.get("currentRatio")
        if cr and cr < 1.0:
            risks.append(f"Current ratio of {cr:.1f} indicates tight liquidity")
        rev_g = info.get("revenueGrowth")
        if rev_g and rev_g < -0.05:
            risks.append(f"Declining revenue ({rev_g * 100:.1f}%) signals business headwinds")
        pm = info.get("profitMargins")
        if pm and pm < 0.03:
            risks.append(f"Very thin profit margins ({pm * 100:.1f}%)")
        if not risks:
            risks.append("No significant red flags detected from quantitative screening")
        return risks

    def _overall_risk(self, name, downside_metrics, risk_factors):
        parts = [f"{name}"]
        worst = None
        try:
            ds = downside_metrics.get("max_downside_from_current", "N/A")
            if ds != "N/A":
                worst = float(ds.replace("%", ""))
        except (ValueError, AttributeError):
            pass
        if worst is not None and worst < -50:
            parts.append(f"faces severe downside risk ({worst:.0f}%) in a worst-case scenario.")
        elif worst is not None and worst < -30:
            parts.append(f"has meaningful downside risk of {worst:.0f}% in adverse conditions.")
        elif worst is not None and worst < 0:
            parts.append(f"has moderate downside risk ({worst:.0f}%) in worst-case.")
        elif worst is not None:
            parts.append(f"appears resilient even in severe downside scenarios.")
        else:
            parts.append("downside risk assessment requires additional data.")

        if risk_factors and risk_factors[0] != "No significant red flags detected from quantitative screening":
            parts.append(f"Key concern{'s' if len(risk_factors) > 1 else ''}: {'; '.join(risk_factors[:2])}.")
        else:
            parts.append(" Balance sheet appears well-positioned for adverse conditions.")

        return " ".join(parts)
