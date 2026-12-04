"""Corre el análisis completo y escribe los resultados que usan la página y el README."""

from __future__ import annotations

import json
import math
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from msa_calidad import anova, caso, referencia_aiag, xbar_r
from msa_calidad.capacidad import capacidad, cp_real
from msa_calidad.criterios import dictaminar, resolucion_aparente
from msa_calidad.datos import Estudio, leer_csv
from msa_calidad.sesgo_linealidad import linealidad, sesgo

RAIZ = Path(__file__).resolve().parents[2]


def resumen_grr(estudio: Estudio, tolerancia: float | None = None) -> dict:
    """Todo lo que se sabe de un estudio Gage R&R, en tipos que van a JSON."""
    res_anova = anova.analizar(estudio, tolerancia)
    try:
        res_xr = xbar_r.analizar(estudio, tolerancia)
    except xbar_r.DisenoNoSoportado as error:
        res_xr, aviso_xr = None, str(error)
    else:
        aviso_xr = None
    resolucion = resolucion_aparente(estudio.datos["medicion"].to_numpy())
    pct_tol = res_anova.pct_tolerancia["grr"] if tolerancia else None
    dictamen = dictaminar(res_anova.pct_grr, pct_tol, res_anova.ndc, resolucion, tolerancia)

    y = estudio.matriz()  # (operadores, réplicas, piezas)
    return {
        "diseno": {
            "piezas": list(estudio.piezas),
            "operadores": list(estudio.operadores),
            "replicas": estudio.replicas,
            "tolerancia": tolerancia,
            "resolucion": resolucion,
        },
        "anova": {
            "tabla": res_anova.tabla_anova().to_dict(orient="records"),
            "interaccion_agrupada": res_anova.interaccion_agrupada,
            "p_interaccion": res_anova.p_interaccion,
            "componentes": res_anova.componentes().to_dict(orient="records"),
            "pct_grr": res_anova.pct_grr,
            "pct_grr_tolerancia": pct_tol,
            "ndc": res_anova.ndc,
        },
        "xbar_r": None
        if res_xr is None
        else {
            **{k: v for k, v in asdict(res_xr).items() if k != "rangos_fuera"},
            "rangos_fuera": [
                {"operador": o, "pieza": p, "rango": r} for o, p, r in res_xr.rangos_fuera
            ],
            "pct_variacion_estudio": res_xr.pct_variacion_estudio,
            "pct_tolerancia": res_xr.pct_tolerancia,
            "ndc": res_xr.ndc,
        },
        "aviso_xbar_r": aviso_xr,
        "dictamen": {
            "nivel": str(dictamen.nivel),
            "para_proceso": str(dictamen.para_proceso),
            "para_producto": None
            if dictamen.para_producto is None
            else str(dictamen.para_producto),
            "ndc_suficiente": dictamen.ndc_suficiente,
            "resolucion_suficiente": dictamen.resolucion_suficiente,
            "razones": dictamen.razones,
        },
        "graficas": {
            "media_operador_pieza": y.mean(axis=1).tolist(),
            "rango_operador_pieza": np.ptp(y, axis=1).tolist(),
            "mediciones": y.tolist(),
        },
    }


def resumen_caso(raiz: Path = RAIZ) -> dict:
    """Analiza el caso del buje: los dos Gage R&R, la linealidad y el Cpk."""
    carpeta = raiz / "data" / "caso"
    tolerancia = caso.LSE - caso.LIE
    instrumentos = {}
    for inst in caso.INSTRUMENTOS:
        estudio = leer_csv(carpeta / f"grr_{inst.clave}.csv")
        instrumentos[inst.clave] = {"nombre": inst.nombre, **resumen_grr(estudio, tolerancia)}

    prod = pd.read_csv(carpeta / "produccion.csv")
    cpk = {}
    for inst in caso.INSTRUMENTOS:
        subgrupos = prod.pivot_table(
            index="subgrupo", columns="pieza", values=inst.clave
        ).to_numpy()
        c = capacidad(subgrupos, caso.LIE, caso.LSE)
        sigma_grr = math.sqrt(
            next(
                x["varianza"]
                for x in instrumentos[inst.clave]["anova"]["componentes"]
                if x["componente"].startswith("Gage")
            )
        )
        pct_proceso = 100 * sigma_grr / c.sigma_dentro
        cpk[inst.clave] = {
            **asdict(c),
            "pct_grr_proceso": pct_proceso,
            "cp_sin_error": cp_real(c.cp, pct_proceso) if pct_proceso < 100 else None,
            "subgrupos": subgrupos.tolist(),
        }

    lin_datos = pd.read_csv(carpeta / "linealidad_micrometro.csv")
    variacion = 6 * math.sqrt(
        next(
            x["varianza"]
            for x in instrumentos["micrometro"]["anova"]["componentes"]
            if x["componente"].startswith("Variación total")
        )
    )
    lin = linealidad(lin_datos, variacion_proceso=variacion)
    ref_central = caso.NOMINAL
    ses = sesgo(
        lin_datos.loc[lin_datos["referencia"] == ref_central, "medicion"],
        ref_central,
        variacion_proceso=variacion,
    )
    x = np.linspace(lin_datos["referencia"].min(), lin_datos["referencia"].max(), 41)
    ajuste, inf, sup = lin.banda(x)
    return {
        "especificacion": {"nominal": caso.NOMINAL, "lie": caso.LIE, "lse": caso.LSE},
        "instrumentos": instrumentos,
        "capacidad": cpk,
        "linealidad": {
            "pendiente": lin.pendiente,
            "intercepto": lin.intercepto,
            "r2": lin.r2,
            "t_pendiente": lin.t_pendiente,
            "p_pendiente": lin.p_pendiente,
            "t_intercepto": lin.t_intercepto,
            "p_intercepto": lin.p_intercepto,
            "t_critico": lin.t_critico,
            "pct_linealidad": lin.pct_linealidad,
            "aceptable": lin.aceptable,
            "por_referencia": lin.sesgo_por_referencia.to_dict(orient="records"),
            "puntos": lin_datos.assign(sesgo=lin_datos.medicion - lin_datos.referencia)[
                ["referencia", "sesgo"]
            ].to_dict(orient="records"),
            "banda": {
                "x": x.tolist(),
                "ajuste": ajuste.tolist(),
                "inferior": inf.tolist(),
                "superior": sup.tolist(),
            },
        },
        "sesgo": {**asdict(ses), "aceptable": ses.aceptable, "pct_sesgo": ses.pct_sesgo},
        "validacion": validacion(raiz),
    }


