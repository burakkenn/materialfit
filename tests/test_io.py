import numpy as np
import pandas as pd
import pytest

from materialfit.io import load_table, to_engineering
from tests.synthetic import make_curve


def test_semicolon_decimal_comma_csv(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("strain;stress\n0,001;200,5\n0,002;401,0\n", encoding="utf-8")
    df = load_table(str(p), "d.csv")
    assert np.allclose(df["strain"], [0.001, 0.002])
    assert np.allclose(df["stress"], [200.5, 401.0])


def test_xlsx_roundtrip(tmp_path):
    p = tmp_path / "d.xlsx"
    src = pd.DataFrame({"F": [0.0, 100.0], "dL": [0.0, 0.01]})
    src.to_excel(p, index=False)
    df = load_table(str(p), "d.xlsx")
    assert np.allclose(df["F"], src["F"]) and np.allclose(df["dL"], src["dL"])


def test_load_from_file_like(tmp_path):
    import io
    buf = io.BytesIO(b"a,b\n1,2\n3,4\n")
    df = load_table(buf, "x.csv")
    assert list(df.columns) == ["a", "b"] and df["b"].tolist() == [2, 4]


def test_force_extension_conversion():
    df = pd.DataFrame({"F": [0.0, 7850.0], "ext": [0.0, 0.05]})
    c = to_engineering(df, "force_extension", "ext", "F", A0=78.5, L0=50.0)
    assert np.allclose(c.stress, [0.0, 100.0])
    assert np.allclose(c.strain, [0.0, 0.001])


def test_missing_A0_raises():
    df = pd.DataFrame({"F": [0.0, 1.0], "ext": [0.0, 0.1]})
    with pytest.raises(ValueError):
        to_engineering(df, "force_extension", "ext", "F", A0=None, L0=50.0)


def test_percent_strain_converted():
    df = pd.DataFrame({"e": [0.0, 10.0, 25.0], "s": [0.0, 300.0, 400.0]})
    c = to_engineering(df, "stress_strain", "e", "s")
    assert c.strain.max() == pytest.approx(0.25)
    assert len(c.warnings) == 1


def test_truncates_after_fracture():
    strain, stress = make_curve(after_fracture=True)
    df = pd.DataFrame({"e": strain, "s": stress})
    c = to_engineering(df, "stress_strain", "e", "s")
    assert c.stress[-1] > 0.1 * c.stress.max()
    assert any("Kopma" in w for w in c.warnings)


def test_clean_curve_has_no_warnings():
    strain, stress = make_curve()
    df = pd.DataFrame({"e": strain, "s": stress})
    c = to_engineering(df, "stress_strain", "e", "s")
    assert c.warnings == [] and len(c.strain) == len(strain)
