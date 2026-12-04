import pandas as pd
import pytest

from msa_calidad import anova, caso, datos


@pytest.fixture(scope="module")
def archivos(tmp_path_factory):
    return caso.generar(tmp_path_factory.mktemp("caso"))


def test_es_reproducible(archivos, tmp_path):
    otra = caso.generar(tmp_path)
    for clave, ruta in archivos.items():
        pd.testing.assert_frame_equal(pd.read_csv(ruta), pd.read_csv(otra[clave]))


def test_estudios_son_validos_y_balanceados(archivos):
    for instrumento in caso.INSTRUMENTOS:
        estudio = datos.leer_csv(archivos[f"grr_{instrumento.clave}"])
        assert (estudio.n_piezas, estudio.n_operadores, estudio.replicas) == (10, 3, 3)


def test_lecturas_respetan_la_resolucion(archivos):
    for instrumento in caso.INSTRUMENTOS:
        lecturas = pd.read_csv(archivos[f"grr_{instrumento.clave}"])["medicion"]
        pasos = (lecturas / instrumento.resolucion).round(6)
        assert (pasos == pasos.round()).all()


def test_el_analisis_recupera_la_repetibilidad_simulada(archivos):
    # Con 60 grados de libertad, la σ estimada cae a ±25 % de la simulada.
    # El calibrador suma el error de redondear a 0.01 mm (≈ 0.01/√12).
    for instrumento in caso.INSTRUMENTOS:
        r = anova.analizar(datos.leer_csv(archivos[f"grr_{instrumento.clave}"]))
        esperado = (instrumento.sigma_repetibilidad**2 + instrumento.resolucion**2 / 12) ** 0.5
        assert r.sigma["repetibilidad"] == pytest.approx(esperado, rel=0.25)


def test_el_calibrador_es_peor_que_el_micrometro(archivos):
    grr = {
        i.clave: anova.analizar(datos.leer_csv(archivos[f"grr_{i.clave}"])).pct_grr
        for i in caso.INSTRUMENTOS
    }
    assert grr["calibrador"] > 30 > 10 > grr["micrometro"]
