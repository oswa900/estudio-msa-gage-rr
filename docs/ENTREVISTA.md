# Preguntas de entrevista sobre este proyecto

Respuestas cortas para explicar el proyecto a un gerente de calidad o a un reclutador técnico.

**¿Qué problema resuelve?**
Un Cpk debajo de 1.33 no siempre es culpa del proceso. Si el instrumento agrega mucha
variación, un proceso capaz parece incapaz. El estudio MSA separa las dos cosas antes de
gastar en ajustar la línea.

**¿Por qué ANOVA y X̄-R, si dicen lo mismo?**
X̄-R es la hoja del manual que se puede revisar a mano, pero no separa la interacción
operador × pieza. ANOVA sí, y es lo que usa Minitab. Reportar los dos muestra que el
resultado no depende del método. En el caso del calibrador dan 58.9 % y 58.9 %.

**¿%GRR contra la tolerancia o contra el proceso?**
Depende de para qué se usa el instrumento. Para aceptar o rechazar piezas importa la
tolerancia. Para SPC y Cpk importa la variación del proceso. Un instrumento puede servir
para inspección final y no servir para SPC. El dictamen del proyecto reporta el peor.

**¿Qué es el ndc y por qué 5?**
Cuántos grupos de piezas puede distinguir el instrumento dentro de la variación del
proceso. Con 1 no distingue nada: todas las piezas le parecen iguales. AIAG pide al menos 5.

**¿Por qué en la carta X̄ del estudio se quieren puntos fuera de los límites?**
Los límites salen del error de medición (R̄). Si las medias de las piezas caen fuera,
quiere decir que la diferencia entre piezas es mayor que el error, o sea que el
instrumento sí las distingue.

**El micrómetro tiene sesgo significativo. ¿Lo rechazas?**
No. El sesgo es de 0.7 µm, el 1.4 % de la variación del proceso. Es significativo porque el
micrómetro es muy repetible, no porque importe. Se documenta y se corrige ajustando el cero
en la siguiente calibración.

**¿Cómo sabes que tus cálculos están bien?**
Por tres caminos: reproducen los ejemplos publicados por AIAG, un libro de Excel con solo
fórmulas da los mismos 91 valores (diferencia máxima 3.3 × 10⁻¹¹) y la calculadora web en
JavaScript se prueba contra Python. Todo corre en la CI.

**¿Qué harías distinto con datos reales?**
Elegir las 10 piezas para que cubran toda la variación del proceso (si son muy parecidas,
el %GRR sale inflado), medir a ciegas y en orden aleatorio, y repetir el estudio después de
cada calibración o cambio de instrumento, como pide el plan de control.

**¿Qué falta?**
Estudios por atributos (concordancia Kappa) para inspección pasa/no pasa, y estudios de
estabilidad en el tiempo.
