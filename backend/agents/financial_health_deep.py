from .base import BaseAgent


class FinancialHealthDeepAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name

        fs = await self._run_in_thread(self.provider.financials, 5)
        bs = await self._run_in_thread(self.provider.balance_sheet, 5)
        cf = await self._run_in_thread(self.provider.cashflow, 5)

        owner_earnings = self._owner_earnings(info, cf, fs)
        earnings_quality = self._earnings_quality(cf, fs)
        balance_strength = self._balance_strength(info, bs)
        z_score = self._altman_z(info, fs, bs)
        overall, score = self._overall_health(owner_earnings, earnings_quality, balance_strength)

        return {
            "agent": "Financial Health Deep Dive",
            "summary": f"Earnings quality and balance sheet strength for {name} ({self.stock_name})",
            "owner_earnings": owner_earnings,
            "earnings_quality": earnings_quality,
            "balance_sheet_strength": balance_strength,
            "altman_z_score": z_score,
            "overall_health": overall,
            "health_score": score,
            "verdict": self._verdict(name, overall, owner_earnings),
        }

    def _owner_earnings(self, info, cf, fs):
        """Buffett's Owner Earnings = Net Income + Depreciation +/- Other Non-Cash Charges - Maintenance Capex"""
        net = info.get("netIncomeToCommon")
        if net is None and fs is not None:
            series = self._series(fs, "Net Income")
            net = series[0] if series else None

        depr = None
        if cf is not None:
            depr_series = self._series(cf, "Depreciation Amortization Depletion") or self._series(cf, "Depreciation And Amortization")
            depr = depr_series[0] if depr_series else None

        sbc = None
        if cf is not None:
            sbc_series = self._series(cf, "Stock Based Compensation")
            sbc = sbc_series[0] if sbc_series else None

        # Use total capex as a proxy for maintenance capex (conservative)
        total_capex = info.get("capitalExpenditures")
        if total_capex is None and cf is not None:
            capex_series = self._series(cf, "Capital Expenditure")
            total_capex = capex_series[0] if capex_series else None

        shares = info.get("sharesOutstanding")

        if net is None:
            return {"owner_earnings": "N/A", "per_share": "N/A"}

        owner_earnings = net
        if depr:
            owner_earnings += depr
        if sbc:
            owner_earnings -= sbc
        if total_capex:
            owner_earnings += total_capex  # capex is negative, so adding = subtracting

        oe_per_share = owner_earnings / shares if shares else None

        pe_on_oe = None
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if price and oe_per_share and oe_per_share > 0:
            pe_on_oe = price / oe_per_share

        return {
            "owner_earnings": self._billions(owner_earnings),
            "owner_earnings_per_share": f"${self._fmt(oe_per_share)}" if oe_per_share else "N/A",
            "pe_on_owner_earnings": self._fmt(pe_on_oe),
            "reported_net_income": self._billions(net),
        }

    def _earnings_quality(self, cf, fs):
        """Check quality: CFO vs Net Income, SBC as % of CFO, consistency"""
        if cf is None or fs is None:
            return {}
        cfo_series = self._series(cf, "Operating Cash Flow")
        ni_series = self._series(fs, "Net Income")
        sbc_series = self._series(cf, "Stock Based Compensation")

        if not cfo_series or not ni_series:
            return {}

        ratios = []
        for cfo, ni in zip(cfo_series, ni_series):
            if cfo and ni and ni != 0:
                ratios.append(cfo / ni)

        sbc_pct = []
        for sbc, cfo in zip(sbc_series, cfo_series):
            if sbc and cfo and cfo != 0:
                sbc_pct.append(abs(sbc) / abs(cfo) * 100)

        latest_ratio = ratios[0] if ratios else None
        avg_ratio = sum(ratios) / len(ratios) if ratios else None

        quality_label = "Excellent" if avg_ratio and avg_ratio > 1.2 else \
                        "Good" if avg_ratio and avg_ratio > 1.0 else \
                        "Fair" if avg_ratio and avg_ratio > 0.8 else "Poor"

        return {
            "cfo_to_net_income": f"{latest_ratio:.2f}x" if latest_ratio else "N/A",
            "3yr_avg_cfo_to_ni": f"{avg_ratio:.2f}x" if avg_ratio else "N/A",
            "sbc_as_pct_of_cfo": f"{sbc_pct[0]:.1f}%" if sbc_pct else "N/A",
            "earnings_quality": quality_label,
        }

    def _balance_strength(self, info, bs):
        cr = info.get("currentRatio")
        de = info.get("debtToEquity")
        cash = info.get("totalCash")
        total_debt = info.get("totalDebt")

        if bs is not None:
            total_assets_series = self._series(bs, "Total Assets")
            equity_series = self._series(bs, "Stockholders Equity")
            goodwill_series = self._series(bs, "Goodwill And Other Intangible Assets")

        cash_to_debt = None
        if cash and total_debt and total_debt > 0:
            cash_to_debt = cash / total_debt

        tangible_equity = None
        if equity_series and equity_series[0] and goodwill_series and goodwill_series[0]:
            tangible_equity = equity_series[0] - goodwill_series[0]

        return {
            "current_ratio": self._fmt(cr),
            "debt_to_equity": f"{de:.1f}%" if de else "N/A",
            "cash_to_debt": f"{cash_to_debt:.2f}x" if cash_to_debt else "N/A",
            "tangible_book_value": self._billions(tangible_equity) if tangible_equity else "N/A",
        }

    def _altman_z(self, info, fs, bs):
        """Simplified Altman Z-Score for non-manufacturing (Z'' Score)"""
        if fs is None or bs is None:
            return {"score": "N/A", "zone": "N/A"}

        net_income_series = self._series(fs, "Net Income")
        total_assets_series = self._series(bs, "Total Assets")
        current_assets_series = self._series(bs, "Current Assets")
        current_liab_series = self._series(bs, "Current Liabilities")
        equity_series = self._series(bs, "Stockholders Equity")
        total_liab_series = self._series(bs, "Total Liabilities Net Minority Interest")
        revenue_series = self._series(fs, "Total Revenue")

        if not all([net_income_series, total_assets_series, revenue_series]):
            return {"score": "N/A", "zone": "N/A"}

        ni = net_income_series[0]
        ta = total_assets_series[0]
        rev = revenue_series[0]
        ca = current_assets_series[0] if current_assets_series else 0
        cl = current_liab_series[0] if current_liab_series else 0
        eq = equity_series[0] if equity_series else 0
        tl = total_liab_series[0] if total_liab_series else 0

        if not all([ni, ta, rev]) or ta == 0:
            return {"score": "N/A", "zone": "N/A"}

        A = (ca - cl) / ta if ta else 0  # Working capital / Total assets
        B = (ni + 0) / ta if ta else 0   # Retained earnings approximated by net income
        C = ni / ta if ta else 0          # EBIT approximated by net income
        D = eq / tl if tl and tl != 0 else 0  # Market cap / Total liabilities (using book equity)

        z_score = 6.56 * A + 3.26 * B + 6.72 * C + 1.05 * D

        if z_score > 2.6:
            zone = "Safe"
        elif z_score > 1.1:
            zone = "Grey Zone"
        else:
            zone = "Distress Zone"

        return {"score": round(z_score, 2), "zone": zone}

    def _overall_health(self, owner_earnings, earnings_quality, balance_strength):
        score = 0

        pe_oe = owner_earnings.get("pe_on_owner_earnings")
        if pe_oe and pe_oe != "N/A":
            try:
                p = float(pe_oe)
                if p < 10:
                    score += 3
                elif p < 15:
                    score += 2
                elif p < 20:
                    score += 1
                else:
                    score -= 1
            except ValueError:
                pass

        eq = earnings_quality.get("earnings_quality")
        if eq == "Excellent":
            score += 2
        elif eq == "Good":
            score += 1
        elif eq == "Poor":
            score -= 2

        de = balance_strength.get("debt_to_equity", "N/A")
        if de != "N/A":
            try:
                d = float(de.replace("%", ""))
                if d < 30:
                    score += 2
                elif d < 60:
                    score += 1
                elif d > 100:
                    score -= 2
            except ValueError:
                pass

        if score >= 5:
            return "Excellent", score
        elif score >= 3:
            return "Good", score
        elif score >= 1:
            return "Fair", score
        else:
            return "Weak", score

    def _verdict(self, name, overall, owner_earnings):
        parts = [f"{name}"]
        parts.append(f"financial health is {overall.lower()}.")
        pe_oe = owner_earnings.get("pe_on_owner_earnings")
        if pe_oe and pe_oe != "N/A":
            try:
                p = float(pe_oe)
                if p < 10:
                    parts.append(f"Trading at {p:.1f}x owner earnings — attractive for value investors.")
                elif p < 15:
                    parts.append(f"Owner earnings P/E of {p:.1f}x — reasonable valuation.")
                else:
                    parts.append(f"Owner earnings P/E of {p:.1f}x — premium to intrinsic estimate.")
            except ValueError:
                pass
        return " ".join(parts)
