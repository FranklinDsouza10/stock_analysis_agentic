import yfinance as yf
from .base import BaseAgent


class CompetitorBenchmarkingAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        sector = info.get("sector") or "Unknown"
        name = info.get("shortName") or self.stock_name

        peer_tickers = self._find_peers(sector)
        competitors = await self._run_in_thread(self._fetch_peer_data, peer_tickers)
        positioning = self._generate_positioning(name, info, competitors)

        return {
            "agent": "Competitor Benchmarking",
            "summary": f"{name} ({self.stock_name}) vs industry peers",
            "sector": sector,
            "competitors": competitors,
            "positioning": positioning,
        }

    def _find_peers(self, sector):
        sector_peers = {
            "Technology": ["MSFT", "GOOGL", "AMZN", "META", "CRM", "ADBE", "ORCL", "IBM"],
            "Healthcare": ["JNJ", "PFE", "MRK", "ABBV", "LLY", "UNH", "TMO", "ABT"],
            "Financial Services": ["JPM", "BAC", "WFC", "GS", "MS", "V", "MA", "BLK"],
            "Consumer Cyclical": ["AMZN", "TSLA", "HD", "MCD", "NKE", "SBUX", "LOW", "GM"],
            "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "T", "VZ", "CMCSA"],
            "Energy": ["XOM", "CVX", "COP", "EOG", "SLB", "OXY", "PSX"],
            "Industrials": ["CAT", "BA", "GE", "HON", "UPS", "UNP", "RTX"],
            "Consumer Defensive": ["PG", "KO", "PEP", "WMT", "COST", "CL", "KMB"],
            "Real Estate": ["PLD", "AMT", "EQIX", "PSA", "O", "DLR", "SPG"],
            "Basic Materials": ["LIN", "SHW", "APD", "ECL", "NEM", "DOW"],
            "Utilities": ["NEE", "DUK", "SO", "D", "AEP", "EXC", "SRE"],
        }
        return sector_peers.get(sector, [])[:4]

    def _fetch_peer_data(self, tickers):
        competitors = []
        for t in tickers:
            try:
                s = yf.Ticker(t).info
                mcap = s.get("marketCap")
                competitors.append({
                    "ticker": t,
                    "name": s.get("shortName") or t,
                    "market_cap": f"${mcap / 1e9:.1f}B" if mcap else "N/A",
                    "pe_ratio": self._fmt(s.get("trailingPE")),
                    "revenue_growth": f"{s.get('revenueGrowth', 0) * 100:.1f}%" if s.get("revenueGrowth") is not None else "N/A",
                    "profit_margin": f"{s.get('profitMargins', 0) * 100:.1f}%" if s.get("profitMargins") is not None else "N/A",
                    "price": s.get("currentPrice") or s.get("regularMarketPrice"),
                })
            except Exception:
                pass
        return competitors

    def _generate_positioning(self, name, info, competitors):
        my_growth = info.get("revenueGrowth")
        my_margin = info.get("profitMargins")
        comp_growth = []
        comp_margin = []
        for c in competitors:
            try:
                cg = c.get("revenue_growth", "N/A")
                if cg != "N/A":
                    comp_growth.append(float(cg.replace("%", "")))
                cm = c.get("profit_margin", "N/A")
                if cm != "N/A":
                    comp_margin.append(float(cm.replace("%", "")))
            except (ValueError, TypeError):
                pass
        parts = [f"Within its peer group, {name}"]
        if my_growth is not None and comp_growth:
            avg = sum(comp_growth) / len(comp_growth)
            direction = "outpaces" if my_growth * 100 > avg else "lags"
            parts.append(f"{direction} peers in revenue growth ({my_growth * 100:.1f}% vs {avg:.1f}% avg)")
        if my_margin is not None and comp_margin:
            avg = sum(comp_margin) / len(comp_margin)
            direction = "enjoys superior" if my_margin * 100 > avg else "trails on"
            parts.append(f"{direction} profitability ({my_margin * 100:.1f}% vs {avg:.1f}% avg margin)")
        if len(parts) == 1:
            return f"{name} operates in a competitive landscape. Further analysis recommended for full benchmarking."
        return ". ".join(parts) + "."
