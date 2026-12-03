"""Elastic modulus, 0.2 % offset yield and yield-point (Lüders) detection."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from materialfit.notes import InputError, Note

E_MIN, E_MAX = 40_000.0, 450_000.0  # MPa — outside this E is suspicious


@dataclass
class ElasticResult:
    E: float
    intercept: float
    r2: float
    stress_range: tuple[float, float]
    warnings: list[Note] = field(default_factory=list)


@dataclass
class YieldResult:
    rp02: float
    strain_at_rp02: float
    upper_yield: float | None
    lower_yield: float | None
    luders_end_strain: float | None = None  # engineering strain where the plateau ends


def _linfit(x, y):
    slope, icpt = np.polyfit(x, y, 1)
    pred = slope * x + icpt
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return float(slope), float(icpt), r2


def _rising_part(stress):
    """Indices of the initial loading branch: up to first point >= 60 % of max."""
    smax = stress.max()
    above = np.nonzero(stress >= 0.6 * smax)[0]
    end = int(above[0]) + 1 if len(above) else len(stress)
    return np.arange(end)


def auto_elastic_range(strain, stress) -> tuple[float, float]:
    strain, stress = np.asarray(strain, float), np.asarray(stress, float)
    smax = float(stress.max())
    idx = _rising_part(stress)
    s, t = strain[idx], stress[idx]
    width = 0.2 * smax
    cands = []
    for lo in np.arange(0.10, 0.40 + 1e-9, 0.02) * smax:
        m = (t >= lo) & (t <= lo + width)
        if m.sum() < 8:
            continue
        slope, _, r2 = _linfit(s[m], t[m])
        cands.append((slope, r2, lo))
    if not cands:
        return (0.1 * smax, 0.3 * smax)
    best_r2 = max(c[1] for c in cands)
    good = [c for c in cands if c[1] >= best_r2 - 0.005]
    lo = max(good, key=lambda c: c[0])[2]
    return (float(lo), float(lo + width))


def fit_modulus(strain, stress, stress_range) -> ElasticResult:
    strain, stress = np.asarray(strain, float), np.asarray(stress, float)
    idx = _rising_part(stress)
    s, t = strain[idx], stress[idx]
    lo, hi = stress_range
    m = (t >= lo) & (t <= hi)
    if m.sum() < 2:
        raise InputError("Seçilen aralıkta yeterli veri noktası yok.", "range")
    E, icpt, r2 = _linfit(s[m], t[m])
    warnings = []
    if not (E_MIN <= E <= E_MAX):
        warnings.append(Note(f"E beklenmedik ({E / 1000:.0f} GPa). "
                             "Makine esnekliği veya yanlış aralık olabilir."))
    return ElasticResult(E=E, intercept=icpt, r2=r2,
                         stress_range=(float(lo), float(hi)), warnings=warnings)


def _median5(x):
    pad = np.pad(x, 2, mode="edge")
    return np.median(np.lib.stride_tricks.sliding_window_view(pad, 5), axis=1)


def _luders(strain, stress):
    """Upper/lower yield and plateau-end strain, or (None, None, None)."""
    none = (None, None, None)
    region = strain < 0.05
    i_uts = int(np.argmax(stress))
    n = min(int(region.sum()), i_uts + 1)
    if n < 10:
        return none
    s = _median5(stress[:n])
    run_max = np.maximum.accumulate(s)
    # a yield drop only counts once the curve is well above toe/noise level
    drop = np.nonzero((s < 0.98 * run_max) & (run_max > 0.3 * stress.max()))[0]
    if not len(drop):
        return none
    j = int(drop[0])
    upper = float(np.max(stress[:j + 1]))
    # plateau = after the drop transient, until hardening rises clearly above it
    tail = s[j:]
    lo_guess = float(np.min(tail[: max(len(tail) // 2, 1)]))
    mid = lo_guess + 0.5 * (upper - lo_guess)
    below = np.nonzero(tail <= mid)[0]
    if not len(below):
        return none
    k0 = j + int(below[0])
    above = np.nonzero(s[k0:] > mid)[0]
    end = k0 + int(above[0]) if len(above) else n
    lower = float(np.min(s[k0:end]))
    # plateau end = last point still near the lower yield before hardening resumes
    near = np.nonzero(s[k0:end] <= lower + 0.1 * (upper - lower))[0]
    last = k0 + int(near[-1]) if len(near) else end - 1
    return upper, lower, float(strain[last])


def offset_yield(strain, stress, elastic: ElasticResult, offset: float = 0.002) -> YieldResult:
    strain, stress = np.asarray(strain, float), np.asarray(stress, float)
    d = stress - (elastic.E * (strain - offset) + elastic.intercept)
    neg = np.nonzero(d < 0)[0]
    if not len(neg) or neg[0] == 0:
        raise ValueError("%0.2 offset doğrusu eğriyi kesmiyor.")
    i = int(neg[0])
    t = d[i - 1] / (d[i - 1] - d[i])
    rp = float(stress[i - 1] + t * (stress[i] - stress[i - 1]))
    ep = float(strain[i - 1] + t * (strain[i] - strain[i - 1]))
    upper, lower, end = _luders(strain, stress)
    return YieldResult(rp02=rp, strain_at_rp02=ep, upper_yield=upper, lower_yield=lower,
                       luders_end_strain=end)
