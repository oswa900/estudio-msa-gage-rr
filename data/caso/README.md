# Caso de estudio: diámetro exterior de un buje

Datos **sintéticos** generados por `msa_calidad.caso` con una semilla fija
(`python -m msa_calidad generar`). Simulan una situación común en una planta de
autopartes: el Cpk de una característica sale debajo de 1.33 y hay que decidir
si el problema es el proceso o el instrumento.

| Archivo | Contenido |
|---|---|
| `grr_calibrador.csv` | Gage R&R del calibrador digital (resolución 0.01 mm): 10 piezas × 3 operadores × 3 réplicas |
| `grr_micrometro.csv` | El mismo estudio, con las mismas 10 piezas, medido con un micrómetro (0.001 mm) |
| `linealidad_micrometro.csv` | 5 bloques patrón de 24.950 a 25.050 mm, 10 lecturas cada uno |
| `produccion.csv` | 25 subgrupos de 5 piezas; cada pieza medida con los dos instrumentos |
| `piezas_verdaderas.csv` | Valor verdadero de las 10 piezas del estudio (solo para comprobar el análisis) |

Especificación: 25.000 ± 0.050 mm (LIE 24.950, LSE 25.050).
