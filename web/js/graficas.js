// Gráficas SVG sin dependencias. Cada función recibe un contenedor y datos ya
// calculados; ninguna hace estadística, solo dibuja.

const NS = "http://www.w3.org/2000/svg";
export const COLORES_OPERADOR = ["var(--op-1)", "var(--op-2)", "var(--op-3)", "#2f7a4e", "#8a3b56", "#5b6b2e"];
const reducido = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function el(tag, attrs = {}, hijos = []) {
  const nodo = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) nodo.setAttribute(k, v);
  for (const h of [].concat(hijos)) nodo.append(h);
  return nodo;
}

const texto = (x, y, contenido, attrs = {}) => el("text", { x, y, class: "svg-texto", ...attrs }, contenido);

function lienzo(contenedor, ancho, alto, etiqueta) {
  const svg = el("svg", { viewBox: `0 0 ${ancho} ${alto}`, role: "img", "aria-label": etiqueta });
  contenedor.replaceChildren(svg);
  return svg;
}

export const escala = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);

export function marcas(min, max, n = 5) {
  const paso0 = (max - min) / n;
  const mag = 10 ** Math.floor(Math.log10(paso0));
  const paso = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((p) => p >= paso0) ?? 10 * mag;
  const lista = [];
  for (let v = Math.ceil(min / paso) * paso; v <= max + paso * 1e-9; v += paso) lista.push(Number(v.toFixed(10)));
  return { lista, decimales: Math.max(0, -Math.floor(Math.log10(paso) + 1e-9)) };
}

function ejeY(svg, y, min, max, x0, x1, n = 5, formato) {
  const { lista, decimales } = marcas(min, max, n);
  const g = el("g", { class: "eje" });
  for (const v of lista) {
    g.append(el("line", { x1: x0, x2: x1, y1: y(v), y2: y(v), stroke: "var(--linea)", "stroke-width": 1 }));
    g.append(texto(x0 - 6, y(v) + 4, formato ? formato(v) : v.toFixed(decimales), { "text-anchor": "end" }));
  }
  svg.append(g);
}

function lineaRef(svg, x0, x1, yv, etiqueta, color = "var(--tinta)", guiones = "5 4") {
  svg.append(el("line", { x1: x0, x2: x1, y1: yv, y2: yv, stroke: color, "stroke-width": 1.2, "stroke-dasharray": guiones }));
  if (etiqueta) svg.append(texto(x1 + 4, yv + 4, etiqueta, { fill: color }));
}

// ------------------------------------------------------------------ portada

/**
 * La regla de la portada: una fila por instrumento con el histograma de las
 * mismas piezas, sobre una escala con marcas de milímetro y los límites.
 */
