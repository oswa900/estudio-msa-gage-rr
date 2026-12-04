# Metodología

Fórmulas que implementa el proyecto, en el orden del manual AIAG MSA (4.ª ed., cap. III).
Notación: *o* operadores, *p* piezas, *r* réplicas; y<sub>ijk</sub> es la lectura del
operador *i* en la pieza *j*, réplica *k*.

## Gage R&R por ANOVA

Sumas de cuadrados del modelo de dos factores cruzados con interacción:

| Fuente | SC | gl |
|---|---|---|
| Operador | p·r·Σ(ȳ<sub>i··</sub> − ȳ)² | o − 1 |
| Pieza | o·r·Σ(ȳ<sub>·j·</sub> − ȳ)² | p − 1 |
| Operador × pieza | r·Σ(ȳ<sub>ij·</sub> − ȳ)² − SC<sub>op</sub> − SC<sub>pieza</sub> | (o − 1)(p − 1) |
| Repetibilidad | Σ(y<sub>ijk</sub> − ȳ<sub>ij·</sub>)² | o·p·(r − 1) |

**Interacción.** F = CM<sub>int</sub> / CM<sub>rep</sub>. Si su valor p es mayor que α = 0.05,
la interacción se agrupa con la repetibilidad:
CM<sub>error</sub> = (SC<sub>int</sub> + SC<sub>rep</sub>) / (gl<sub>int</sub> + gl<sub>rep</sub>).

**Componentes de varianza** (con interacción en el modelo):

- σ²<sub>repetibilidad</sub> = CM<sub>rep</sub>
- σ²<sub>interacción</sub> = (CM<sub>int</sub> − CM<sub>rep</sub>) / r
- σ²<sub>operador</sub> = (CM<sub>op</sub> − CM<sub>int</sub>) / (p·r)
- σ²<sub>pieza</sub> = (CM<sub>pieza</sub> − CM<sub>int</sub>) / (o·r)

Sin interacción, CM<sub>int</sub> se sustituye por CM<sub>error</sub> y σ²<sub>interacción</sub> = 0.
Todo componente negativo se trunca en cero.

- σ²<sub>reproducibilidad</sub> = σ²<sub>operador</sub> + σ²<sub>interacción</sub>
- σ²<sub>GRR</sub> = σ²<sub>repetibilidad</sub> + σ²<sub>reproducibilidad</sub>
- σ²<sub>total</sub> = σ²<sub>GRR</sub> + σ²<sub>pieza</sub>

**Índices:**

- % contribución = 100 · σ²<sub>c</sub> / σ²<sub>total</sub>
- % variación del estudio = 100 · σ<sub>c</sub> / σ<sub>total</sub>
- % tolerancia = 100 · 6σ<sub>c</sub> / (LSE − LIE)
- ndc = max(1, ⌊√2 · σ<sub>pieza</sub> / σ<sub>GRR</sub>⌋)

## Gage R&R por promedios y rangos (X̄-R)

| Componente | Fórmula |
|---|---|
| EV | R̄ · K1 |
| AV | √[(X̄<sub>dif</sub> · K2)² − EV² / (p·r)] (cero si el radicando es negativo) |
| GRR | √(EV² + AV²) |
| PV | R<sub>p</sub> · K3 |
| TV | √(GRR² + PV²) |

R̄ es el promedio de los rangos por operador y pieza; X̄<sub>dif</sub>, el rango de las medias
de los operadores; R<sub>p</sub>, el rango de las medias de las piezas. Las constantes:

| n | K1 (réplicas) | K2 (operadores) | K3 (piezas) |
|---:|---:|---:|---:|
| 2 | 0.8862 | 0.7071 | 0.7071 |
| 3 | 0.5908 | 0.5231 | 0.5231 |
| 4 | | | 0.4467 |
| 5 | | | 0.4030 |
| 6 | | | 0.3742 |
| 7 | | | 0.3534 |
| 8 | | | 0.3375 |
| 9 | | | 0.3249 |
| 10 | | | 0.3146 |

La carta R usa LCS = D4 · R̄ (D4 = 3.267 con 2 réplicas, 2.574 con 3). Un rango sobre el
LCS indica una lectura que hay que revisar antes de confiar en el estudio.

## Criterios de aceptación (AIAG)

| %GRR | Dictamen |
|---|---|
| < 10 % | Aceptable |
| 10 % a 30 % | Condicional: depende de la importancia de la característica, el costo del instrumento y el de reparar |
| > 30 % | No aceptable |

Además: ndc ≥ 5 y resolución ≤ 1/10 de la tolerancia. El dictamen del proyecto es el peor
de los criterios que aplican.

## Sesgo

Con *n* lecturas de una pieza patrón de valor *x*<sub>ref</sub>:

- sesgo = x̄ − x<sub>ref</sub>
- t = sesgo / (s / √n), con n − 1 grados de libertad
- IC = sesgo ± t<sub>α/2, n−1</sub> · s / √n

El sesgo es aceptable si el cero cae dentro del intervalo.

## Linealidad

Se ajusta por mínimos cuadrados sesgo = b + a · referencia con todas las lecturas (*gm* en total):

- t<sub>a</sub> = a / (s / √Σ(x − x̄)²)
- t<sub>b</sub> = b / (s · √(1/gm + x̄² / Σ(x − x̄)²))
- banda: ŷ ± t<sub>gm−2, α/2</sub> · s · √(1/gm + (x − x̄)² / Σ(x − x̄)²)

El instrumento es lineal si |t<sub>a</sub>| y |t<sub>b</sub>| no superan el valor crítico, lo que
equivale a que la línea "sesgo = 0" quepa completa en la banda.

## Efecto en la capacidad

σ²<sub>observada</sub> = σ²<sub>proceso</sub> + σ²<sub>GRR</sub>, por lo que

Cp<sub>real</sub> = Cp<sub>observado</sub> / √(1 − (%GRR/100)²)

con %GRR expresado contra la variación observada del proceso. Cp y Cpk usan
σ = R̄ / d2 de subgrupos de 5 (d2 = 2.326).
