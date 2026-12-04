// Motor del estudio Gage R&R en el navegador. Es un port directo de
// src/msa_calidad (datos.py, anova.py, xbar_r.py, criterios.py); la prueba
// tests_js/msa.test.mjs comprueba que da los mismos números que Python.

export const ALFA_INTERACCION = 0.05;
export const SIGMAS_ESTUDIO = 6;
const K1 = { 2: 0.8862, 3: 0.5908 };
const K2 = { 2: 0.7071, 3: 0.5231 };
const K3 = { 2: 0.7071, 3: 0.5231, 4: 0.4467, 5: 0.403, 6: 0.3742, 7: 0.3534, 8: 0.3375, 9: 0.3249, 10: 0.3146 };
const D4 = { 2: 3.267, 3: 2.574 };
const COLUMNAS = ["pieza", "operador", "replica", "medicion"];

export class EstudioInvalido extends Error {
  constructor(problemas) {
    super("El estudio no es válido:\n- " + problemas.join("\n- "));
    this.problemas = problemas;
  }
}

// ---------------------------------------------------------------- lectura

export function leerCsv(texto) {
  const lineas = texto.replace(/^﻿/, "").split(/\r?\n/).filter((l) => l.trim() !== "");
  if (lineas.length < 2) throw new EstudioInvalido(["el archivo no tiene filas de datos"]);
  const sep = [",", ";", "\t"].reduce((a, b) => (lineas[0].split(b).length > lineas[0].split(a).length ? b : a));
  const encabezado = lineas[0].split(sep).map((c) => c.trim().toLowerCase().replace(/^"|"$/g, ""));
  const faltan = COLUMNAS.filter((c) => !encabezado.includes(c));
  if (faltan.length) throw new EstudioInvalido([`faltan las columnas: ${faltan.join(", ")}`]);
  const idx = Object.fromEntries(COLUMNAS.map((c) => [c, encabezado.indexOf(c)]));
  const filas = lineas.slice(1).map((linea) => {
    const v = linea.split(sep).map((c) => c.trim().replace(/^"|"$/g, ""));
    // Acepta coma decimal cuando el separador es punto y coma (Excel en español).
    const medicion = sep === ";" ? v[idx.medicion]?.replace(",", ".") : v[idx.medicion];
    return { pieza: v[idx.pieza] ?? "", operador: v[idx.operador] ?? "", replica: v[idx.replica] ?? "", medicion };
  });
  return validar(filas);
}

const ordenNatural = (a, b) => {
  const na = /^\d+$/.test(a), nb = /^\d+$/.test(b);
  if (na && nb) return Number(a) - Number(b);
  if (na !== nb) return na ? -1 : 1;
  return a < b ? -1 : a > b ? 1 : 0;
};

