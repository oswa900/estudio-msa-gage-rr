# Estudio MSA: Gage R&R, sesgo y linealidad

[![CI](https://github.com/oswa900/estudio-msa-gage-rr/actions/workflows/ci.yml/badge.svg)](https://github.com/oswa900/estudio-msa-gage-rr/actions/workflows/ci.yml)
[![Página de resultados](https://github.com/oswa900/estudio-msa-gage-rr/actions/workflows/pages.yml/badge.svg)](https://oswa900.github.io/estudio-msa-gage-rr/)
![Python 3.11 | 3.12](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

**Página de resultados interactiva:** https://oswa900.github.io/estudio-msa-gage-rr/

Antes de calcular un Cpk hay que saber si el instrumento mide bien. Este proyecto
hace el análisis del sistema de medición (MSA) que pide IATF 16949 para el PPAP:

- Gage R&R por **ANOVA** y por el método de promedios y rangos (**X̄-R**).
- **%GRR** contra la tolerancia y contra la variación del estudio, y número de categorías distintas (**ndc**).
- Estudios de **sesgo** y **linealidad**.

Los cálculos reproducen los ejemplos publicados en el manual **AIAG MSA (4.ª ed.)**, y
un libro de Excel calcula lo mismo **solo con fórmulas de Excel**. Las tres fuentes
coinciden en las 91 medidas comparadas.

![Portada de la página: las mismas piezas medidas con cada instrumento](docs/img/portada.png)

## El problema

El plan de control de un buje de suspensión pide Cpk ≥ 1.33 en el diámetro exterior
(25.000 ± 0.050 mm). Producción lo mide con un calibrador digital y reporta un **Cpk de
1.29**. La reacción típica es ajustar la línea. La pregunta correcta es otra:
**¿cuánto de esa variación es del proceso y cuánto del instrumento?**

Se hizo un estudio Gage R&R a dos instrumentos con las mismas 10 piezas, 3 operadores
y 3 réplicas, y se midieron las mismas 125 piezas de producción con los dos:

| Instrumento | %GRR (var. estudio) | %GRR (tolerancia) | ndc | Dictamen | Cp | Cpk |
|---|---:|---:|---:|---|---:|---:|
| Calibrador digital (0.01 mm) | 58.9 % | 36.5 % | 1 | **No aceptable** | 1.59 | **1.29** |
| Micrómetro de exteriores (0.001 mm) | 9.0 % | 4.5 % | 15 | **Aceptable** | 2.08 | **1.61** |

**Conclusión:** el proceso era capaz. Si se quita la varianza del calibrador
(σ²<sub>observada</sub> = σ²<sub>proceso</sub> + σ²<sub>GRR</sub>), su Cp estimado sube a
1.95, cerca del 2.08 que da el micrómetro. La acción correcta es cambiar el instrumento
en el plan de control, no mover la línea.

El micrómetro además es **lineal** en todo el rango (pendiente −0.0024, t = −0.79). Tiene
un sesgo de +0.7 µm que es estadísticamente significativo (p = 0.010) pero equivale al
1.4 % de la variación del proceso: se documenta y se corrige en la siguiente calibración.

> Los datos del buje son **sintéticos** (semilla fija, `python -m msa_calidad generar`).
> Los del manual AIAG son los publicados. Ver [data/caso/README.md](data/caso/README.md).

## Qué incluye

| Pieza | Qué hace |
|---|---|
| [`datos.py`](src/msa_calidad/datos.py) | Lee un estudio en forma larga y rechaza diseños desbalanceados con mensajes concretos ("el operador B no midió la pieza 4") |
| [`anova.py`](src/msa_calidad/anova.py) | ANOVA de dos factores con interacción; la agrupa con la repetibilidad si p > 0.05, como Minitab |
| [`xbar_r.py`](src/msa_calidad/xbar_r.py) | Método X̄-R con las constantes K1, K2 y K3 del manual y revisión de la carta R |
| [`sesgo_linealidad.py`](src/msa_calidad/sesgo_linealidad.py) | Prueba t de sesgo, regresión de linealidad y su banda de confianza |
| [`criterios.py`](src/msa_calidad/criterios.py) | Dictamen AIAG por uso: control del producto (%tolerancia) o del proceso (%variación), ndc ≥ 5 y regla de 1/10 de resolución |
| [`capacidad.py`](src/msa_calidad/capacidad.py) | Cp/Cpk y el Cp sin el error de medición |
| [`excel.py`](src/msa_calidad/excel.py) | Libro de Excel con el estudio completo en fórmulas (DEVSQ, AVERAGEIFS, AGGREGATE, SLOPE, F.DIST.RT) |
| [`web/`](web/) | Página de resultados y calculadora para analizar un estudio propio; el motor en JavaScript da los mismos números que Python |

![Sección Gage R&R de la página](docs/img/gage_rr.png)

## Cómo se validó

Tres comprobaciones independientes, todas automáticas:

1. **Contra el manual AIAG.** Las pruebas reproducen los resultados publicados: la tabla ANOVA
   (SC de 3.1673, 88.3619, 0.3590 y 2.7589), la hoja X̄-R (%GRR 26.68 %, ndc 5), la
   linealidad (pendiente −0.1317, t = 12.043) y el sesgo (IC de −0.1107 a 0.1241). Incluso
   detectan el rango fuera de control del evaluador B en la pieza 4 que señala el manual.
2. **Contra Excel.** [`scripts/validar_excel.py`](scripts/validar_excel.py) construye los
   libros, los abre en Excel por COM, fuerza un recálculo completo y compara: **91 de 91
   medidas iguales**, con una diferencia máxima de 3.3 × 10⁻¹¹. La evidencia queda en
   [`resultados/validacion_excel.csv`](resultados/validacion_excel.csv).
3. **JavaScript contra Python.** El motor de la calculadora web se prueba en Node contra
   el JSON que genera Python, incluido el valor p de la F contra `scipy.stats`.

La CI corre en Windows y Ubuntu con Python 3.11 y 3.12, y además regenera el caso desde
cero para comprobar que los datos y resultados versionados salen idénticos.
El detalle está en [docs/VALIDACION.md](docs/VALIDACION.md).

![Tabla de validación: manual AIAG, Python y Excel](docs/img/validacion.png)

## Cómo ejecutarlo

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"

# Analizar cualquier estudio (CSV con pieza, operador, replica, medicion)
python -m msa_calidad grr data\referencia\aiag_grr.csv
python -m msa_calidad grr data\caso\grr_calibrador.csv --tolerancia 0.1

# Regenerar el caso y sus resultados (resultados\ y web\datos\)
python -m msa_calidad generar
python -m msa_calidad caso

# Pruebas
python -m pytest
node --test "tests_js/*.test.mjs"

# Validación contra Excel (Windows con Excel instalado)
pip install -e ".[excel]"
python scripts\validar_excel.py

# Ver la página en local
python -m http.server 8000 -d web
```

Fragmento de la salida de `python -m msa_calidad grr data\caso\grr_calibrador.csv --tolerancia 0.1`:

```text
Componente                %Contrib  Desv. est.  %Var.est.     %Tol
Gage R&R total              34.65%     0.00608     58.87%   36.47%
Repetibilidad (EV)          24.21%     0.00508     49.20%   30.48%
Reproducibilidad (AV)       10.45%     0.00334     32.32%   20.03%
Pieza a pieza (PV)          65.35%     0.00835     80.84%   50.09%

Dictamen: NO ACEPTABLE
  · Para control del proceso, el %GRR es 58.9 % de la variación del estudio: no aceptable.
  · Para control del producto, el %GRR es 36.5 % de la tolerancia: no aceptable.
  · Distingue 1 categoría de piezas; se necesitan al menos 5.
```

## Libro de Excel

[`excel/`](excel/) trae tres libros: el ejemplo del manual AIAG, el calibrador y el micrómetro.
Ningún resultado está escrito como valor: todo sale de fórmulas sobre la hoja `Datos`,
así que un auditor puede revisar cada cálculo celda por celda.

![Hoja Gage R&R del libro de Excel](docs/img/excel_gage_rr.png)

## Decisiones de diseño

- **Interacción agrupada con α = 0.05.** Es el valor por omisión de Minitab; el manual
  AIAG deja el nivel a criterio. Se puede cambiar en el código y en la celda amarilla del libro.
- **Dos usos, dos criterios.** El %GRR contra la tolerancia decide si el instrumento sirve
  para aceptar piezas; contra la variación del proceso, si sirve para SPC y Cpk. El
  dictamen reporta el peor.
- **Componentes negativos en cero.** Cuando el cuadrado medio del operador es menor que el
  del error, la varianza estimada sale negativa; se trunca en cero, como Minitab.
- **ndc truncado.** ⌊√2 · σ<sub>pieza</sub> / σ<sub>GRR</sub>⌋, con mínimo 1.

Las fórmulas completas están en [docs/METODOLOGIA.md](docs/METODOLOGIA.md), y las preguntas
de entrevista que suele provocar el proyecto, en [docs/ENTREVISTA.md](docs/ENTREVISTA.md).

## Estructura

```text
src/msa_calidad/     cálculo (Python)
tests/               pruebas, incluidos los ejemplos publicados por AIAG
tests_js/            pruebas del motor de la calculadora web
data/referencia/     datos publicados en el manual AIAG
data/caso/           caso sintético del buje
excel/               libros con fórmulas, recalculados por Excel
resultados/          CSV de resultados y evidencia de la validación con Excel
web/                 página de resultados (GitHub Pages)
docs/                metodología, validación e imágenes
```

## Referencia

AIAG (2010). *Measurement Systems Analysis, Reference Manual*, 4.ª edición. Automotive
Industry Action Group.
