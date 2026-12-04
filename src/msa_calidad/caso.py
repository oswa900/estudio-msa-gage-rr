"""Genera el caso de estudio sintético: el diámetro exterior de un buje.

Escenario: el plan de control pide Cpk ≥ 1.33 para el diámetro exterior de un
buje de suspensión (25.000 ± 0.050 mm). Producción lo mide con un calibrador
digital y el Cpk sale por debajo de 1.33. Antes de parar la línea, calidad hace
un estudio MSA del calibrador y de un micrómetro.

Todo sale de una semilla fija, así que el caso es reproducible. Los valores
verdaderos de cada pieza se guardan aparte para poder comprobar que el análisis
recupera los parámetros con los que se generó.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

SEMILLA = 20261204
NOMINAL = 25.000
LIE, LSE = 24.950, 25.050
MEDIA_PROCESO = 25.013
SIGMA_PROCESO = 0.008
OPERADORES = ("Ana", "Beto", "Carla")
N_PIEZAS, N_REPLICAS = 10, 3
N_SUBGRUPOS, TAMANO_SUBGRUPO = 25, 5
BLOQUES_PATRON = (24.950, 24.975, 25.000, 25.025, 25.050)
LECTURAS_POR_BLOQUE = 10


@dataclass(frozen=True)
class Instrumento:
    """Modelo de error de un instrumento: lectura = valor + sesgo + error, redondeada."""

    clave: str
    nombre: str
    resolucion: float
    sigma_repetibilidad: float
    sesgo_operador: dict[str, float]
    sigma_interaccion: float

    def medir(
        self,
        valores: np.ndarray,
        operador: str,
        rng: np.random.Generator,
        efecto_pieza: np.ndarray | None = None,
    ) -> np.ndarray:
        lectura = valores + self.sesgo_operador[operador]
        if efecto_pieza is not None:
            lectura = lectura + efecto_pieza
        lectura = lectura + rng.normal(0, self.sigma_repetibilidad, np.shape(valores))
        return np.round(lectura / self.resolucion) * self.resolucion


CALIBRADOR = Instrumento(
    clave="calibrador",
    nombre="Calibrador digital (0.01 mm)",
    resolucion=0.01,
    sigma_repetibilidad=0.0045,
    # Carla aprieta más las puntas: lee de menos.
    sesgo_operador={"Ana": 0.0, "Beto": 0.001, "Carla": -0.006},
    sigma_interaccion=0.0015,
)
MICROMETRO = Instrumento(
    clave="micrometro",
    nombre="Micrómetro de exteriores (0.001 mm)",
    resolucion=0.001,
    sigma_repetibilidad=0.0006,
    sesgo_operador={"Ana": 0.0, "Beto": 0.0003, "Carla": -0.0002},
    sigma_interaccion=0.0,
)
INSTRUMENTOS = (CALIBRADOR, MICROMETRO)


def piezas_del_estudio(rng: np.random.Generator) -> np.ndarray:
    """Diez piezas que cubren la variación del proceso, como pide AIAG."""
    cuantiles = (np.arange(N_PIEZAS) + 0.5) / N_PIEZAS
    base = MEDIA_PROCESO + SIGMA_PROCESO * stats.norm.ppf(cuantiles)
    return rng.permutation(base + rng.normal(0, SIGMA_PROCESO * 0.1, N_PIEZAS))


def estudio_grr(
    instrumento: Instrumento, verdaderos: np.ndarray, rng: np.random.Generator
) -> pd.DataFrame:
    """Cada operador mide las 10 piezas en orden aleatorio, tres rondas."""
    filas = []
    for operador in OPERADORES:
        interaccion = (
            rng.normal(0, instrumento.sigma_interaccion, N_PIEZAS)
            if instrumento.sigma_interaccion
            else None
        )
        for replica in range(1, N_REPLICAS + 1):
            lecturas = instrumento.medir(verdaderos, operador, rng, interaccion)
            for idx in rng.permutation(N_PIEZAS):
                filas.append(
                    {
                        "pieza": idx + 1,
                        "operador": operador,
                        "replica": replica,
                        "medicion": round(float(lecturas[idx]), 4),
                    }
                )
    return pd.DataFrame(filas)


def estudio_linealidad(instrumento: Instrumento, rng: np.random.Generator) -> pd.DataFrame:
    """Bloques patrón a lo largo de la tolerancia; el micrómetro tiene un sesgo constante leve."""
    filas = []
    for pieza, ref in enumerate(BLOQUES_PATRON, 1):
        sesgo = 0.0006  # sesgo constante y pequeño: el cero del micrómetro está corrido
        lecturas = instrumento.medir(np.full(LECTURAS_POR_BLOQUE, ref + sesgo), "Ana", rng)
        for ensayo, valor in enumerate(lecturas, 1):
            filas.append(
                {
                    "pieza": pieza,
                    "referencia": ref,
                    "ensayo": ensayo,
                    "medicion": round(float(valor), 4),
                }
            )
    return pd.DataFrame(filas)


def produccion(rng: np.random.Generator) -> pd.DataFrame:
    """25 subgrupos de 5 piezas, cada pieza medida con los dos instrumentos."""
    reales = rng.normal(MEDIA_PROCESO, SIGMA_PROCESO, (N_SUBGRUPOS, TAMANO_SUBGRUPO))
    filas = []
    for s in range(N_SUBGRUPOS):
        operadores = rng.choice(OPERADORES, TAMANO_SUBGRUPO)
        for k in range(TAMANO_SUBGRUPO):
            valor = reales[s, k : k + 1]
            filas.append(
                {
                    "subgrupo": s + 1,
                    "pieza": k + 1,
                    "operador": operadores[k],
                    "calibrador": round(float(CALIBRADOR.medir(valor, operadores[k], rng)[0]), 4),
                    "micrometro": round(float(MICROMETRO.medir(valor, operadores[k], rng)[0]), 4),
                }
            )
    return pd.DataFrame(filas)


def generar(destino: Path, semilla: int = SEMILLA) -> dict[str, Path]:
    """Escribe todos los archivos del caso y devuelve sus rutas."""
    rng = np.random.default_rng(semilla)
    destino.mkdir(parents=True, exist_ok=True)
    verdaderos = piezas_del_estudio(rng)
    archivos = {}
    for instrumento in INSTRUMENTOS:
        ruta = destino / f"grr_{instrumento.clave}.csv"
        estudio_grr(instrumento, verdaderos, rng).to_csv(ruta, index=False, lineterminator="\n")
        archivos[f"grr_{instrumento.clave}"] = ruta
    archivos["linealidad_micrometro"] = destino / "linealidad_micrometro.csv"
    estudio_linealidad(MICROMETRO, rng).to_csv(
        archivos["linealidad_micrometro"], index=False, lineterminator="\n"
    )
    archivos["produccion"] = destino / "produccion.csv"
    produccion(rng).to_csv(archivos["produccion"], index=False, lineterminator="\n")
    archivos["piezas_verdaderas"] = destino / "piezas_verdaderas.csv"
    pd.DataFrame({"pieza": range(1, N_PIEZAS + 1), "valor_verdadero": verdaderos.round(5)}).to_csv(
        archivos["piezas_verdaderas"], index=False
    )
    return archivos
