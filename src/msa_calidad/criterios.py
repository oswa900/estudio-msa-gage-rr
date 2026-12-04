"""Criterios de aceptación del manual AIAG MSA, 4.ª ed., y el dictamen del estudio.

El %GRR se juzga contra lo que el instrumento va a decidir:

* **Control del producto** (aceptar o rechazar piezas): %GRR contra la tolerancia.
* **Control del proceso** (cartas de control, Cp/Cpk): %GRR contra la variación
  del proceso (aquí, la variación total del estudio).

Un mismo calibrador puede servir para inspección final y no servir para SPC.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

import numpy as np

LIMITE_ACEPTABLE = 10.0
LIMITE_CONDICIONAL = 30.0
NDC_MINIMO = 5


class Nivel(StrEnum):
    ACEPTABLE = "aceptable"
    CONDICIONAL = "condicional"
    NO_ACEPTABLE = "no aceptable"


def clasificar_grr(pct: float) -> Nivel:
    if pct < LIMITE_ACEPTABLE:
        return Nivel.ACEPTABLE
    if pct <= LIMITE_CONDICIONAL:
        return Nivel.CONDICIONAL
    return Nivel.NO_ACEPTABLE


def resolucion_aparente(valores: np.ndarray, decimales: int = 9) -> float:
    """Menor paso entre lecturas distintas: aproxima la resolución del instrumento."""
    unicos = np.unique(np.round(np.asarray(valores, dtype=float), decimales))
    pasos = np.diff(unicos)
    pasos = pasos[pasos > 10 ** (-decimales)]
    return float(pasos.min()) if pasos.size else 0.0


@dataclass(frozen=True)
class Dictamen:
    para_proceso: Nivel
    para_producto: Nivel | None
    ndc_suficiente: bool
    resolucion_suficiente: bool | None
    razones: list[str] = field(default_factory=list)

    @property
    def nivel(self) -> Nivel:
        """El peor de los criterios aplicables: es lo que se reporta en el PPAP."""
        niveles = [self.para_proceso]
        if self.para_producto is not None:
            niveles.append(self.para_producto)
        if not self.ndc_suficiente or self.resolucion_suficiente is False:
            niveles.append(Nivel.NO_ACEPTABLE)
        orden = list(Nivel)
        return max(niveles, key=orden.index)


def dictaminar(
    pct_variacion_estudio: float,
    pct_tolerancia: float | None,
    ndc: int,
    resolucion: float | None = None,
    tolerancia: float | None = None,
) -> Dictamen:
    """Aplica los criterios de AIAG y explica cada conclusión en una frase."""
    razones = []
    proceso = clasificar_grr(pct_variacion_estudio)
    razones.append(
        f"Para control del proceso, el %GRR es {pct_variacion_estudio:.1f} % de la variación "
        f"del estudio: {proceso}."
    )
    producto = None
    if pct_tolerancia is not None:
        producto = clasificar_grr(pct_tolerancia)
        razones.append(
            f"Para control del producto, el %GRR es {pct_tolerancia:.1f} % de la tolerancia: "
            f"{producto}."
        )
    ndc_ok = ndc >= NDC_MINIMO
    categorias = "1 categoría" if ndc == 1 else f"{ndc} categorías"
    razones.append(
        f"Distingue {categorias} de piezas"
        + (" (el mínimo es 5)." if ndc_ok else "; se necesitan al menos 5.")
    )
    resolucion_ok = None
    if resolucion and tolerancia:
        resolucion_ok = resolucion <= tolerancia / 10 + 1e-12  # 0.01 ≤ 0.1/10 en flotante
        razones.append(
            f"Resolución de {resolucion:g}: "
            + ("cumple" if resolucion_ok else "no cumple")
            + f" la regla de 1/10 de la tolerancia ({tolerancia / 10:g})."
        )
    return Dictamen(proceso, producto, ndc_ok, resolucion_ok, razones)
