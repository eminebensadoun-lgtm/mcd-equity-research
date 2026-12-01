"""Figures (matplotlib) and LaTeX tables for the README and the report."""
from dataclasses import replace
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from . import valuation as V
from .inputs import HIST, PEERS, MCD_AT_MARKET, MARKET

NAVY, ORANGE, GREY, GREEN, RED, LIGHT = "#132E57", "#ED942D", "#8C8C8C", "#2E8B57", "#C0392B", "#9DB4D6"
plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "figure.dpi": 150, "savefig.bbox": "tight"})
money = FuncFormatter(lambda x, _: f"{x:,.0f}")

def _save(fig, path, name): fig.savefig(path / f"{name}.png"); plt.close(fig)

def fig_revenue_margin(pf, path):
    yrs = HIST["year"] + list(pf.index); rev = HIST["revenue"] + list(pf.revenue)
    mar = [e / r for e, r in zip(HIST["ebit"], HIST["revenue"])] + list(pf.ebit_margin)
    fig, ax = plt.subplots(figsize=(8, 4)); cols = [NAVY] * 5 + [LIGHT] * 5
    ax.bar(yrs, rev, color=cols); ax.yaxis.set_major_formatter(money); ax.set_ylabel("Revenue (USD m)")
    ax2 = ax.twinx(); ax2.plot(yrs, np.array(mar) * 100, color=ORANGE, marker="o"); ax2.set_ylim(35, 50); ax2.set_ylabel("EBIT margin (%)"); ax2.grid(False)
    ax.set_title("Revenue and operating margin, 2021-2030 (dark = reported, light = pro forma)"); _save(fig, path, "fig01_revenue_margin")

def fig_capital_allocation(pf, path):
    yrs = HIST["year"] + list(pf.index)
    div = HIST["dividends"] + list(pf.dividends); bb = HIST["buybacks"] + list(pf.buybacks_net)
    fcf = [c - k for c, k in zip(HIST["cfo"], HIST["capex"])] + list(pf.fcf)
    fig, ax = plt.subplots(figsize=(8, 4)); ax.bar(yrs, div, color=NAVY, label="Dividends"); ax.bar(yrs, bb, bottom=div, color=ORANGE, label="Buybacks (net after 2025)")
    ax.plot(yrs, fcf, color=GREEN, marker="o", label="Free cash flow (CFO - capex)"); ax.axvline(2025.5, color=GREY, ls="--")
    ax.yaxis.set_major_formatter(money); ax.set_ylabel("USD m"); ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, -.1))
    ax.set_title("Capital allocation versus free cash flow"); _save(fig, path, "fig02_capital_allocation")

def fig_cashflow_waterfall(pf, path):
    r = pf.iloc[0]; steps = [("CFO", r.cfo), ("Capex", -r.capex), ("Other investing", r.other_inv), ("Dividends", -r.dividends), ("Net buybacks", -r.buybacks_net), ("Net debt issued", 200.0)]
    other = r.cash - 774.0 - sum(v for _, v in steps); steps.append(("Other", other))
    fig, ax = plt.subplots(figsize=(8, 4)); cum = 0
    for i, (n, v) in enumerate(steps):
        ax.bar(i, v, bottom=cum if v >= 0 else cum + v, color=GREEN if v >= 0 else RED); ax.text(i, cum + max(v, 0) + 120, f"{v:,.0f}", ha="center", fontsize=8); cum += v
    ax.bar(len(steps), cum, color=NAVY); ax.text(len(steps), cum + 120, f"{cum:,.0f}", ha="center", fontsize=8)
    ax.set_xticks(range(len(steps) + 1)); ax.set_xticklabels([n for n, _ in steps] + ["Change in cash"], rotation=25, ha="right"); ax.yaxis.set_major_formatter(money)
    ax.set_title("2026E cash flow bridge (USD m): from operating cash flow to the change in cash"); _save(fig, path, "fig03_cashflow_bridge_2026")

def fig_fcff(d, path):
    t = d["table"]; yrs = [str(y) for y in t.index] + ["2031\n(stable)"]; f = list(t.fcff) + [d["fcff_terminal"]]; pv = list(d["pv"])
    fig, ax = plt.subplots(figsize=(8, 4)); ax.bar(yrs, f, color=[NAVY] * 5 + [ORANGE], label="FCFF"); ax.bar(yrs[:5], pv, color=LIGHT, width=.45, label="Present value")
    for i, v in enumerate(f): ax.text(i, v + 150, f"{v:,.0f}", ha="center", fontsize=8)
    ax.yaxis.set_major_formatter(money); ax.legend(frameon=False); ax.set_title("Free cash flow to the firm and present values (USD m)"); _save(fig, path, "fig04_fcff")

