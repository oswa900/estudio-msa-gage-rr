"""Valores publicados en el manual AIAG MSA, 4.ª ed., para los datos de ``data/referencia``.

Cada fila dice qué publicó el manual, con cuántos decimales, y qué celda del libro
de Excel calcula lo mismo. La página y el README muestran la comparación de tres
columnas: manual, Python y Excel.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from msa_calidad import anova, xbar_r
from msa_calidad.datos import leer_csv
from msa_calidad.sesgo_linealidad import linealidad, sesgo

#: El manual redondea R̄, X̄dif y Rp a 4 cifras antes de multiplicar por K1, K2 y K3,
#: así que en X̄-R se acepta una diferencia relativa de hasta 0.05 %.
TOLERANCIA_RELATIVA = 5e-4
NOTA_XR = "El manual redondea R̄, X̄dif y Rp antes de multiplicar por K1, K2 y K3."

# (estudio, medida, valor publicado, decimales publicados, nombre en el libro de Excel)
PUBLICADOS = (
    ("ANOVA", "SC operador", 3.1673, 4, "SC_Operador"),
    ("ANOVA", "SC pieza", 88.3619, 4, "SC_Pieza"),
    ("ANOVA", "SC operador × pieza", 0.3590, 4, "SC_Interaccion"),
    ("ANOVA", "SC repetibilidad", 2.7589, 4, "SC_Repetibilidad"),
    ("ANOVA", "σ repetibilidad", 0.199933, 6, "Var_Repetibilidad"),
    ("ANOVA", "σ reproducibilidad", 0.226838, 6, "Var_Reproducibilidad"),
    ("ANOVA", "σ pieza", 1.042327, 6, "Var_Pieza"),
    ("X̄-R", "EV", 0.20188, 5, "XR_EV"),
    ("X̄-R", "AV", 0.22963, 5, "XR_AV"),
    ("X̄-R", "GRR", 0.30575, 5, "XR_GRR"),
    ("X̄-R", "PV", 1.10456, 5, "XR_PV"),
    ("X̄-R", "%GRR", 26.68, 2, "XR_PctGRR"),
    ("X̄-R", "ndc", 5, 0, "XR_NDC"),
    ("Linealidad", "pendiente", -0.1317, 4, "Lin_Pendiente"),
    ("Linealidad", "intercepto", 0.7367, 4, "Lin_Intercepto"),
    ("Linealidad", "t de la pendiente", 12.043, 3, "Lin_TPendiente"),
    ("Linealidad", "t del intercepto", 10.158, 3, "Lin_TIntercepto"),
    ("Sesgo", "sesgo", 0.0067, 4, "Sesgo_Valor"),
    ("Sesgo", "IC 95 % inferior", -0.1107, 4, "Sesgo_ICInf"),
    ("Sesgo", "IC 95 % superior", 0.1241, 4, "Sesgo_ICSup"),
)


def calcular(referencia: Path) -> dict[tuple[str, str], float]:
    """Los mismos valores calculados por este proyecto."""
    estudio = leer_csv(referencia / "aiag_grr.csv")
    completo = {f.fuente: f.sc for f in anova.analizar(estudio, alfa_interaccion=1).tabla}
    s = anova.analizar(estudio).sigma
    x = xbar_r.analizar(estudio)
    lin = linealidad(pd.read_csv(referencia / "aiag_linealidad.csv"))
    ses = sesgo(pd.read_csv(referencia / "aiag_sesgo.csv")["medicion"], 6.0)
    return {
        ("ANOVA", "SC operador"): completo["Operador"],
        ("ANOVA", "SC pieza"): completo["Pieza"],
        ("ANOVA", "SC operador × pieza"): completo["Operador × pieza"],
        ("ANOVA", "SC repetibilidad"): completo["Repetibilidad"],
        ("ANOVA", "σ repetibilidad"): s["repetibilidad"],
        ("ANOVA", "σ reproducibilidad"): s["reproducibilidad"],
        ("ANOVA", "σ pieza"): s["pieza"],
        ("X̄-R", "EV"): x.ev,
        ("X̄-R", "AV"): x.av,
        ("X̄-R", "GRR"): x.grr,
        ("X̄-R", "PV"): x.pv,
        ("X̄-R", "%GRR"): x.pct_grr,
        ("X̄-R", "ndc"): x.ndc,
        ("Linealidad", "pendiente"): lin.pendiente,
        ("Linealidad", "intercepto"): lin.intercepto,
        ("Linealidad", "t de la pendiente"): abs(lin.t_pendiente),
        ("Linealidad", "t del intercepto"): abs(lin.t_intercepto),
        ("Sesgo", "sesgo"): ses.sesgo,
        ("Sesgo", "IC 95 % inferior"): ses.ic_inferior,
        ("Sesgo", "IC 95 % superior"): ses.ic_superior,
    }


def comparar(referencia: Path, validacion_excel: Path | None = None) -> list[dict]:
    """Tabla manual vs. Python vs. Excel. Excel queda vacío si no se ha corrido la validación."""
    python = calcular(referencia)
    excel: dict[str, float] = {}
    if validacion_excel is not None and validacion_excel.exists():
        tabla = pd.read_csv(validacion_excel)
        tabla = tabla[tabla["libro"] == "msa_referencia_aiag.xlsx"]
        excel = dict(zip(tabla["medida"], tabla["excel"], strict=True))
    filas = []
    for estudio, medida, publicado, decimales, nombre in PUBLICADOS:
        valor_excel = excel.get(nombre) if nombre else None
        if valor_excel is not None and nombre.startswith("Var_"):
            valor_excel = valor_excel**0.5  # el libro guarda varianzas; el manual publica σ
        if valor_excel is not None and nombre.startswith("Lin_T"):
            valor_excel = abs(valor_excel)
        py = python[(estudio, medida)]
        filas.append(
            {
                "estudio": estudio,
                "medida": medida,
                "publicado": publicado,
                "decimales": decimales,
                "python": py,
                "excel": valor_excel,
                "coincide": abs(py - publicado)
                <= max(0.5 * 10**-decimales, TOLERANCIA_RELATIVA * abs(publicado)),
                "nota": NOTA_XR if estudio == "X̄-R" and round(py, decimales) != publicado else "",
            }
        )
    return filas
