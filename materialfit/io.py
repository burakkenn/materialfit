"""Loading tensile-test files and building the engineering stress-strain curve."""
from __future__ import annotations

import csv
import io as _io
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd

from materialfit.dropout import find_dropout, stitch
from materialfit.loops import envelope_mask, find_loops, unload_modulus
from materialfit.notes import InputError, Note
from materialfit.units import column_unit

X_HINTS = ("uzama", "ext", "strain", "gerinim", "dl", "disp", "elong", "deplasman")
X2_HINTS = ("crosshead", "cross", "stroke", "traverse", "travers", "weg", "position", "piston",
            "makine", "machine", "ram", "deplasman", "displacement")
Y_HINTS = ("kuvvet", "force", "load", "yük", "yuk", "stress", "gerilme", "kn")


@dataclass
class CurveData:
    strain: np.ndarray
    stress: np.ndarray
    warnings: list[Note] = field(default_factory=list)
    stitch_strain: float | None = None  # where the extensometer stopped and the crosshead took over
    strain_guess: str | None = None  # "oran"/"yüzde" when the scale was guessed (no unit in the header)
    unload_E: float | None = None  # MPa, median slope of the unload–reload loops (taken out of the curve)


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
    xs = [i for i, c in enumerate(low) if any(h in c for h in X_HINTS)]
    # an extensometer/strain column beats the machine's crosshead when both are there
    xi = next((i for i in xs if not any(h in low[i] for h in X2_HINTS)), xs[0] if xs else 0)
    yi = next((i for i, c in enumerate(low) if i != xi and any(h in c for h in Y_HINTS)), None)
    if yi is None:
        yi = next((i for i in range(len(low)) if i != xi), 0)
    return xi, yi


def guess_continuation(cols, taken=()) -> int | None:
    """Column of the machine's own extension (crosshead/stroke), used when the extensometer stops."""
    low = [str(c).lower() for c in cols]
    return next((i for i, c in enumerate(low) if i not in taken and any(h in c for h in X2_HINTS)), None)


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
    return [[c.strip().strip('"') for c in r] for r in csv.reader(lines, delimiter=sep)]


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


MIN_BLOCK = 20  # rows; shorter numeric runs before the data are tables of specimen info


def _runs(rows) -> list[tuple[int, int]]:
    """(start, end) of each run of consecutive numeric rows."""
    out, lo = [], None
    for i, r in enumerate(rows):
        if _is_numeric_row(r):
            lo = i if lo is None else lo
        elif lo is not None:
            out.append((lo, i))
            lo = None
    if lo is not None:
        out.append((lo, len(rows)))
    return out


def _frame(rows, gap_start: int, lo: int, hi: int) -> tuple[pd.DataFrame, list | None]:
    """DataFrame of rows[lo:hi], named from the header found in rows[gap_start:lo]; also the header row."""
    width = len(rows[lo])
    names = [f"Sütun {k + 1}" for k in range(width)]
    pre = [i for i in range(gap_start, lo) if len(rows[i]) >= 2]
    hdr = None
    if pre:
        h, units = pre[-1], None
        short = all(len(str(c)) <= 6 for c in rows[h] if not _blank(c))
        if len(pre) >= 2 and pre[-2] == h - 1 and h == lo - 1 and short:
            units, h = rows[h], pre[-2]
        hdr = rows[h]
        for k in range(width):
            if k < len(hdr) and not _blank(hdr[k]):
                names[k] = str(hdr[k]).strip()
            if units and k < len(units) and not _blank(units[k]):
                u = str(units[k]).strip()
                names[k] = f"{names[k]} {u}" if u[:1] in "([" else f"{names[k]} ({u})"
    seen: dict[str, int] = {}
    for k, n in enumerate(names):
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[k] = f"{n} ({seen[n]})"
    data = [[_num(r[k]) if k < len(r) else None for k in range(width)] for r in rows[lo:hi]]
    df = pd.DataFrame(data, columns=names, dtype=float)
    df = df.dropna(axis=1, how="all").dropna(axis=0, how="all")
    return df.reset_index(drop=True), hdr


