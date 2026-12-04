"""Capacidad del proceso y el efecto del error de medición sobre el Cpk.

La varianza que se observa es la del proceso más la del sistema de medición:

    σ²_observada = σ²_proceso + σ²_GRR

Por eso un calibrador malo hace que un proceso capaz parezca incapaz. Si el
%GRR se expresa contra la variación observada del proceso, el Cp real es

    Cp_real = Cp_observado / √(1 − (%GRR/100)²)
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

#: d2 para estimar σ dentro de subgrupos con R̄/d2, según el tamaño de subgrupo.
D2 = {2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704, 8: 2.847, 9: 2.970, 10: 3.078}


@dataclass(frozen=True)
class Capacidad:
    media: float
    sigma_dentro: float
    sigma_global: float
    cp: float
    cpk: float
    pp: float
    ppk: float


def capacidad(subgrupos: np.ndarray, lie: float, lse: float) -> Capacidad:
    """Cp/Cpk con σ dentro de subgrupos (R̄/d2) y Pp/Ppk con σ global."""
    x = np.asarray(subgrupos, dtype=float)
    if x.ndim != 2 or x.shape[1] not in D2:
        raise ValueError("se esperan subgrupos de 2 a 10 piezas con forma (k, n)")
    media = float(x.mean())
    sigma_dentro = float(np.ptp(x, axis=1).mean()) / D2[x.shape[1]]
    sigma_global = float(x.std(ddof=1))
    tol = lse - lie
    return Capacidad(
        media=media,
        sigma_dentro=sigma_dentro,
        sigma_global=sigma_global,
        cp=tol / (6 * sigma_dentro),
        cpk=min(lse - media, media - lie) / (3 * sigma_dentro),
        pp=tol / (6 * sigma_global),
        ppk=min(lse - media, media - lie) / (3 * sigma_global),
    )


def cp_real(cp_observado: float, pct_grr_proceso: float) -> float:
    """Cp sin el error de medición; ``pct_grr_proceso`` es σ_GRR / σ_observada × 100."""
    fraccion = pct_grr_proceso / 100
    if not 0 <= fraccion < 1:
        raise ValueError("el %GRR contra el proceso debe estar entre 0 y 100")
    return cp_observado / math.sqrt(1 - fraccion**2)


def cp_observado(cp_proceso: float, pct_grr_proceso: float) -> float:
    """Cp que se vería con un instrumento de cierto %GRR; inversa de :func:`cp_real`."""
    return cp_proceso * math.sqrt(1 - (pct_grr_proceso / 100) ** 2)
