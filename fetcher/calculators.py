"""
Financial metric calculations for services trading comps.
LTM only — no NTM calendarization or analyst estimates.
All pure functions, no I/O.
"""


def calc_tev(market_cap, total_debt, total_cash):
    """TEV = Market Cap + Total Debt - Total Cash."""
    if not market_cap:
        return None
    debt = total_debt or 0
    cash = total_cash or 0
    return market_cap + debt - cash


def calc_pct_52wk_high(current_price, fifty_two_week_high):
    """Current price as % of 52 week high."""
    if current_price and fifty_two_week_high and fifty_two_week_high > 0:
        return current_price / fifty_two_week_high
    return None


def calc_margins(ltm_revenue, ltm_gross_profit, ltm_ebitda, ltm_ebit):
    """
    Compute gross, EBITDA, and EBIT margins.
    Returns (gross_margin, ebitda_margin, ebit_margin) as decimals.
    """
    gm = em = ebm = None
    if ltm_revenue and ltm_revenue > 0:
        if ltm_gross_profit is not None:
            gm = ltm_gross_profit / ltm_revenue
        if ltm_ebitda is not None:
            em = ltm_ebitda / ltm_revenue
        if ltm_ebit is not None:
            ebm = ltm_ebit / ltm_revenue
    return gm, em, ebm


def calc_ltm_ev_revenue(tev, ltm_revenue):
    """LTM EV/Revenue multiple."""
    if tev and ltm_revenue and ltm_revenue > 0:
        val = tev / ltm_revenue
        return val if val < 100 else None
    return None


def calc_ltm_ev_ebitda(tev, ltm_ebitda):
    """LTM EV/EBITDA."""
    if tev and ltm_ebitda and ltm_ebitda > 0:
        val = tev / ltm_ebitda
        return val if 0 < val < 200 else None
    return None


def calc_fcf_yield(free_cash_flow, enterprise_value):
    """FCF Yield = Free Cash Flow / Enterprise Value."""
    if free_cash_flow and enterprise_value and enterprise_value > 0:
        return free_cash_flow / enterprise_value
    return None


def calc_net_debt_ebitda(total_debt, total_cash, ltm_ebitda):
    """Net Debt / EBITDA = (Debt - Cash) / EBITDA."""
    if ltm_ebitda and ltm_ebitda > 0:
        debt = total_debt or 0
        cash = total_cash or 0
        return (debt - cash) / ltm_ebitda
    return None


def calc_price_changes(price_history):
    """
    Compute 2 week and 2 month price changes from a price history DataFrame.
    Returns (change_2w, change_2m) as decimals.
    """
    if price_history is None or len(price_history) < 2:
        return None, None

    closes = price_history["Close"]
    if not hasattr(closes, "iloc"):
        return None, None

    latest = closes.iloc[-1]

    idx_2w = min(10, len(closes) - 1)
    price_2w_ago = closes.iloc[-(idx_2w + 1)]
    change_2w = (latest / price_2w_ago) - 1.0 if price_2w_ago > 0 else None

    idx_2m = min(42, len(closes) - 1)
    price_2m_ago = closes.iloc[-(idx_2m + 1)]
    change_2m = (latest / price_2m_ago) - 1.0 if price_2m_ago > 0 else None

    return change_2w, change_2m
