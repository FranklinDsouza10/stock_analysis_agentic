import asyncio
from abc import ABC, abstractmethod
from .data_provider import StockDataProvider


class BaseAgent(ABC):
    def __init__(self, provider: StockDataProvider):
        self.provider = provider
        self.stock_name = provider.stock_name

    def _info(self) -> dict:
        return self.provider.info()

    def _fmt(self, val, decimals=2):
        if val is None:
            return "N/A"
        if isinstance(val, (int, float)):
            return round(float(val), decimals)
        return val

    def _pct(self, v):
        if v is None:
            return "N/A"
        return f"{v * 100:.1f}%"

    def _billions(self, v):
        if v is None:
            return "N/A"
        return f"${v / 1e9:.2f}B"

    def _millions(self, v):
        if v is None:
            return "N/A"
        return f"${v / 1e6:.1f}M"

    def _smart_fmt(self, v):
        if v is None:
            return "N/A"
        if abs(v) >= 1e12:
            return f"${v / 1e12:.2f}T"
        if abs(v) >= 1e9:
            return f"${v / 1e9:.2f}B"
        if abs(v) >= 1e6:
            return f"${v / 1e6:.1f}M"
        if abs(v) >= 1e3:
            return f"${v / 1e3:.1f}K"
        return f"${v:.2f}"

    def _val_or_nan(self, v):
        if v is None:
            return float('nan')
        return float(v)

    def _series(self, df, label):
        if df is None:
            return []
        try:
            if label in df.index:
                return [float(v) if v is not None else None for v in df.loc[label]]
        except Exception:
            pass
        return []

    async def _run_in_thread(self, fn, *args):
        return await asyncio.to_thread(fn, *args)

    @abstractmethod
    async def analyze(self) -> dict:
        pass
