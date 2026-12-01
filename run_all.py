"""Run the whole analysis: pro forma -> valuation -> extensions -> figures -> LaTeX tables.

Usage:  python run_all.py            (from the python/ directory)
"""
import json, pathlib, sys
import numpy as np, pandas as pd
from dataclasses import replace
from mcd.inputs import load_model_inputs, MARKET, PEERS, ROOT
from mcd.proforma import run_proforma
from mcd import valuation as V, analytics as A, plots

OUT = ROOT / "outputs"; FIG = ROOT / "figures"; TAB = ROOT / "latex" / "tables"
for d in (OUT, FIG, TAB): d.mkdir(exist_ok=True, parents=True)

inp = load_model_inputs(); pf = run_proforma(inp); p = V.Params()
pf.attrs["ebitda2025"] = 12393 + 2199

# ---- 1. validate the Python replica against the Excel model (cached values)
tgt = inp["target"]; chk = {}
for k, col in dict(rev="revenue", ebit="ebit", ni="ni", eps="eps", cash="cash", debt="debt", equity="equity", cfo="cfo", assets="total_assets", other_assets="other_assets").items():
    chk[k] = float(np.max(np.abs(np.array(tgt[k], dtype=float) - pf[col].values)))
print("max abs difference vs Excel (USD m / $):", {k: round(v, 3) for k, v in chk.items()})

# ---- 2. valuation
b = V.blend(pf, p); d, e, x = b["dcf"], b["pe"], b["exit"]
res = dict(wacc=d["wacc"], ke=d["ke"], v0_dcf=d["v0"], target_dcf=d["target"], v0_pe=e["v0"], target_pe=e["target"],
           v0_exit=x["v0"], target_exit=x["target"], v0_blend=b["v0"], target_blend=b["target"], vs_price=b["vs_price"],
           ev=d["ev"], pv_stage1=float(d["pv"].sum()), pv_tv=d["pv_tv"], tv=d["tv"], tv_share=d["tv_share"], equity=d["equity"],
           implied_tv_multiple=d["implied_tv_multiple"], exit_implied_g=x["implied_g"], price=p.price, verdict=V.verdict(b["target"], p.price))
# ---- 3. extensions
rev = A.reverse_dcf(pf, p); scen = A.scenarios(pf, p); base_t, torn = A.tornado(pf, p); mc_series, mc = A.monte_carlo(pf, p)
res.update({f"reverse_{k}": v for k, v in rev.items()}); res.update({f"mc_{k}": v for k, v in mc.items()})
# sensitivity grids
w0 = d["wacc"]; waccs = [w0 - .01, w0 - .005, w0, w0 + .005, w0 + .01]
gs = [0.0175, 0.02, 0.0225, 0.025, 0.0275]; ms = [-0.02, -0.01, 0.0, 0.01, 0.02]
S1 = V.sensitivity_wacc_g(pf, p, waccs, gs); S2 = V.sensitivity_wacc_margin(pf, p, waccs, ms)

# ---- 4. save tables
pf.round(2).to_csv(OUT / "proforma_2026_2030.csv"); d["table"].round(2).to_csv(OUT / "fcff_table.csv")
S1.round(2).to_csv(OUT / "sensitivity_wacc_g.csv"); S2.round(2).to_csv(OUT / "sensitivity_wacc_margin.csv")
scen.round(4).to_csv(OUT / "scenarios.csv"); torn.round(2).to_csv(OUT / "tornado.csv"); mc_series.round(2).to_csv(OUT / "monte_carlo_targets.csv", index=False)
json.dump({k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in res.items()}, open(OUT / "results.json", "w"), indent=2)

# ---- 5. figures and LaTeX tables
plots.make_all(pf, d, e, x, b, S1, S2, scen, base_t, torn, mc_series, mc, rev, p, FIG)
plots.write_latex_tables(pf, d, e, x, b, S1, S2, scen, torn, mc, rev, res, TAB)
print(json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in res.items()}, indent=1))
