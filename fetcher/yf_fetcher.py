"""
Yahoo Finance data fetcher (LTM only).
Pulls raw market data for a single company.
No analyst estimates required — all metrics derived from trailing actuals.
"""

import logging
import yfinance as yf

logger = logging.getLogger(__name__)


def fetch_company_data(yahoo_ticker: str) -> dict | None:
    """
    Fetch all raw data for one company from Yahoo Finance.
    Returns a flat dict of raw fields, or None on failure.
    """
    try:
        stock = yf.Ticker(yahoo_ticker)
        info = stock.info or {}

        if not info.get("regularMarketPrice") and not info.get("currentPrice"):
            logger.warning(f"{yahoo_ticker}: no price data returned")
            return None

        result = {}

        # Price and market data
        result["current_price"] = info.get("currentPrice") or info.get("regularMarketPrice")
        result["market_cap"] = info.get("marketCap")
        result["enterprise_value"] = info.get("enterpriseValue")
        result["total_debt"] = info.get("totalDebt")
        result["total_cash"] = info.get("totalCash")
        result["shares_outstanding"] = info.get("sharesOutstanding")
        result["fifty_two_week_high"] = info.get("fiftyTwoWeekHigh")
        result["currency"] = info.get("currency", "USD")

        # LTM income statement
        result["ltm_revenue"] = info.get("totalRevenue")
        result["ltm_gross_profit"] = info.get("grossProfits")
        result["ltm_ebitda"] = info.get("ebitda")
        result["ltm_ebit"] = info.get("operatingIncome")

        # Growth rates (YoY from Yahoo)
        result["revenue_growth"] = info.get("revenueGrowth")      # decimal, e.g. 0.12
        result["earnings_growth"] = info.get("earningsGrowth")     # decimal, e.g. 0.15

        # P/E and yields
        result["trailing_pe"] = info.get("trailingPE")
        result["forward_pe"] = info.get("forwardPE")
        result["trailing_eps"] = info.get("trailingEps")
        result["dividend_yield"] = info.get("dividendYield")
        result["free_cash_flow"] = info.get("freeCashflow")

        # Price history for 2w/2m change calculation
        try:
            result["price_history"] = stock.history(period="3mo")
        except Exception:
            result["price_history"] = None

        return result

    except Exception as e:
        logger.error(f"{yahoo_ticker}: fetch failed: {e}")
        return None
