"""Past-UTS extension of the true hardening curve.

After necking the force–extension data no longer gives the local stress, so the curve
is extended with a blend of Swift (keeps hardening, upper bound) and Voce (saturates,
lower bound): B = alpha*Swift + (1-alpha)*Voce. If the reduction of area Z at fracture is
known, the fracture point (Bridgman-corrected, neck shape from Le Roy) fixes alpha.
"""
from __future__ import annotations

import numpy as np

from materialfit.hardening import FitResult, predict

LE_ROY = 1.1  # a/R = 1.1 * (eps_f - eps_u), Le Roy et al. (1981)


def fracture_point(Z: float, eng_stress_f: float, eps_u_true: float,
                   E: float) -> tuple[float, float] | None:
    """(true plastic strain, Bridgman equivalent stress) at fracture; None if Z is unusable.

    Z: reduction of area as a fraction (0..1). eng_stress_f: engineering stress at fracture
    (fracture force / A0). eps_u_true: true uniform strain ln(1 + Ag).
    """
    if not 0.0 < Z < 1.0:
        return None
    eps_f = float(np.log(1.0 / (1.0 - Z)))
    if eps_f <= eps_u_true:
        return None
    s_avg = eng_stress_f / (1.0 - Z)
    a_over_R = LE_ROY * (eps_f - eps_u_true)
    R_over_a = 1.0 / a_over_R
    s_eq = s_avg / ((1.0 + 2.0 * R_over_a) * np.log(1.0 + a_over_R / 2.0))
    return eps_f - s_eq / E, float(s_eq)


def blend(swift: FitResult, voce: FitResult, alpha: float, eps) -> np.ndarray:
    return alpha * predict(swift, eps) + (1.0 - alpha) * predict(voce, eps)


def extend(eps_end: float, sig_end: float, swift: FitResult, voce: FitResult,
           alpha: float, eps) -> np.ndarray:
    """Blend shifted so it starts exactly at the last measured point."""
    return sig_end + blend(swift, voce, alpha, eps) - blend(swift, voce, alpha, [eps_end])[0]


def alpha_for_point(eps_end: float, sig_end: float, swift: FitResult, voce: FitResult,
                    eps_pf: float, sig_pf: float) -> tuple[float, bool]:
    """alpha that makes the extension pass through (eps_pf, sig_pf); (alpha, was_clipped)."""
    dS = predict(swift, [eps_pf])[0] - predict(swift, [eps_end])[0]
    dV = predict(voce, [eps_pf])[0] - predict(voce, [eps_end])[0]
    if abs(dS - dV) < 1e-9:
        return 0.5, True
    a = (sig_pf - sig_end - dV) / (dS - dV)
    clipped = not 0.0 <= a <= 1.0
    return float(min(max(a, 0.0), 1.0)), clipped
