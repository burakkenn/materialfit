"""Loading tensile-test files and building the engineering stress-strain curve."""
from __future__ import annotations

import io as _io
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd


@dataclass
class CurveData:
    strain: np.ndarray
    stress: np.ndarray
    warnings: list[str] = field(default_factory=list)


def _read_bytes(source) -> bytes:
    if isinstance(source, bytes):
        return source
    if isinstance(source, str):
        with open(source, "rb") as f:
            return f.read()
    if hasattr(source, "getvalue"):
        return source.getvalue()
    return source.read()


def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "cp1254"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def load_table(source, filename: str) -> pd.DataFrame:
    """Read CSV/TXT/XLSX into a DataFrame of numeric columns only."""
    name = filename.lower()
    raw = _read_bytes(source)
    if name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(_io.BytesIO(raw))
    else:
        text = _decode(raw)
        lines = [ln for ln in text.splitlines() if ln.strip()]
        header = lines[0] if lines else ""
        body = "\n".join(lines[1:6])
        if ";" in header:
            sep = ";"
            decimal = "," if "," in body else "."
        elif "\t" in header:
            sep = "\t"
            decimal = "," if "," in body and "." not in body else "."
        else:
            sep, decimal = ",", "."
        df = pd.read_csv(_io.StringIO(text), sep=sep, decimal=decimal)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.dropna(axis=1, how="all").dropna(axis=0, how="all")
    return df.reset_index(drop=True)


def to_engineering(df: pd.DataFrame,
                   mode: Literal["stress_strain", "force_extension"],
                   x_col: str, y_col: str,
                   A0: float | None = None, L0: float | None = None) -> CurveData:
    """x_col = strain or extension (mm), y_col = stress (MPa) or force (N)."""
    warnings: list[str] = []
    sub = df[[x_col, y_col]].dropna()
    x = sub[x_col].to_numpy(dtype=float)
    y = sub[y_col].to_numpy(dtype=float)
    if mode == "force_extension":
        if not A0 or not L0 or A0 <= 0 or L0 <= 0:
            raise ValueError("A₀ ve L₀ girilmeli (sıfırdan büyük).")
        strain, stress = x / L0, y / A0
    else:
        strain, stress = x, y
        if strain.max() > 1.0:
            strain = strain / 100.0
            warnings.append("Gerinim yüzde olarak algılandı, 100'e bölündü.")
    if len(stress) == 0:
        raise ValueError("Seçilen sütunlarda sayısal veri yok.")
    i_max = int(np.argmax(stress))
    low = np.nonzero(stress[i_max:] < 0.1 * stress[i_max])[0]
    if len(low):
        end = i_max + int(low[0])
        strain, stress = strain[:end], stress[:end]
        warnings.append("Kopma sonrası veri kesildi.")
    return CurveData(strain=strain, stress=stress, warnings=warnings)
