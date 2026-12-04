import pandas as pd
import pytest

from msa_calidad.datos import EstudioInvalido, validar


def test_estudio_aiag_tiene_la_forma_esperada(aiag_grr):
    estudio = validar(aiag_grr)
    assert (estudio.n_piezas, estudio.n_operadores, estudio.replicas) == (10, 3, 3)
    assert estudio.piezas[:3] == ("1", "2", "3")  # orden natural, no "1", "10", "2"
    assert estudio.matriz().shape == (3, 3, 10)


def test_matriz_conserva_cada_medicion(aiag_grr):
    m = validar(aiag_grr).matriz()
    assert m[0, 0, 0] == pytest.approx(0.29)  # operador A, ensayo 1, pieza 1
    assert m[2, 2, 9] == pytest.approx(-2.16)  # operador C, ensayo 3, pieza 10


def test_acepta_columnas_con_mayusculas_y_espacios(aiag_grr):
    renombrado = aiag_grr.rename(columns={"pieza": " Pieza ", "medicion": "MEDICION"})
    assert validar(renombrado).n_piezas == 10


def test_rechaza_columnas_faltantes(aiag_grr):
    with pytest.raises(EstudioInvalido, match="replica"):
        validar(aiag_grr.drop(columns="replica"))


def test_rechaza_mediciones_no_numericas_y_dice_la_fila(aiag_grr):
    malo = aiag_grr.astype({"medicion": object})
    malo.loc[4, "medicion"] = "n/d"
    with pytest.raises(EstudioInvalido, match=r"filas 6"):
        validar(malo)


def test_rechaza_estudio_desbalanceado(aiag_grr):
    with pytest.raises(EstudioInvalido) as error:
        validar(aiag_grr.drop(index=0))
    assert any("2 réplicas en vez de 3" in p for p in error.value.problemas)


def test_rechaza_celda_sin_medir(aiag_grr):
    sin_celda = aiag_grr[~((aiag_grr.pieza == "4") & (aiag_grr.operador == "B"))]
    with pytest.raises(EstudioInvalido, match="operador B no midió la pieza 4"):
        validar(sin_celda)


def test_rechaza_duplicados(aiag_grr):
    with pytest.raises(EstudioInvalido, match="repiten"):
        validar(pd.concat([aiag_grr, aiag_grr.head(1)]))


def test_renumera_replicas(aiag_grr):
    horas = aiag_grr.assign(replica=aiag_grr["replica"] * 100)
    assert validar(horas).datos["replica"].max() == 3
