from .base import BaseAgent


class FinancialDueDiligenceAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name

        balance = await self._run_in_thread(self.provider.balance_sheet)
        financials = await self._run_in_thread(self.provider.financials)
        cashflow = await self._run_in_thread(self.provider.cashflow)

        liquidity = self._liquidity(info, balance)
        solvency = self._solvency(info, balance)
        profitability = self._profitability(info, financials)
        cash_flow = self._cashflow_analysis(cashflow, info)
        red_flags = self._find_red_flags(liquidity, solvency, profitability, cash_flow)
        overall = self._overall_health(liquidity, solvency, profitability, cash_flow, red_flags)

        return {
            "agent": "Financial Due Diligence",
            "summary": f"Deep-dive financial health check for {name} ({self.stock_name})",
            "financial_health": {
                "liquidity": liquidity,
                "solvency": solvency,
                "profitability": profitability,
                "cash_flow": cash_flow,
            },
            "red_flags": red_flags,
            "overall_health": overall,
        }

    def _get_financial_val(self, df, label, default=None):
        if df is None:
            return default
        try:
            if label in df.index:
                val = df.loc[label].iloc[0]
                if val is not None:
                    return float(val)
        except Exception:
            pass
        return default

    def _liquidity(self, info, balance):
        cash = info.get("totalCash") or self._get_financial_val(balance, "Cash Cash Equivalents And Short Term Investments") or info.get("cash")
        current_assets = self._get_financial_val(balance, "Current Assets")
        current_liabilities = self._get_financial_val(balance, "Current Liabilities")
        current_ratio = round(current_assets / current_liabilities, 2) if current_assets and current_liabilities else None
        quick_ratio = round((current_assets - (info.get("inventory") or 0)) / current_liabilities, 2) if current_assets and current_liabilities else None
        parts = []
        if current_ratio and current_ratio > 1.5:
            parts.append("Strong liquidity position with ample current assets")
        elif current_ratio and current_ratio < 1:
            parts.append("Tight liquidity — current liabilities exceed current assets")
        elif current_ratio:
            parts.append("Adequate liquidity")
        return {
            "current_ratio": current_ratio,
            "quick_ratio": quick_ratio,
            "cash_reserves": f"${cash / 1e9:.2f}B" if cash else "N/A",
            "assessment": ". ".join(parts) if parts else "Liquidity data not fully available"
        }

    def _solvency(self, info, balance):
        total_debt = info.get("totalDebt") or self._get_financial_val(balance, "Total Debt")
        de = info.get("debtToEquity")
        ebit = self._get_financial_val(self.provider.financials(), "EBIT")
        interest = info.get("interestExpense") or self._get_financial_val(self.provider.financials(), "Interest Expense Non Operating") or 1
        interest_coverage = round(ebit / abs(interest), 2) if ebit and interest and interest != 0 else None
        parts = []
        if de is not None and de < 50:
            parts.append(f"Low leverage with debt-to-equity of {de:.1f}%")
        elif de is not None and de > 100:
            parts.append(f"Elevated debt levels (D/E {de:.1f}%)")
        if interest_coverage and interest_coverage > 5:
            parts.append(f"Earnings cover interest {interest_coverage}x — comfortable")
        elif interest_coverage and interest_coverage < 2:
            parts.append("Interest coverage is thin — potential stress")
        return {
            "debt_to_equity": f"{de:.1f}%" if de is not None else "N/A",
            "total_debt": f"${total_debt / 1e9:.2f}B" if total_debt else "N/A",
            "interest_coverage": interest_coverage,
            "assessment": ". ".join(parts) if parts else "Solvency data not fully available"
        }

    def _profitability(self, info, financials):
        gross = info.get("grossMargins")
        op = info.get("operatingMargins")
        net = info.get("profitMargins")
        roe = info.get("returnOnEquity")
        roic = info.get("returnOnCapital") or info.get("returnOnInvestedCapital")

        def pct(v):
            return f"{v * 100:.1f}%" if v is not None else "N/A"

        parts = []
        if net and net > 0.15:
            parts.append(f"Healthy net margin of {pct(net)}")
        elif net and net < 0.05:
            parts.append(f"Thin margins at {pct(net)}")
        if roe and roe > 0.15:
            parts.append(f"Strong ROE of {pct(roe)}")
        if gross and gross > 0.40:
            parts.append(f"Impressive gross margin of {pct(gross)}")
        return {
            "gross_margin": pct(gross),
            "operating_margin": pct(op),
            "net_margin": pct(net),
            "roe": pct(roe),
            "roic": pct(roic),
            "assessment": ". ".join(parts) if parts else "Profitability data not fully available"
        }

    def _cashflow_analysis(self, cashflow, info):
        op_cf = self._get_financial_val(cashflow, "Operating Cash Flow") or info.get("operatingCashFlow")
        fcf = self._get_financial_val(cashflow, "Free Cash Flow") or info.get("freeCashflow")
        capex = self._get_financial_val(cashflow, "Capital Expenditure") or info.get("capitalExpenditures")
        mcap = info.get("marketCap")
        fcf_yield = round(abs(fcf) / mcap * 100, 2) if fcf and mcap else None
        parts = []
        if fcf and fcf > 0:
            parts.append("Positive free cash flow indicates self-funding capability")
        if fcf_yield and fcf_yield > 3:
            parts.append(f"FCF yield of {fcf_yield:.1f}% is attractive")
        if op_cf and fcf:
            ratio = abs(fcf) / abs(op_cf) if op_cf != 0 else 0
            parts.append("High FCF conversion from operations" if ratio > 0.5 else "Moderate FCF conversion")
        return {
            "operating_cf": f"${abs(op_cf) / 1e9:.2f}B" if op_cf else "N/A",
            "free_cf": f"${abs(fcf) / 1e9:.2f}B" if fcf else "N/A",
            "fcf_yield": f"{fcf_yield:.1f}%" if fcf_yield else "N/A",
            "capex": f"${abs(capex) / 1e9:.2f}B" if capex else "N/A",
            "assessment": ". ".join(parts) if parts else "Cash flow data not fully available"
        }

    def _find_red_flags(self, liquidity, solvency, profitability, cash_flow):
        flags = []
        if liquidity.get("current_ratio") and liquidity["current_ratio"] < 1:
            flags.append("Current ratio below 1.0 — potential liquidity risk")
        if solvency.get("interest_coverage") and solvency["interest_coverage"] < 2:
            flags.append("Interest coverage below 2x — earnings may not cover debt costs")
        nm = profitability.get("net_margin", "N/A")
        if nm != "N/A":
            try:
                if float(nm.replace("%", "")) < 2:
                    flags.append("Net margin below 2% — very thin profitability")
            except ValueError:
                pass
        fy = cash_flow.get("fcf_yield", "N/A")
        if fy != "N/A":
            try:
                if float(fy.replace("%", "")) < 0:
                    flags.append("Negative free cash flow yield — may require external financing")
            except ValueError:
                pass
        return flags

    def _overall_health(self, liquidity, solvency, profitability, cash_flow, red_flags):
        score = 0
        if liquidity.get("current_ratio") and liquidity["current_ratio"] > 1.5:
            score += 2
        elif liquidity.get("current_ratio") and liquidity["current_ratio"] > 1:
            score += 1
        if solvency.get("interest_coverage") and solvency["interest_coverage"] > 5:
            score += 2
        elif solvency.get("interest_coverage") and solvency["interest_coverage"] > 2:
            score += 1
        nm = profitability.get("net_margin", "N/A")
        if nm != "N/A":
            try:
                nm_val = float(nm.replace("%", ""))
                if nm_val > 15:
                    score += 2
                elif nm_val > 5:
                    score += 1
            except ValueError:
                pass
        fy = cash_flow.get("fcf_yield", "N/A")
        if fy != "N/A":
            try:
                fy_val = float(fy.replace("%", ""))
                if fy_val > 5:
                    score += 2
                elif fy_val > 0:
                    score += 1
            except ValueError:
                pass
        score -= len(red_flags)
        if score >= 5:
            return "Strong"
        elif score >= 2:
            return "Fair"
        else:
            return "Weak"
