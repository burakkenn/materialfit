"""One-call analysis: engineering curve -> all results. Used by the app and later by SimLink."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from materialfit.ansys_export import multilinear_table
from materialfit.elastic import (ElasticResult, YieldResult, auto_elastic_range,
                                 fit_modulus, offset_yield)
from materialfit.hardening import FitResult, fit_hollomon, fit_ludwik
from materialfit.io import CurveData
from materialfit.tensile import TensileProps, plastic_true, tensile_props, true_curve


@dataclass
class Analysis:
    curve: CurveData
    elastic: ElasticResult
    yld: YieldResult
    props: TensileProps
    true_strain: np.ndarray
    true_stress: np.ndarray
    eps_p: np.ndarray
    sigma_p: np.ndarray
    hollomon: FitResult | None
    ludwik: FitResult | None
    table: pd.DataFrame
    nu: float
    warnings: list[str]


def analyze(curve: CurveData, stress_range: tuple[float, float] | None = None,
            nu: float = 0.3) -> Analysis:
    s, t = curve.strain, curve.stress
    if stress_range is None:
        stress_range = auto_elastic_range(s, t)
    el = fit_modulus(s, t, stress_range)
    yld = offset_yield(s, t, el)
    props = tensile_props(s, t, el)
    ts, tt = true_curve(s, t, props.idx_uts)
    luders = None
    if yld.upper_yield is not None and yld.luders_end_strain is not None:
        luders = (yld.lower_yield, yld.luders_end_strain)
    ep, sp = plastic_true(ts, tt, el.E, yld.rp02, el.intercept, luders=luders)
    warnings = list(curve.warnings) + list(el.warnings)
    # hardening fits use only the work-hardening branch (Lüders plateau excluded)
    fe, fs = (ep[2:], sp[2:]) if luders else (ep, sp)
    fits = {}
    for name, fn in (("hollomon", fit_hollomon), ("ludwik", fit_ludwik)):
        try:
            fits[name] = fn(fe, fs)
        except (ValueError, RuntimeError) as exc:
            fits[name] = None
            warnings.append(f"{name.capitalize()} uydurulamadı: {exc}")
    return Analysis(curve=curve, elastic=el, yld=yld, props=props,
                    true_strain=ts, true_stress=tt, eps_p=ep, sigma_p=sp,
                    hollomon=fits["hollomon"], ludwik=fits["ludwik"],
                    table=multilinear_table(ep, sp), nu=nu, warnings=warnings)
