"""Libro de Excel con el estudio MSA calculado **solo con fórmulas de Excel**.

El libro sirve para dos cosas:

1. **Validación independiente.** Ningún número del análisis se escribe desde
   Python: Excel calcula sumas de cuadrados, componentes de varianza, X̄-R,
   linealidad y sesgo con sus propias funciones (DEVSQ, AVERAGEIFS, AGGREGATE,
   SLOPE, F.DIST.RT, T.INV.2T). ``scripts/validar_excel.py`` abre el libro en
   Excel, recalcula y compara contra Python.
2. **Entregable.** Un ingeniero de calidad puede revisar cada fórmula, que es lo
   que pide un auditor de IATF cuando el cálculo no sale de Minitab.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter, quote_sheetname
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.worksheet import Worksheet

from msa_calidad.constantes import D4, K1, K2, K3
from msa_calidad.datos import Estudio

TINTA = "1F2933"
ACENTO = "0F5C8C"
ENCABEZADO = Font(bold=True, color="FFFFFF")
RELLENO_ENCABEZADO = PatternFill("solid", fgColor=ACENTO)
RELLENO_ENTRADA = PatternFill("solid", fgColor="FFF4CE")
RELLENO_CLAVE = PatternFill("solid", fgColor="E6F0F7")
LINEA = Side(style="thin", color="C9D2DA")
CAJA = Border(top=LINEA, bottom=LINEA, left=LINEA, right=LINEA)
TITULO = Font(bold=True, size=14, color=TINTA)
NOTA = Font(italic=True, size=9, color="52606D")

#: Celdas que la validación lee, por hoja: nombre lógico -> nombre definido en Excel.
SALIDAS_GRR = (
    "SC_Operador",
    "SC_Pieza",
    "SC_Interaccion",
    "SC_Repetibilidad",
    "SC_Total",
    "P_Interaccion",
    "Var_Repetibilidad",
    "Var_Operador",
    "Var_Reproducibilidad",
    "Var_Interaccion",
    "Var_Pieza",
    "Var_GRR",
    "Var_Total",
    "PctVE_GRR",
    "PctTol_GRR",
    "PctContrib_GRR",
    "NDC",
    "XR_EV",
    "XR_AV",
    "XR_GRR",
    "XR_PV",
    "XR_TV",
    "XR_PctGRR",
    "XR_NDC",
)
SALIDAS_LINEALIDAD = (
    "Lin_Pendiente",
    "Lin_Intercepto",
    "Lin_R2",
    "Lin_S",
    "Lin_TPendiente",
    "Lin_TIntercepto",
)
SALIDAS_SESGO = ("Sesgo_Valor", "Sesgo_T", "Sesgo_ICInf", "Sesgo_ICSup")


def construir_libro(
    estudio: Estudio,
    tolerancia: float | None,
    destino: Path,
    titulo: str,
    linealidad: pd.DataFrame | None = None,
    sesgo: tuple[pd.Series, float] | None = None,
) -> Path:
    libro = Workbook()
    datos = libro.active
    datos.title = "Datos"
    _hoja_datos(datos, estudio)
    calc = libro.create_sheet("GageRR")
    _hoja_grr(libro, calc, estudio, tolerancia, titulo)
    if linealidad is not None:
        _hoja_linealidad(libro, libro.create_sheet("Linealidad"), linealidad)
    if sesgo is not None:
        _hoja_sesgo(libro, libro.create_sheet("Sesgo"), *sesgo)
    libro.active = libro.index(calc)
    destino.parent.mkdir(parents=True, exist_ok=True)
    libro.save(destino)
    return destino


# --- utilidades -----------------------------------------------------------------------


def _nombrar(libro: Workbook, nombre: str, hoja: Worksheet, rango: str) -> None:
    absoluto = _absoluto(rango)
    libro.defined_names[nombre] = DefinedName(
        nombre, attr_text=f"{quote_sheetname(hoja.title)}!{absoluto}"
    )


def _absoluto(rango: str) -> str:
    partes = []
    for ref in rango.split(":"):
        letras = "".join(c for c in ref if c.isalpha())
        numeros = ref[len(letras) :]
        partes.append(f"${letras}${numeros}")
    return ":".join(partes)


def _encabezado(hoja: Worksheet, fila: int, col: int, textos: list[str]) -> None:
    for i, texto in enumerate(textos):
        celda = hoja.cell(fila, col + i, texto)
        celda.font = ENCABEZADO
        celda.fill = RELLENO_ENCABEZADO
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celda.border = CAJA


def _fila(
    hoja: Worksheet,
    libro: Workbook,
    fila: int,
    etiqueta: str,
    formula: str,
    nombre: str | None = None,
    formato: str = "0.000000",
    nota: str = "",
    clave: bool = False,
) -> None:
    hoja.cell(fila, 1, etiqueta).border = CAJA
    celda = hoja.cell(fila, 2, formula)
    celda.number_format = formato
    celda.border = CAJA
    if clave:
        celda.fill = RELLENO_CLAVE
        celda.font = Font(bold=True)
    if nota:
        hoja.cell(fila, 3, nota).font = NOTA
    if nombre:
        _nombrar(libro, nombre, hoja, f"B{fila}")


# --- hojas ----------------------------------------------------------------------------


def _hoja_datos(hoja: Worksheet, estudio: Estudio) -> None:
    _encabezado(hoja, 1, 1, ["pieza", "operador", "replica", "medicion"])
    for i, fila in enumerate(estudio.datos.itertuples(index=False), start=2):
        hoja.cell(i, 1, str(fila.pieza))
        hoja.cell(i, 2, str(fila.operador))
        hoja.cell(i, 3, int(fila.replica))
        hoja.cell(i, 4, float(fila.medicion))
    hoja.freeze_panes = "A2"
    for col, ancho in zip("ABCD", (10, 12, 10, 14), strict=True):
        hoja.column_dimensions[col].width = ancho


def _hoja_grr(
    libro: Workbook, hoja: Worksheet, estudio: Estudio, tolerancia: float | None, titulo: str
) -> None:
    n = len(estudio.datos) + 1
    _nombrar(libro, "Col_Pieza", libro["Datos"], f"A2:A{n}")
    _nombrar(libro, "Col_Operador", libro["Datos"], f"B2:B{n}")
    _nombrar(libro, "Mediciones", libro["Datos"], f"D2:D{n}")
    o, p = estudio.n_operadores, estudio.n_piezas

    hoja["A1"] = f"Estudio Gage R&R: {titulo}"
    hoja["A1"].font = TITULO
    hoja["A2"] = (
        "Todo se calcula con fórmulas a partir de la hoja Datos. "
        "Celdas amarillas: entradas. Celdas azules: resultados clave."
    )
    hoja["A2"].font = NOTA

    # Diseño del estudio --------------------------------------------------------------
    _encabezado(hoja, 4, 1, ["Diseño", "Valor", "Nota"])
    _fila(hoja, libro, 5, "Operadores (o)", f"=COUNTA($G$13:$G${12 + o})", "N_Op", "0")
    _fila(
        hoja,
        libro,
        6,
        "Piezas (p)",
        f"=COUNTA($H$12:${get_column_letter(7 + p)}$12)",
        "N_Pzas",
        "0",
    )
    _fila(hoja, libro, 7, "Réplicas (r)", "=COUNT(Mediciones)/(N_Op*N_Pzas)", "N_Rep", "0")
    _fila(
        hoja,
        libro,
        8,
        "Tolerancia (LSE − LIE)",
        tolerancia if tolerancia else None,
        "Tolerancia",
        "0.0000",
        "Entrada; vacía si no aplica",
    )
    hoja["B8"].fill = RELLENO_ENTRADA
    _fila(hoja, libro, 9, "α para agrupar la interacción", 0.05, "Alfa", "0.00", "Minitab usa 0.05")
    hoja["B9"].fill = RELLENO_ENTRADA
    _fila(hoja, libro, 10, "Media general", "=AVERAGE(Mediciones)", "Media_General")

    # Medias y rangos por celda (operador × pieza) ------------------------------------
    hoja.cell(11, 7, "Medias por operador y pieza").font = Font(bold=True)
    _encabezado(hoja, 12, 7, ["Operador"] + [str(x) for x in estudio.piezas] + ["Media"])
    ult_col = get_column_letter(7 + p)
    col_media = get_column_letter(8 + p)
    for i, operador in enumerate(estudio.operadores):
        fila = 13 + i
        hoja.cell(fila, 7, str(operador)).font = Font(bold=True)
        for j in range(p):
            col = get_column_letter(8 + j)
            hoja.cell(
                fila, 8 + j, f"=AVERAGEIFS(Mediciones,Col_Operador,$G{fila},Col_Pieza,{col}$12)"
            ).number_format = "0.0000"
        hoja.cell(
            fila, 8 + p, f"=AVERAGEIFS(Mediciones,Col_Operador,$G{fila})"
        ).number_format = "0.0000"
    fila_media = 13 + o
    hoja.cell(fila_media, 7, "Media pieza").font = Font(bold=True)
    for j in range(p):
        col = get_column_letter(8 + j)
        hoja.cell(
            fila_media, 8 + j, f"=AVERAGEIFS(Mediciones,Col_Pieza,{col}$12)"
        ).number_format = "0.0000"
    _nombrar(libro, "Medias_Celda", hoja, f"H13:{ult_col}{12 + o}")
    _nombrar(libro, "Medias_Op", hoja, f"{col_media}13:{col_media}{12 + o}")
    _nombrar(libro, "Medias_Pieza", hoja, f"H{fila_media}:{ult_col}{fila_media}")

    inicio_r = fila_media + 2
    hoja.cell(inicio_r, 7, "Rangos por operador y pieza").font = Font(bold=True)
    _encabezado(hoja, inicio_r + 1, 7, ["Operador"] + [str(x) for x in estudio.piezas])
    for i, operador in enumerate(estudio.operadores):
        fila = inicio_r + 2 + i
        hoja.cell(fila, 7, str(operador)).font = Font(bold=True)
        for j in range(p):
            col = get_column_letter(8 + j)
            filtro = f"Mediciones/((Col_Operador=$G{fila})*(Col_Pieza={col}${inicio_r + 1}))"
            hoja.cell(
                fila, 8 + j, f"=_xlfn.AGGREGATE(14,6,{filtro},1)-_xlfn.AGGREGATE(15,6,{filtro},1)"
            ).number_format = "0.0000"
    _nombrar(libro, "Rangos", hoja, f"H{inicio_r + 2}:{ult_col}{inicio_r + 1 + o}")

    # Tabla ANOVA ------------------------------------------------------------------------
    _encabezado(hoja, 12, 1, ["ANOVA (modelo completo)", "Valor", "Nota"])
    filas_anova = [
        ("SC operador", "=N_Pzas*N_Rep*DEVSQ(Medias_Op)", "SC_Operador", ""),
        ("SC pieza", "=N_Op*N_Rep*DEVSQ(Medias_Pieza)", "SC_Pieza", ""),
        (
            "SC operador × pieza",
            "=N_Rep*DEVSQ(Medias_Celda)-SC_Operador-SC_Pieza",
            "SC_Interaccion",
            "",
        ),
        ("SC repetibilidad", "=SC_Total-N_Rep*DEVSQ(Medias_Celda)", "SC_Repetibilidad", ""),
        ("SC total", "=DEVSQ(Mediciones)", "SC_Total", ""),
        ("gl operador", "=N_Op-1", "GL_Operador", ""),
        ("gl pieza", "=N_Pzas-1", "GL_Pieza", ""),
        ("gl interacción", "=GL_Operador*GL_Pieza", "GL_Interaccion", ""),
        ("gl repetibilidad", "=N_Op*N_Pzas*(N_Rep-1)", "GL_Repetibilidad", ""),
        ("CM operador", "=SC_Operador/GL_Operador", "CM_Operador", ""),
        ("CM pieza", "=SC_Pieza/GL_Pieza", "CM_Pieza", ""),
        ("CM interacción", "=SC_Interaccion/GL_Interaccion", "CM_Interaccion", ""),
        ("CM repetibilidad", "=SC_Repetibilidad/GL_Repetibilidad", "CM_Repetibilidad", ""),
        ("F interacción", "=CM_Interaccion/CM_Repetibilidad", "F_Interaccion", ""),
        (
            "p interacción",
            "=_xlfn.F.DIST.RT(F_Interaccion,GL_Interaccion,GL_Repetibilidad)",
            "P_Interaccion",
            "Si p > α, se agrupa con la repetibilidad",
        ),
        ("¿Se agrupa la interacción?", '=IF(P_Interaccion>Alfa,"Sí","No")', "Agrupada", ""),
        (
            "CM error del modelo",
            "=IF(P_Interaccion>Alfa,(SC_Interaccion+SC_Repetibilidad)/(GL_Interaccion+"
            "GL_Repetibilidad),CM_Repetibilidad)",
            "CM_Error",
            "",
        ),
    ]
    fila = 13
    for etiqueta, formula, nombre, nota in filas_anova:
        formato = "0" if nombre.startswith("GL_") else "0.000000"
        _fila(hoja, libro, fila, etiqueta, formula, nombre, formato, nota)
        fila += 1

    # Componentes de varianza ------------------------------------------------------------
    fila += 1
    _encabezado(hoja, fila, 1, ["Componentes de varianza", "Valor", "Nota"])
    fila += 1
    componentes = [
        ("Repetibilidad", "=CM_Error", "Var_Repetibilidad", ""),
        (
            "Operador",
            "=MAX(0,(CM_Operador-IF(P_Interaccion>Alfa,CM_Error,CM_Interaccion))/(N_Pzas*N_Rep))",
            "Var_Operador",
            "Negativos se truncan en cero",
        ),
        (
            "Operador × pieza",
            "=IF(P_Interaccion>Alfa,0,MAX(0,(CM_Interaccion-CM_Repetibilidad)/N_Rep))",
            "Var_Interaccion",
            "",
        ),
        (
            "Pieza a pieza",
            "=MAX(0,(CM_Pieza-IF(P_Interaccion>Alfa,CM_Error,CM_Interaccion))/(N_Op*N_Rep))",
            "Var_Pieza",
            "",
        ),
        ("Reproducibilidad", "=Var_Operador+Var_Interaccion", "Var_Reproducibilidad", ""),
        ("Gage R&R", "=Var_Repetibilidad+Var_Reproducibilidad", "Var_GRR", ""),
        ("Total", "=Var_GRR+Var_Pieza", "Var_Total", ""),
        ("%Contribución GRR", "=100*Var_GRR/Var_Total", "PctContrib_GRR", ""),
        (
            "%Variación del estudio GRR",
            "=100*SQRT(Var_GRR/Var_Total)",
            "PctVE_GRR",
            "<10 aceptable · 10–30 condicional · >30 no aceptable",
        ),
        (
            "%Tolerancia GRR",
            '=IF(Tolerancia="","",100*6*SQRT(Var_GRR)/Tolerancia)',
            "PctTol_GRR",
            "6σ / tolerancia",
        ),
        (
            "Categorías distintas (ndc)",
            "=MAX(1,INT(SQRT(2)*SQRT(Var_Pieza/Var_GRR)))",
            "NDC",
            "Mínimo 5",
        ),
    ]
    for etiqueta, formula, nombre, nota in componentes:
        clave = nombre in {"PctVE_GRR", "PctTol_GRR", "NDC"}
        formato = "0" if nombre == "NDC" else "0.00" if nombre.startswith("Pct") else "0.000000000"
        _fila(hoja, libro, fila, etiqueta, formula, nombre, formato, nota, clave)
        fila += 1

    # Método X̄-R -----------------------------------------------------------------------
    fila += 1
    _encabezado(hoja, fila, 1, ["Método X̄-R (AIAG)", "Valor", "Nota"])
    fila += 1
    hoja_k = _hoja_constantes(libro)
    xr = [
        ("R̄ (rango promedio)", "=AVERAGE(Rangos)", "XR_RBarra", ""),
        ("X̄ dif (rango de medias de operador)", "=MAX(Medias_Op)-MIN(Medias_Op)", "XR_XDif", ""),
        ("Rp (rango de medias de pieza)", "=MAX(Medias_Pieza)-MIN(Medias_Pieza)", "XR_Rp", ""),
        ("K1", f"=VLOOKUP(N_Rep,{hoja_k}!$A$3:$B$4,2,FALSE)", "XR_K1", "Según réplicas"),
        ("K2", f"=VLOOKUP(N_Op,{hoja_k}!$D$3:$E$4,2,FALSE)", "XR_K2", "Según operadores"),
        ("K3", f"=VLOOKUP(N_Pzas,{hoja_k}!$G$3:$H$11,2,FALSE)", "XR_K3", "Según piezas"),
        (
            "LCS de la carta R",
            f"=VLOOKUP(N_Rep,{hoja_k}!$J$3:$K$4,2,FALSE)*XR_RBarra",
            "XR_LCS",
            "",
        ),
        ("Rangos fuera del LCS", '=COUNTIF(Rangos,">"&XR_LCS)', "XR_Fuera", "Revisar si > 0"),
        ("EV (repetibilidad)", "=XR_RBarra*XR_K1", "XR_EV", ""),
        (
            "AV (reproducibilidad)",
            "=SQRT(MAX(0,(XR_XDif*XR_K2)^2-XR_EV^2/(N_Pzas*N_Rep)))",
            "XR_AV",
            "",
        ),
        ("GRR", "=SQRT(XR_EV^2+XR_AV^2)", "XR_GRR", ""),
        ("PV (pieza a pieza)", "=XR_Rp*XR_K3", "XR_PV", ""),
        ("TV (total)", "=SQRT(XR_GRR^2+XR_PV^2)", "XR_TV", ""),
        ("%GRR", "=100*XR_GRR/XR_TV", "XR_PctGRR", ""),
        ("ndc", "=MAX(1,INT(SQRT(2)*XR_PV/XR_GRR))", "XR_NDC", ""),
    ]
    for etiqueta, formula, nombre, nota in xr:
        clave = nombre in {"XR_PctGRR", "XR_NDC"}
        formato = "0" if nombre in {"XR_NDC", "XR_Fuera"} else "0.00" if clave else "0.000000"
        _fila(hoja, libro, fila, etiqueta, formula, nombre, formato, nota, clave)
        fila += 1

    hoja.column_dimensions["A"].width = 36
    hoja.column_dimensions["B"].width = 16
    hoja.column_dimensions["C"].width = 40
    hoja.column_dimensions["G"].width = 13
    for j in range(p + 1):
        hoja.column_dimensions[get_column_letter(8 + j)].width = 9
    hoja.freeze_panes = "A4"


def _hoja_constantes(libro: Workbook) -> str:
    if "Constantes" in libro.sheetnames:
        return quote_sheetname("Constantes")
    hoja = libro.create_sheet("Constantes")
    hoja["A1"] = "Constantes del manual AIAG MSA, 4.ª ed."
    hoja["A1"].font = Font(bold=True)
    for col, (titulo, tabla) in zip(
        (1, 4, 7, 10),
        (
            ("Réplicas → K1", K1),
            ("Operadores → K2", K2),
            ("Piezas → K3", K3),
            ("Réplicas → D4", D4),
        ),
        strict=True,
    ):
        _encabezado(hoja, 2, col, titulo.split(" → "))
        for i, (n, k) in enumerate(tabla.items(), start=3):
            hoja.cell(i, col, n)
            hoja.cell(i, col + 1, k)
    return quote_sheetname("Constantes")


def _hoja_linealidad(libro: Workbook, hoja: Worksheet, datos: pd.DataFrame) -> None:
    hoja["A1"] = "Estudio de linealidad"
    hoja["A1"].font = TITULO
    _encabezado(hoja, 3, 1, ["referencia", "medicion", "sesgo"])
    for i, fila in enumerate(datos.itertuples(index=False), start=4):
        hoja.cell(i, 1, float(fila.referencia))
        hoja.cell(i, 2, float(fila.medicion))
        hoja.cell(i, 3, f"=B{i}-A{i}")
    ultima = 3 + len(datos)
    _nombrar(libro, "Lin_Ref", hoja, f"A4:A{ultima}")
    _nombrar(libro, "Lin_Sesgo", hoja, f"C4:C{ultima}")
    calculos = [
        ("Pendiente (a)", "=SLOPE(Lin_Sesgo,Lin_Ref)", "Lin_Pendiente"),
        ("Intercepto (b)", "=INTERCEPT(Lin_Sesgo,Lin_Ref)", "Lin_Intercepto"),
        ("R²", "=RSQ(Lin_Sesgo,Lin_Ref)", "Lin_R2"),
        ("s (error estándar de la regresión)", "=STEYX(Lin_Sesgo,Lin_Ref)", "Lin_S"),
        ("t de la pendiente", "=Lin_Pendiente/(Lin_S/SQRT(DEVSQ(Lin_Ref)))", "Lin_TPendiente"),
        (
            "t del intercepto",
            "=Lin_Intercepto/(Lin_S*SQRT(1/COUNT(Lin_Ref)+AVERAGE(Lin_Ref)^2/DEVSQ(Lin_Ref)))",
            "Lin_TIntercepto",
        ),
        ("t crítico (α = 0.05)", "=_xlfn.T.INV.2T(0.05,COUNT(Lin_Ref)-2)", "Lin_TCritico"),
        (
            "¿Lineal?",
            "=IF(AND(ABS(Lin_TPendiente)<=Lin_TCritico,ABS(Lin_TIntercepto)<=Lin_TCritico),"
            '"Sí","No")',
            "Lin_Aceptable",
        ),
    ]
    _encabezado(hoja, 3, 5, ["Resultado", "Valor"])
    for i, (etiqueta, formula, nombre) in enumerate(calculos, start=4):
        hoja.cell(i, 5, etiqueta).border = CAJA
        celda = hoja.cell(i, 6, formula)
        celda.number_format = "0.000000"
        celda.border = CAJA
        _nombrar(libro, nombre, hoja, f"F{i}")
    hoja.column_dimensions["E"].width = 34
    hoja.column_dimensions["F"].width = 14


def _hoja_sesgo(libro: Workbook, hoja: Worksheet, mediciones: pd.Series, referencia: float) -> None:
    hoja["A1"] = "Estudio de sesgo"
    hoja["A1"].font = TITULO
    _encabezado(hoja, 3, 1, ["medicion"])
    for i, valor in enumerate(mediciones, start=4):
        hoja.cell(i, 1, float(valor))
    _nombrar(libro, "Ses_Med", hoja, f"A4:A{3 + len(mediciones)}")
    calculos = [
        ("Referencia", referencia, "Sesgo_Ref"),
        ("Sesgo", "=AVERAGE(Ses_Med)-Sesgo_Ref", "Sesgo_Valor"),
        ("σ repetibilidad", "=_xlfn.STDEV.S(Ses_Med)", "Sesgo_S"),
        ("t", "=Sesgo_Valor/(Sesgo_S/SQRT(COUNT(Ses_Med)))", "Sesgo_T"),
        (
            "IC inferior 95 %",
            "=Sesgo_Valor-_xlfn.T.INV.2T(0.05,COUNT(Ses_Med)-1)*Sesgo_S/SQRT(COUNT(Ses_Med))",
            "Sesgo_ICInf",
        ),
        (
            "IC superior 95 %",
            "=Sesgo_Valor+_xlfn.T.INV.2T(0.05,COUNT(Ses_Med)-1)*Sesgo_S/SQRT(COUNT(Ses_Med))",
            "Sesgo_ICSup",
        ),
        (
            "¿Aceptable? (0 dentro del IC)",
            '=IF(AND(Sesgo_ICInf<=0,Sesgo_ICSup>=0),"Sí","No")',
            "Sesgo_Aceptable",
        ),
    ]
    _encabezado(hoja, 3, 3, ["Resultado", "Valor"])
    for i, (etiqueta, formula, nombre) in enumerate(calculos, start=4):
        hoja.cell(i, 3, etiqueta).border = CAJA
        celda = hoja.cell(i, 4, formula)
        celda.number_format = "0.000000"
        celda.border = CAJA
        _nombrar(libro, nombre, hoja, f"D{i}")
    hoja["D4"].fill = RELLENO_ENTRADA
    hoja.column_dimensions["C"].width = 30
    hoja.column_dimensions["D"].width = 14
