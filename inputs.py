"""Inputs: forecast assumptions (from the Excel model) and market data (Nov 2026)."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]

def load_model_inputs():
    with open(ROOT / "data" / "model_inputs.json") as f:
        return json.load(f)

# Market and valuation inputs used by the group (Group Assignment 4). Sources: see README.
MARKET = dict(
    price=276.52,            # NYSE close 6-Nov-2026 (group's latest verified close)
    shares=705.78,           # millions outstanding (StockAnalysis, Nov 2026)
    rf=0.04, mrp=0.055,      # given in the assignment guidance
    beta_raw=0.43,           # 5-year monthly vs S&P 500 (Yahoo 0.42 / StockAnalysis 0.43)
    kd_pretax=0.05,          # 4% risk-free + ~100bp BBB+ spread
    tax_stable=0.22,
    g=0.0225,                # stable growth (guidance: 2-2.5%)
    ronic=0.15,              # return on new invested capital in the stable stage
    pe_forward=20.0,         # selected forward P/E
    ev_ebitda_exit=16.0,     # selected exit multiple
    weights=dict(dcf=0.50, pe=0.25, exit=0.25),   # 50% DCF, 25% + 25% relative
    consensus_target=299.0,
    range_52w=(234.03, 341.75),
    fair_band=0.10,
)

PEERS = [  # StockAnalysis, 20-Nov-2026
    dict(name="Yum! Brands", ticker="YUM", mcap=43.11, ev=53.76, fwd_pe=25.08, ev_ebitda=17.57, beta=0.53, op_margin=0.3201),
    dict(name="Restaurant Brands Intl.", ticker="QSR", mcap=34.06, ev=48.72, fwd_pe=17.58, ev_ebitda=16.53, beta=0.59, op_margin=0.2703),
    dict(name="Domino's Pizza", ticker="DPZ", mcap=11.44, ev=16.33, fwd_pe=16.95, ev_ebitda=15.72, beta=0.97, op_margin=0.1950),
]
MCD_AT_MARKET = dict(fwd_pe=20.54, ev_ebitda=16.06, beta=0.43, op_margin=0.461)

# Historical series (USD m) 2021-2025 from the 10-K filings (see data/historical_2021_2025.csv)

HIST = dict(  # USD m; income statement and cash flow from the 10-K filings (see AUDIT.md for the debt series)
    year=[2021, 2022, 2023, 2024, 2025],
    revenue=[23222.9, 23182.6, 25493.7, 25920, 26885],
    ebit=[10356.0, 9371.0, 11646.7, 11712, 12393],
    da=[1868.1, 1870.6, 1978.2, 2097, 2199],
    interest=[1185.8, 1207.0, 1360.8, 1506, 1582],
    net_income=[7545.2, 6177.4, 8468.8, 8223, 8563],
    cfo=[9141.5, 7386.7, 9611.9, 9447, 10551],
    capex=[2040.0, 1899.2, 2357.4, 2775, 3365],
    dividends=[3918.6, 4168.2, 4532.8, 4870, 5115],
    buybacks=[845.5, 3896.0, 3054.3, 2824, 2056],
    net_debt_flow=[-1070.5, 1197.6, 2992.8, -71, -72],
    cash=[4709.2, 2583.8, 4579.3, 1085, 774],
    debt_carrying=[None, 35903.5, 39345.3, 38424, 39973],   # balance-sheet carrying amount incl. current portion
    equity=[-4601.0, -6003.4, -4706.7, -3796, -1790],
)
