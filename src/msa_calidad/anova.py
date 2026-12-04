"""Gage R&R cruzado por ANOVA de dos factores (pieza × operador).

Sigue el procedimiento del manual AIAG MSA (4.ª ed., cap. III, sec. B) y el de
Minitab: primero se ajusta el modelo con interacción; si la interacción no es
significativa (p > ``alfa_interaccion``) se agrupa con la repetibilidad y se
reajusta sin ella. Los componentes de varianza que salen negativos se truncan
en cero, igual que en Minitab.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from msa_calidad.datos import Estudio

#: Minitab usa 0.05 por omisión; el manual AIAG deja el nivel a criterio.
ALFA_INTERACCION = 0.05
#: Ancho de la variación del estudio: 6σ cubre el 99.73 % de una normal.
SIGMAS_ESTUDIO = 6.0


@dataclass(frozen=True)
class FilaAnova:
    fuente: str
    gl: int
    sc: float
    cm: float
    f: float | None
    p: float | None


@dataclass(frozen=True)
class ResultadoAnova:
    """Tabla ANOVA, componentes de varianza e índices del estudio."""

    tabla: tuple[FilaAnova, ...]
    interaccion_agrupada: bool
    p_interaccion: float
    varianzas: dict[str, float]
    tolerancia: float | None

    @property
    def sigma(self) -> dict[str, float]:
        return {k: math.sqrt(v) for k, v in self.varianzas.items()}

    @property
    def pct_contribucion(self) -> dict[str, float]:
        total = self.varianzas["total"]
        return {k: 100 * v / total for k, v in self.varianzas.items()}

    @property
    def pct_variacion_estudio(self) -> dict[str, float]:
        total = self.sigma["total"]
        return {k: 100 * s / total for k, s in self.sigma.items()}

    @property
    def pct_tolerancia(self) -> dict[str, float] | None:
        if not self.tolerancia:
            return None
        return {k: 100 * SIGMAS_ESTUDIO * s / self.tolerancia for k, s in self.sigma.items()}

    @property
    def pct_grr(self) -> float:
        return self.pct_variacion_estudio["grr"]

    @property
    def ndc(self) -> int:
        """Número de categorías distintas: ⌊√2 · σ_pieza / σ_GRR⌋, mínimo 1."""
        return numero_categorias(self.sigma["pieza"], self.sigma["grr"])

    def componentes(self) -> pd.DataFrame:
        """Tabla de componentes de variación como la de Minitab."""
        filas = []
        tol = self.pct_tolerancia
        for clave, nombre in NOMBRES_COMPONENTES.items():
            fila = {
                "componente": nombre,
                "varianza": self.varianzas[clave],
                "pct_contribucion": self.pct_contribucion[clave],
                "desv_est": self.sigma[clave],
                "variacion_estudio": SIGMAS_ESTUDIO * self.sigma[clave],
                "pct_variacion_estudio": self.pct_variacion_estudio[clave],
            }
            if tol is not None:
                fila["pct_tolerancia"] = tol[clave]
            filas.append(fila)
        return pd.DataFrame(filas)

    def tabla_anova(self) -> pd.DataFrame:
        return pd.DataFrame([f.__dict__ for f in self.tabla])


NOMBRES_COMPONENTES = {
    "grr": "Gage R&R total",
    "repetibilidad": "Repetibilidad (EV)",
    "reproducibilidad": "Reproducibilidad (AV)",
    "operador": "Operador",
    "interaccion": "Operador × pieza",
    "pieza": "Pieza a pieza (PV)",
    "total": "Variación total (TV)",
}


def numero_categorias(sigma_pieza: float, sigma_grr: float) -> int:
    if sigma_grr == 0:
        return 1
    return max(1, math.floor(math.sqrt(2) * sigma_pieza / sigma_grr))


def analizar(
    estudio: Estudio,
    tolerancia: float | None = None,
    alfa_interaccion: float = ALFA_INTERACCION,
) -> ResultadoAnova:
    """Calcula el Gage R&R por ANOVA de un estudio cruzado y balanceado."""
    y = estudio.matriz()  # (operadores, réplicas, piezas)
    o, r, p = y.shape
    media = y.mean()
    media_operador = y.mean(axis=(1, 2))
    media_pieza = y.mean(axis=(0, 1))
    media_celda = y.mean(axis=1)  # (operadores, piezas)

    sc_operador = p * r * float(np.sum((media_operador - media) ** 2))
    sc_pieza = o * r * float(np.sum((media_pieza - media) ** 2))
    sc_celdas = r * float(np.sum((media_celda - media) ** 2))
    sc_interaccion = sc_celdas - sc_operador - sc_pieza
    sc_repet = float(np.sum((y - media_celda[:, None, :]) ** 2))
    sc_total = float(np.sum((y - media) ** 2))

    gl_operador, gl_pieza = o - 1, p - 1
    gl_interaccion = gl_operador * gl_pieza
    gl_repet = o * p * (r - 1)
    cm_operador = sc_operador / gl_operador
    cm_pieza = sc_pieza / gl_pieza
    cm_interaccion = sc_interaccion / gl_interaccion
    cm_repet = sc_repet / gl_repet

    f_interaccion = _cociente(cm_interaccion, cm_repet)
    p_interaccion = _valor_p(f_interaccion, gl_interaccion, gl_repet)
    agrupada = p_interaccion > alfa_interaccion

    if agrupada:
        gl_error = gl_interaccion + gl_repet
        cm_error = (sc_interaccion + sc_repet) / gl_error
        f_operador = _cociente(cm_operador, cm_error)
        f_pieza = _cociente(cm_pieza, cm_error)
        tabla = (
            FilaAnova(
                "Pieza",
                gl_pieza,
                sc_pieza,
                cm_pieza,
                f_pieza,
                _valor_p(f_pieza, gl_pieza, gl_error),
            ),
            FilaAnova(
                "Operador",
                gl_operador,
                sc_operador,
                cm_operador,
                f_operador,
                _valor_p(f_operador, gl_operador, gl_error),
            ),
            FilaAnova("Repetibilidad", gl_error, sc_interaccion + sc_repet, cm_error, None, None),
            FilaAnova("Total", o * p * r - 1, sc_total, sc_total / (o * p * r - 1), None, None),
        )
        var_repet = cm_error
        var_interaccion = 0.0
        var_operador = max((cm_operador - cm_error) / (p * r), 0.0)
        var_pieza = max((cm_pieza - cm_error) / (o * r), 0.0)
    else:
        f_operador = _cociente(cm_operador, cm_interaccion)
        f_pieza = _cociente(cm_pieza, cm_interaccion)
        tabla = (
            FilaAnova(
                "Pieza",
                gl_pieza,
                sc_pieza,
                cm_pieza,
                f_pieza,
                _valor_p(f_pieza, gl_pieza, gl_interaccion),
            ),
            FilaAnova(
                "Operador",
                gl_operador,
                sc_operador,
                cm_operador,
                f_operador,
                _valor_p(f_operador, gl_operador, gl_interaccion),
            ),
            FilaAnova(
                "Operador × pieza",
                gl_interaccion,
                sc_interaccion,
                cm_interaccion,
                f_interaccion,
                p_interaccion,
            ),
            FilaAnova("Repetibilidad", gl_repet, sc_repet, cm_repet, None, None),
            FilaAnova("Total", o * p * r - 1, sc_total, sc_total / (o * p * r - 1), None, None),
        )
        var_repet = cm_repet
        var_interaccion = max((cm_interaccion - cm_repet) / r, 0.0)
        var_operador = max((cm_operador - cm_interaccion) / (p * r), 0.0)
        var_pieza = max((cm_pieza - cm_interaccion) / (o * r), 0.0)

    var_reprod = var_operador + var_interaccion
    var_grr = var_repet + var_reprod
    varianzas = {
        "grr": var_grr,
        "repetibilidad": var_repet,
        "reproducibilidad": var_reprod,
        "operador": var_operador,
        "interaccion": var_interaccion,
        "pieza": var_pieza,
        "total": var_grr + var_pieza,
    }
    return ResultadoAnova(
        tabla=tabla,
        interaccion_agrupada=agrupada,
        p_interaccion=p_interaccion,
        varianzas=varianzas,
        tolerancia=tolerancia,
    )


def _cociente(numerador: float, denominador: float) -> float:
    if denominador == 0:
        return math.inf if numerador > 0 else math.nan
    return numerador / denominador


def _valor_p(f: float, gl1: int, gl2: int) -> float:
    if math.isnan(f):
        return 1.0
    return float(stats.f.sf(f, gl1, gl2))
