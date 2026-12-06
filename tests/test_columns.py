"""Column names from multi-row headers, and column/mode guesses for German and English exports."""
import pytest

from materialfit.io import guess_columns, guess_continuation, guess_mode, load_table
from materialfit.units import column_unit

DATA = "\n".join(f"{i * 1e-4},{i * 2.0},{i * 1.1e-4},{i * 1.9}" for i in range(40))


def test_name_unit_and_tag_rows_are_combined():
    text = ("Eng. Strain,Eng. Stress,Eng. Strain,Eng. Stress\n"
            ",MPa,,MPa\n"
            "25C,25C,300C,300C\n"
            ",,,\n" + DATA)
    df = load_table(text.encode(), "e.csv")
    assert list(df.columns) == ["Eng. Strain 25C", "Eng. Stress 25C (MPa)",
                                "Eng. Strain 300C", "Eng. Stress 300C (MPa)"]
    assert column_unit(df.columns[1]).kind == "stress"


def test_units_row_with_a_word_in_it():
    text = ("Tensile curve with unloadings\n\n"
            "Axial Count;Axial Strain;Axial Stress recounted\n"
            "segments;mm/mm;MPa\n" + "\n".join(f"0;{i * 1e-4};{i * 2.0}" for i in range(40)))
    df = load_table(text.encode(), "c.csv")
    assert list(df.columns) == ["Axial Count (segments)", "Axial Strain (mm/mm)",
                                "Axial Stress recounted (MPa)"]
    assert column_unit(df.columns[1]).kind == "strain"


def test_plain_header_unchanged():
    df = load_table(("Kuvvet (N);Uzama (mm)\n" + "\n".join(f"{i};{i * 0.01}" for i in range(30))).encode(), "a.csv")
    assert list(df.columns) == ["Kuvvet (N)", "Uzama (mm)"]


@pytest.mark.parametrize("cols, guess, mode", [
    (["Zeit (sec)", "Weg (mm)", "Kraft (kN)", "Dehnung (%)", "Spannung (MPa)"], (3, 4), "stress_strain"),
    (["Zeit (s)", "Kraft (kN)", "Längenänderung (mm)"], (2, 1), "force_extension"),
    (["Time (sec)", "Crosshead separation (mm)", "Load (kN)", "Extensometer elongation (%)"], (3, 2),
     "force_extension"),
    (["Time (s)", "Force (N)", "Position (mm)"], (2, 1), "force_extension"),
    (["Axial Count (segments)", "Axial Strain (mm/mm)", "Axial Stress recounted (MPa)"], (1, 2),
     "stress_strain"),
    (["Eng. Strain 25C", "Eng. Stress 25C (MPa)", "Eng. Strain 300C", "Eng. Stress 300C (MPa)"], (0, 1),
     "stress_strain"),
    (["Kuvvet (N)", "Uzama (mm)"], (1, 0), "force_extension"),
    (["Zaman (s)", "Kuvvet (N)", "Uzama (mm)"], (2, 1), "force_extension"),
    (["Strain (%)", "Stress (MPa)"], (0, 1), "stress_strain"),
])
def test_guesses(cols, guess, mode):
    xi, yi = guess_columns(cols)
    assert (xi, yi) == guess
    assert guess_mode(cols, yi) == mode


def test_german_crosshead_is_the_continuation():
    cols = ["Zeit (sec)", "Weg (mm)", "Kraft (kN)", "Dehnung (%)", "Spannung (MPa)"]
    assert guess_continuation(cols, guess_columns(cols)) == 1
