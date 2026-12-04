# Datos de referencia

Ejemplos publicados en el manual *Measurement Systems Analysis*, 4.ª edición
(AIAG, 2010), capítulo III. Se usan como prueba de oro: el código debe
reproducir los resultados que el manual publica para estos datos.

| Archivo | Ejemplo del manual | Resultado publicado que se verifica |
|---|---|---|
| `aiag_grr.csv` | Gage R&R, 10 piezas × 3 evaluadores × 3 ensayos | Tabla ANOVA (SC de 3.1673, 88.3619, 0.3590, 2.7589) y X̄-R (EV 0.202, AV 0.230, %GRR 26.68 %, ndc 5) |
| `aiag_linealidad.csv` | Linealidad, 5 piezas patrón × 12 mediciones | Pendiente −0.1317, intercepto 0.7367, R² 0.71 |
| `aiag_sesgo.csv` | Sesgo, 15 mediciones de una pieza patrón de 6.00 | Sesgo 0.0067, σr 0.2120, t 0.1215 |