export function validar(filasCrudas) {
  const problemas = [];
  const filas = filasCrudas.map((f) => ({
    pieza: String(f.pieza).trim(),
    operador: String(f.operador).trim(),
    replica: f.replica,
    medicion: f.medicion === "" || f.medicion == null ? NaN : Number(f.medicion),
  }));
  const malas = filas.map((f, i) => (Number.isFinite(f.medicion) ? -1 : i)).filter((i) => i >= 0);
  if (malas.length) {
    problemas.push(`${malas.length} mediciones vacías o no numéricas (filas ${malas.slice(0, 10).map((i) => i + 2).join(", ")})`);
  }
  const vacias = filas.filter((f) => !f.pieza || !f.operador).length;
  if (vacias) problemas.push(`${vacias} filas sin pieza u operador`);
  const vistas = new Map();
  filas.forEach((f) => {
    const k = `${f.pieza}\u0000${f.operador}\u0000${f.replica}`;
    vistas.set(k, (vistas.get(k) ?? 0) + 1);
  });
  const repetidas = [...vistas.values()].filter((n) => n > 1).reduce((a, n) => a + n, 0);
  if (repetidas) problemas.push(`${repetidas} filas repiten pieza, operador y réplica`);
  if (problemas.length) throw new EstudioInvalido(problemas);

  const piezas = [...new Set(filas.map((f) => f.pieza))].sort(ordenNatural);
  const operadores = [...new Set(filas.map((f) => f.operador))].sort(ordenNatural);
  if (piezas.length < 2) problemas.push("se necesitan al menos 2 piezas");
  if (operadores.length < 2) problemas.push("se necesitan al menos 2 operadores");

  const celdas = new Map();
  filas.forEach((f) => {
    const k = `${f.operador}\u0000${f.pieza}`;
    if (!celdas.has(k)) celdas.set(k, []);
    celdas.get(k).push(f);
  });
  const conteos = [];
  for (const o of operadores) {
    for (const p of piezas) {
      const n = celdas.get(`${o}\u0000${p}`)?.length ?? 0;
      if (n === 0) problemas.push(`el operador ${o} no midió la pieza ${p}`);
      else conteos.push({ o, p, n });
    }
  }
  const frecuencia = new Map();
  conteos.forEach(({ n }) => frecuencia.set(n, (frecuencia.get(n) ?? 0) + 1));
  const moda = [...frecuencia.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0])[0]?.[0] ?? 0;
  conteos.filter(({ n }) => n !== moda).slice(0, 10)
    .forEach(({ o, p, n }) => problemas.push(`pieza ${p}, operador ${o}: ${n} réplicas en vez de ${moda}`));
  const replicas = Math.max(0, ...conteos.map(({ n }) => n));
  if (replicas < 2) problemas.push("se necesitan al menos 2 réplicas por pieza y operador");
  if (problemas.length) throw new EstudioInvalido(problemas.slice(0, 15));

  const valorReplica = (r) => (Number.isFinite(Number(r)) && String(r).trim() !== "" ? Number(r) : String(r));
  const y = operadores.map((o) => {
    const porPieza = piezas.map((p) =>
      celdas.get(`${o}\u0000${p}`).slice()
        .sort((a, b) => ordenNatural(String(valorReplica(a.replica)), String(valorReplica(b.replica))))
        .map((f) => f.medicion));
    return Array.from({ length: replicas }, (_, k) => porPieza.map((col) => col[k]));
  });
  return { piezas, operadores, replicas, y };
}

// ---------------------------------------------------------------- estadística

const suma = (xs) => xs.reduce((a, b) => a + b, 0);
const media = (xs) => suma(xs) / xs.length;
const rango = (xs) => Math.max(...xs) - Math.min(...xs);
const devsq = (xs) => { const m = media(xs); return suma(xs.map((x) => (x - m) ** 2)); };

function lnGamma(x) {
  const g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155,
    0.1208650973866179e-2, -0.5395239384953e-5];
  let y = x;
  const t = x + 5.5 - (x + 0.5) * Math.log(x + 5.5);
  let s = 1.000000000190015;
  for (const c of g) s += c / ++y;
  return -t + Math.log((2.5066282746310005 * s) / x);
}

function fraccionBeta(a, b, x) {
  const MAX = 300, EPS = 3e-16, MIN = 1e-300;
  let c = 1, d = 1 - ((a + b) * x) / (a + 1);
  if (Math.abs(d) < MIN) d = MIN;
  d = 1 / d;
  let h = d;
  for (let m = 1; m <= MAX; m++) {
    const m2 = 2 * m;
    let aa = (m * (b - m) * x) / ((a + m2 - 1) * (a + m2));
    d = 1 + aa * d; if (Math.abs(d) < MIN) d = MIN;
    c = 1 + aa / c; if (Math.abs(c) < MIN) c = MIN;
    d = 1 / d; h *= d * c;
    aa = (-(a + m) * (a + b + m) * x) / ((a + m2) * (a + m2 + 1));
    d = 1 + aa * d; if (Math.abs(d) < MIN) d = MIN;
    c = 1 + aa / c; if (Math.abs(c) < MIN) c = MIN;
    d = 1 / d;
    const delta = d * c;
    h *= delta;
    if (Math.abs(delta - 1) < EPS) break;
  }
  return h;
}

