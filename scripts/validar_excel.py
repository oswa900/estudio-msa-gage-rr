"""Valida el análisis de Python contra Excel.

1. Construye los libros con fórmulas (``msa_calidad.excel``).
2. Los abre en Excel por COM, fuerza un recálculo completo y los guarda.
3. Lee los valores que calculó Excel y los compara con los de Python.

Necesita Windows con Excel instalado (``pip install -e .[excel]``). En CI no hay
Excel: ahí las pruebas comparan contra los valores publicados por AIAG, y este
script deja su evidencia en ``resultados/validacion_excel.csv``.
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from msa_calidad import anova, caso, excel, xbar_r
from msa_calidad.datos import leer_csv
from msa_calidad.sesgo_linealidad import linealidad, sesgo

RAIZ = Path(__file__).resolve().parents[1]
TOLERANCIA_REL = 1e-9


def libros() -> list[dict]:
    ref = RAIZ / "data" / "referencia"
    cas = RAIZ / "data" / "caso"
    lin_aiag = pd.read_csv(ref / "aiag_linealidad.csv")
    ses_aiag = pd.read_csv(ref / "aiag_sesgo.csv")
    lin_mic = pd.read_csv(cas / "linealidad_micrometro.csv")
    ses_mic = lin_mic.loc[lin_mic["referencia"] == caso.NOMINAL, "medicion"]
    tol = caso.LSE - caso.LIE
    return [
        {
            "archivo": "msa_referencia_aiag.xlsx",
            "titulo": "ejemplo del manual AIAG MSA 4.ª ed.",
            "estudio": leer_csv(ref / "aiag_grr.csv"),
            "tolerancia": None,
            "linealidad": lin_aiag,
            "sesgo": (ses_aiag["medicion"], 6.0),
        },
        {
            "archivo": "msa_calibrador.xlsx",
            "titulo": caso.CALIBRADOR.nombre,
            "estudio": leer_csv(cas / "grr_calibrador.csv"),
            "tolerancia": tol,
            "linealidad": None,
            "sesgo": None,
        },
        {
            "archivo": "msa_micrometro.xlsx",
            "titulo": caso.MICROMETRO.nombre,
            "estudio": leer_csv(cas / "grr_micrometro.csv"),
            "tolerancia": tol,
            "linealidad": lin_mic,
            "sesgo": (ses_mic, caso.NOMINAL),
        },
    ]


def valores_python(libro: dict) -> dict[str, float]:
    estudio, tol = libro["estudio"], libro["tolerancia"]
    completo = {f.fuente: f.sc for f in anova.analizar(estudio, tol, alfa_interaccion=1).tabla}
    r = anova.analizar(estudio, tol)
    x = xbar_r.analizar(estudio, tol)
    v = {
        "SC_Operador": completo["Operador"],
        "SC_Pieza": completo["Pieza"],
        "SC_Interaccion": completo["Operador × pieza"],
        "SC_Repetibilidad": completo["Repetibilidad"],
        "SC_Total": completo["Total"],
        "P_Interaccion": r.p_interaccion,
        "Var_Repetibilidad": r.varianzas["repetibilidad"],
        "Var_Operador": r.varianzas["operador"],
        "Var_Interaccion": r.varianzas["interaccion"],
        "Var_Reproducibilidad": r.varianzas["reproducibilidad"],
        "Var_Pieza": r.varianzas["pieza"],
        "Var_GRR": r.varianzas["grr"],
        "Var_Total": r.varianzas["total"],
        "PctVE_GRR": r.pct_grr,
        "PctContrib_GRR": r.pct_contribucion["grr"],
        "NDC": r.ndc,
        "XR_EV": x.ev,
        "XR_AV": x.av,
        "XR_GRR": x.grr,
        "XR_PV": x.pv,
        "XR_TV": x.tv,
        "XR_PctGRR": x.pct_grr,
        "XR_NDC": x.ndc,
    }
    if tol:
        v["PctTol_GRR"] = r.pct_tolerancia["grr"]
    if libro["linealidad"] is not None:
        lin = linealidad(libro["linealidad"])
        v |= {
            "Lin_Pendiente": lin.pendiente,
            "Lin_Intercepto": lin.intercepto,
            "Lin_R2": lin.r2,
            "Lin_S": lin.s,
            "Lin_TPendiente": lin.t_pendiente,
            "Lin_TIntercepto": lin.t_intercepto,
        }
    if libro["sesgo"] is not None:
        s = sesgo(*libro["sesgo"])
        v |= {
            "Sesgo_Valor": s.sesgo,
            "Sesgo_T": s.t,
            "Sesgo_ICInf": s.ic_inferior,
            "Sesgo_ICSup": s.ic_superior,
        }
    return v


LLAMADA_RECHAZADA = -2147418111  # RPC_E_CALL_REJECTED: Excel sigue ocupado


def _reintentar(llamada, intentos: int = 20):
    """Repite una llamada COM mientras Excel esté ocupado recalculando o guardando."""
    import pywintypes

    for intento in range(intentos):
        try:
            return llamada()
        except pywintypes.com_error as error:
            if error.hresult != LLAMADA_RECHAZADA or intento == intentos - 1:
                raise
            time.sleep(0.5)
    return None


def recalcular_en_excel(rutas: list[Path]) -> str:
    import win32com.client  # solo existe en Windows

    app = win32com.client.DispatchEx("Excel.Application")
    app.Visible = False
    app.DisplayAlerts = False
    try:
        version = f"Excel {app.Version} (compilación {app.Build})"
        for ruta in rutas:
            libro = _reintentar(lambda r=ruta: app.Workbooks.Open(str(r.resolve())))
            _reintentar(app.CalculateFull)
            _reintentar(libro.Save)
            _reintentar(lambda b=libro: b.Close(SaveChanges=False))
    finally:
        _reintentar(app.Quit)
    return version


def leer_valores_excel(ruta: Path, nombres: list[str]) -> dict[str, object]:
    libro = load_workbook(ruta, data_only=True)
    valores = {}
    for nombre in nombres:
        hoja, celda = next(libro.defined_names[nombre].destinations)
        valores[nombre] = libro[hoja][celda.replace("$", "")].value
    return valores


def main() -> int:
    if sys.platform != "win32":
        print("Este script necesita Windows con Excel.", file=sys.stderr)
        return 1
    destino = RAIZ / "excel"
    definiciones = libros()
    rutas = [
        excel.construir_libro(
            d["estudio"],
            d["tolerancia"],
            destino / d["archivo"],
            d["titulo"],
            d["linealidad"],
            d["sesgo"],
        )
        for d in definiciones
    ]
    version = recalcular_en_excel(rutas)

    filas = []
    for d, ruta in zip(definiciones, rutas, strict=True):
        esperados = valores_python(d)
        obtenidos = leer_valores_excel(ruta, list(esperados))
        for nombre, py in esperados.items():
            xl = obtenidos[nombre]
            ok = isinstance(xl, int | float) and math.isclose(
                py, xl, rel_tol=TOLERANCIA_REL, abs_tol=1e-12
            )
            filas.append(
                {
                    "libro": d["archivo"],
                    "medida": nombre,
                    "python": py,
                    "excel": xl,
                    "diferencia": (xl - py) if isinstance(xl, int | float) else None,
                    "coincide": ok,
                }
            )
    tabla = pd.DataFrame(filas)
    salida = RAIZ / "resultados" / "validacion_excel.csv"
    tabla.to_csv(salida, index=False, lineterminator="\n", float_format="%.12g")
    (RAIZ / "resultados" / "validacion_excel_version.txt").write_text(
        version + "\n", encoding="utf-8"
    )
    fallas = tabla[~tabla["coincide"]]
    print(
        f"{version}: {len(tabla) - len(fallas)} de {len(tabla)} medidas coinciden "
        f"(tolerancia relativa {TOLERANCIA_REL:g})."
    )
    if len(fallas):
        print(fallas.to_string(index=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
