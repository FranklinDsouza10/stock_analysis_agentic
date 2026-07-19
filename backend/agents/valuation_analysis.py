from .base import BaseAgent


class ValuationAnalysisAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        name = info.get("shortName") or self.stock_name
        price = info.get("currentPrice") or info.get("regularMarketPrice")

        pe = info.get("trailingPE")
        fwd_pe = info.get("forwardPE")
        pb = info.get("priceToBook")
        ps = info.get("priceToSalesTrailing12Months")
        ev_ebitda = info.get("enterpriseToEbitda")
        ev_rev = info.get("enterpriseToRevenue")
        eps = info.get("trailingEps")
        bvps = info.get("bookValue")
        peg = info.get("pegRatio")
        fcf = info.get("freeCashflow")
        mcap = info.get("marketCap")
        div_yield = info.get("dividendYield")
        earnings_growth = info.get("earningsGrowth")
        rev_growth = info.get("revenueGrowth")
        shares = info.get("sharesOutstanding")

        fcf_yield = abs(fcf) / mcap if fcf and mcap else None
        fcf_per_share = abs(fcf) / shares if fcf and shares else None

        graham_number = self._graham_number(eps, bvps)
        graham_intrinsic = self._graham_intrinsic(eps, earnings_growth)
        dcf_estimate = self._dcf_intrinsic(fcf_per_share, shares, earnings_growth, mcap)

        best_intrinsic = None
        intrinsic_sources = [v for v in [graham_number, graham_intrinsic, dcf_estimate] if v is not None]
        if intrinsic_sources:
            raw = sum(intrinsic_sources) / len(intrinsic_sources)
            best_intrinsic = min(raw, price * 3) if price else raw

        if best_intrinsic and price:
            margin_of_safety = (best_intrinsic - price) / price * 100
        else:
            margin_of_safety = None

        multiples = {
            "current_price": f"${self._fmt(price)}",
            "trailing_pe": self._fmt(pe),
            "forward_pe": self._fmt(fwd_pe),
            "peg_ratio": self._fmt(peg),
            "price_to_book": self._fmt(pb),
            "price_to_sales": self._fmt(ps),
            "ev_to_ebitda": self._fmt(ev_ebitda),
            "ev_to_revenue": self._fmt(ev_rev),
            "fcf_yield": f"{fcf_yield * 100:.1f}%" if fcf_yield else "N/A",
            "dividend_yield": f"{div_yield * 100:.2f}%" if div_yield else "N/A",
        }

        value_estimates = {
            "graham_number": f"${self._fmt(graham_number)}" if graham_number else "N/A",
            "graham_intrinsic": f"${self._fmt(graham_intrinsic)}" if graham_intrinsic else "N/A",
            "dcf_estimate": f"${self._fmt(dcf_estimate)}" if dcf_estimate else "N/A",
            "avg_intrinsic_value": f"${self._fmt(best_intrinsic)}" if best_intrinsic else "N/A",
            "margin_of_safety": f"{margin_of_safety:.1f}%" if margin_of_safety is not None else "N/A",
        }

        verdict = self._verdict(margin_of_safety, pe, pb, fcf_yield, peg, name)

        return {
            "agent": "Valuation Analysis",
            "summary": f"Intrinsic value and margin of safety for {name} ({self.stock_name})",
            "multiples": multiples,
            "value_estimates": value_estimates,
            "verdict": verdict,
        }

    def _graham_number(self, eps, bvps):
        if eps and bvps and eps > 0 and bvps > 0:
            return (22.5 * eps * bvps) ** 0.5
        if eps and eps > 0:
            return (22.5 * eps * eps) ** 0.5
        return None

    def _graham_intrinsic(self, eps, growth):
        if eps and eps > 0 and growth is not None:
            g = growth * 100
            fair_pe = min(8.5 + 2 * g, 25)
            value = eps * fair_pe
            return value
        if eps and eps > 0:
            return eps * 15
        return None

    def _dcf_intrinsic(self, fcf_per_share, shares, growth, mcap):
        if fcf_per_share and fcf_per_share > 0 and growth is not None and shares:
            g = min(growth, 0.12)
            terminal_g = 0.03
            wacc = 0.10
            cf = fcf_per_share
            pv = 0
            for y in range(1, 6):
                cf *= (1 + g)
                pv += cf / ((1 + wacc) ** y)
            terminal = cf * (1 + terminal_g) / (wacc - terminal_g)
            pv += terminal / ((1 + wacc) ** 5)
            price = self._info().get("currentPrice") or self._info().get("regularMarketPrice")
            if price:
                return min(pv, price * 3)
            return pv
        return None

    def _verdict(self, mos, pe, pb, fcf_yield, peg, name):
        parts = [f"{name}"]
        if mos is not None and mos > 0:
            parts.append(f"trades at a {mos:.0f}% discount to estimated intrinsic value")
        elif mos is not None and mos < -50:
            parts.append(f"appears significantly overvalued ({abs(mos):.0f}% above intrinsic estimate)")
        elif mos is not None and mos < 0:
            parts.append(f"is slightly overvalued relative to intrinsic estimate")
        else:
            parts.append("valuation assessment requires more data")

        if pe and pe < 15:
            parts.append("with an attractive P/E ratio")
        elif pe and pe > 30:
            parts.append("but carries an elevated P/E multiple")
        if fcf_yield and fcf_yield > 0.05:
            parts.append(f"and a solid FCF yield of {fcf_yield * 100:.1f}%")
        if peg and peg < 1.0:
            parts.append(f"— PEG under 1.0 suggests undervaluation relative to growth")
        elif peg and peg > 2.0:
            parts.append(f"— PEG of {peg:.1f} suggests premium pricing for growth")
        if pb and pb < 1.5:
            parts.append(f"and modest price-to-book of {pb:.1f}")
        if mos is not None:
            if mos > 20:
                parts.append("— offers a meaningful margin of safety.")
            elif mos > 0:
                parts.append("— limited margin of safety.")
            else:
                parts.append("— no margin of safety.")
        return " ".join(parts)