def fig_ev_bridge(d, p, path):
    steps = [("PV FCFF\n2026-30", d["pv"].sum()), ("PV terminal\nvalue", d["pv_tv"]), ("Debt", -p.debt0), ("Cash", p.cash0)]
    fig, ax = plt.subplots(figsize=(8, 4)); cum = 0
    for i, (n, v) in enumerate(steps):
        ax.bar(i, v, bottom=cum if v >= 0 else cum + v, color=NAVY if v >= 0 else RED); ax.text(i, cum + max(v, 0) + 2500, f"{v:,.0f}", ha="center", fontsize=8); cum += v
    ax.bar(len(steps), cum, color=ORANGE); ax.text(len(steps), cum + 2500, f"{cum:,.0f}\n= ${d['v0']:.2f}/share", ha="center", fontsize=8)
    ax.set_xticks(range(len(steps) + 1)); ax.set_xticklabels([n for n, _ in steps] + ["Equity\nvalue"]); ax.yaxis.set_major_formatter(money)
    ax.set_title("From free cash flow to equity value (USD m, 31-Dec-2025)"); _save(fig, path, "fig05_ev_bridge")

def fig_sensitivity(S1, S2, p, path):
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for ax, S, xl, fmt in ((axs[0], S1, "Stable growth g", lambda v: f"{v:.2%}"), (axs[1], S2, "EBIT margin vs pro forma", lambda v: f"{v:+.0%}")):
        im = ax.imshow(S.values, cmap="RdYlGn", aspect="auto"); ax.set_xticks(range(S.shape[1])); ax.set_xticklabels([fmt(c) for c in S.columns]); ax.set_yticks(range(S.shape[0])); ax.set_yticklabels([f"{w:.2%}" for w in S.index])
        ax.set_xlabel(xl); ax.set_ylabel("WACC"); ax.grid(False)
        for i in range(S.shape[0]):
            for j in range(S.shape[1]): ax.text(j, i, f"{S.values[i, j]:.0f}", ha="center", va="center", fontsize=9, fontweight="bold" if (i == 2 and j == 2) else None)
    fig.suptitle("DCF value per share at 31-Dec-2025 (USD): WACC against terminal growth and against the operating margin"); _save(fig, path, "fig06_sensitivity")

def fig_football(pf, p, b, path):
    ke = V.cost_of_equity(p); w0 = V.wacc(p)
    dcf_rng = [V.dcf(pf, replace(p, wacc_override=w))["target"] for w in (w0 + .005, w0 - .005)]
    pe_rng = [V.pe_value(pf, replace(p, pe_forward=m))["target"] for m in (18, 22)]
    ex_rng = [V.exit_multiple_value(pf, replace(p, ev_ebitda_exit=m))["target"] for m in (14, 18)]
    rows = [("DCF two-stage (WACC +/-0.5 pt)", *sorted(dcf_rng), b["dcf"]["target"]), ("Forward P/E (18x-22x)", *sorted(pe_rng), b["pe"]["target"]),
            ("EV/EBITDA exit (14x-18x)", *sorted(ex_rng), b["exit"]["target"]), ("52-week trading range", *MARKET["range_52w"], None)]
    fig, ax = plt.subplots(figsize=(8.5, 4.2)); tr = ax.get_xaxis_transform()
    for i, (n, lo, hi, mid) in enumerate(rows):
        ax.barh(i, hi - lo, left=lo, color=NAVY if i < 3 else LIGHT, height=.5); ax.text(lo - 2, i, f"{lo:.0f}", ha="right", va="center", fontsize=8); ax.text(hi + 2, i, f"{hi:.0f}", va="center", fontsize=8)
        if mid: ax.plot([mid, mid], [i - .25, i + .25], color=ORANGE, lw=3)
    for x_, c_, lab, ls_ in ((p.price, RED, f"Price ${p.price:.0f}", "--"), (b["target"], GREEN, f"Blended ${b['target']:.0f}", "-."), (MARKET["consensus_target"], GREY, "Consensus $299", ":")):
        ax.axvline(x_, color=c_, ls=ls_); ax.text(x_, 1.02, lab, color=c_, ha="center", fontsize=8, transform=tr)
    ax.set_xlim(170, 365); ax.set_yticks(range(4)); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlabel("Target price at 31-Dec-2026 (USD)")
    ax.set_title("Valuation football field (orange tick = base case)", pad=24); _save(fig, path, "fig07_football_field")

