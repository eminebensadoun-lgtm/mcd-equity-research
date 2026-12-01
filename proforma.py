"""Three-statement pro forma for McDonald's FY2026-FY2030 (Python replica of the Excel model).

Follows the professor's 11-step logic:
 1-3  revenue by segment, COGS and SG&A as % of revenue
 4    working capital from days (AR, inventory, AP) and other balances
 5    PP&E roll-forward: open + capex - D&A
 6    EBIT
 7    debt schedule and interest on opening debt
 8    non-operating items, tax, net income, EPS
 9    equity roll-forward (retained earnings, equity capital)
 10   cash flow statement (indirect method), closing cash feeds the balance sheet
 11   'other assets' is the balancing item (small, documented)
"""
import pandas as pd
from .inputs import load_model_inputs

YEARS = [2026, 2027, 2028, 2029, 2030]

def run_proforma(inp=None, overrides=None):
    inp = inp or load_model_inputs()
    a = {k: list(v) for k, v in inp["assump"].items()}
    if overrides:
        for k, v in overrides.items(): a[k] = v
    sg = inp["seg_growth"]; seg_prev = {k: v[-1] for k, v in inp["seg_hist"].items()}
    bs = dict(inp["bs2025"]); nwc_prev = inp["bs2025_nwc"]
    rows = []
    for t, y in enumerate(YEARS):
        seg = {k: seg_prev[k] * (1 + sg[k][t]) for k in seg_prev}
        rev = sum(seg.values())
        cogs, sga = rev * a["cogs"][t], rev * a["sga"][t]
        da = bs["ppe"] * a["da"][t]
        oth = rev * a["other_opex"][t]
        ebit = rev - cogs - sga - da - oth
        interest = bs["debt"] * a["interest"][t]
        nonop = rev * a["nonop"][t]
        ebt = ebit - interest - nonop
        tax = ebt * a["tax"][t]; ni = ebt - tax
        shares = inp["shares"][t]
        ar, inv = rev * a["ar_days"][t] / 365, cogs * a["inv_days"][t] / 365
        ap = cogs * a["ap_days"][t] / 365
        nwc = ar + inv + a["oca"][t] - ap - a["ocl"][t]
        dnwc = nwc - nwc_prev
        ppe = bs["ppe"] + a["capex"][t] - da + inp["ppe_adj"][t]
        debt = bs["debt"] + a["debt_iss"][t]
        cfo = ni + da + a["sbc"][t] + inp["other_noncash"][t] - dnwc
        cfi = -a["capex"][t] + inp["other_inv"][t]
        cff = a["debt_iss"][t] + a["cash_equity"][t] - a["dividends"][t] + inp["other_fin"][t]
        cash = bs["cash"] + cfo + cfi + cff + inp["adj"][t]
        eq_cap = bs["eq_cap"] + a["cash_equity"][t] + a["sbc"][t]
        re = bs["re"] + ni - a["dividends"][t]
        liab = ap + a["ocl"][t] + debt + a["lt_lease"][t] + a["other_ltl"][t]
        equity = eq_cap + re + a["aoci"][t]
        other_assets = liab + equity - (cash + ar + inv + a["oca"][t] + ppe + a["rou"][t])
        rows.append(dict(year=y, revenue=rev, cogs=cogs, sga=sga, da=da, other_opex=oth, ebit=ebit, interest=interest,
                         nonop=nonop, ebt=ebt, tax=tax, ni=ni, shares=shares, eps=ni / shares,
                         ar=ar, inventory=inv, oca=a["oca"][t], ap=ap, ocl=a["ocl"][t], nwc=nwc, d_nwc=dnwc,
                         capex=a["capex"][t], sbc=a["sbc"][t], other_noncash=inp["other_noncash"][t], other_inv=inp["other_inv"][t],
                         cfo=cfo, cfi=cfi, cff=cff, cash=cash, ppe=ppe, rou=a["rou"][t], other_assets=other_assets,
                         total_assets=cash + ar + inv + a["oca"][t] + ppe + a["rou"][t] + other_assets,
                         debt=debt, lt_lease=a["lt_lease"][t], other_ltl=a["other_ltl"][t], equity=equity,
                         dividends=a["dividends"][t], buybacks_net=-a["cash_equity"][t],
                         plug=other_assets - bs["other_assets"] - (-inp["other_inv"][t]) - (-inp["other_noncash"][t]) if t == 0 else None))
        seg_prev = seg; nwc_prev = nwc
        bs.update(ppe=ppe, debt=debt, cash=cash, eq_cap=eq_cap, re=re, other_assets=other_assets)
    df = pd.DataFrame(rows).set_index("year")
    df["ebitda"] = df.ebit + df.da
    df["ebit_margin"] = df.ebit / df.revenue
    df["fcf"] = df.cfo - df.capex
    df["fcf_conversion"] = df.fcf / df.ni
    df["debt_ebitda"] = df.debt / df.ebitda
    df["interest_cover"] = df.ebit / df.interest
    # balancing item: change in other assets minus the explained cash-flow items
    oa = df.other_assets.diff(); oa.iloc[0] = df.other_assets.iloc[0] - inp["bs2025"]["other_assets"]
    df["plug"] = oa - (-df.other_inv) - (-df.other_noncash)
    return df
