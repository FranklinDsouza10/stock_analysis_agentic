from .base import BaseAgent


class CapitalAllocationAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name

        cf = await self._run_in_thread(self.provider.cashflow, 5)
        bs = await self._run_in_thread(self.provider.balance_sheet, 5)
        fs = await self._run_in_thread(self.provider.financials, 5)

        buyback = self._buyback_analysis(cf)
        dividends = self._dividend_analysis(info, cf)
        debt_management = self._debt_management(bs, cf)
        reinvestment = self._reinvestment_analysis(cf, fs)
        allocation_score = self._allocation_score(buyback, dividends, debt_management)

        return {
            "agent": "Capital Allocation & Management",
            "summary": f"How {name} ({self.stock_name}) deploys its capital",
            "buyback_analysis": buyback,
            "dividend_analysis": dividends,
            "debt_management": debt_management,
            "reinvestment": reinvestment,
            "allocation_score": allocation_score,
            "verdict": self._verdict(name, allocation_score, buyback, dividends),
        }

    def _buyback_analysis(self, cf):
        if cf is None:
            return {}
        buybacks = self._series(cf, "Repurchase Of Capital Stock")
        if not buybacks:
            return {"trend": "No buyback data available", "accretive": "N/A"}
        recent = [abs(v) for v in buybacks[:3] if v is not None]
        if not recent:
            return {"trend": "No buyback data", "accretive": "N/A"}
        shares = [abs(v) for v in buybacks if v is not None]
        trend = "increasing" if len(shares) >= 2 and shares[0] > shares[1] else ("decreasing" if len(shares) >= 2 and shares[0] < shares[1] else "stable")
        total = sum(recent)
        return {
            "latest_buyback": self._billions(abs(buybacks[0])) if buybacks[0] else "N/A",
            "3yr_total_buyback": self._billions(total),
            "trend": trend,
            "accretive": "Yes — reducing share count" if total > 0 else "No buybacks",
        }

    def _dividend_analysis(self, info, cf):
        div_yield = info.get("dividendYield")
        payout = info.get("payoutRatio")
        fcf = info.get("freeCashflow")

        if cf is not None:
            div_paid = self._series(cf, "Cash Dividends Paid")
        else:
            div_paid = []

        fcf_covers = None
        if fcf and fcf > 0 and div_paid and div_paid[0]:
            fcf_covers = abs(fcf) / abs(div_paid[0])

        div_growth_years = 0
        if len(div_paid) >= 2:
            for i in range(len(div_paid) - 1):
                if div_paid[i] and div_paid[i + 1] and abs(div_paid[i]) > abs(div_paid[i + 1]):
                    div_growth_years += 1

        return {
            "dividend_yield": f"{div_yield * 100:.2f}%" if div_yield else "None",
            "payout_ratio": f"{payout * 100:.1f}%" if payout else "N/A",
            "fcf_coverage": f"{fcf_covers:.1f}x" if fcf_covers else "N/A",
            "growth_years": div_growth_years,
            "sustainable": "Yes" if fcf_covers and fcf_covers > 1.0 and payout and payout < 0.75 else
                         "Watch" if payout and payout > 0.9 else "N/A",
        }

    def _debt_management(self, bs, cf):
        if bs is None:
            return {}
        total_debt_series = self._series(bs, "Total Debt")
        if not total_debt_series:
            return {"trend": "No debt data"}

        recent_debt = [v for v in total_debt_series[:3] if v is not None]
        if len(recent_debt) < 2:
            return {"latest_debt": self._billions(recent_debt[0]) if recent_debt else "N/A"}

        trend = "paying down" if recent_debt[0] < recent_debt[1] else ("increasing" if recent_debt[0] > recent_debt[1] else "stable")

        total_change = None
        if len(recent_debt) >= 2:
            total_change = (recent_debt[0] - recent_debt[-1]) / recent_debt[-1] * 100

        # Debt paydown from cash flow
        debt_repayment = None
        if cf is not None:
            debt_payments = self._series(cf, "Repayment Of Debt")
            if debt_payments and debt_payments[0]:
                debt_repayment = abs(debt_payments[0])

        return {
            "latest_debt": self._billions(recent_debt[0]),
            "trend": trend,
            "change_over_period": f"{total_change:.1f}%" if total_change is not None else "N/A",
            "debt_paydown": self._billions(debt_repayment) if debt_repayment else "N/A",
        }

    def _reinvestment_analysis(self, cf, fs):
        if cf is None:
            return {}
        capex = self._series(cf, "Capital Expenditure")
        rnd_series = self._series(fs, "Research And Development") if fs is not None else []
        sbc = self._series(cf, "Stock Based Compensation")

        total_capex = sum(abs(v) for v in capex[:3] if v is not None) if capex else 0
        total_rnd = sum(v for v in rnd_series[:3] if v is not None) if rnd_series else 0

        sbc_warning = None
        if sbc and sbc[0] and len(sbc) >= 2:
            sbc_growth = (sbc[0] / sbc[1] - 1) * 100 if sbc[1] else 0
            if sbc_growth > 15:
                sbc_warning = f"SBC growing {sbc_growth:.0f}% YoY — dilutive"

        return {
            "capex_3yr_total": self._billions(total_capex),
            "rnd_3yr_total": self._billions(total_rnd) if total_rnd else "N/A",
            "investment_focus": "R&D heavy" if total_rnd > total_capex else "CapEx heavy",
            "stock_comp_warning": sbc_warning or "Within normal range",
        }

    def _allocation_score(self, buyback, dividends, debt_management):
        score = 0
        if buyback.get("accretive") == "Yes — reducing share count":
            score += 2
        if dividends.get("sustainable") == "Yes":
            score += 2
        elif dividends.get("sustainable") == "Watch":
            score -= 1
        if debt_management.get("trend") == "paying down":
            score += 2
        elif debt_management.get("trend") == "increasing":
            score -= 1
        if score >= 4:
            return "Excellent — disciplined capital allocation"
        elif score >= 2:
            return "Good — sensible capital management"
        elif score >= 0:
            return "Adequate — room for improvement"
        else:
            return "Poor — concerning allocation decisions"

    def _verdict(self, name, score, buyback, dividends):
        parts = [f"{name}"]

        if buyback.get("accretive") == "Yes — reducing share count":
            parts.append("has been returning capital via buybacks")
        if dividends.get("sustainable") == "Yes":
            parts.append("and paying a sustainable dividend")
        elif dividends.get("dividend_yield") and dividends["dividend_yield"] != "None":
            parts.append(f"with a {dividends['dividend_yield']} dividend yield")

        if buyback.get("trend") == "increasing" and buyback.get("latest_buyback", "N/A") != "N/A":
            parts.append(f"Buybacks increased to {buyback['latest_buyback']}")
        if dividends.get("fcf_coverage", "N/A") != "N/A":
            parts.append(f"with dividend covered {dividends['fcf_coverage']} by FCF")

        parts.append(f"Overall allocation: {score}.")
        return " ".join(parts)