def fig_peers(path):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4)); names = [x["ticker"] for x in PEERS] + ["MCD"]
    pe = [x["fwd_pe"] for x in PEERS] + [MCD_AT_MARKET["fwd_pe"]]; ev = [x["ev_ebitda"] for x in PEERS] + [MCD_AT_MARKET["ev_ebitda"]]
    mc = [x["mcap"] for x in PEERS] + [195.2]; om = [x["op_margin"] * 100 for x in PEERS] + [MCD_AT_MARKET["op_margin"] * 100]
    axs[0].scatter(pe, ev, s=[m * 6 for m in mc], color=[LIGHT] * 3 + [ORANGE], edgecolor=NAVY)
    for n, x, y in zip(names, pe, ev): axs[0].annotate(n, (x, y), xytext=(6, 6), textcoords="offset points")
    axs[0].set_xlabel("Forward P/E (x)"); axs[0].set_ylabel("EV/EBITDA (x)"); axs[0].set_title("Valuation multiples (bubble = market cap)")
    axs[1].bar(names, om, color=[LIGHT] * 3 + [ORANGE]); axs[1].set_ylabel("Operating margin (%)"); axs[1].set_title("Operating margin")
    for i, v in enumerate(om): axs[1].text(i, v + .6, f"{v:.0f}%", ha="center", fontsize=8)
    _save(fig, path, "fig08_peers")

def fig_tornado(base_t, torn, path):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for i, (n, r) in enumerate(torn.iterrows()):
        ax.barh(i, r.low_case, color=RED); ax.barh(i, r.high_case, color=GREEN)
        ax.text(min(r.low_case, r.high_case) - 1, i, f"{min(r.low_case, r.high_case):+.0f}", ha="right", va="center", fontsize=8); ax.text(max(r.low_case, r.high_case) + 1, i, f"{max(r.low_case, r.high_case):+.0f}", va="center", fontsize=8)
    ax.set_yticks(range(len(torn))); ax.set_yticklabels(torn.index); ax.axvline(0, color="k", lw=.8); ax.set_xlabel(f"Change in DCF target price (USD) vs base ${base_t:.2f}")
    ax.set_title("Tornado: which assumption matters most?"); _save(fig, path, "fig09_tornado")

def fig_mc(mc_series, mc, p, path):
    fig, ax = plt.subplots(figsize=(8, 3.8)); ax.hist(mc_series, bins=60, color=LIGHT, edgecolor="white")
    ax.axvline(p.price, color=RED, ls="--", label=f"Price ${p.price:.0f}"); ax.axvline(mc["median"], color=NAVY, label=f"Median ${mc['median']:.0f}")
    ax.axvspan(mc["p05"], mc["p95"], color=ORANGE, alpha=.12, label=f"90% range ${mc['p05']:.0f}-${mc['p95']:.0f}")
    ax.set_xlabel("DCF target price at 31-Dec-2026 (USD)"); ax.set_ylabel("Draws"); ax.legend(frameon=False)
    ax.set_title(f"Monte Carlo (20,000 draws): P(target > price) = {mc['prob_above_price']:.0%}"); _save(fig, path, "fig10_monte_carlo")

def fig_leverage(pf, path):
    yrs = HIST["year"][1:] + list(pf.index)
    debt = [x for x in HIST["debt_carrying"][1:]] + list(pf.debt); ebitda = [e + d for e, d in zip(HIST["ebit"][1:], HIST["da"][1:])] + list(pf.ebitda)
    cov = [e / i for e, i in zip(HIST["ebit"][1:], HIST["interest"][1:])] + list(pf.interest_cover)
    fig, ax = plt.subplots(figsize=(8, 3.8)); ax.bar(yrs, np.array(debt) / np.array(ebitda), color=[NAVY] * 4 + [LIGHT] * 5); ax.set_ylabel("Debt / EBITDA (x)"); ax.set_ylim(0, 3.5)
    ax2 = ax.twinx(); ax2.plot(yrs, cov, color=ORANGE, marker="o"); ax2.set_ylabel("Interest cover EBIT / interest (x)"); ax2.set_ylim(0, 12); ax2.grid(False)
    ax.set_title("Leverage and interest cover (dark = reported, light = pro forma)"); _save(fig, path, "fig11_leverage")

