from pathlib import Path

import pandas as pd
import pytest

REFERENCIA = Path(__file__).resolve().parents[1] / "data" / "referencia"


@pytest.fixture
def aiag_grr() -> pd.DataFrame:
    """Estudio de ejemplo del manual AIAG MSA, 4.ª ed.: 10 piezas, 3 operadores, 3 ensayos."""
    return pd.read_csv(REFERENCIA / "aiag_grr.csv", dtype={"pieza": str, "operador": str})


@pytest.fixture
def aiag_linealidad() -> pd.DataFrame:
    return pd.read_csv(REFERENCIA / "aiag_linealidad.csv")


@pytest.fixture
def aiag_sesgo() -> pd.DataFrame:
    return pd.read_csv(REFERENCIA / "aiag_sesgo.csv")