export function regla(contenedor, filas, espec) {
  const W = 1000, izq = 20, der = 830, filaAlto = 128, arriba = 46;
  const H = arriba + filas.length * filaAlto + 6;
  const svg = lienzo(contenedor, W, H, "Histogramas de las mismas piezas medidas con cada instrumento");
  const min = espec.lie - 0.01, max = espec.lse + 0.01;
  const x = escala(min, max, izq, der);

  // Escala grabada: marcas cada 0.002 mm, medianas cada 0.01 y números cada 0.01.
  const regla = el("g", { class: "eje" });
  regla.append(el("line", { x1: izq, x2: der, y1: arriba, y2: arriba, class: "marca-regla" }));
  for (let i = 0; i <= Math.round((max - min) / 0.002); i++) {
    const v = min + i * 0.002;
    const mayor = Math.abs((v * 1000) % 10) < 1e-6 || Math.abs((v * 1000) % 10 - 10) < 1e-6;
    regla.append(el("line", { x1: x(v), x2: x(v), y1: arriba, y2: arriba - (mayor ? 12 : 5), class: "marca-regla", "stroke-width": mayor ? 1.4 : 0.8 }));
    if (mayor) regla.append(texto(x(v), arriba - 18, v.toFixed(2), { "text-anchor": "middle", "font-weight": Math.abs(v - espec.nominal) < 1e-6 ? 600 : 400 }));
  }
  svg.append(regla);

  // Fuera de especificación: sombreado a ambos lados.
  const fondo = arriba + filas.length * filaAlto;
  for (const [a, b] of [[min, espec.lie], [espec.lse, max]]) {
    svg.append(el("rect", { x: x(a), y: arriba, width: x(b) - x(a), height: fondo - arriba, fill: "var(--no-conforme)", opacity: 0.07 }));
  }
  for (const [v, nombre] of [[espec.lie, "LIE"], [espec.lse, "LSE"]]) {
    svg.append(el("line", { x1: x(v), x2: x(v), y1: arriba, y2: fondo, stroke: "var(--no-conforme)", "stroke-width": 1.5 }));
    svg.append(texto(x(v) + (nombre === "LIE" ? -6 : 6), arriba + 16, nombre, { "text-anchor": nombre === "LIE" ? "end" : "start", fill: "var(--no-conforme)", "font-weight": 600 }));
  }

  const ancho = 0.002;
  const conteos = filas.map((f) => {
    const m = new Map();
    f.valores.forEach((v) => { const k = Math.round(v / ancho); m.set(k, (m.get(k) ?? 0) + 1); });
    return m;
  });
  const maxConteo = Math.max(...conteos.flatMap((m) => [...m.values()]));
  const barras = [];

  filas.forEach((f, i) => {
    const base = arriba + (i + 1) * filaAlto - 14;
    const alto = filaAlto - 40;
    const h = (c) => (c / maxConteo) * alto;
    svg.append(texto(x(espec.lie) + 8, base - alto - 8, f.nombre, { class: "svg-titulo halo" }));
    svg.append(el("line", { x1: izq, x2: der, y1: base, y2: base, stroke: "var(--linea)" }));
    for (const [k, c] of conteos[i]) {
      const v = k * ancho;
      const r = el("rect", { x: x(v - ancho / 2) + 0.6, width: x(ancho) - x(0) - 1.2, y: base - h(c), height: h(c), fill: f.color, class: "punto-caida" });
      r.style.transformOrigin = `0 ${base}px`;
      barras.push(r);
      svg.append(r);
    }
    // Curva normal con la media y la σ dentro de subgrupos que usa el Cpk.
    const pts = [];
    for (let v = min; v <= max; v += (max - min) / 160) {
      const z = (v - f.media) / f.sigma;
      const dens = Math.exp(-0.5 * z * z) / (f.sigma * Math.sqrt(2 * Math.PI));
      pts.push(`${x(v).toFixed(1)},${(base - (dens * f.valores.length * ancho / maxConteo) * alto).toFixed(1)}`);
    }
    svg.append(el("polyline", { points: pts.join(" "), fill: "none", stroke: "var(--tinta)", "stroke-width": 1.4 }));

    const cumple = f.cpk >= 1.33;
    svg.append(texto(der + 30, base - alto + 14, "Cpk", { class: "svg-texto" }));
    svg.append(texto(der + 30, base - alto + 50, f.cpk.toFixed(2), { class: "svg-cifra", fill: cumple ? "var(--conforme)" : "var(--no-conforme)" }));
    svg.append(texto(der + 30, base - alto + 72, cumple ? "cumple 1.33" : "no cumple 1.33", { class: "svg-texto" }));
  });

  // Único movimiento automático de la página: las barras crecen una vez al cargar.
  if (!reducido()) {
    barras.forEach((b) => { b.style.transform = "scaleY(0)"; });
    requestAnimationFrame(() => requestAnimationFrame(() => barras.forEach((b, i) => {
      b.style.transitionDelay = `${(i % 40) * 12}ms`;
      b.style.transform = "scaleY(1)";
    })));
  }
}

// ------------------------------------------------------------------ componentes