def load_tables(source, filename: str) -> list[pd.DataFrame]:
    """Read CSV/TXT/XLSX into one DataFrame of numeric columns per specimen.

    Handles lines before the header (specimen info, small tables of sizes or results), an
    optional units row under the header, `;`/tab/`,` separators, quoted cells, decimal commas
    and thousands separators. Machines that write several specimens into one file repeat the
    header before each one; every such block becomes its own table.
    """
    raw = _read_bytes(source)
    if filename.lower().endswith((".xlsx", ".xls")):
        xl = pd.read_excel(_io.BytesIO(raw), header=None, dtype=object)
        rows = [list(r) for r in xl.itertuples(index=False)]
    else:
        rows = _rows_from_text(_decode(raw))
    rows = [_filled(r) for r in rows]
    runs = _runs(rows)
    if not runs:
        raise InputError("Dosyada sayısal veri bulunamadı. Sütunlarda sayı olduğundan "
                         "ve ayraç olarak ; , veya sekme kullanıldığından emin ol.", "file")
    need = min(MIN_BLOCK, max(b - a for a, b in runs))
    runs = [r for r in runs if r[1] - r[0] >= need]
    blocks, gap = [], 0  # [gap_start, lo, hi]
    header = None
    for lo, hi in runs:
        if blocks:
            between = [_filled(r) for r in rows[blocks[-1][2]:lo]]
            if header is None or not any(r == header for r in between):
                blocks[-1][2] = hi  # same specimen: stray lines inside
                continue
            gap = blocks[-1][2]
        blocks.append([gap, lo, hi])
        if header is None:
            header = _frame(rows, gap, lo, lo + 1)[1]
    blocks[-1][2] = len(rows)  # the last block runs to the end, as a single table always did
    return [_frame(rows, *b)[0] for b in blocks]


def load_table(source, filename: str) -> pd.DataFrame:
    """The first specimen of the file (see load_tables)."""
    return load_tables(source, filename)[0]


def _wrong_column(what: str, mode_name: str) -> InputError:
    return InputError(f"Seçilen {what}; bu dosya için üstteki '{mode_name}' modunu seç.", "columns")


