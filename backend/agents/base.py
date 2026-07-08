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

    async def _run_in_thread(self, fn, *args):
        return await asyncio.to_thread(fn, *args)

    @abstractmethod
    async def analyze(self) -> dict:
        pass
