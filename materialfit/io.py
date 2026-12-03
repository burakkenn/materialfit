"""Loading tensile-test files and building the engineering stress-strain curve."""
from __future__ import annotations

import io as _io
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd

from materialfit.notes import InputError, Note

X_HINTS = ("uzama", "ext", "strain", "gerinim", "dl", "disp", "elong", "deplasman")
Y_HINTS = ("kuvvet", "force", "load", "yük", "yuk", "stress", "gerilme", "kn")


@dataclass
class CurveData:
    strain: np.ndarray
    stress: np.ndarray
    warnings: list[Note] = field(default_factory=list)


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


def guess_columns(cols) -> tuple[int, int]:
    """Best guess for (x = extension/strain, y = force/stress) column indices."""
    low = [str(c).lower() for c in cols]
    xi = next((i for i, c in enumerate(low) if any(h in c for h in X_HINTS)), 0)
    yi = next((i for i, c in enumerate(low) if i != xi and any(h in c for h in Y_HINTS)), None)
    if yi is None:
        yi = next((i for i in range(len(low)) if i != xi), 0)
    return xi, yi


def _num(cell) -> float | None:
    """Parse a cell written as 10.5, 10,5, 1.234,5 or 1,234.5; None if not a number."""
    if cell is None or isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float, np.integer, np.floating)):
        return None if np.isnan(cell) else float(cell)
    t = str(cell).strip().strip('"').replace(" ", "").replace(" ", "")
    if not t:
        return None
    if "," in t and "." in t:
        if t.rfind(",") > t.rfind("."):
            t = t.replace(".", "").replace(",", ".")
        else:
            t = t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".") if t.count(",") == 1 else t.replace(",", "")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def _rows_from_text(text: str) -> list[list[str]]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    half = max(len(lines) // 2, 1)
    if sum(";" in ln for ln in lines) >= half:
        sep = ";"
    elif sum("\t" in ln for ln in lines) >= half:
        sep = "\t"
    else:
        sep = ","
    return [[c.strip().strip('"') for c in ln.split(sep)] for ln in lines]


def _blank(c) -> bool:
    return c is None or str(c).strip() in ("", "nan", "None")


def _filled(row) -> list:
    out = list(row)
    while out and _blank(out[-1]):
        out.pop()
    return out


def _is_numeric_row(row) -> bool:
    cells = [c for c in row if not _blank(c)]
    return len(cells) >= 2 and all(_num(c) is not None for c in cells)


def load_table(source, filename: str) -> pd.DataFrame:
    """Read CSV/TXT/XLSX into a DataFrame of numeric columns.

    Handles lines before the header (specimen info), an optional units row under
    the header, `;`/tab/`,` separators, decimal commas and thousands separators.
    """
    raw = _read_bytes(source)
    if filename.lower().endswith((".xlsx", ".xls")):
        xl = pd.read_excel(_io.BytesIO(raw), header=None, dtype=object)
        rows = [list(r) for r in xl.itertuples(index=False)]
    else:
        rows = _rows_from_text(_decode(raw))
    rows = [_filled(r) for r in rows]
    first = next((i for i, r in enumerate(rows) if _is_numeric_row(r)), None)
    if first is None:
        raise InputError("Dosyada sayısal veri bulunamadı. Sütunlarda sayı olduğundan "
                         "ve ayraç olarak ; , veya sekme kullanıldığından emin ol.", "file")
    width = len(rows[first])
    names = [f"Sütun {k + 1}" for k in range(width)]
    pre = [i for i in range(first) if len(rows[i]) >= 2]
    if pre:
        h, units = pre[-1], None
        short = all(len(str(c)) <= 6 for c in rows[h] if not _blank(c))
        if len(pre) >= 2 and pre[-2] == h - 1 and h == first - 1 and short:
            units, h = rows[h], pre[-2]
        hdr = rows[h]
        for k in range(width):
            if k < len(hdr) and not _blank(hdr[k]):
                names[k] = str(hdr[k]).strip()
            if units and k < len(units) and not _blank(units[k]):
                names[k] = f"{names[k]} ({str(units[k]).strip()})"
    seen: dict[str, int] = {}
    for k, n in enumerate(names):
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[k] = f"{n} ({seen[n]})"
    data = [[_num(r[k]) if k < len(r) else None for k in range(width)] for r in rows[first:]]
    df = pd.DataFrame(data, columns=names, dtype=float)
    df = df.dropna(axis=1, how="all").dropna(axis=0, how="all")
    return df.reset_index(drop=True)


def to_engineering(df: pd.DataFrame,
                   mode: Literal["stress_strain", "force_extension"],
                   x_col: str, y_col: str,
                   A0: float | None = None, L0: float | None = None) -> CurveData:
    """x_col = strain or extension (mm), y_col = stress (MPa) or force (N)."""
    warnings: list[Note] = []
    sub = df[[x_col, y_col]].dropna()
    x = sub[x_col].to_numpy(dtype=float)
    y = sub[y_col].to_numpy(dtype=float)
    if len(y) == 0:
        raise InputError("Seçilen sütunlarda sayısal veri yok.", "columns")
    if mode == "force_extension":
        if not A0 or not L0 or A0 <= 0 or L0 <= 0:
            raise InputError("A₀ ve L₀ girilmeli (sıfırdan büyük).",
                             "A0" if not A0 or A0 <= 0 else "L0")
        strain, stress = x / L0, y / A0
    else:
        strain, stress = x, y
    if stress.max() <= 0:
        raise InputError("Kuvvet/gerilme değerleri pozitif değil. Sütun seçimini ve veri türünü kontrol et.",
                         "columns")
    # cut post-fracture data first, so junk after fracture can't fake "percent" strain
    i_max = int(np.argmax(stress))
    low = np.nonzero(stress[i_max:] < 0.1 * stress[i_max])[0]
    if len(low):
        end = i_max + int(low[0])
        strain, stress = strain[:end], stress[:end]
        warnings.append(Note("Kopma sonrası veri kesildi.", "bilgi"))
    if mode == "stress_strain" and strain.max() > 1.0:
        strain = strain / 100.0
        warnings.insert(0, Note("Gerinim yüzde olarak algılandı, 100'e bölündü.", "bilgi"))
    return CurveData(strain=strain, stress=stress, warnings=warnings)
