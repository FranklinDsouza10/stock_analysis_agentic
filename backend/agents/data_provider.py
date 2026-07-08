import yfinance as yf


class StockDataProvider:
    """Fetches and caches all yfinance data for a ticker in one shot."""

    def __init__(self, stock_name: str):
        self.stock_name = stock_name
        self._ticker = yf.Ticker(stock_name)
        self._info = None
        self._news = None
        self._recommendations = None
        self._price_targets = None
        self._balance_sheet = None
        self._financials = None
        self._cashflow = None

    def _fetch(self):
        if self._info is not None:
            return
        self._info = self._ticker.info
        if not self._info:
            raise ValueError(f"No data returned for '{self.stock_name}'")
        if self._info.get("currentPrice") is None and self._info.get("regularMarketPrice") is None:
            raise ValueError(f"Could not find price data for '{self.stock_name}'")

    def info(self) -> dict:
        self._fetch()
        return self._info

    def news(self) -> list:
        if self._news is None:
            self._fetch()
            self._news = self._ticker.news or []
        return self._news

    def recommendations(self):
        if self._recommendations is None:
            self._fetch()
            try:
                self._recommendations = self._ticker.recommendations
            except Exception:
                self._recommendations = None
        return self._recommendations

    def price_targets(self):
        if self._price_targets is None:
            self._fetch()
            try:
                self._price_targets = self._ticker.analyst_price_targets if hasattr(self._ticker, 'analyst_price_targets') else {}
            except Exception:
                self._price_targets = {}
        return self._price_targets

    def balance_sheet(self):
        if self._balance_sheet is None:
            self._fetch()
            try:
                self._balance_sheet = self._ticker.balance_sheet
            except Exception:
                self._balance_sheet = None
        return self._balance_sheet

    def financials(self):
        if self._financials is None:
            self._fetch()
            try:
                self._financials = self._ticker.financials
            except Exception:
                self._financials = None
        return self._financials

    def cashflow(self):
        if self._cashflow is None:
            self._fetch()
            try:
                self._cashflow = self._ticker.cashflow
            except Exception:
                self._cashflow = None
        return self._cashflow