/** Beta incompleta regularizada I_x(a, b). */
export function betaRegularizada(x, a, b) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  const ln = lnGamma(a + b) - lnGamma(a) - lnGamma(b) + a * Math.log(x) + b * Math.log(1 - x);
  return x < (a + 1) / (a + b + 2)
    ? (Math.exp(ln) * fraccionBeta(a, b, x)) / a
    : 1 - (Math.exp(ln) * fraccionBeta(b, a, 1 - x)) / b;
}

/** P(F > f) para una F con (d1, d2) grados de libertad. */
export function valorPF(f, d1, d2) {
  if (Number.isNaN(f)) return 1;
  if (f === Infinity) return 0;
  return betaRegularizada(d2 / (d2 + d1 * f), d2 / 2, d1 / 2);
}

// ---------------------------------------------------------------- Gage R&R

export const ndc = (sPieza, sGrr) => (sGrr === 0 ? 1 : Math.max(1, Math.floor((Math.SQRT2 * sPieza) / sGrr)));
const cociente = (n, d) => (d === 0 ? (n > 0 ? Infinity : NaN) : n / d);

export function anova(estudio, tolerancia = null, alfa = ALFA_INTERACCION) {
  const { y } = estudio;
  const o = y.length, r = y[0].length, p = y[0][0].length;
  const todas = y.flat(2);
  const m = media(todas);
  const mediasOp = y.map((filas) => media(filas.flat()));
  const mediasPieza = Array.from({ length: p }, (_, j) => media(y.flatMap((filas) => filas.map((f) => f[j]))));
  const celdas = y.map((filas) => Array.from({ length: p }, (_, j) => media(filas.map((f) => f[j]))));

  const scOp = p * r * suma(mediasOp.map((x) => (x - m) ** 2));
  const scPieza = o * r * suma(mediasPieza.map((x) => (x - m) ** 2));
  const scCeldas = r * suma(celdas.flat().map((x) => (x - m) ** 2));
  const scInt = scCeldas - scOp - scPieza;
  const scRep = suma(y.flatMap((filas, i) => filas.flatMap((f) => f.map((v, j) => (v - celdas[i][j]) ** 2))));
  const scTotal = devsq(todas);
  const glOp = o - 1, glPieza = p - 1, glInt = glOp * glPieza, glRep = o * p * (r - 1), glTotal = o * p * r - 1;
  const cmOp = scOp / glOp, cmPieza = scPieza / glPieza, cmInt = scInt / glInt, cmRep = scRep / glRep;
  const fInt = cociente(cmInt, cmRep);
  const pInt = valorPF(fInt, glInt, glRep);
  const agrupada = pInt > alfa;

  let tabla, v;
  if (agrupada) {
    const glErr = glInt + glRep, cmErr = (scInt + scRep) / glErr;
    const fOp = cociente(cmOp, cmErr), fPieza = cociente(cmPieza, cmErr);
    tabla = [
      { fuente: "Pieza", gl: glPieza, sc: scPieza, cm: cmPieza, f: fPieza, p: valorPF(fPieza, glPieza, glErr) },
      { fuente: "Operador", gl: glOp, sc: scOp, cm: cmOp, f: fOp, p: valorPF(fOp, glOp, glErr) },
      { fuente: "Repetibilidad", gl: glErr, sc: scInt + scRep, cm: cmErr, f: null, p: null },
    ];
    v = { repetibilidad: cmErr, interaccion: 0,
      operador: Math.max((cmOp - cmErr) / (p * r), 0), pieza: Math.max((cmPieza - cmErr) / (o * r), 0) };
  } else {
    const fOp = cociente(cmOp, cmInt), fPieza = cociente(cmPieza, cmInt);
    tabla = [
      { fuente: "Pieza", gl: glPieza, sc: scPieza, cm: cmPieza, f: fPieza, p: valorPF(fPieza, glPieza, glInt) },
      { fuente: "Operador", gl: glOp, sc: scOp, cm: cmOp, f: fOp, p: valorPF(fOp, glOp, glInt) },
      { fuente: "Operador × pieza", gl: glInt, sc: scInt, cm: cmInt, f: fInt, p: pInt },
      { fuente: "Repetibilidad", gl: glRep, sc: scRep, cm: cmRep, f: null, p: null },
    ];
    v = { repetibilidad: cmRep, interaccion: Math.max((cmInt - cmRep) / r, 0),
      operador: Math.max((cmOp - cmInt) / (p * r), 0), pieza: Math.max((cmPieza - cmInt) / (o * r), 0) };
  }
  tabla.push({ fuente: "Total", gl: glTotal, sc: scTotal, cm: scTotal / glTotal, f: null, p: null });
  v.reproducibilidad = v.operador + v.interaccion;
  v.grr = v.repetibilidad + v.reproducibilidad;
  v.total = v.grr + v.pieza;

  const nombres = {
    grr: "Gage R&R total", repetibilidad: "Repetibilidad (EV)", reproducibilidad: "Reproducibilidad (AV)",
    operador: "Operador", interaccion: "Operador × pieza", pieza: "Pieza a pieza (PV)", total: "Variación total (TV)",
  };
  const sTotal = Math.sqrt(v.total);
  const componentes = Object.entries(nombres).map(([k, nombre]) => {
    const s = Math.sqrt(v[k]);
    const fila = {
      clave: k, componente: nombre, varianza: v[k], pct_contribucion: (100 * v[k]) / v.total,
      desv_est: s, variacion_estudio: SIGMAS_ESTUDIO * s, pct_variacion_estudio: (100 * s) / sTotal,
    };
    if (tolerancia) fila.pct_tolerancia = (100 * SIGMAS_ESTUDIO * s) / tolerancia;
    return fila;
  });
  return {
    tabla, interaccion_agrupada: agrupada, p_interaccion: pInt, varianzas: v, componentes,
    pct_grr: (100 * Math.sqrt(v.grr)) / sTotal,
    pct_grr_tolerancia: tolerancia ? (100 * SIGMAS_ESTUDIO * Math.sqrt(v.grr)) / tolerancia : null,
    ndc: ndc(Math.sqrt(v.pieza), Math.sqrt(v.grr)),
  };
}