export function componentes(contenedor, filas, conTolerancia) {
  const series = [
    { clave: "pct_contribucion", nombre: "% contribución (varianza)", color: "var(--acero-claro)" },
    { clave: "pct_variacion_estudio", nombre: "% variación del estudio", color: "var(--acero)" },
  ];
  if (conTolerancia) series.push({ clave: "pct_tolerancia", nombre: "% tolerancia", color: "var(--tinta)" });
  const usar = ["grr", "repetibilidad", "reproducibilidad", "pieza"];
  const nombres = { grr: "Gage R&R", repetibilidad: "Repetibilidad", reproducibilidad: "Reproducibilidad", pieza: "Pieza a pieza" };
  const datos = usar.map((k) => filas.find((f) => (f.clave ?? claveDe(f.componente)) === k));
  const W = 640, izq = 120, der = 600, arriba = 10, grupo = 20 + series.length * 14;
  const H = arriba + datos.length * grupo + 34;
  const svg = lienzo(contenedor, W, H, "Componentes de variación");
  const maxV = Math.max(100, ...datos.flatMap((d) => series.map((s) => d[s.clave] ?? 0)));
  const x = escala(0, maxV, izq, der);
  const fondo = arriba + datos.length * grupo;
  for (const [v, txt] of [[10, "10 %"], [30, "30 %"]]) {
    svg.append(el("line", { x1: x(v), x2: x(v), y1: arriba - 4, y2: fondo, stroke: v === 10 ? "var(--conforme)" : "var(--no-conforme)", "stroke-dasharray": "4 3" }));
    svg.append(texto(x(v), fondo + 16, txt, { "text-anchor": "middle" }));
  }
  svg.append(texto(x(100), fondo + 16, "100 %", { "text-anchor": "middle" }));
  datos.forEach((d, i) => {
    const y0 = arriba + i * grupo;
    svg.append(texto(izq - 10, y0 + grupo / 2 + 2, nombres[usar[i]], { "text-anchor": "end", fill: "var(--tinta)", "font-weight": usar[i] === "grr" ? 600 : 400 }));
    series.forEach((s, j) => {
      const v = d[s.clave] ?? 0;
      const y = y0 + 8 + j * 14;
      svg.append(el("rect", { x: izq, y, width: Math.max(0, x(v) - izq), height: 11, fill: s.color }, el("title", {}, `${s.nombre}: ${v.toFixed(1)} %`)));
      svg.append(texto(x(v) + 4, y + 9.5, `${v.toFixed(1)}`, { "font-size": 11 }));
    });
  });
  svg.append(el("line", { x1: izq, x2: izq, y1: arriba - 4, y2: fondo, stroke: "var(--tinta)" }));
  return series;
}

const claveDe = (nombre) => ({
  "Gage R&R total": "grr", "Repetibilidad (EV)": "repetibilidad", "Reproducibilidad (AV)": "reproducibilidad",
  Operador: "operador", "Operador × pieza": "interaccion", "Pieza a pieza (PV)": "pieza", "Variación total (TV)": "total",
}[nombre]);

// ------------------------------------------------------------------ cartas por operador

function panelesPorOperador(contenedor, valores, operadores, piezas, lineas, etiqueta, decimales) {
  const W = 640, H = 240, izq = 58, der = 590, arriba = 16, abajo = 200;
  const svg = lienzo(contenedor, W, H, etiqueta);
  const planos = valores.flat();
  const refs = lineas.map((l) => l.valor);
  let min = Math.min(...planos, ...refs), max = Math.max(...planos, ...refs);
  const holgura = (max - min) * 0.08 || 0.001;
  min -= holgura; max += holgura;
  const y = escala(min, max, abajo, arriba);
  ejeY(svg, y, min, max, izq, der, 5, (v) => v.toFixed(decimales));
  const anchoPanel = (der - izq) / operadores.length;
  operadores.forEach((op, i) => {
    const x0 = izq + i * anchoPanel;
    const x = escala(0, piezas.length - 1, x0 + 12, x0 + anchoPanel - 12);
    if (i > 0) svg.append(el("line", { x1: x0, x2: x0, y1: arriba, y2: abajo, stroke: "var(--tinta-suave)", "stroke-width": 0.8 }));
    svg.append(texto(x0 + anchoPanel / 2, abajo + 32, op, { "text-anchor": "middle", fill: "var(--tinta)", "font-weight": 600 }));
    const color = COLORES_OPERADOR[i % COLORES_OPERADOR.length];
    svg.append(el("polyline", { points: valores[i].map((v, j) => `${x(j)},${y(v)}`).join(" "), fill: "none", stroke: color, "stroke-width": 1.4 }));
    valores[i].forEach((v, j) => {
      const fuera = lineas.some((l) => (l.tipo === "lcs" && v > l.valor) || (l.tipo === "lci" && v < l.valor));
      svg.append(el("circle", { cx: x(j), cy: y(v), r: fuera ? 4.2 : 3.2, fill: fuera ? "var(--no-conforme)" : color },
        el("title", {}, `${op}, pieza ${piezas[j]}: ${v.toFixed(decimales + 1)}`)));
      svg.append(texto(x(j), abajo + 14, piezas[j], { "text-anchor": "middle", "font-size": 10 }));
    });
  });
  for (const l of lineas) lineaRef(svg, izq, der, y(l.valor), l.nombre, l.color ?? "var(--tinta)", l.tipo === "centro" ? null : "5 4");
}

