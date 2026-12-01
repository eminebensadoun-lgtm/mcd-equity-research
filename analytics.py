"""Extensions beyond the assignment: reverse DCF, scenarios, tornado and Monte Carlo."""
from dataclasses import replace
import numpy as np, pandas as pd
from scipy.optimize import brentq
from .valuation import Params, dcf, blend, wacc, cost_of_equity, blume, exit_multiple_value, pe_value, verdict, beta_used as V_beta

def reverse_dcf(pf, p: Params):
    """WACC (and Blume-adjusted beta) at which the two-stage DCF target price equals the market price."""
    f = lambda w: dcf(pf, replace(p, wacc_override=w))["target"] - p.price
    w_star = brentq(f, 0.04, 0.10)
    E = p.price * p.shares; D = p.debt0
    ke = (w_star - D / (E + D) * p.kd_pretax * (1 - p.tax_stable)) * (E + D) / E
    beta_adj = (ke - p.rf) / p.mrp
    g_star = brentq(lambda g: dcf(pf, replace(p, g=g))["target"] - p.price, 0.0, wacc(p) - 0.003)
    return dict(wacc=w_star, beta_adj=beta_adj, beta_raw=(beta_adj - 1 / 3) * 1.5, ke=ke, g_implied=g_star)

def scenarios(pf, p: Params):
    """Bear / Base / Bull on the drivers that matter most (discount rate, margin, stable growth, RONIC)."""
    S = {
        "Bear": dict(beta_override=0.80, margin_adj=-0.02, g=0.0200, ronic=0.12),
        "Base": dict(),
        "Bull": dict(beta_override=0.43, margin_adj=+0.015, g=0.0250, ronic=0.20),
    }
    rows = []
    for name, ch in S.items():
        q = replace(p, **ch); b = blend(pf, q)
        rows.append(dict(scenario=name, beta_used=V_beta(q), wacc=wacc(q), margin_adj=q.margin_adj, g=q.g, ronic=q.ronic,
                         dcf_v0=b["dcf"]["v0"], dcf_target=b["dcf"]["target"], blended_target=b["target"],
                         vs_price=b["target"] / p.price - 1, verdict=verdict(b["target"], p.price)))
    return pd.DataFrame(rows).set_index("scenario")

def tornado(pf, p: Params):
    """One-at-a-time change in the DCF target price (USD) for a reasonable low/high range of each driver."""
    base = dcf(pf, p)["target"]
    T = {
        "WACC (+/-0.5 pt)": (dict(wacc_override=wacc(p) + 0.005), dict(wacc_override=wacc(p) - 0.005)),
        "Beta used (0.80 / 0.43)": (dict(beta_override=0.80), dict(beta_override=0.43)),
        "Stable growth g (2.0% / 2.5%)": (dict(g=0.020), dict(g=0.025)),
        "EBIT margin (-1 pt / +1 pt)": (dict(margin_adj=-0.01), dict(margin_adj=0.01)),
        "RONIC (12% / 20%)": (dict(ronic=0.12), dict(ronic=0.20)),
        "Pre-tax cost of debt (6% / 4.5%)": (dict(kd_pretax=0.06), dict(kd_pretax=0.045)),
    }
    out = {k: (dcf(pf, replace(p, **lo))["target"] - base, dcf(pf, replace(p, **hi))["target"] - base) for k, (lo, hi) in T.items()}
    df = pd.DataFrame(out, index=["low_case", "high_case"]).T
    df["swing"] = (df.high_case - df.low_case).abs()
    return base, df.sort_values("swing")

def monte_carlo(pf, p: Params, n=20000, seed=42):
    """Illustrative distribution of the DCF target price. Distributions are judgemental, not estimated."""
    rng = np.random.default_rng(seed)
    beta = rng.triangular(0.43, 0.62, 0.97, n)       # beta used: raw MCD 0.43, Blume-adjusted 0.62 (mode), Domino's 0.97
    g = rng.uniform(0.020, 0.025, n)
    m = np.clip(rng.normal(0.0, 0.010, n), -0.03, 0.03)
    ronic = rng.uniform(0.12, 0.20, n)
    out = np.empty(n)
    for i in range(n):
        out[i] = dcf(pf, replace(p, beta_override=beta[i], g=g[i], margin_adj=m[i], ronic=ronic[i]))["target"]
    s = pd.Series(out)
    return s, dict(mean=s.mean(), median=s.median(), p05=s.quantile(.05), p25=s.quantile(.25), p75=s.quantile(.75),
                   p95=s.quantile(.95), prob_above_price=(s > p.price).mean())