def fig_reverse(pf, p, rev, path):
    ws = np.linspace(.055, .085, 40); ts = [V.dcf(pf, replace(p, wacc_override=w))["target"] for w in ws]
    fig, ax = plt.subplots(figsize=(8, 3.8)); ax.plot(ws * 100, ts, color=NAVY); ax.axhline(p.price, color=RED, ls="--"); ax.axvline(rev["wacc"] * 100, color=GREEN, ls=":")
    ax.plot([V.wacc(p) * 100], [V.dcf(pf, p)["target"]], "o", color=ORANGE, label="Base case"); ax.text(rev["wacc"] * 100 + .05, p.price + 6, f"Market-implied WACC {rev['wacc']:.2%}\n(adj. beta {rev['beta_adj']:.2f}, raw {rev['beta_raw']:.2f})", fontsize=8)
    ax.set_xlabel("WACC (%)"); ax.set_ylabel("DCF target price (USD)"); ax.legend(frameon=False); ax.set_title("Reverse DCF: the discount rate the market is using"); _save(fig, path, "fig12_reverse_dcf")

def fig_scenarios(scen, p, path):
    fig, ax = plt.subplots(figsize=(7, 3.8)); x = np.arange(3); ax.bar(x - .2, scen.dcf_target, .4, color=NAVY, label="DCF target"); ax.bar(x + .2, scen.blended_target, .4, color=ORANGE, label="Blended target")
    for i, (a, b_) in enumerate(zip(scen.dcf_target, scen.blended_target)): ax.text(i - .2, a + 4, f"{a:.0f}", ha="center", fontsize=8); ax.text(i + .2, b_ + 4, f"{b_:.0f}", ha="center", fontsize=8)
    ax.axhline(p.price, color=RED, ls="--", label=f"Price ${p.price:.0f}"); ax.set_xticks(x); ax.set_xticklabels(scen.index); ax.legend(frameon=False); ax.set_ylabel("USD per share (31-Dec-2026)")
    ax.set_title("Bear / Base / Bull scenarios"); _save(fig, path, "fig13_scenarios")

def make_all(pf, d, e, x, b, S1, S2, scen, base_t, torn, mc_series, mc, rev, p, path):
    fig_revenue_margin(pf, path); fig_capital_allocation(pf, path); fig_cashflow_waterfall(pf, path); fig_fcff(d, path); fig_ev_bridge(d, p, path)
    fig_sensitivity(S1, S2, p, path); fig_football(pf, p, b, path); fig_peers(path); fig_tornado(base_t, torn, path); fig_mc(mc_series, mc, p, path)
    fig_leverage(pf, path); fig_reverse(pf, p, rev, path); fig_scenarios(scen, p, path)