export function xbarR(estudio, tolerancia = null) {
  const { y, operadores, piezas } = estudio;
  const o = y.length, r = y[0].length, p = y[0][0].length;
  const faltan = [];
  if (!(r in K1)) faltan.push(`${r} réplicas (el manual trae 2 o 3)`);
  if (!(o in K2)) faltan.push(`${o} operadores (el manual trae 2 o 3)`);
  if (!(p in K3)) faltan.push(`${p} piezas (el manual trae de 2 a 10)`);
  if (faltan.length) return { aviso: `El método X̄-R no tiene constantes para ${faltan.join(", ")}. Usa el ANOVA.` };

  const rangos = y.map((filas) => Array.from({ length: p }, (_, j) => rango(filas.map((f) => f[j]))));
  const rBarra = media(rangos.flat());
  const lcs = D4[r] * rBarra;
  const fuera = [];
  rangos.forEach((fila, i) => fila.forEach((v, j) => { if (v > lcs) fuera.push({ operador: operadores[i], pieza: piezas[j], rango: v }); }));
  const dif = rango(y.map((filas) => media(filas.flat())));
  const rp = rango(Array.from({ length: p }, (_, j) => media(y.flatMap((filas) => filas.map((f) => f[j])))));
  const ev = rBarra * K1[r];
  const av = Math.sqrt(Math.max((dif * K2[o]) ** 2 - ev ** 2 / (p * r), 0));
  const grr = Math.hypot(ev, av), pv = rp * K3[p], tv = Math.hypot(grr, pv);
  const sigma = { repetibilidad: ev, reproducibilidad: av, grr, pieza: pv, total: tv };
  const pct = Object.fromEntries(Object.entries(sigma).map(([k, s]) => [k, (100 * s) / tv]));
  const pctTol = tolerancia ? Object.fromEntries(Object.entries(sigma).map(([k, s]) => [k, (100 * SIGMAS_ESTUDIO * s) / tolerancia])) : null;
  return { rango_promedio: rBarra, diferencia_operadores: dif, rango_piezas: rp, lcs_rango: lcs, rangos_fuera: fuera,
    ev, av, grr, pv, tv, pct_variacion_estudio: pct, pct_tolerancia: pctTol, ndc: ndc(pv, grr) };
}

