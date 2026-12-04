"""Sesgo y linealidad contra los ejemplos publicados del manual AIAG MSA, 4.ª ed."""

import numpy as np
import pandas as pd
import pytest

from msa_calidad.sesgo_linealidad import linealidad, sesgo


def test_sesgo_del_manual(aiag_sesgo):
    r = sesgo(aiag_sesgo["medicion"], referencia=6.0)
    assert r.sesgo == pytest.approx(0.0067, abs=1e-4)
    assert r.desv_repetibilidad == pytest.approx(0.2120, abs=1e-4)
    assert r.t == pytest.approx(0.1215, abs=1e-3)
    assert (r.ic_inferior, r.ic_superior) == pytest.approx((-0.1107, 0.1241), abs=1e-4)
    assert r.aceptable


def test_sesgo_significativo_no_es_aceptable(aiag_sesgo):
    r = sesgo(aiag_sesgo["medicion"] + 0.2, referencia=6.0, variacion_proceso=2.5)
    assert not r.aceptable
    assert r.p < 0.01
    assert r.pct_sesgo == pytest.approx(100 * r.sesgo / 2.5)


def test_linealidad_del_manual(aiag_linealidad):
    r = linealidad(aiag_linealidad)
    assert r.pendiente == pytest.approx(-0.1317, abs=1e-4)
    assert r.intercepto == pytest.approx(0.7367, abs=1e-4)
    assert r.r2 == pytest.approx(0.71, abs=0.005)
    assert r.s == pytest.approx(0.23954, abs=1e-5)
    assert r.t_pendiente == pytest.approx(-12.043, abs=1e-3)
    assert r.t_intercepto == pytest.approx(10.158, abs=1e-3)
    assert not r.aceptable  # el manual concluye que hay un problema de linealidad
    assert r.pct_linealidad == pytest.approx(13.17, abs=0.01)


def test_sesgo_por_referencia(aiag_linealidad):
    tabla = linealidad(aiag_linealidad).sesgo_por_referencia.set_index("referencia")
    assert tabla.loc[2.0, "sesgo"] == pytest.approx(0.491667, abs=1e-6)
    assert tabla.loc[10.0, "sesgo"] == pytest.approx(-0.616667, abs=1e-6)


def test_banda_contiene_la_recta(aiag_linealidad):
    r = linealidad(aiag_linealidad)
    x = np.linspace(2, 10, 5)
    ajuste, inf, sup = r.banda(x)
    assert np.all(inf < ajuste) and np.all(ajuste < sup)
    # La banda es más angosta en el centro de los datos.
    assert np.argmin(sup - inf) == 2


def test_instrumento_lineal():
    rng = np.random.default_rng(7)
    refs = np.repeat([10.0, 20.0, 30.0, 40.0], 10)
    datos = pd.DataFrame({"referencia": refs, "medicion": refs + rng.normal(0, 0.05, refs.size)})
    assert linealidad(datos).aceptable