export function cartaR(contenedor, resumen) {
  const { rango_operador_pieza: rangos } = resumen.graficas;
  const { operadores, piezas, replicas } = resumen.diseno;
  const rBarra = rangos.flat().reduce((a, b) => a + b, 0) / rangos.flat().length;
  const d4 = { 2: 3.267, 3: 2.574, 4: 2.282, 5: 2.114 }[replicas] ?? 2;
  const dec = decimalesPara(resumen);
  panelesPorOperador(contenedor, rangos, operadores, piezas, [
    { valor: rBarra, nombre: "R̄", tipo: "centro" },
    { valor: d4 * rBarra, nombre: "LCS", tipo: "lcs", color: "var(--no-conforme)" },
  ], "Carta de rangos por operador", dec);
}

export function cartaX(contenedor, resumen) {
  const { media_operador_pieza: medias, rango_operador_pieza: rangos } = resumen.graficas;
  const { operadores, piezas, replicas } = resumen.diseno;
  const rBarra = rangos.flat().reduce((a, b) => a + b, 0) / rangos.flat().length;
  const centro = medias.flat().reduce((a, b) => a + b, 0) / medias.flat().length;
  const a2 = { 2: 1.88, 3: 1.023, 4: 0.729, 5: 0.577 }[replicas] ?? 1;
  const dec = decimalesPara(resumen);
  panelesPorOperador(contenedor, medias, operadores, piezas, [
    { valor: centro, nombre: "X̿", tipo: "centro" },
    { valor: centro + a2 * rBarra, nombre: "LCS", tipo: "lcs-x", color: "var(--no-conforme)" },
    { valor: centro - a2 * rBarra, nombre: "LCI", tipo: "lci-x", color: "var(--no-conforme)" },
  ], "Carta de medias por operador", dec);
  const fuera = medias.flat().filter((v) => Math.abs(v - centro) > a2 * rBarra).length;
  return { fuera, total: medias.flat().length };
}

export function porPieza(contenedor, resumen) {
  const { mediciones } = resumen.graficas;
  const { operadores, piezas } = resumen.diseno;
  const W = 640, H = 240, izq = 58, der = 600, arriba = 16, abajo = 205;
  const svg = lienzo(contenedor, W, H, "Mediciones por pieza");
  const planos = mediciones.flat(2);
  const min = Math.min(...planos), max = Math.max(...planos);
  const h = (max - min) * 0.08 || 0.001;
  const y = escala(min - h, max + h, abajo, arriba);
  ejeY(svg, y, min - h, max + h, izq, der, 5, (v) => v.toFixed(decimalesPara(resumen)));
  const x = escala(-0.5, piezas.length - 0.5, izq, der);
  const medias = [];
  piezas.forEach((p, j) => {
    const valores = [];
    operadores.forEach((op, i) => mediciones[i].forEach((fila) => valores.push([fila[j], i])));
    valores.forEach(([v, i], k) => svg.append(el("circle", {
      cx: x(j) + ((k % 3) - 1) * 4 + (i - (operadores.length - 1) / 2) * 9, cy: y(v), r: 2.6,
      fill: COLORES_OPERADOR[i % COLORES_OPERADOR.length], opacity: 0.8,
    })));
    medias.push(valores.reduce((a, [v]) => a + v, 0) / valores.length);
    svg.append(texto(x(j), abajo + 16, p, { "text-anchor": "middle", "font-size": 10 }));
  });
  svg.append(el("polyline", { points: medias.map((m, j) => `${x(j)},${y(m)}`).join(" "), fill: "none", stroke: "var(--tinta)", "stroke-width": 1.6 }));
  svg.append(texto(der, abajo + 32, "pieza", { "text-anchor": "end" }));
}

