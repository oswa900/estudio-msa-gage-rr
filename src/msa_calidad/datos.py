"""Lectura y validación de un estudio Gage R&R cruzado.

Un estudio cruzado tiene la forma larga ``pieza, operador, replica, medicion``:
cada operador mide cada pieza el mismo número de veces. Los cálculos de ANOVA y
de X̄-R suponen un diseño balanceado, así que aquí se rechaza cualquier estudio
que no lo sea, con un mensaje que dice qué falta y dónde.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNAS = ("pieza", "operador", "replica", "medicion")


class EstudioInvalido(ValueError):
    """El estudio no cumple el diseño cruzado y balanceado."""

    def __init__(self, problemas: list[str]):
        self.problemas = problemas
        super().__init__("El estudio no es válido:\n- " + "\n- ".join(problemas))


@dataclass(frozen=True)
class Estudio:
    """Estudio cruzado y balanceado, listo para analizar."""

    datos: pd.DataFrame
    piezas: tuple[str, ...]
    operadores: tuple[str, ...]
    replicas: int

    @property
    def n_piezas(self) -> int:
        return len(self.piezas)

    @property
    def n_operadores(self) -> int:
        return len(self.operadores)

    def matriz(self) -> np.ndarray:
        """Mediciones con forma (operadores, réplicas, piezas)."""
        ordenado = self.datos.sort_values(["operador", "replica", "pieza"])
        valores = ordenado["medicion"].to_numpy(dtype=float)
        return valores.reshape(self.n_operadores, self.replicas, self.n_piezas)


def leer_csv(ruta: str | Path) -> Estudio:
    """Lee un CSV en forma larga y lo valida."""
    return validar(pd.read_csv(ruta, dtype={"pieza": str, "operador": str}))


def validar(crudo: pd.DataFrame) -> Estudio:
    """Valida un estudio y devuelve los datos normalizados.

    Las réplicas se renumeran 1..r dentro de cada pieza y operador, así que el
    archivo puede traer el número de ensayo o la hora de la medición.
    """
    df = crudo.rename(columns=lambda c: str(c).strip().lower())
    faltantes = [c for c in COLUMNAS if c not in df.columns]
    if faltantes:
        raise EstudioInvalido([f"faltan las columnas: {', '.join(faltantes)}"])

    df = df.loc[:, list(COLUMNAS)].copy()
    for col in ("pieza", "operador"):
        df[col] = df[col].astype(str).str.strip()
    problemas: list[str] = []

    numerico = pd.to_numeric(df["medicion"], errors="coerce")
    malas = df.index[numerico.isna()]
    if len(malas):
        filas = ", ".join(str(i + 2) for i in malas[:10])
        problemas.append(f"{len(malas)} mediciones vacías o no numéricas (filas {filas})")
    df["medicion"] = numerico

    vacias = df.index[df["pieza"].isin(["", "nan"]) | df["operador"].isin(["", "nan"])]
    if len(vacias):
        problemas.append(f"{len(vacias)} filas sin pieza u operador")

    duplicadas = df[df.duplicated(["pieza", "operador", "replica"], keep=False)]
    if len(duplicadas):
        ejemplo = duplicadas.iloc[0]
        problemas.append(
            f"{len(duplicadas)} filas repiten pieza, operador y réplica "
            f"(p. ej. pieza {ejemplo.pieza}, operador {ejemplo.operador}, "
            f"réplica {ejemplo.replica})"
        )
    if problemas:
        raise EstudioInvalido(problemas)

    piezas = tuple(sorted(df["pieza"].unique(), key=_orden_natural))
    operadores = tuple(sorted(df["operador"].unique(), key=_orden_natural))
    if len(piezas) < 2:
        problemas.append("se necesitan al menos 2 piezas")
    if len(operadores) < 2:
        problemas.append("se necesitan al menos 2 operadores")

    conteo = df.groupby(["pieza", "operador"]).size()
    completo = pd.MultiIndex.from_product([piezas, operadores], names=["pieza", "operador"])
    conteo = conteo.reindex(completo, fill_value=0)
    sin_medir = conteo[conteo == 0]
    for pieza, operador in sin_medir.index[:10]:
        problemas.append(f"el operador {operador} no midió la pieza {pieza}")
    medidas = conteo[conteo > 0]
    if len(medidas) and (medidas != medidas.iloc[0]).any():
        moda = int(medidas.mode().iloc[0])
        distintas = medidas[medidas != moda]
        for (pieza, operador), n in distintas.head(10).items():
            problemas.append(f"pieza {pieza}, operador {operador}: {n} réplicas en vez de {moda}")
    replicas = int(medidas.max()) if len(medidas) else 0
    if replicas < 2:
        problemas.append("se necesitan al menos 2 réplicas por pieza y operador")
    if problemas:
        raise EstudioInvalido(problemas)

    df = df.sort_values(["operador", "pieza", "replica"]).reset_index(drop=True)
    df["replica"] = df.groupby(["operador", "pieza"]).cumcount() + 1
    df["pieza"] = pd.Categorical(df["pieza"], categories=piezas, ordered=True)
    df["operador"] = pd.Categorical(df["operador"], categories=operadores, ordered=True)
    return Estudio(datos=df, piezas=piezas, operadores=operadores, replicas=replicas)


def _orden_natural(texto: str) -> tuple[int, int | str]:
    """Ordena "2" antes que "10" y deja los textos después de los números."""
    return (0, int(texto)) if texto.isdigit() else (1, texto)
