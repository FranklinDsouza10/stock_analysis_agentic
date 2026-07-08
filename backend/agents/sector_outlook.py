import yfinance as yf
from .base import BaseAgent


class SectorOutlookAgent(BaseAgent):
    async def analyze(self) -> dict:
        info = self._info()
        sector = info.get("sector") or "Unknown"
        industry = info.get("industry") or "Unknown"
        name = info.get("shortName") or self.stock_name

        peer_tickers = self._find_sector_peers(sector)
        sector_metrics = await self._run_in_thread(self._compute_sector_metrics, peer_tickers)
        trends, outlook, risks = self._sector_analysis(sector, industry, sector_metrics, name)

        return {
            "agent": "Sector Outlook",
            "summary": f"Sector trends affecting {name} ({self.stock_name})",
            "sector": sector,
            "industry": industry,
            "peer_count": len(peer_tickers),
            "sector_metrics": sector_metrics,
            "trends": trends,
            "outlook": outlook,
            "risk_factors": risks,
        }

    def _find_sector_peers(self, sector):
        sector_etfs = {
            "Technology": ["MSFT", "GOOGL", "AMZN", "NVDA", "META"],
            "Healthcare": ["JNJ", "UNH", "PFE", "LLY", "TMO"],
            "Financial Services": ["JPM", "BAC", "V", "MA", "GS"],
            "Consumer Cyclical": ["AMZN", "TSLA", "HD", "MCD", "NKE"],
            "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "CMCSA"],
            "Energy": ["XOM", "CVX", "COP", "SLB", "OXY"],
            "Industrials": ["CAT", "BA", "GE", "HON", "UPS"],
            "Consumer Defensive": ["PG", "KO", "PEP", "WMT", "COST"],
            "Real Estate": ["PLD", "AMT", "EQIX", "PSA", "O"],
            "Basic Materials": ["LIN", "SHW", "APD", "NEM", "DOW"],
            "Utilities": ["NEE", "DUK", "SO", "D", "AEP"],
        }
        candidates = sector_etfs.get(sector, [])
        return [t for t in candidates if t.upper() != self.stock_name.upper()][:5]

    def _compute_sector_metrics(self, tickers):
        if not tickers:
            return {}
        count = len(tickers)
        total_pe = 0
        pe_count = 0
        total_growth = 0
        growth_count = 0
        for t in tickers:
            try:
                s = yf.Ticker(t).info
                pe = s.get("trailingPE")
                g = s.get("revenueGrowth")
                if pe:
                    total_pe += pe
                    pe_count += 1
                if g is not None:
                    total_growth += g
                    growth_count += 1
            except Exception:
                pass
        return {
            "avg_pe": round(total_pe / pe_count, 2) if pe_count else "N/A",
            "avg_revenue_growth": f"{total_growth / growth_count * 100:.1f}%" if growth_count else "N/A",
            "sample_size": count,
        }

    def _sector_analysis(self, sector, industry, metrics, name):
        trends_map = {
            "Technology": [
                "AI/ML adoption accelerating across all segments",
                "Cloud migration driving recurring revenue models",
                "Cybersecurity spending growing at 14% CAGR",
                "Edge computing and IoT expanding addressable markets",
            ],
            "Healthcare": [
                "Aging population driving structural demand growth",
                "Precision medicine and gene therapy gaining traction",
                "Drug pricing reform remains a key policy risk",
                "Digital health and telemedicine adoption expanding",
            ],
            "Financial Services": [
                "Rising rate environment boosting net interest margins",
                "Fintech disruption pushing incumbents to innovate",
                "Regulatory tightening around capital requirements",
                "Digital payments growth continuing at double-digits",
            ],
            "Energy": [
                "Energy transition driving capital allocation shifts",
                "Oil & gas supply discipline supporting prices",
                "Renewable investment reaching record levels",
                "Carbon capture and hydrogen emerging as growth areas",
            ],
        }
        outlook_map = {
            "Technology": f"The Technology sector maintains strong structural tailwinds from digital transformation and AI adoption. Companies with proprietary technology and recurring revenue streams are best positioned.",
            "Healthcare": f"The Healthcare sector benefits from secular demand drivers, though regulatory and pricing pressures create near-term uncertainty.",
            "Financial Services": f"The Financial sector faces a mixed environment with supportive macro conditions offset by regulatory scrutiny.",
            "Energy": f"The Energy sector is navigating the dual challenge of meeting current demand while investing in the energy transition.",
        }
        risk_map = {
            "Technology": ["Regulatory antitrust actions in big tech", "Rising interest rates compressing growth valuations", "Geopolitical supply chain disruptions"],
            "Healthcare": ["Drug pricing legislation risk", "Patent cliff exposure for major products", "Clinical trial failures"],
            "Financial Services": ["Credit cycle deterioration in a slowdown", "Regulatory capital requirement increases", "Fintech disintermediation"],
            "Energy": ["Energy transition regulatory headwinds", "Commodity price volatility", "Stranded asset risk from climate policy"],
        }
        trends = trends_map.get(sector, ["Sector-specific trends data being gathered"])
        outlook = outlook_map.get(sector, f"The {sector} sector outlook remains tied to macroeconomic conditions.")
        risks = risk_map.get(sector, ["Regulatory changes", "Macroeconomic shifts", "Competitive pressures"])
        return trends, f"For {name}: {outlook}", risks