// ---------------------------------------------------------------- dictamen

export function clasificar(pct) {
  if (pct < 10) return "aceptable";
  if (pct <= 30) return "condicional";
  return "no aceptable";
}

export function resolucionAparente(valores) {
  const unicos = [...new Set(valores.map((v) => Math.round(v * 1e9) / 1e9))].sort((a, b) => a - b);
  let minimo = Infinity;
  for (let i = 1; i < unicos.length; i++) {
    const paso = unicos[i] - unicos[i - 1];
    if (paso > 1e-9 && paso < minimo) minimo = paso;
  }
  return Number.isFinite(minimo) ? Number(minimo.toPrecision(6)) : 0;
}

const NIVELES = ["aceptable", "condicional", "no aceptable"];
const fmt = (x) => x.toFixed(1);

export function dictaminar(pctEstudio, pctTol, n, resolucion = null, tolerancia = null) {
  const razones = [];
  const proceso = clasificar(pctEstudio);
  razones.push(`Para control del proceso, el %GRR es ${fmt(pctEstudio)} % de la variación del estudio: ${proceso}.`);
  let producto = null;
  if (pctTol != null) {
    producto = clasificar(pctTol);
    razones.push(`Para control del producto, el %GRR es ${fmt(pctTol)} % de la tolerancia: ${producto}.`);
  }
  const ndcOk = n >= 5;
  const categorias = n === 1 ? "1 categoría" : `${n} categorías`;
  razones.push(`Distingue ${categorias} de piezas${ndcOk ? " (el mínimo es 5)." : "; se necesitan al menos 5."}`);
  let resolucionOk = null;
  if (resolucion && tolerancia) {
    resolucionOk = resolucion <= tolerancia / 10 + 1e-12;
    razones.push(`Resolución de ${resolucion}: ${resolucionOk ? "cumple" : "no cumple"} la regla de 1/10 de la tolerancia (${Number((tolerancia / 10).toPrecision(6))}).`);
  }
  const niveles = [proceso];
  if (producto) niveles.push(producto);
  if (!ndcOk || resolucionOk === false) niveles.push("no aceptable");
  const nivel = niveles.reduce((a, b) => (NIVELES.indexOf(b) > NIVELES.indexOf(a) ? b : a));
  return { nivel, para_proceso: proceso, para_producto: producto, ndc_suficiente: ndcOk, resolucion_suficiente: resolucionOk, razones };
}

/** Análisis completo con la misma forma que pipeline.resumen_grr de Python. */
export function analizar(estudio, tolerancia = null) {
  const a = anova(estudio, tolerancia);
  const x = xbarR(estudio, tolerancia);
  const resolucion = resolucionAparente(estudio.y.flat(2));
  return {
    diseno: { piezas: estudio.piezas, operadores: estudio.operadores, replicas: estudio.replicas, tolerancia, resolucion },
    anova: a,
    xbar_r: x.aviso ? null : x,
    aviso_xbar_r: x.aviso ?? null,
    dictamen: dictaminar(a.pct_grr, a.pct_grr_tolerancia, a.ndc, resolucion, tolerancia),
    graficas: {
      media_operador_pieza: estudio.y.map((filas) => filas[0].map((_, j) => media(filas.map((f) => f[j])))),
      rango_operador_pieza: estudio.y.map((filas) => filas[0].map((_, j) => rango(filas.map((f) => f[j])))),
      mediciones: estudio.y,
    },
  };
}

/** Cp que se vería con un sistema de medición de cierto %GRR (contra el proceso). */
export const cpObservado = (cpProceso, pctGrr) => cpProceso * Math.sqrt(1 - (pctGrr / 100) ** 2);
