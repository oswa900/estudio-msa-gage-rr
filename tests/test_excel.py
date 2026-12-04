"""El libro debe calcular con fórmulas; la comparación numérica la hace scripts/validar_excel.py."""

from openpyxl import load_workbook

from msa_calidad.datos import validar
from msa_calidad.excel import SALIDAS_GRR, SALIDAS_LINEALIDAD, SALIDAS_SESGO, construir_libro


def test_libro_tiene_formulas_y_nombres(tmp_path, aiag_grr, aiag_linealidad, aiag_sesgo):
    ruta = construir_libro(
        validar(aiag_grr),
        5.0,
        tmp_path / "msa.xlsx",
        "AIAG",
        aiag_linealidad,
        (aiag_sesgo["medicion"], 6.0),
    )
    libro = load_workbook(ruta)
    assert libro.sheetnames == ["Datos", "GageRR", "Constantes", "Linealidad", "Sesgo"]
    for nombre in SALIDAS_GRR + SALIDAS_LINEALIDAD + SALIDAS_SESGO:
        hoja, celda = next(libro.defined_names[nombre].destinations)
        valor = libro[hoja][celda.replace("$", "")].value
        assert isinstance(valor, str) and valor.startswith("="), nombre


def test_datos_se_copian_completos(tmp_path, aiag_grr):
    ruta = construir_libro(validar(aiag_grr), None, tmp_path / "msa.xlsx", "AIAG")
    hoja = load_workbook(ruta)["Datos"]
    assert hoja.max_row == 1 + len(aiag_grr)
    assert hoja["B1"].value == "operador"