export function interaccion(contenedor, resumen) {
  const { media_operador_pieza: medias } = resumen.graficas;
  const { operadores, piezas } = resumen.diseno;
  const W = 640, H = 240, izq = 58, der = 600, arriba = 16, abajo = 205;
  const svg = lienzo(contenedor, W, H, "Interacción operador por pieza");
  const planos = medias.flat();
  const min = Math.min(...planos), max = Math.max(...planos);
  const h = (max - min) * 0.08 || 0.001;
  const y = escala(min - h, max + h, abajo, arriba);
  ejeY(svg, y, min - h, max + h, izq, der, 5, (v) => v.toFixed(decimalesPara(resumen)));
  const x = escala(0, piezas.length - 1, izq + 14, der - 14);
  medias.forEach((fila, i) => {
    const color = COLORES_OPERADOR[i % COLORES_OPERADOR.length];
    svg.append(el("polyline", { points: fila.map((v, j) => `${x(j)},${y(v)}`).join(" "), fill: "none", stroke: color, "stroke-width": 1.6 }));
    fila.forEach((v, j) => svg.append(el("circle", { cx: x(j), cy: y(v), r: 3, fill: color }, el("title", {}, `${operadores[i]}, pieza ${piezas[j]}: ${v.toFixed(4)}`))));
  });
  piezas.forEach((p, j) => svg.append(texto(x(j), abajo + 16, p, { "text-anchor": "middle", "font-size": 10 })));
  svg.append(texto(der, abajo + 32, "pieza", { "text-anchor": "end" }));
}

export function leyendaOperadores(operadores) {
  const div = document.createElement("div");
  div.className = "leyenda";
  operadores.forEach((op, i) => {
    const s = document.createElement("span");
    const marca = document.createElement("i");
    marca.style.background = COLORES_OPERADOR[i % COLORES_OPERADOR.length];
    s.append(marca, op);
    div.append(s);
  });
  return div;
}

function decimalesPara(resumen) {
  const res = resumen.diseno.resolucion;
  return res > 0 ? Math.min(6, Math.max(2, Math.ceil(-Math.log10(res)) + 1)) : 4;
}

// ------------------------------------------------------------------ linealidad

