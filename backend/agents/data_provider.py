import yfinance as yf


class StockDataProvider:
    def __init__(self, stock_name: str):
        self.stock_name = stock_name
        self._ticker = yf.Ticker(stock_name)
        self._info = None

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
        self._fetch()
        return self._ticker.news or []

    def recommendations(self):
        self._fetch()
        try:
            return self._ticker.recommendations
        except Exception:
            return None

    def price_targets(self):
        self._fetch()
        try:
            return self._ticker.analyst_price_targets if hasattr(self._ticker, 'analyst_price_targets') else {}
        except Exception:
            return {}

    def financials(self, years=5):
        self._fetch()
        try:
            df = self._ticker.financials
            return df.iloc[:, :years] if df is not None and not df.empty else None
        except Exception:
            return None

    def balance_sheet(self, years=5):
        self._fetch()
        try:
            df = self._ticker.balance_sheet
            return df.iloc[:, :years] if df is not None and not df.empty else None
        except Exception:
            return None

    def cashflow(self, years=5):
        self._fetch()
        try:
            df = self._ticker.cashflow
            return df.iloc[:, :years] if df is not None and not df.empty else None
        except Exception:
            return None

    def _financial_val(self, df, label, default=None):
        if df is None:
            return default
        try:
            if label in df.index:
                row = df.loc[label]
                vals = [float(v) for v in row if v is not None]
                return vals if vals else default
        except Exception:
            pass
        return default
