import yfinance as yf
from .base import BaseAgent


class PeerValueComparisonAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        sector = info.get("sector") or "Unknown"
        name = info.get("shortName") or self.stock_name
        price = info.get("currentPrice") or info.get("regularMarketPrice")

        peer_tickers = self._find_peers(sector)
        peers = await self._run_in_thread(self._fetch_peer_data, peer_tickers, info)
        ranking = self._rank_value(info, peers)
        verdict = self._verdict(name, info, ranking)

        return {
            "agent": "Peer Value Comparison",
            "summary": f"Value ranking of {name} ({self.stock_name}) vs sector peers",
            "sector": sector,
            "peers": peers,
            "ranking": ranking,
            "verdict": verdict,
        }

    def _find_peers(self, sector):
        sector_peers = {
            "Technology": ["MSFT", "GOOGL", "AMZN", "META", "CRM", "ADBE", "ORCL", "IBM", "NVDA", "INTC"],
            "Healthcare": ["JNJ", "PFE", "MRK", "ABBV", "LLY", "UNH", "TMO", "ABT", "BMY", "AMGN"],
            "Financial Services": ["JPM", "BAC", "WFC", "GS", "MS", "V", "MA", "BLK", "AXP", "C"],
            "Consumer Cyclical": ["AMZN", "TSLA", "HD", "MCD", "NKE", "SBUX", "LOW", "GM", "F", "BKNG"],
            "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "T", "VZ", "CMCSA", "CHTR", "EA", "TTWO"],
            "Energy": ["XOM", "CVX", "COP", "EOG", "SLB", "OXY", "PSX", "MPC", "VLO", "WMB"],
            "Industrials": ["CAT", "BA", "GE", "HON", "UPS", "UNP", "RTX", "LMT", "MMM", "ETN"],
            "Consumer Defensive": ["PG", "KO", "PEP", "WMT", "COST", "CL", "KMB", "GIS", "K", "SYY"],
            "Real Estate": ["PLD", "AMT", "EQIX", "PSA", "O", "DLR", "SPG", "WELL", "AVB", "CCI"],
            "Basic Materials": ["LIN", "SHW", "APD", "ECL", "NEM", "DOW", "DD", "PPG", "LYB", "FCX"],
            "Utilities": ["NEE", "DUK", "SO", "D", "AEP", "EXC", "SRE", "XEL", "PEG", "ED"],
        }
        return sector_peers.get(sector, ["MSFT", "GOOGL", "AMZN", "META"])[:8]

    def _fetch_peer_data(self, tickers, my_info):
        my_pe = my_info.get("trailingPE")
        my_pb = my_info.get("priceToBook")
        my_ev_ebitda = my_info.get("enterpriseToEbitda")
        my_fcf = my_info.get("freeCashflow")
        my_mcap = my_info.get("marketCap")
        my_fcf_yield = abs(my_fcf) / my_mcap if my_fcf and my_mcap else None

        peers = []
        for t in tickers:
            try:
                s = yf.Ticker(t).info
                mcap = s.get("marketCap")
                fcf = s.get("freeCashflow")
                peers.append({
                    "ticker": t,
                    "name": s.get("shortName") or t,
                    "market_cap": f"${mcap / 1e9:.1f}B" if mcap else "N/A",
                    "pe_ratio": self._fmt(s.get("trailingPE")),
                    "price_to_book": self._fmt(s.get("priceToBook")),
                    "ev_ebitda": self._fmt(s.get("enterpriseToEbitda")),
                    "fcf_yield": f"{abs(fcf) / mcap * 100:.1f}%" if fcf and mcap else "N/A",
                    "div_yield": f"{s.get('dividendYield', 0) * 100:.2f}%" if s.get("dividendYield") else "N/A",
                })
            except Exception:
                pass
        return peers

    def _rank_value(self, my_info, peers):
        my_pe = my_info.get("trailingPE")
        my_pb = my_info.get("priceToBook")
        my_ev_ebitda = my_info.get("enterpriseToEbitda")

        def pct_rank(val, others):
            if val is None or not others:
                return None
            sorted_vals = sorted(others)
            count = len(sorted_vals)
            for i, v in enumerate(sorted_vals):
                if val <= v:
                    return round((i + 1) / count * 100)
            return 100

        pe_vals = []
        pb_vals = []
        ev_vals = []
        for p in peers:
            try:
                pe = p.get("pe_ratio")
                if pe != "N/A":
                    pe_vals.append(float(pe))
                pb = p.get("price_to_book")
                if pb != "N/A":
                    pb_vals.append(float(pb))
                ev = p.get("ev_ebitda")
                if ev != "N/A":
                    ev_vals.append(float(ev))
            except (ValueError, TypeError):
                pass

        return {
            "pe_percentile": f"{pct_rank(my_pe, pe_vals)}%" if pct_rank(my_pe, pe_vals) is not None else "N/A",
            "pb_percentile": f"{pct_rank(my_pb, pb_vals)}%" if pct_rank(my_pb, pb_vals) is not None else "N/A",
            "ev_ebitda_percentile": f"{pct_rank(my_ev_ebitda, ev_vals)}%" if pct_rank(my_ev_ebitda, ev_vals) is not None else "N/A",
            "pe_vs_peers": self._pctile_text(pct_rank(my_pe, pe_vals)),
            "pb_vs_peers": self._pctile_text(pct_rank(my_pb, pb_vals)),
        }

    def _pctile_text(self, p):
        if p is None:
            return "N/A"
        if p <= 20:
            return "Cheapest in group"
        if p <= 40:
            return "Below average"
        if p <= 60:
            return "Around average"
        if p <= 80:
            return "Above average"
        return "Most expensive in group"

    def _verdict(self, name, info, ranking):
        parts = [f"Among its sector peers, {name}"]
        if ranking.get("pe_percentile", "N/A") != "N/A":
            parts.append(f"ranks at the {ranking['pe_percentile']} percentile on P/E ({ranking['pe_vs_peers'].lower()})")
        if ranking.get("pb_percentile", "N/A") != "N/A":
            parts.append(f"and {ranking['pb_percentile']} percentile on P/B ({ranking['pb_vs_peers'].lower()})")
        return ". ".join(parts) + "."