# ------------------------------------------------------------------ LaTeX tables
def _tab(df, fmt, colfmt, header=None):
    hdr = header or list(df.columns); lines = [r"\begin{tabular}{" + colfmt + "}", r"\toprule", " & ".join(hdr) + r" \\", r"\midrule"]
    for idx, r in df.iterrows(): lines.append(" & ".join([str(idx)] + [f(v) if callable(f) else f.format(v) for f, v in zip(fmt, r.values)]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]; import re; return re.sub(r"(?<!\\)%", r"\\%", "\n".join(lines))

def write_latex_tables(pf, d, e, x, b, S1, S2, scen, torn, mc, rev, res, path):
    n0 = lambda v: f"{v:,.0f}"
    t = pd.DataFrame({"Revenue": pf.revenue, "EBIT": pf.ebit, "EBIT margin": pf.ebit_margin * 100, "Net income": pf.ni, "EPS (\\$)": pf.eps, "CFO": pf.cfo, "Capex": pf.capex, "FCF conv. (\\%)": pf.fcf_conversion * 100, "Debt/EBITDA": pf.debt_ebitda}).T
    t.columns = [str(c) + "E" for c in t.columns]
    rows = []
    for k, r in t.iterrows(): f = (lambda v: f"{v:.1f}") if k in ("EBIT margin", "FCF conv. (\\%)") else ((lambda v: f"{v:.2f}") if k in ("EPS (\\$)", "Debt/EBITDA") else n0); rows.append(" & ".join([k] + [f(v) for v in r]) + r" \\")
    open(path / "proforma.tex", "w").write("\\begin{tabular}{lccccc}\n\\toprule\nUSD m & " + " & ".join(t.columns) + " \\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}")
    f = d["table"]; ft = f[["revenue", "ebit", "nopat", "da", "capex", "d_nwc", "other_noncash", "other_inv", "fcff"]].T
    ft["2031"] = [pf.revenue.iloc[-1] * (1 + MARKET["g"]), np.nan, d["fcff_terminal"] / (1 - MARKET["g"] / MARKET["ronic"]), np.nan, np.nan, np.nan, np.nan, np.nan, d["fcff_terminal"]]
    names = ["Revenue", "EBIT", "NOPAT", "+ D\\&A", "$-$ Capex", "$-$ Increase in NWC", "$\\pm$ Other non-cash", "$-$ Other investing", "\\textbf{FCFF}"]
    lines = ["\\begin{tabular}{lcccccc}", "\\toprule", "USD m & 2026E & 2027E & 2028E & 2029E & 2030E & 2031 stable \\\\", "\\midrule"]
    for nm, (k, r) in zip(names, ft.iterrows()):
        if k in ("ebit",): continue
        vals = [("" if pd.isna(v) else n0(v)) for v in r.values]
        if k == "revenue": vals = [n0(v) for v in r.values]
        lines.append(" & ".join([nm] + vals) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]; open(path / "fcff.tex", "w").write("\n".join(lines))
    open(path / "sens_wacc_g.tex", "w").write(_tab(S1.rename(index=lambda w: f"{w:.2%}", columns=lambda g: f"{g:.2%}"), [lambda v: f"{v:.0f}"] * 5, "l" + "c" * 5, ["WACC $\\backslash$ $g$"] + [f"{g:.2%}" for g in S1.columns]))
    open(path / "sens_wacc_margin.tex", "w").write(_tab(S2.rename(index=lambda w: f"{w:.2%}", columns=lambda g: f"{g:+.0%}"), [lambda v: f"{v:.0f}"] * 5, "l" + "c" * 5, ["WACC $\\backslash$ margin"] + [f"{g:+.0%}" for g in S2.columns]))
    sc = scen.copy(); sc["beta_used"] = sc.beta_used.map("{:.2f}".format); sc["wacc"] = sc.wacc.map("{:.2%}".format); sc["margin_adj"] = sc.margin_adj.map("{:+.1%}".format); sc["g"] = sc.g.map("{:.2%}".format); sc["ronic"] = sc.ronic.map("{:.0%}".format)
    sc["dcf_target"] = sc.dcf_target.map("{:.0f}".format); sc["blended_target"] = sc.blended_target.map("{:.0f}".format); sc["vs_price"] = sc.vs_price.map("{:+.1%}".format)
    open(path / "scenarios.tex", "w").write(_tab(sc[["beta_used", "wacc", "margin_adj", "g", "ronic", "dcf_target", "blended_target", "vs_price"]], ["{}"] * 8, "lcccccccc", ["Scenario", "Beta", "WACC", "Margin", "$g$", "RONIC", "DCF", "Blend", "vs price"]))
    tt = torn.iloc[::-1][["low_case", "high_case"]]
    open(path / "tornado.tex", "w").write(_tab(tt, ["{:+.1f}"] * 2, "lcc", ["Driver (low / high)", "Low case (\\$)", "High case (\\$)"]))
    pr = pd.DataFrame([[x_["name"], x_["mcap"], x_["fwd_pe"], x_["ev_ebitda"], x_["beta"], x_["op_margin"] * 100] for x_ in PEERS], columns=["Company", "Mkt cap", "Fwd P/E", "EV/EBITDA", "Beta", "Op. margin"]).set_index("Company")
    open(path / "peers.tex", "w").write(_tab(pr, ["{:.1f}", "{:.1f}x", "{:.1f}x", "{:.2f}", "{:.0f}\\%"], "lccccc", ["Company", "Mkt cap (\\$bn)", "Fwd P/E", "EV/EBITDA", "Beta", "Op. margin"]))
    with open(path / "macros.tex", "w") as m:
        for k in ("wacc", "ke", "v0_dcf", "target_dcf", "v0_pe", "target_pe", "v0_exit", "target_exit", "v0_blend", "target_blend", "tv_share", "reverse_wacc", "reverse_beta_adj", "reverse_beta_raw", "reverse_g_implied", "mc_median", "mc_p05", "mc_p95", "mc_prob_above_price", "implied_tv_multiple", "exit_implied_g", "vs_price"):
            v = res[k]; s = f"{v:.2%}".replace("%", "\\%") if k in ("wacc", "ke", "tv_share", "reverse_wacc", "reverse_g_implied", "mc_prob_above_price", "exit_implied_g", "vs_price") else (f"{v:.2f}" if "beta" in k or "multiple" in k else f"{v:,.2f}")
            m.write("\\newcommand{\\" + k.replace("_", "").replace("v0", "vzero").replace("p05", "pfive").replace("p95", "pninetyfive") + "}{" + s + "}\n")
