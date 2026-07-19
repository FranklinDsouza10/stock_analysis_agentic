from .base import BaseAgent


class BusinessQualityAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name

        fs = await self._run_in_thread(self.provider.financials, 5)
        bs = await self._run_in_thread(self.provider.balance_sheet, 5)
        cf = await self._run_in_thread(self.provider.cashflow, 5)

        margins = self._margin_analysis(fs)
        roe_roic = self._roe_roic_analysis(fs, bs)
        consistency = self._consistency_score(fs)
        moat_score, moat_label = self._moat_assessment(info, margins, roe_roic, consistency, cf)

        return {
            "agent": "Business Quality & Moat",
            "summary": f"Competitive advantage and earnings quality for {name} ({self.stock_name})",
            "profitability_trend": margins,
            "returns_profile": roe_roic,
            "consistency": consistency,
            "moat_assessment": moat_label,
            "moat_score": moat_score,
            "verdict": self._verdict(name, moat_score, roe_roic, margins),
        }

    def _margin_analysis(self, fs):
        if fs is None:
            return {}
        revs = self._series(fs, "Total Revenue")
        gross = self._series(fs, "Gross Profit")
        op = self._series(fs, "Operating Income")
        net = self._series(fs, "Net Income")
        rnd = self._series(fs, "Research And Development")
        sga = self._series(fs, "Selling General And Administration")

        gross_margins = [g / r * 100 if r and g else None for g, r in zip(gross, revs)]
        op_margins = [o / r * 100 if r and o else None for o, r in zip(op, revs)]
        net_margins = [n / r * 100 if r and n else None for n, r in zip(net, revs)]
        rnd_pct = [x / r * 100 if r and x else None for x, r in zip(rnd, revs)] if rnd else []
        sga_pct = [x / r * 100 if r and x else None for x, r in zip(sga, revs)] if sga else []

        def avg(vals):
            clean = [v for v in vals if v is not None]
            return round(sum(clean) / len(clean), 1) if clean else None

        return {
            "latest_gross_margin": f"{gross_margins[0]:.1f}%" if gross_margins and gross_margins[0] else "N/A",
            "latest_operating_margin": f"{op_margins[0]:.1f}%" if op_margins and op_margins[0] else "N/A",
            "latest_net_margin": f"{net_margins[0]:.1f}%" if net_margins and net_margins[0] else "N/A",
            "3yr_avg_gross_margin": f"{avg(gross_margins):.1f}%" if avg(gross_margins) else "N/A",
            "3yr_avg_operating_margin": f"{avg(op_margins):.1f}%" if avg(op_margins) else "N/A",
            "3yr_avg_net_margin": f"{avg(net_margins):.1f}%" if avg(net_margins) else "N/A",
            "rnd_to_revenue": f"{avg(rnd_pct):.1f}%" if avg(rnd_pct) else "N/A",
            "sga_to_revenue": f"{avg(sga_pct):.1f}%" if avg(sga_pct) else "N/A",
            "trend": "stable"
        }

    def _roe_roic_analysis(self, fs, bs):
        if fs is None or bs is None:
            return {}
        net = self._series(fs, "Net Income")
        equity = self._series(bs, "Stockholders Equity")
        total_assets = self._series(bs, "Total Assets")
        current_liab = self._series(bs, "Current Liabilities")
        cash = self._series(bs, "Cash Cash Equivalents And Short Term Investments")

        roes = [n / e * 100 if n and e and e != 0 else None for n, e in zip(net, equity)]
        roas = [n / a * 100 if n and a and a != 0 else None for n, a in zip(net, total_assets)]

        # Rough ROIC: Net Income / (Total Assets - Cash - Current Liabilities)
        roics = []
        for i in range(min(len(net), len(total_assets), len(cash), len(current_liab))):
            n, a, c, cl = net[i], total_assets[i], cash[i] if i < len(cash) else 0, current_liab[i] if i < len(current_liab) else 0
            invested = a - c - cl
            if n and invested and invested > 0:
                roics.append(n / invested * 100)

        def avg(vals):
            clean = [v for v in vals if v is not None]
            return round(sum(clean) / len(clean), 1) if clean else None

        return {
            "latest_roe": f"{roes[0]:.1f}%" if roes and roes[0] else "N/A",
            "3yr_avg_roe": f"{avg(roes):.1f}%" if avg(roes) else "N/A",
            "latest_roa": f"{roas[0]:.1f}%" if roas and roas[0] else "N/A",
            "3yr_avg_roic": f"{avg(roics):.1f}%" if avg(roics) else "N/A",
        }

    def _consistency_score(self, fs):
        if fs is None:
            return {"score": "N/A", "revenue_growth_years": 0}
        revs = self._series(fs, "Total Revenue")
        net = self._series(fs, "Net Income")
        growth_years = 0
        profit_years = 0
        for i in range(len(revs) - 1):
            if revs[i] and revs[i + 1] and revs[i] > revs[i + 1]:
                growth_years += 1
        for n in net:
            if n and n > 0:
                profit_years += 1
        return {
            "score": f"{growth_years}/{len(revs) - 1}" if len(revs) > 1 else "N/A",
            "revenue_growth_years": growth_years,
            "total_years": max(len(revs) - 1, 0),
            "profitable_years": profit_years,
            "total_profit_years": len(net),
        }

    def _moat_assessment(self, info, margins, roe_roic, consistency, cf):
        score = 0
        reasons = []

        latest_net_margin = None
        if margins.get("latest_net_margin", "N/A") != "N/A":
            try:
                latest_net_margin = float(margins["latest_net_margin"].replace("%", ""))
            except ValueError:
                pass
        if latest_net_margin and latest_net_margin > 20:
            score += 3
            reasons.append(f"wide net margin ({latest_net_margin:.1f}%)")
        elif latest_net_margin and latest_net_margin > 10:
            score += 2
            reasons.append(f"good net margin ({latest_net_margin:.1f}%)")
        elif latest_net_margin and latest_net_margin > 5:
            score += 1

        latest_roe = None
        if roe_roic.get("latest_roe", "N/A") != "N/A":
            try:
                latest_roe = float(roe_roic["latest_roe"].replace("%", ""))
            except ValueError:
                pass
        if latest_roe and latest_roe > 20:
            score += 3
            reasons.append(f"exceptional ROE ({latest_roe:.1f}%)")
        elif latest_roe and latest_roe > 15:
            score += 2
            reasons.append(f"strong ROE ({latest_roe:.1f}%)")
        elif latest_roe and latest_roe > 10:
            score += 1

        de = info.get("debtToEquity")
        if de is not None and de < 30:
            score += 2
            reasons.append("low leverage")
        elif de is not None and de < 60:
            score += 1

        avg_roic = None
        if roe_roic.get("3yr_avg_roic", "N/A") != "N/A":
            try:
                avg_roic = float(roe_roic["3yr_avg_roic"].replace("%", ""))
            except ValueError:
                pass
        if avg_roic and avg_roic > 15:
            score += 2
            reasons.append("high ROIC > 15%")
        elif avg_roic and avg_roic > 10:
            score += 1

        fcf = info.get("freeCashflow")
        if fcf and fcf > 0:
            score += 1
            reasons.append("positive FCF")

        de = info.get("debtToEquity")
        if de is not None and de > 100:
            score -= 2
            reasons.append("high leverage penalty")

        if 0 <= score <= 3:
            label = "Weak / No Moat — lacks durable competitive advantage"
        elif score <= 5:
            label = "Narrow Moat — some advantages but limited durability"
        elif score <= 8:
            label = "Wide Moat — strong and durable competitive advantages"
        else:
            label = "Very Wide Moat — exceptional competitive position"

        return score, label

    def _verdict(self, name, moat_score, roe_roic, margins):
        parts = [f"{name}"]
        if moat_score >= 6:
            parts.append("possesses a strong economic moat with durable competitive advantages.")
        elif moat_score >= 3:
            parts.append("has some competitive advantages but faces competitive pressures.")
        else:
            parts.append("has limited competitive protections in its market.")

        latest_roe = roe_roic.get("latest_roe", "N/A")
        if latest_roe != "N/A":
            parts.append(f"ROE of {latest_roe}")

        latest_net = margins.get("latest_net_margin", "N/A")
        if latest_net != "N/A":
            parts.append(f"and net margin of {latest_net}")

        return " ".join(parts) + "."