def to_engineering(df: pd.DataFrame,
                   mode: Literal["stress_strain", "force_extension"],
                   x_col: str, y_col: str,
                   A0: float | None = None, L0: float | None = None,
                   x2_col: str | None = None) -> CurveData:
    """x_col = strain or extension, y_col = stress or force; units come from the column names
    when they carry one (else MPa/strain, or N/mm). x2_col: machine extension used to continue
    the curve if the extensometer (x_col) stops mid-test."""
    warnings: list[Note] = []
    ux, uy = column_unit(x_col), column_unit(y_col)
    if mode == "stress_strain":
        if uy and uy.kind == "force":
            raise _wrong_column(f"Y sütunu kuvvet ({uy.label})", "Kuvvet–Uzama")
        if ux and ux.kind == "length":
            raise _wrong_column(f"X sütunu uzama ({ux.label}), birim şekil değil", "Kuvvet–Uzama")
    else:
        if uy and uy.kind == "stress":
            raise _wrong_column(f"Y sütunu gerilme ({uy.label})", "Gerilme–Birim şekil")
    cols = [x_col, y_col] + ([x2_col] if x2_col and x2_col not in (x_col, y_col) else [])
    sub = df[cols].dropna(subset=[y_col])
    x = sub[x_col].to_numpy(dtype=float)
    y = sub[y_col].to_numpy(dtype=float)
    if len(y) == 0 or not np.isfinite(x).any():
        raise InputError("Seçilen sütunlarda sayısal veri yok.", "columns")

    # extensometer taken off mid-test: continue with the machine's extension, or stop there
    stitch_x = None
    k = find_dropout(x, y)
    if k is not None:
        done = stitch(x, sub[x2_col].to_numpy(dtype=float), k) if len(cols) == 3 else None
        if done is not None:
            x, scale = done
            stitch_x = float(x[k - 1])
            warnings.append(Note(
                f"Ekstensometre verisi bir noktada bitiyor (çıkarılmış); eğri oradan '{x2_col}' sütunuyla "
                f"birleştirildi (ölçek {scale:.3g}). Bu kısım makine uzaması olduğu için yaklaşık.", "bilgi"))
        else:
            peak_after = float(np.nanmax(y[k:])) if np.isfinite(y[k:]).any() else -np.inf
            peak_before = float(np.nanmax(y[:k]))
            x, y = x[:k], y[:k]
            msg = ("Ekstensometre verisi bir noktada bitiyor (çıkarılmış ya da bozulmuş); sonrası kullanılmadı. "
                   "Makinenin kendi uzama sütununu 'Devam sütunu' olarak seçersen eğriyi oradan sürdürürüm.")
            if peak_after > 1.01 * peak_before:
                f = (uy.factor if uy else 1.0) / (A0 if mode == "force_extension" and A0 else 1.0)
                msg += (f" Dikkat: kuvvet sonrasında da arttı; gerçek UTS en az {peak_after * f:.0f} "
                        "(gerilme birimiyle), çekme dayanımı ve uzamalar eksik.")
            warnings.append(Note(msg))
    keep = np.isfinite(x) & np.isfinite(y)
    x, y = x[keep], y[keep]
    if len(y) == 0:
        raise InputError("Seçilen sütunlarda sayısal veri yok.", "columns")

    strain_guess = None
    if mode == "force_extension":
        if not A0 or A0 <= 0:
            raise InputError("A₀ girilmeli (sıfırdan büyük).", "A0")
        force = y * (uy.factor if uy else 1.0)
        if uy and uy.factor != 1.0:
            warnings.append(Note(f"Kuvvet {uy.label} olarak okundu, N'ye çevrildi.", "bilgi"))
        stress = force / A0
        if ux and ux.kind == "strain":
            strain = x * ux.factor
            warnings.append(Note(f"X sütunu birim şekil ({ux.label}); L₀ kullanılmadı.", "bilgi"))
        else:
            if not L0 or L0 <= 0:
                raise InputError("L₀ girilmeli (sıfırdan büyük).", "L0")
            strain = x * (ux.factor if ux else 1.0) / L0
        if stitch_x is not None:
            stitch_x = stitch_x * (ux.factor if ux and ux.kind == "strain" else (ux.factor if ux else 1.0) / L0)
        if not uy and 0 < stress.max() < 2.0:
            warnings.append(Note(f"En büyük gerilme çok küçük ({stress.max():.3g} MPa). Kuvvet kN mi? "
                                 "Kuvvet N, uzama mm olmalı ya da sütun adında birim yazmalı."))
    else:
        stress = y * (uy.factor if uy else 1.0)
        if uy and uy.factor != 1.0:
            warnings.append(Note(f"Gerilme {uy.label} olarak okundu, MPa'ya çevrildi.", "bilgi"))
        strain = x * (ux.factor if ux else 1.0)
        if stitch_x is not None and ux:
            stitch_x *= ux.factor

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
    if mode == "stress_strain" and ux is None:
        if strain.max() > 1.0:
            strain = strain / 100.0
            if stitch_x is not None:
                stitch_x /= 100.0
            strain_guess = "yüzde"
            warnings.insert(0, Note("Gerinim yüzde olarak algılandı, 100'e bölündü.", "bilgi"))
        else:
            strain_guess = "oran"
    elif mode == "stress_strain" and ux.kind == "strain" and ux.factor == 0.01:
        warnings.insert(0, Note("Gerinim yüzde (%) olarak okundu, 100'e bölündü.", "bilgi"))
    loops = find_loops(strain, stress)
    unload_E = None
    if loops:
        unload_E = unload_modulus(strain, stress, loops)
        keep = envelope_mask(len(stress), loops)
        strain, stress = strain[keep], stress[keep]
        how = " E boşaltma eğimlerinden alınacak." if unload_E else ""
        warnings.append(Note(f"{len(loops)} boşaltma–yükleme döngüsü ayıklandı; akma, UTS ve "
                             f"pekleşme kesintisiz eğriden hesaplandı.{how}", "bilgi"))
    return CurveData(strain=strain, stress=stress, warnings=warnings,
                     stitch_strain=stitch_x, strain_guess=strain_guess, unload_E=unload_E)
