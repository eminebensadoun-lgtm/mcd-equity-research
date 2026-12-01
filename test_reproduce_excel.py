"""Regression tests: the Python replica must reproduce the group's Excel model and valuation."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mcd.inputs import load_model_inputs
from mcd.proforma import run_proforma
from mcd import valuation as V

inp = load_model_inputs(); pf = run_proforma(inp)

def test_proforma_matches_excel():
    for key, col in dict(rev="revenue", ebit="ebit", ni="ni", eps="eps", cash="cash", debt="debt", equity="equity", cfo="cfo", assets="total_assets", other_assets="other_assets").items():
        assert np.allclose(inp["target"][key], pf[col].values, atol=0.01), key

def test_balance_sheet_balances_by_construction_and_plug_is_small():
    assert (pf.plug.abs() < 60).all()          # unexplained balancing item stays below USD 60m a year

def test_valuation_matches_excel():
    b = V.blend(pf, V.Params())
    assert abs(b["dcf"]["v0"] - 222.966) < 0.01 and abs(b["dcf"]["target"] - 231.940) < 0.01
    assert abs(b["pe"]["v0"] - 250.586) < 0.01 and abs(b["pe"]["target"] - 261.606) < 0.01
    assert abs(b["exit"]["v0"] - 287.282) < 0.01 and abs(b["exit"]["target"] - 301.021) < 0.01
    assert abs(b["v0"] - 245.950) < 0.01 and abs(b["target"] - 256.626) < 0.01
    assert abs(b["dcf"]["wacc"] - 0.068133) < 1e-5

def test_sensitivity_centre_equals_base():
    p = V.Params(); w = V.wacc(p)
    S = V.sensitivity_wacc_g(pf, p, [w], [p.g])
    assert abs(S.iloc[0, 0] - V.dcf(pf, p)["v0"]) < 1e-9
