"""Gage R&R por el método de promedios y rangos (X̄-R) del manual AIAG.

Es el método de la hoja de trabajo en papel del manual: solo usa promedios y
rangos, así que se puede revisar a mano. No separa la interacción operador ×
pieza, por eso conviene leerlo junto con el ANOVA.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from msa_calidad.anova import SIGMAS_ESTUDIO, numero_categorias
from msa_calidad.constantes import D4, K1, K2, K3
from msa_calidad.datos import Estudio


class DisenoNoSoportado(ValueError):
    """El diseño no cabe en las tablas de constantes del manual."""


@dataclass(frozen=True)
class ResultadoXR:
    rango_promedio: float
    diferencia_operadores: float
    rango_piezas: float
    lcs_rango: float
    rangos_fuera: tuple[tuple[str, str, float], ...]
    ev: float
    av: float
    grr: float
    pv: float
    tv: float
    tolerancia: float | None

    @property
    def sigma(self) -> dict[str, float]:
        return {
            "repetibilidad": self.ev,
            "reproducibilidad": self.av,
            "grr": self.grr,
            "pieza": self.pv,
            "total": self.tv,
        }

    @property
    def pct_variacion_estudio(self) -> dict[str, float]:
        return {k: 100 * v / self.tv for k, v in self.sigma.items()}

    @property
    def pct_tolerancia(self) -> dict[str, float] | None:
        if not self.tolerancia:
            return None
        return {k: 100 * SIGMAS_ESTUDIO * v / self.tolerancia for k, v in self.sigma.items()}

    @property
    def pct_grr(self) -> float:
        return self.pct_variacion_estudio["grr"]

    @property
    def ndc(self) -> int:
        return numero_categorias(self.pv, self.grr)


def analizar(estudio: Estudio, tolerancia: float | None = None) -> ResultadoXR:
    """Calcula EV, AV, GRR, PV y TV con las constantes K1, K2 y K3."""
    o, r, p = estudio.n_operadores, estudio.replicas, estudio.n_piezas
    faltan = []
    if r not in K1:
        faltan.append(f"{r} réplicas (el manual trae 2 o 3)")
    if o not in K2:
        faltan.append(f"{o} operadores (el manual trae 2 o 3)")
    if p not in K3:
        faltan.append(f"{p} piezas (el manual trae de 2 a 10)")
    if faltan:
        raise DisenoNoSoportado(
            "El método X̄-R no tiene constantes para " + ", ".join(faltan) + ". Usa el ANOVA."
        )

    y = estudio.matriz()  # (operadores, réplicas, piezas)
    rangos = np.ptp(y, axis=1)  # (operadores, piezas)
    rango_promedio = float(rangos.mean())
    lcs = D4[r] * rango_promedio
    fuera = tuple(
        (estudio.operadores[i], estudio.piezas[j], float(rangos[i, j]))
        for i, j in zip(*np.nonzero(rangos > lcs), strict=True)
    )
    diferencia = float(np.ptp(y.mean(axis=(1, 2))))
    rango_piezas = float(np.ptp(y.mean(axis=(0, 1))))

    ev = rango_promedio * K1[r]
    av = math.sqrt(max((diferencia * K2[o]) ** 2 - ev**2 / (p * r), 0.0))
    grr = math.hypot(ev, av)
    pv = rango_piezas * K3[p]
    tv = math.hypot(grr, pv)
    return ResultadoXR(
        rango_promedio=rango_promedio,
        diferencia_operadores=diferencia,
        rango_piezas=rango_piezas,
        lcs_rango=lcs,
        rangos_fuera=fuera,
        ev=ev,
        av=av,
        grr=grr,
        pv=pv,
        tv=tv,
        tolerancia=tolerancia,
    )
