"""El ANOVA debe reproducir la tabla publicada en el manual AIAG MSA, 4.ª ed."""

import pandas as pd
import pytest

from msa_calidad.anova import analizar
from msa_calidad.datos import validar


@pytest.fixture
def resultado(aiag_grr):
    return analizar(validar(aiag_grr))


def test_sumas_de_cuadrados_del_manual(aiag_grr):
    # Con alfa = 1 nunca se agrupa: así se ve la tabla completa del manual.
    tabla = analizar(validar(aiag_grr), alfa_interaccion=1).tabla_anova().set_index("fuente")
    assert tabla.loc["Operador", "sc"] == pytest.approx(3.1673, abs=1e-4)
    assert tabla.loc["Pieza", "sc"] == pytest.approx(88.3619, abs=1e-4)
    assert tabla.loc["Operador × pieza", "sc"] == pytest.approx(0.3590, abs=1e-4)
    assert tabla.loc["Repetibilidad", "sc"] == pytest.approx(2.7589, abs=1e-4)
    assert tabla.loc["Total", "sc"] == pytest.approx(94.6471, abs=1e-4)
    assert tabla.loc["Operador × pieza", "f"] == pytest.approx(0.434, abs=1e-3)


def test_interaccion_no_significativa_se_agrupa(resultado):
    assert resultado.interaccion_agrupada
    assert resultado.p_interaccion > 0.9
    assert [f.fuente for f in resultado.tabla] == ["Pieza", "Operador", "Repetibilidad", "Total"]


def test_desviaciones_del_manual(resultado):
    # Manual AIAG, tabla III-B 6: EV 0.199933, AV 0.226838, GRR 0.302373, PV 1.042327.
    s = resultado.sigma
    assert s["repetibilidad"] == pytest.approx(0.199933, abs=1e-6)
    assert s["reproducibilidad"] == pytest.approx(0.226838, abs=1e-6)
    assert s["grr"] == pytest.approx(0.302373, abs=1e-5)  # el manual redondea
    assert s["pieza"] == pytest.approx(1.042327, abs=1e-6)


def test_indices(resultado):
    assert resultado.pct_grr == pytest.approx(27.86, abs=0.01)
    assert resultado.pct_contribucion["grr"] == pytest.approx(7.76, abs=0.01)
    assert resultado.ndc == 4
    pct = resultado.pct_contribucion
    assert pct["grr"] + pct["pieza"] == pytest.approx(100)


def test_porcentaje_de_tolerancia(aiag_grr):
    r = analizar(validar(aiag_grr), tolerancia=5.0)
    assert r.pct_tolerancia["grr"] == pytest.approx(100 * 6 * 0.302373 / 5, abs=1e-3)
    assert analizar(validar(aiag_grr)).pct_tolerancia is None


def test_componentes_negativos_se_truncan_en_cero():
    # Operadores idénticos: la varianza del operador estimada sale negativa.
    filas = [
        {"pieza": p, "operador": o, "replica": k, "medicion": base + ruido}
        for p, base in enumerate([1.0, 2.0, 3.0], 1)
        for o in ("A", "B")
        for k, ruido in enumerate([0.01, -0.01], 1)
    ]
    r = analizar(validar(pd.DataFrame(filas)))
    assert r.varianzas["operador"] == 0
    assert r.varianzas["reproducibilidad"] == 0


def test_interaccion_significativa_se_conserva():
    # El operador B lee de más solo en la pieza 3: hay interacción real.
    filas = []
    for p, base in enumerate([1.0, 2.0, 3.0, 4.0], 1):
        for o in ("A", "B", "C"):
            sesgo = 0.5 if (o == "B" and p == 3) else 0.0
            for k, ruido in enumerate([0.02, -0.01, 0.0], 1):
                filas.append(
                    {"pieza": p, "operador": o, "replica": k, "medicion": base + sesgo + ruido}
                )
    r = analizar(validar(pd.DataFrame(filas)))
    assert not r.interaccion_agrupada
    assert r.varianzas["interaccion"] > 0
    assert len(r.tabla) == 5