def validacion(raiz: Path = RAIZ) -> dict:
    """Manual AIAG vs. Python vs. Excel, más el resumen de la validación con Excel."""
    csv_excel = raiz / "resultados" / "validacion_excel.csv"
    resumen_excel = None
    if csv_excel.exists():
        tabla = pd.read_csv(csv_excel)
        version = raiz / "resultados" / "validacion_excel_version.txt"
        resumen_excel = {
            "medidas": int(len(tabla)),
            "coinciden": int(tabla["coincide"].sum()),
            "libros": sorted(tabla["libro"].unique().tolist()),
            "diferencia_maxima": float(tabla["diferencia"].abs().max()),
            "version": version.read_text(encoding="utf-8").strip() if version.exists() else None,
        }
    return {
        "aiag": referencia_aiag.comparar(raiz / "data" / "referencia", csv_excel),
        "excel": resumen_excel,
    }


def escribir_resultados(resumen: dict, raiz: Path = RAIZ) -> list[Path]:
    """CSV legibles en ``resultados/`` y el JSON que lee la página."""
    salida = raiz / "resultados"
    salida.mkdir(exist_ok=True)
    rutas = []
    for clave, datos_inst in resumen["instrumentos"].items():
        ruta = salida / f"componentes_{clave}.csv"
        pd.DataFrame(datos_inst["anova"]["componentes"]).round(8).to_csv(
            ruta, index=False, lineterminator="\n"
        )
        rutas.append(ruta)
        ruta = salida / f"anova_{clave}.csv"
        pd.DataFrame(datos_inst["anova"]["tabla"]).round(10).to_csv(
            ruta, index=False, lineterminator="\n"
        )
        rutas.append(ruta)

    filas = []
    for clave, d in resumen["instrumentos"].items():
        c = resumen["capacidad"][clave]
        filas.append(
            {
                "instrumento": d["nombre"],
                "pct_grr_variacion_estudio": round(d["anova"]["pct_grr"], 2),
                "pct_grr_tolerancia": round(d["anova"]["pct_grr_tolerancia"], 2),
                "ndc": d["anova"]["ndc"],
                "dictamen": d["dictamen"]["nivel"],
                "cp_produccion": round(c["cp"], 3),
                "cpk_produccion": round(c["cpk"], 3),
            }
        )
    ruta = salida / "resumen.csv"
    pd.DataFrame(filas).to_csv(ruta, index=False, lineterminator="\n")
    rutas.append(ruta)

    web = raiz / "web" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    ruta = web / "caso.json"
    texto = json.dumps(_redondear(resumen), ensure_ascii=False, indent=1) + "\n"
    ruta.write_text(texto, encoding="utf-8", newline="\n")
    rutas.append(ruta)

    # Archivos que ofrece la sección "Analiza tu estudio".
    ejemplo = raiz / "data" / "referencia" / "aiag_grr.csv"
    ruta = web / "ejemplo_aiag.csv"
    ruta.write_text(ejemplo.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    rutas.append(ruta)
    ruta = web / "plantilla.csv"
    plantilla = ["pieza,operador,replica,medicion"] + [
        f"{p},{o},{r}," for o in ("A", "B", "C") for r in (1, 2, 3) for p in range(1, 11)
    ]
    ruta.write_text("\n".join(plantilla) + "\n", encoding="utf-8", newline="\n")
    rutas.append(ruta)
    return rutas


def _redondear(valor, cifras: int = 8):
    """Recorta decimales para que el JSON sea legible y estable entre plataformas."""
    if isinstance(valor, float):
        if math.isnan(valor) or math.isinf(valor):
            return None
        return float(f"{valor:.{cifras}g}")
    if isinstance(valor, dict):
        return {k: _redondear(v, cifras) for k, v in valor.items()}
    if isinstance(valor, list | tuple):
        return [_redondear(v, cifras) for v in valor]
    if isinstance(valor, np.generic):
        return _redondear(valor.item(), cifras)
    return valor
