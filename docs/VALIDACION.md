# Validación

Un cálculo de MSA que no cuadra con Minitab o con el manual no pasa una auditoría. Por
eso cada número del proyecto se comprueba de tres formas independientes.

## 1. Contra el manual AIAG

`data/referencia/` tiene los datos de los ejemplos del capítulo III del manual AIAG MSA,
4.ª ed. Las pruebas de `tests/` verifican los resultados publicados:

| Estudio | Prueba | Qué verifica |
|---|---|---|
| ANOVA | `tests/test_anova.py` | SC, F de la interacción, σ de cada componente, %GRR 27.86 %, ndc 4 |
| X̄-R | `tests/test_xbar_r.py` | R̄, X̄dif, Rp, LCS, EV, AV, GRR, PV, TV, %GRR 26.68 %, ndc 5 y el rango fuera de control de B en la pieza 4 |
| Linealidad | `tests/test_sesgo_linealidad.py` | Pendiente, intercepto, R², s, t de la pendiente y del intercepto, dictamen "no lineal" |
| Sesgo | `tests/test_sesgo_linealidad.py` | Sesgo, σ de repetibilidad, t, intervalo de confianza |

**Diferencias conocidas.** En la hoja X̄-R el manual redondea R̄ (0.3417), X̄dif (0.4447) y
Rp (3.511) antes de multiplicar por las constantes, así que EV, AV, GRR y PV difieren en la
quinta cifra. Las pruebas aceptan esa diferencia (< 0.05 % relativo) y la página la explica.

## 2. Contra Excel

```powershell
pip install -e ".[excel]"
python scripts\validar_excel.py
```

1. `msa_calidad.excel` escribe tres libros (manual AIAG, calibrador, micrómetro). Los
   resultados son fórmulas de Excel, nunca valores escritos desde Python.
2. El script abre cada libro en Excel por COM, ejecuta `CalculateFull()` y guarda.
3. Lee los valores calculados por Excel (`openpyxl`, `data_only=True`) y los compara con
   Python con tolerancia relativa de 10⁻⁹.

Resultado actual: **91 de 91 medidas iguales** en Excel 16.0, con una diferencia máxima de
3.3 × 10⁻¹¹. La tabla completa está en `resultados/validacion_excel.csv`.

Las funciones de Excel que hacen el trabajo: `DEVSQ` para las sumas de cuadrados,
`AVERAGEIFS` para las medias por celda, `AGGREGATE(14|15, 6, …)` para los rangos sin
fórmulas matriciales, `F.DIST.RT` y `T.INV.2T` para las pruebas, y `SLOPE`, `INTERCEPT`,
`RSQ` y `STEYX` para la linealidad.

## 3. JavaScript contra Python

La calculadora de la página corre en el navegador. `tests_js/msa.test.mjs` comprueba
en Node que da lo mismo que Python:

- el valor p de la F contra `scipy.stats.f.sf`, incluso en la cola (10⁻¹⁹);
- los ejemplos del manual AIAG;
- cada componente, el ndc, el dictamen y sus frases para los dos instrumentos del caso.

## 4. El caso se recupera a sí mismo

Los datos sintéticos se generan con parámetros conocidos. `tests/test_caso.py` comprueba
que el análisis recupera la repetibilidad simulada, incluido el error de redondear a la
resolución del instrumento (resolución / √12).

## En la CI

`.github/workflows/ci.yml` corre lint, pruebas de Python en Windows y Ubuntu (3.11 y
3.12), pruebas del motor JavaScript, y regenera el caso desde cero con
`git diff --exit-code` para asegurar que datos y resultados versionados son reproducibles.
Excel no existe en la CI; su evidencia queda versionada en `resultados/`.
