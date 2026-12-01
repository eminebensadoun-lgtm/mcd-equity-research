"""Equity valuation of McDonald's (Group Assignment 4).

Method 1  Two-stage FCFF DCF: explicit 2026E-2030E cash flows + Gordon terminal value whose reinvestment
          is tied to growth (reinvestment rate = g / RONIC).
Method 2  Forward P/E x EPS 2027E (relative valuation, 'first method' in the guidance).
Method 3  EV/EBITDA exit multiple replaces the Gordon terminal value ('second method' in the guidance).
Blend     50% DCF + 25% P/E + 25% exit multiple (= 50/50 DCF vs relative).

Date convention: V0 is the value at 31-Dec-2025 (FY2025 balance sheet: debt, cash).  The target price at
31-Dec-2026 is V0 x (1 + cost of equity) - DPS 2026E.
"""
from dataclasses import dataclass, replace
import numpy as np, pandas as pd
from .inputs import MARKET

@dataclass
class Params:
    price: float = MARKET["price"]; shares: float = MARKET["shares"]
    rf: float = MARKET["rf"]; mrp: float = MARKET["mrp"]; beta_raw: float = MARKET["beta_raw"]
    kd_pretax: float = MARKET["kd_pretax"]; tax_stable: float = MARKET["tax_stable"]
    g: float = MARKET["g"]; ronic: float = MARKET["ronic"]; margin_adj: float = 0.0
    pe_forward: float = MARKET["pe_forward"]; ev_ebitda_exit: float = MARKET["ev_ebitda_exit"]
    wacc_override: float | None = None
    beta_override: float | None = None      # use this beta directly (skips the Blume adjustment)
    debt0: float = 39973.0; cash0: float = 774.0          # FY2025 balance sheet

def blume(beta_raw): return 2 / 3 * beta_raw + 1 / 3

def beta_used(p: Params): return p.beta_override if p.beta_override is not None else blume(p.beta_raw)

def cost_of_equity(p: Params): return p.rf + beta_used(p) * p.mrp

def wacc(p: Params):
    if p.wacc_override is not None: return p.wacc_override
    E = p.price * p.shares; D = p.debt0
    return E / (E + D) * cost_of_equity(p) + D / (E + D) * p.kd_pretax * (1 - p.tax_stable)

def fcff_table(pf: pd.DataFrame, p: Params) -> pd.DataFrame:
    """Free cash flow to the firm 2026E-2030E and the stable-stage (2031) cash flow."""
    t = pd.DataFrame(index=pf.index)
    t["revenue"] = pf.revenue
    t["ebit"] = pf.ebit + p.margin_adj * pf.revenue
    tax = pf.tax / pf.ebt                       # effective tax rate of the pro forma
    t["nopat"] = t.ebit * (1 - tax)
    t["da"] = pf.da; t["capex"] = -pf.capex; t["d_nwc"] = -pf.d_nwc
    t["other_noncash"] = pf.other_noncash; t["other_inv"] = pf.other_inv
    t["fcff"] = t.nopat + t.da + t.capex + t.d_nwc + t.other_noncash + t.other_inv
    return t

def terminal_fcff(tab: pd.DataFrame, p: Params):
    rev = tab.revenue.iloc[-1] * (1 + p.g)
    margin = tab.ebit.iloc[-1] / tab.revenue.iloc[-1]
    nopat = rev * margin * (1 - p.tax_stable)
    return nopat * (1 - p.g / p.ronic), rev, nopat

def dcf(pf, p: Params = Params(), dps=None):
    tab = fcff_table(pf, p); w = wacc(p); ke = cost_of_equity(p)
    t = np.arange(1, len(tab) + 1); df = 1 / (1 + w) ** t
    pv = tab.fcff.values * df
    f31, rev31, nopat31 = terminal_fcff(tab, p)
    tv = f31 / (w - p.g); pv_tv = tv * df[-1]
    ev = pv.sum() + pv_tv; eq = ev - p.debt0 + p.cash0; v0 = eq / p.shares
    dps = dps if dps is not None else pf.dividends.iloc[0] / pf.shares.iloc[0]
    target = v0 * (1 + ke) - dps
    ebitda30 = tab.ebit.iloc[-1] + tab.da.iloc[-1]
    return dict(table=tab, wacc=w, ke=ke, discount=df, pv=pv, fcff_terminal=f31, tv=tv, pv_tv=pv_tv, ev=ev, equity=eq,
                v0=v0, target=target, dps=dps, tv_share=pv_tv / ev, implied_tv_multiple=tv / ebitda30,
                implied_ev_ebitda_2025=ev / (pf.attrs.get("ebitda2025", 14592.0)))

def exit_multiple_value(pf, p: Params = Params(), dps=None):
    base = dcf(pf, p, dps); w = base["wacc"]; ke = base["ke"]
    ebitda30 = base["table"].ebit.iloc[-1] + base["table"].da.iloc[-1]
    tv = p.ev_ebitda_exit * ebitda30; pv_tv = tv * base["discount"][-1]
    ev = base["pv"].sum() + pv_tv; v0 = (ev - p.debt0 + p.cash0) / p.shares
    target = v0 * (1 + ke) - base["dps"]
    f5 = base["table"].fcff.iloc[-1]
    implied_g = (tv * w - f5) / (tv + f5)
    return dict(tv=tv, pv_tv=pv_tv, ev=ev, v0=v0, target=target, implied_g=implied_g, tv_share=pv_tv / ev, ebitda30=ebitda30)

def pe_value(pf, p: Params = Params(), dps=None):
    ke = cost_of_equity(p); dps = dps if dps is not None else pf.dividends.iloc[0] / pf.shares.iloc[0]
    price = p.pe_forward * pf.eps.iloc[1]            # EPS 2027E
    v0 = (price + dps) / (1 + ke)
    return dict(target=price, v0=v0, eps2027=pf.eps.iloc[1])

def blend(pf, p: Params = Params(), weights=None):
    w = weights or MARKET["weights"]
    d, e, x = dcf(pf, p), pe_value(pf, p), exit_multiple_value(pf, p)
    v0 = w["dcf"] * d["v0"] + w["pe"] * e["v0"] + w["exit"] * x["v0"]
    tgt = w["dcf"] * d["target"] + w["pe"] * e["target"] + w["exit"] * x["target"]
    return dict(dcf=d, pe=e, exit=x, v0=v0, target=tgt, vs_price=tgt / p.price - 1)

def verdict(target, price, band=MARKET["fair_band"]):
    if target > price * (1 + band): return "UNDERVALUED - Buy"
    if target < price * (1 - band): return "OVERVALUED - Sell"
    return "FAIRLY VALUED - Hold"

def sensitivity_wacc_g(pf, p: Params, waccs, gs):
    return pd.DataFrame([[dcf(pf, replace(p, wacc_override=w, g=g))["v0"] for g in gs] for w in waccs], index=waccs, columns=gs)

def sensitivity_wacc_margin(pf, p: Params, waccs, margins):
    return pd.DataFrame([[dcf(pf, replace(p, wacc_override=w, margin_adj=m))["v0"] for m in margins] for w in waccs], index=waccs, columns=margins)
