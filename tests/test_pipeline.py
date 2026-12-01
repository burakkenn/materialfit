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
