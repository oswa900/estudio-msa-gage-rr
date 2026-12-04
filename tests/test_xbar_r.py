"""El método X̄-R debe reproducir la hoja de trabajo del manual AIAG MSA, 4.ª ed."""

import pandas as pd
import pytest

from msa_calidad.datos import validar
from msa_calidad.xbar_r import DisenoNoSoportado, analizar


@pytest.fixture
def resultado(aiag_grr):
    return analizar(validar(aiag_grr))


def test_estadisticos_de_la_hoja(resultado):
    assert resultado.rango_promedio == pytest.approx(0.3417, abs=1e-4)
    assert resultado.diferencia_operadores == pytest.approx(0.4447, abs=1e-4)
    assert resultado.rango_piezas == pytest.approx(3.511, abs=1e-3)
    assert resultado.lcs_rango == pytest.approx(0.8795, abs=1e-3)
    # El manual señala este punto: el rango del evaluador B en la pieza 4 excede el LCS.
    assert [(o, p) for o, p, _ in resultado.rangos_fuera] == [("B", "4")]
    assert resultado.rangos_fuera[0][2] == pytest.approx(1.02)


def test_componentes_del_manual(resultado):
    # Hoja de trabajo del manual: EV 0.20188, AV 0.22963, GRR 0.30575, PV 1.10456, TV 1.14610.
    # El manual redondea R̄ a 0.3417 antes de multiplicar; de ahí la tolerancia.
    assert resultado.ev == pytest.approx(0.20188, abs=5e-5)
    assert resultado.av == pytest.approx(0.22963, abs=5e-5)
    assert resultado.grr == pytest.approx(0.30575, abs=5e-5)
    assert resultado.pv == pytest.approx(1.10456, abs=5e-5)
    assert resultado.tv == pytest.approx(1.14610, abs=5e-5)


def test_porcentajes_y_ndc_del_manual(resultado):
    pct = resultado.pct_variacion_estudio
    assert pct["repetibilidad"] == pytest.approx(17.62, abs=0.01)
    assert pct["reproducibilidad"] == pytest.approx(20.04, abs=0.01)
    assert pct["grr"] == pytest.approx(26.68, abs=0.01)
    assert pct["pieza"] == pytest.approx(96.38, abs=0.01)
    assert resultado.ndc == 5


def test_rechaza_disenos_sin_constantes(aiag_grr):
    cuatro = pd.concat([aiag_grr, aiag_grr[aiag_grr.operador == "A"].assign(operador="D")])
    with pytest.raises(DisenoNoSoportado, match="4 operadores"):
        analizar(validar(cuatro))


def test_detecta_rangos_fuera_de_control(aiag_grr):
    raro = aiag_grr.copy()
    fila = (raro.pieza == "5") & (raro.operador == "A") & (raro.replica == 2)
    raro.loc[fila, "medicion"] = 3.0
    resultado = analizar(validar(raro))
    assert ("A", "5") in [(o, p) for o, p, _ in resultado.rangos_fuera]
