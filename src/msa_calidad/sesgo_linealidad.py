"""Estudios de sesgo y de linealidad del manual AIAG MSA (4.ª ed., cap. III, sec. B).

* **Sesgo:** se mide varias veces una pieza patrón y se prueba si el promedio
  difiere del valor de referencia (prueba t de una muestra).
* **Linealidad:** se repite el estudio de sesgo en varias piezas patrón que
  cubren el rango de operación y se ajusta una recta sesgo = b + a · referencia.
  El instrumento es lineal si la línea "sesgo = 0" cabe completa dentro de la
  banda de confianza de la recta, que equivale a que ni la pendiente ni el
  intercepto sean significativos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

ALFA = 0.05


@dataclass(frozen=True)
class ResultadoSesgo:
    referencia: float
    n: int
    promedio: float
    sesgo: float
    desv_repetibilidad: float
    t: float
    p: float
    ic_inferior: float
    ic_superior: float
    variacion_proceso: float | None

    @property
    def aceptable(self) -> bool:
        """El sesgo es aceptable si el cero cae dentro del intervalo de confianza."""
        return self.ic_inferior <= 0 <= self.ic_superior

    @property
    def pct_sesgo(self) -> float | None:
        if not self.variacion_proceso:
            return None
        return 100 * abs(self.sesgo) / self.variacion_proceso


def sesgo(
    mediciones: pd.Series | np.ndarray,
    referencia: float,
    alfa: float = ALFA,
    variacion_proceso: float | None = None,
) -> ResultadoSesgo:
    x = np.asarray(mediciones, dtype=float)
    n = len(x)
    if n < 2:
        raise ValueError("el estudio de sesgo necesita al menos 2 mediciones")
    promedio = float(x.mean())
    b = promedio - referencia
    s = float(x.std(ddof=1))
    error = s / math.sqrt(n)
    t = b / error if error else math.copysign(math.inf, b) if b else 0.0
    p = float(2 * stats.t.sf(abs(t), n - 1))
    critico = float(stats.t.ppf(1 - alfa / 2, n - 1))
    return ResultadoSesgo(
        referencia=referencia,
        n=n,
        promedio=promedio,
        sesgo=b,
        desv_repetibilidad=s,
        t=t,
        p=p,
        ic_inferior=b - critico * error,
        ic_superior=b + critico * error,
        variacion_proceso=variacion_proceso,
    )


@dataclass(frozen=True)
class ResultadoLinealidad:
    pendiente: float
    intercepto: float
    r2: float
    s: float
    t_pendiente: float
    p_pendiente: float
    t_intercepto: float
    p_intercepto: float
    t_critico: float
    sesgo_por_referencia: pd.DataFrame
    _x_media: float
    _sxx: float
    _n: int
    variacion_proceso: float | None

    @property
    def aceptable(self) -> bool:
        return abs(self.t_pendiente) <= self.t_critico and abs(self.t_intercepto) <= self.t_critico

    @property
    def pct_linealidad(self) -> float:
        """|pendiente| × 100: el porcentaje de la variación que se vuelve sesgo."""
        return 100 * abs(self.pendiente)

    @property
    def linealidad(self) -> float | None:
        if not self.variacion_proceso:
            return None
        return abs(self.pendiente) * self.variacion_proceso

    def banda(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Recta ajustada y banda de confianza al (1 − α) en los puntos ``x``."""
        x = np.asarray(x, dtype=float)
        ajuste = self.intercepto + self.pendiente * x
        mitad = (
            self.t_critico * self.s * np.sqrt(1 / self._n + (x - self._x_media) ** 2 / self._sxx)
        )
        return ajuste, ajuste - mitad, ajuste + mitad


def linealidad(
    datos: pd.DataFrame,
    alfa: float = ALFA,
    variacion_proceso: float | None = None,
) -> ResultadoLinealidad:
    """Ajusta sesgo contra referencia con columnas ``referencia`` y ``medicion``."""
    df = datos.assign(sesgo=datos["medicion"] - datos["referencia"])
    if df["referencia"].nunique() < 2:
        raise ValueError("la linealidad necesita al menos 2 valores de referencia")
    x = df["referencia"].to_numpy(dtype=float)
    y = df["sesgo"].to_numpy(dtype=float)
    n = len(x)
    x_media = float(x.mean())
    sxx = float(np.sum((x - x_media) ** 2))
    pendiente = float(np.sum((x - x_media) * (y - y.mean())) / sxx)
    intercepto = float(y.mean() - pendiente * x_media)
    residuos = y - (intercepto + pendiente * x)
    s = math.sqrt(float(np.sum(residuos**2)) / (n - 2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - float(np.sum(residuos**2)) / sst if sst else 1.0

    t_pendiente = pendiente / (s / math.sqrt(sxx))
    t_intercepto = intercepto / (s * math.sqrt(1 / n + x_media**2 / sxx))
    gl = n - 2

    por_ref = (
        df.groupby("referencia")["sesgo"]
        .agg(n="size", sesgo="mean", desv="std")
        .reset_index()
        .assign(
            t=lambda d: d["sesgo"] / (d["desv"] / np.sqrt(d["n"])),
            p=lambda d: 2 * stats.t.sf(np.abs(d["t"]), d["n"] - 1),
        )
    )
    return ResultadoLinealidad(
        pendiente=pendiente,
        intercepto=intercepto,
        r2=r2,
        s=s,
        t_pendiente=t_pendiente,
        p_pendiente=float(2 * stats.t.sf(abs(t_pendiente), gl)),
        t_intercepto=t_intercepto,
        p_intercepto=float(2 * stats.t.sf(abs(t_intercepto), gl)),
        t_critico=float(stats.t.ppf(1 - alfa / 2, gl)),
        sesgo_por_referencia=por_ref,
        _x_media=x_media,
        _sxx=sxx,
        _n=n,
        variacion_proceso=variacion_proceso,
    )
