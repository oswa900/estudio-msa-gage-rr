// El motor del navegador debe dar los mismos números que Python.
// Correr con: node --test "tests_js/*.test.mjs"
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { analizar, anova, EstudioInvalido, leerCsv, valorPF, xbarR } from "../web/js/msa.js";

const leer = (ruta) => readFileSync(new URL(`../${ruta}`, import.meta.url), "utf8");
const caso = JSON.parse(leer("web/datos/caso.json"));
const cerca = (a, b, rel = 1e-6, abs = 1e-12) =>
  assert.ok(Math.abs(a - b) <= Math.max(abs, rel * Math.abs(b)), `${a} ≠ ${b}`);

test("valor p de la F contra scipy.stats.f.sf", () => {
  cerca(valorPF(0.434, 18, 60), 0.9740208028890078, 1e-9);
  cerca(valorPF(4.0, 2, 60), 0.02340292443388676, 1e-9);
  cerca(valorPF(25.3, 9, 78), 1.0433208519557859e-19, 1e-6, 0);
});

test("ANOVA del manual AIAG", () => {
  const e = leerCsv(leer("data/referencia/aiag_grr.csv"));
  const a = anova(e, null, 1);
  cerca(a.tabla.find((f) => f.fuente === "Operador").sc, 3.1673, 1e-4);
  cerca(a.tabla.find((f) => f.fuente === "Pieza").sc, 88.3619, 1e-5);
  const pooled = anova(e);
  assert.equal(pooled.interaccion_agrupada, true);
  cerca(Math.sqrt(pooled.varianzas.repetibilidad), 0.199933, 1e-5);
  assert.equal(pooled.ndc, 4);
});

test("X̄-R del manual AIAG", () => {
  const x = xbarR(leerCsv(leer("data/referencia/aiag_grr.csv")));
  cerca(x.pct_variacion_estudio.grr, 26.678, 1e-4);
  assert.equal(x.ndc, 5);
  assert.deepEqual(x.rangos_fuera.map((f) => [f.operador, f.pieza]), [["B", "4"]]);
});

for (const clave of ["calibrador", "micrometro"]) {
  test(`caso ${clave}: igual que Python`, () => {
    const py = caso.instrumentos[clave];
    const js = analizar(leerCsv(leer(`data/caso/grr_${clave}.csv`)), py.diseno.tolerancia);
    cerca(js.anova.p_interaccion, py.anova.p_interaccion, 1e-6);
    py.anova.componentes.forEach((c, i) => {
      cerca(js.anova.componentes[i].varianza, c.varianza, 1e-6, 1e-15);
      cerca(js.anova.componentes[i].pct_tolerancia, c.pct_tolerancia, 1e-6, 1e-9);
    });
    assert.equal(js.anova.ndc, py.anova.ndc);
    cerca(js.xbar_r.grr, py.xbar_r.grr, 1e-6);
    assert.equal(js.dictamen.nivel, py.dictamen.nivel);
    assert.deepEqual(js.dictamen.razones, py.dictamen.razones);
  });
}

test("rechaza estudios desbalanceados con un mensaje útil", () => {
  const texto = leer("data/referencia/aiag_grr.csv").split("\n").slice(0, -2).join("\n");
  assert.throws(() => leerCsv(texto), (e) => e instanceof EstudioInvalido && /réplicas en vez de 3/.test(e.message));
});

test("acepta punto y coma con coma decimal (Excel en español)", () => {
  const texto = leer("data/referencia/aiag_grr.csv").replaceAll(",", ";").replace(/(\d)\.(\d)/g, "$1,$2");
  assert.equal(anova(leerCsv(texto)).ndc, 4);
});
