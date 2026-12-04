"""Constantes del manual AIAG MSA, 4.ª ed., para el método de promedios y rangos.

K1, K2 y K3 son 1/d2*: el inverso de la constante d2 ajustada al número de
rangos que se promedian. D4 es el factor del límite superior de la carta R.
"""

#: K1 según el número de ensayos (réplicas) por pieza y operador.
K1 = {2: 0.8862, 3: 0.5908}
#: K2 según el número de operadores.
K2 = {2: 0.7071, 3: 0.5231}
#: K3 según el número de piezas.
K3 = {
    2: 0.7071,
    3: 0.5231,
    4: 0.4467,
    5: 0.4030,
    6: 0.3742,
    7: 0.3534,
    8: 0.3375,
    9: 0.3249,
    10: 0.3146,
}
#: D4 de la carta R según el tamaño de subgrupo (el número de ensayos).
D4 = {2: 3.267, 3: 2.574}