export function linealidad(contenedor, lin) {
  const W = 680, H = 360, izq = 70, der = 650, arriba = 20, abajo = 310;
  const svg = lienzo(contenedor, W, H, "Sesgo contra valor de referencia, con la recta ajustada y su banda de confianza");
  const xs = lin.banda.x;
  const ys = [...lin.puntos.map((p) => p.sesgo), ...lin.banda.inferior, ...lin.banda.superior, 0];
  const min = Math.min(...ys), max = Math.max(...ys);
  const h = (max - min) * 0.1;
  const y = escala(min - h, max + h, abajo, arriba);
  const x = escala(xs[0] - 0.008, xs[xs.length - 1] + 0.008, izq, der);
  ejeY(svg, y, min - h, max + h, izq, der, 6, (v) => v.toFixed(4));
  const banda = lin.banda.x.map((v, i) => `${x(v)},${y(lin.banda.superior[i])}`)
    .concat(lin.banda.x.slice().reverse().map((v, i, arr) => `${x(v)},${y(lin.banda.inferior[arr.length - 1 - i])}`));
  svg.append(el("polygon", { points: banda.join(" "), fill: "var(--acero-claro)", opacity: 0.45 }));
  svg.append(el("polyline", { points: lin.banda.x.map((v, i) => `${x(v)},${y(lin.banda.ajuste[i])}`).join(" "), fill: "none", stroke: "var(--acero)", "stroke-width": 2 }));
  svg.append(el("line", { x1: izq, x2: der, y1: y(0), y2: y(0), stroke: "var(--tinta)", "stroke-width": 1.4 }));
  svg.append(texto(der, y(0) - 6, "sesgo = 0", { "text-anchor": "end", fill: "var(--tinta)" }));
  const conteo = new Map();
  lin.puntos.forEach((p) => {
    const k = `${p.referencia}|${p.sesgo.toFixed(6)}`;
    const n = conteo.get(k) ?? 0;
    conteo.set(k, n + 1);
    svg.append(el("circle", { cx: x(p.referencia) + (n % 2 ? 1 : -1) * Math.ceil(n / 2) * 5, cy: y(p.sesgo), r: 3, fill: "var(--tinta)", opacity: 0.75 }));
  });
  lin.por_referencia.forEach((r) => {
    svg.append(el("rect", { x: x(r.referencia) - 9, y: y(r.sesgo) - 1.5, width: 18, height: 3, fill: "var(--no-conforme)" }));
    svg.append(texto(x(r.referencia), abajo + 22, r.referencia.toFixed(3), { "text-anchor": "middle" }));
  });
  svg.append(texto(der, abajo + 42, "valor de referencia del bloque patrón (mm)", { "text-anchor": "end" }));
  svg.append(texto(16, arriba + 4, "sesgo (mm)", { transform: `rotate(-90 16 ${arriba + 4})`, "text-anchor": "end" }));
}

// ------------------------------------------------------------------ simulador de Cp

export function curvaCp(contenedor, cpReal, grr) {
  const W = 560, H = 230, izq = 48, der = 540, arriba = 14, abajo = 190;
  const svg = lienzo(contenedor, W, H, "Cp observado según el %GRR del instrumento");
  const cpObs = (g) => cpReal * Math.sqrt(1 - (g / 100) ** 2);
  const max = Math.max(2, cpReal * 1.05);
  const y = escala(0, max, abajo, arriba);
  const x = escala(0, 100, izq, der);
  ejeY(svg, y, 0, max, izq, der, 4, (v) => v.toFixed(1));
  [0, 10, 30, 50, 70, 90].forEach((g) => svg.append(texto(x(g), abajo + 16, `${g} %`, { "text-anchor": "middle" })));
  svg.append(el("rect", { x: x(10), y: arriba, width: x(30) - x(10), height: abajo - arriba, fill: "var(--condicional)", opacity: 0.12 }));
  svg.append(el("rect", { x: x(30), y: arriba, width: x(100) - x(30), height: abajo - arriba, fill: "var(--no-conforme)", opacity: 0.07 }));
  lineaRef(svg, izq, der, y(1.33), null, "var(--no-conforme)");
  svg.append(texto(izq + 4, y(1.33) - 5, "1.33", { fill: "var(--no-conforme)" }));
  const pts = [];
  for (let g = 0; g <= 99; g += 1) pts.push(`${x(g)},${y(cpObs(g))}`);
  svg.append(el("polyline", { points: pts.join(" "), fill: "none", stroke: "var(--acero)", "stroke-width": 2.2 }));
  svg.append(el("line", { x1: x(grr), x2: x(grr), y1: y(cpObs(grr)), y2: abajo, stroke: "var(--tinta)", "stroke-dasharray": "3 3" }));
  svg.append(el("circle", { cx: x(grr), cy: y(cpObs(grr)), r: 5, fill: cpObs(grr) >= 1.33 ? "var(--conforme)" : "var(--no-conforme)", stroke: "#fff", "stroke-width": 1.5 }));
  svg.append(texto(der, abajo + 34, "%GRR contra la variación del proceso", { "text-anchor": "end" }));
}
