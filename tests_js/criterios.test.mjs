// Los criterios de AIAG en el navegador deben decidir igual que src/msa_calidad/criterios.py.
// Correr con: node --test "tests_js/*.test.mjs"
import assert from "node:assert/strict";
import { test } from "node:test";
import { clasificar, cpObservado, dictaminar, resolucionAparente } from "../web/js/msa.js";

test("umbrales de AIAG: menos de 10 % aceptable, más de 30 % no aceptable", () => {
  assert.equal(clasificar(9.99), "aceptable");
  assert.equal(clasificar(10), "condicional");
  assert.equal(clasificar(30), "condicional");
  assert.equal(clasificar(30.01), "no aceptable");
});

test("el dictamen toma el peor criterio", () => {
  const d = dictaminar(8, 35, 12);
  assert.equal(d.para_proceso, "aceptable");
  assert.equal(d.para_producto, "no aceptable");
  assert.equal(d.nivel, "no aceptable");
});

test("menos de 5 categorías reprueba aunque el %GRR sea bajo", () => {
  const d = dictaminar(8, 5, 3);
  assert.equal(d.nivel, "no aceptable");
  assert.ok(d.razones.some((r) => r.includes("al menos 5")));
});

test("sin tolerancia se juzga solo contra la variación del estudio", () => {
  const d = dictaminar(20, null, 8);
  assert.equal(d.para_producto, null);
  assert.equal(d.nivel, "condicional");
  assert.equal(d.razones.length, 2);
});

test("regla de resolución de 1/10 de la tolerancia", () => {
  assert.equal(dictaminar(5, 5, 10, 0.001, 0.1).resolucion_suficiente, true);
  assert.equal(dictaminar(5, 5, 10, 0.01, 0.1).resolucion_suficiente, true);
  const d = dictaminar(5, 5, 10, 0.02, 0.1);
  assert.equal(d.resolucion_suficiente, false);
  assert.equal(d.nivel, "no aceptable");
});

test("resolución aparente: el paso más pequeño entre lecturas distintas", () => {
  assert.equal(resolucionAparente([25.01, 25.03, 24.99, 25.01]), 0.02);
  assert.equal(resolucionAparente([1, 1]), 0);
});

test("Cp observado con un instrumento de cierto %GRR", () => {
  // Con %GRR de 60 % del proceso, un Cp real de 1.67 se ve como 1.336.
  assert.ok(Math.abs(cpObservado(1.67, 60) - 1.336) < 1e-9);
  assert.equal(cpObservado(1.5, 0), 1.5);
});
