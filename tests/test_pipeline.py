import json

import pytest

from msa_calidad import pipeline
from msa_calidad.__main__ import main
from msa_calidad.datos import validar


def test_resumen_grr_es_serializable(aiag_grr):
    resumen = pipeline.resumen_grr(validar(aiag_grr), tolerancia=5.0)
    texto = json.dumps(pipeline._redondear(resumen), allow_nan=False)
    assert '"ndc": 4' in texto
    assert resumen["xbar_r"]["ndc"] == 5
    assert len(resumen["graficas"]["mediciones"]) == 3


def test_resumen_del_caso_cuenta_la_historia():
    r = pipeline.resumen_caso()
    cal, mic = r["capacidad"]["calibrador"], r["capacidad"]["micrometro"]
    assert cal["cpk"] < 1.33 <= mic["cpk"]
    # Quitando el error de medición, el Cp del calibrador se acerca al del micrómetro.
    assert cal["cp_sin_error"] == pytest.approx(mic["cp"], rel=0.15)
    assert r["instrumentos"]["calibrador"]["dictamen"]["nivel"] == "no aceptable"
    assert r["instrumentos"]["micrometro"]["dictamen"]["nivel"] == "aceptable"
    assert r["linealidad"]["aceptable"]


def test_cli_grr(capsys):
    codigo = main(["grr", str(pipeline.RAIZ / "data" / "referencia" / "aiag_grr.csv")])
    salida = capsys.readouterr().out
    assert codigo == 0
    assert "Categorías distintas (ndc): 4" in salida


def test_cli_rechaza_un_estudio_invalido(tmp_path, capsys):
    malo = tmp_path / "malo.csv"
    malo.write_text("pieza,operador,medicion\n1,A,2.0\n", encoding="utf-8")
    assert main(["grr", str(malo)]) == 2
    assert "replica" in capsys.readouterr().err


def test_todo_lo_publicado_por_aiag_coincide():
    filas = pipeline.validacion()["aiag"]
    assert len(filas) == 20
    assert all(f["coincide"] for f in filas), [f["medida"] for f in filas if not f["coincide"]]
