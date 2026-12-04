import numpy as np
import pytest

from msa_calidad.capacidad import capacidad, cp_observado, cp_real
from msa_calidad.criterios import Nivel, clasificar_grr, dictaminar, resolucion_aparente


@pytest.mark.parametrize(
    ("pct", "nivel"),
    [
        (9.99, Nivel.ACEPTABLE),
        (10, Nivel.CONDICIONAL),
        (30, Nivel.CONDICIONAL),
        (30.01, Nivel.NO_ACEPTABLE),
    ],
)
def test_umbrales_aiag(pct, nivel):
    assert clasificar_grr(pct) == nivel


def test_dictamen_toma_el_peor_criterio():
    d = dictaminar(pct_variacion_estudio=8, pct_tolerancia=35, ndc=12)
    assert d.para_proceso == Nivel.ACEPTABLE
    assert d.para_producto == Nivel.NO_ACEPTABLE
    assert d.nivel == Nivel.NO_ACEPTABLE


def test_pocas_categorias_reprueban():
    d = dictaminar(pct_variacion_estudio=8, pct_tolerancia=5, ndc=3)
    assert d.nivel == Nivel.NO_ACEPTABLE
    assert any("al menos 5" in r for r in d.razones)


def test_resolucion_regla_de_un_decimo():
    assert dictaminar(5, 5, 10, resolucion=0.001, tolerancia=0.1).resolucion_suficiente
    d = dictaminar(5, 5, 10, resolucion=0.02, tolerancia=0.1)
    assert d.resolucion_suficiente is False
    assert d.nivel == Nivel.NO_ACEPTABLE


def test_resolucion_aparente():
    assert resolucion_aparente(np.array([25.01, 25.03, 24.99, 25.01])) == pytest.approx(0.02)
    assert resolucion_aparente(np.array([1.0, 1.0])) == 0


def test_capacidad_con_proceso_conocido():
    rng = np.random.default_rng(3)
    x = rng.normal(10.0, 0.1, size=(200, 5))
    c = capacidad(x, lie=9.4, lse=10.6)
    assert c.cp == pytest.approx(2.0, rel=0.05)
    assert c.cpk == pytest.approx(2.0, rel=0.05)
    assert c.ppk <= c.pp


def test_cp_real_y_observado_son_inversas():
    assert cp_real(cp_observado(1.8, 40), 40) == pytest.approx(1.8)
    # Con %GRR de 60 % del proceso, un Cp real de 1.67 se ve como 1.33.
    assert cp_observado(1.67, 60) == pytest.approx(1.336)
    with pytest.raises(ValueError):
        cp_real(1.0, 100)
