import pandas as pd
import pytest

from materialfit.io import to_engineering
from materialfit.pipeline import analyze
from tests.synthetic import make_curve, rp02_true_value


def _curve(**kw):
    s, t = make_curve(**kw)
    return to_engineering(pd.DataFrame({"e": s, "s": t}), "stress_strain", "e", "s")


def test_analyze_end_to_end():
    a = analyze(_curve())
    assert a.elastic.E == pytest.approx(200_000, rel=0.01)
    assert a.yld.rp02 == pytest.approx(rp02_true_value(200_000, 300, 600, 0.4), rel=0.02)
    assert a.ludwik.params["n"] == pytest.approx(0.4, rel=0.05)
    assert len(a.table) > 5
    assert a.warnings == []


def test_analyze_manual_range_used():
    a = analyze(_curve(), stress_range=(50.0, 150.0))
    assert a.elastic.stress_range == (50.0, 150.0)


def test_analyze_collects_curve_warnings():
    a = analyze(_curve(after_fracture=True))
    assert any("Kopma" in w for w in a.warnings)


def _luders_curve():
    import numpy as np
    E = 200_000.0
    e1 = np.linspace(0, 320 / E, 60)
    e2 = np.linspace(e1[-1] + 1e-5, e1[-1] + 0.0003, 10)
    e3 = np.linspace(e2[-1] + 1e-4, 0.02, 120)
    e4 = np.linspace(0.0201, 0.15, 400)
    strain = np.concatenate([e1, e2, e3, e4])
    stress = np.concatenate([E * e1, np.linspace(318, 280, 10), np.full(120, 280.0),
                             280 + 700 * (e4 - 0.02) ** 0.45])
    return strain, stress


def test_luders_table_follows_plateau_not_upper_yield():
    import numpy as np
    s, t = _luders_curve()
    a = analyze(to_engineering(pd.DataFrame({"e": s, "s": t}), "stress_strain", "e", "s"))
    assert a.yld.upper_yield == pytest.approx(320, abs=1)
    assert a.yld.luders_end_strain == pytest.approx(0.02, abs=0.002)
    tab = a.table.to_numpy()
    assert tab[0, 1] == pytest.approx(280, abs=2)
    # inside the plateau: true stress ~ 280 * (1 + eps) ~ 283 MPa, not the 320 MPa upper yield
    assert np.interp(0.01, tab[:, 0], tab[:, 1]) == pytest.approx(283.0, rel=0.02)
    assert a.eps_p.min() == 0.0 and a.sigma_p[0] == pytest.approx(280, abs=2)


def test_luders_fit_excludes_plateau():
    s, t = _luders_curve()
    a = analyze(to_engineering(pd.DataFrame({"e": s, "s": t}), "stress_strain", "e", "s"))
    assert a.ludwik.params["n"] == pytest.approx(0.45, abs=0.08)
