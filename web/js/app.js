import * as g from "./graficas.js";
import { analizar, cpObservado, EstudioInvalido, leerCsv } from "./msa.js";

const $ = (sel, raiz = document) => raiz.querySelector(sel);
const f = (v, d = 2) => (v == null || Number.isNaN(v) ? "—" : Number(v).toFixed(d));

function nodo(tag, props = {}, hijos = []) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else n.setAttribute(k, v);
  }
  for (const h of [].concat(hijos)) if (h != null) n.append(h);
  return n;
}

// ------------------------------------------------------------------ estudio (caso y propio)

function renderEstudio(contenedor, resumen, nombre) {
  const a = resumen.anova;
  const d = resumen.dictamen;
  const conTol = resumen.diseno.tolerancia != null;

  const etiqueta = nodo("div", { class: "etiqueta", "data-nivel": d.nivel }, [
    nodo("p", { class: "etiqueta__instrumento", text: nombre }),
    nodo("p", { class: "etiqueta__nivel", text: d.nivel }),
    nodo("ul", {}, d.razones.map((r) => nodo("li", { text: r }))),
  ]);

  const cifra = (titulo, valor, nota) => nodo("div", {}, [nodo("dt", { text: titulo }), nodo("dd", {}, [valor, nota ? nodo("small", { text: nota }) : null])]);
  const cifras = nodo("dl", { class: "cifras" }, [
    conTol ? cifra("%GRR contra la tolerancia", `${f(a.pct_grr_tolerancia, 1)} %`, "para aceptar o rechazar piezas") : null,
    cifra("%GRR contra la variación del estudio", `${f(a.pct_grr, 1)} %`, "para SPC y Cpk"),
    cifra("Categorías distintas (ndc)", String(a.ndc), "mínimo 5"),
    cifra("Interacción operador × pieza", `p = ${f(a.p_interaccion, 3)}`, a.interaccion_agrupada ? "no significativa: se agrupa" : "significativa: se conserva"),
  ]);

  const graficaComp = nodo("figure", { class: "grafica" });
  const lienzoComp = nodo("div");
  graficaComp.append(nodo("h3", { text: "Componentes de variación" }));
  const series = g.componentes(lienzoComp, a.componentes, conTol);
  graficaComp.append(
    nodo("div", { class: "leyenda" }, series.map((s) => {
      const i = nodo("i"); i.style.background = s.color;
      return nodo("span", {}, [i, s.nombre]);
    })),
    lienzoComp,
    nodo("figcaption", { text: "Las líneas punteadas son los límites de AIAG: menos de 10 % es aceptable y más de 30 % no lo es." }),
  );

  const cabeza = nodo("div", { class: "estudio__cabeza" }, [etiqueta, nodo("div", {}, [cifras, graficaComp])]);

  const figura = (titulo, dibujar, pie) => {
    const lienzo = nodo("div");
    const fig = nodo("figure", { class: "grafica" }, [nodo("h3", { text: titulo }), g.leyendaOperadores(resumen.diseno.operadores), lienzo]);
    const extra = dibujar(lienzo);
    const textoPie = typeof pie === "function" ? pie(extra) : pie;
    if (textoPie) fig.append(nodo("figcaption", { text: textoPie }));
    return fig;
  };
  const graficas = nodo("div", { class: "graficas" }, [
    figura("Carta R por operador", (l) => g.cartaR(l, resumen),
      "Repetibilidad: cada punto es el rango de las réplicas de una pieza. Los puntos sobre el LCS son lecturas que hay que revisar."),
    figura("Carta X̄ por operador", (l) => g.cartaX(l, resumen),
      ({ fuera, total }) => `Aquí, a diferencia del SPC, se quiere ver puntos fuera de los límites: significa que el instrumento distingue una pieza de otra. ${fuera} de ${total} medias caen fuera.`),
    figura("Mediciones por pieza", (l) => g.porPieza(l, resumen),
      "Todas las lecturas de cada pieza. La línea une los promedios; la dispersión vertical en cada pieza es el error de medición."),
    figura("Interacción operador × pieza", (l) => g.interaccion(l, resumen),
      "Si las líneas son paralelas, cada operador lee igual todas las piezas. Si se cruzan, el error depende de la pieza."),
  ]);

  const detalle = nodo("details", { class: "detalle" }, [
    nodo("summary", { text: "Tablas: ANOVA, componentes y método X̄-R" }),
    tablaAnova(a), tablaComponentes(a.componentes, conTol), tablaXR(resumen),
  ]);
  contenedor.replaceChildren(cabeza, graficas, detalle);
}

function tabla(encabezados, filas, clases = {}) {
  const t = nodo("table", { class: "tabla" });
  t.append(nodo("thead", {}, nodo("tr", {}, encabezados.map((e) => nodo("th", { scope: "col", text: e })))));
  t.append(nodo("tbody", {}, filas.map((fila, i) => nodo("tr", { class: clases[i] ?? "" }, fila.map((c) => nodo("td", { text: c }))))));
  return nodo("div", { class: "tabla-desliza" }, t);
}

const tablaAnova = (a) => {
  const sig = (v) => (v == null ? "" : v < 1e-4 ? "< 0.0001" : f(v, 4));
  return nodo("div", {}, [
    nodo("h3", { text: a.interaccion_agrupada ? "ANOVA sin interacción (agrupada con la repetibilidad)" : "ANOVA con interacción" }),
    tabla(["Fuente", "gl", "SC", "CM", "F", "p"],
      a.tabla.map((r) => [r.fuente, String(r.gl), r.sc.toExponential(4), r.cm.toExponential(4), r.f == null ? "" : f(r.f, 3), sig(r.p)])),
  ]);
};

const tablaComponentes = (comps, conTol) => nodo("div", {}, [
  nodo("h3", { text: "Componentes de variación" }),
  tabla(["Componente", "Varianza", "% contrib.", "Desv. est.", "6σ", "% var. estudio"].concat(conTol ? ["% tolerancia"] : []),
    comps.map((c) => [c.componente, c.varianza.toExponential(4), f(c.pct_contribucion), c.desv_est.toPrecision(4), c.variacion_estudio.toPrecision(4), f(c.pct_variacion_estudio)].concat(conTol ? [f(c.pct_tolerancia)] : [])),
    { 0: "destacada" }),
]);

function tablaXR(resumen) {
  const x = resumen.xbar_r;
  if (!x) return nodo("p", { class: "aviso", text: resumen.aviso_xbar_r });
  const conTol = x.pct_tolerancia != null;
  const filas = [["EV (repetibilidad)", "repetibilidad", x.ev], ["AV (reproducibilidad)", "reproducibilidad", x.av], ["GRR", "grr", x.grr], ["PV (pieza a pieza)", "pieza", x.pv], ["TV (total)", "total", x.tv]];
  return nodo("div", {}, [
    nodo("h3", { text: "Método X̄-R de AIAG" }),
    tabla(["Componente", "σ", "% var. estudio"].concat(conTol ? ["% tolerancia"] : []),
      filas.map(([n, k, s]) => [n, s.toPrecision(4), f(x.pct_variacion_estudio[k])].concat(conTol ? [f(x.pct_tolerancia[k])] : [])), { 2: "destacada" }),
    nodo("p", { class: "aviso", text: `R̄ = ${x.rango_promedio.toPrecision(4)}, LCS de la carta R = ${x.lcs_rango.toPrecision(4)}, ndc = ${x.ndc}. ${x.rangos_fuera.length ? `Rangos fuera de control: ${x.rangos_fuera.map((r) => `${r.operador} en la pieza ${r.pieza}`).join(", ")}.` : "Ningún rango fuera de control."} X̄-R no separa la interacción, por eso puede diferir un poco del ANOVA.` }),
  ]);
}

// ------------------------------------------------------------------ secciones del caso

function pestañas(caso) {
  const botones = [...document.querySelectorAll('[role="tab"]')];
  const panel = $("#panel-gage");
  const mostrar = (boton) => {
    botones.forEach((b) => { const activo = b === boton; b.setAttribute("aria-selected", activo); b.tabIndex = activo ? 0 : -1; });
    panel.setAttribute("aria-labelledby", boton.id);
    const inst = caso.instrumentos[boton.dataset.instrumento];
    renderEstudio(panel, inst, inst.nombre);
  };
  botones.forEach((b, i) => {
    b.addEventListener("click", () => mostrar(b));
    b.addEventListener("keydown", (e) => {
      if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
      const otro = botones[(i + (e.key === "ArrowRight" ? 1 : -1) + botones.length) % botones.length];
      otro.focus(); mostrar(otro);
    });
  });
  mostrar(botones[0]);
}

function seccionCpk(caso) {
  const { calibrador: cal, micrometro: mic } = caso.capacidad;
  const filas = [["calibrador", cal], ["micrometro", mic]].map(([k, c]) => [
    caso.instrumentos[k].nombre, `${f(c.pct_grr_proceso, 1)} %`, f(c.cp), f(c.cpk), c.cp_sin_error ? f(c.cp_sin_error) : "—",
  ]);
  $("#tabla-cpk").replaceChildren(
    tabla(["Instrumento", "%GRR contra el proceso", "Cp", "Cpk", "Cp sin error de medición"], filas),
    nodo("p", { class: "cpk__nota", text: `Al quitar la varianza del calibrador, su Cp estimado (${f(cal.cp_sin_error)}) queda cerca del que da el micrómetro (${f(mic.cp)}). El proceso era capaz; lo que no cumplía era el sistema de medición. La acción correcta es cambiar el instrumento del plan de control, no ajustar la línea.` }),
  );
  $("#cpk-cal").textContent = f(cal.cpk);

  const cp = $("#sim-cp"), grr = $("#sim-grr");
  // Arranca con el caso del calibrador: Cp real estimado y su %GRR contra el proceso.
  cp.value = f(cal.cp_sin_error);
  grr.value = Math.round(cal.pct_grr_proceso);
  const actualizar = () => {
    const real = Math.min(3, Math.max(0.5, Number(cp.value) || 1.67));
    const pct = Number(grr.value);
    $("#sim-grr-valor").textContent = pct;
    $("#sim-resultado").textContent = f(cpObservado(real, pct));
    g.curvaCp($("#sim-grafica"), real, pct);
  };
  cp.addEventListener("input", actualizar);
  grr.addEventListener("input", actualizar);
  actualizar();
}

function seccionLinealidad(caso) {
  const lin = caso.linealidad, s = caso.sesgo;
  g.linealidad($("#grafica-lin"), lin);
  const sesgoUm = (s.sesgo * 1000).toFixed(1);
  $("#texto-lin").replaceChildren(
    nodo("div", { class: "etiqueta", "data-nivel": lin.aceptable ? "aceptable" : "no aceptable" }, [
      nodo("p", { class: "etiqueta__instrumento", text: "Linealidad del micrómetro" }),
      nodo("p", { class: "etiqueta__nivel", text: lin.aceptable ? "Lineal" : "No lineal" }),
      nodo("ul", {}, [
        nodo("li", { text: `Pendiente ${lin.pendiente.toFixed(4)} (t = ${f(lin.t_pendiente)}, crítico ±${f(lin.t_critico)}).` }),
        nodo("li", { text: `La línea de sesgo cero ${lin.aceptable ? "cabe completa" : "no cabe"} dentro de la banda de confianza del 95 %.` }),
      ]),
    ]),
    nodo("p", { text: `En 25.000 mm el micrómetro lee ${sesgoUm} µm de más (t = ${f(s.t)}, p = ${f(s.p, 3)}). Es estadísticamente significativo, pero equivale al ${f(s.pct_sesgo, 1)} % de la variación del proceso: no cambia ninguna decisión. Se registra y se corrige ajustando el cero en la siguiente calibración.` }),
    nodo("p", { class: "aviso", text: "Los rectángulos rojos son el sesgo promedio en cada bloque; los puntos, cada lectura." }),
  );
}

function seccionValidacion(caso) {
  const v = caso.validacion;
  if (v.excel) {
    $("#resumen-excel").textContent = `${v.excel.coinciden} de ${v.excel.medidas} medidas iguales en ${v.excel.version?.split(" (")[0] ?? "Excel"}, con una diferencia máxima de ${v.excel.diferencia_maxima.toExponential(1)}`;
  } else {
    $("#resumen-excel").hidden = true;
  }
  const t = $("#tabla-validacion");
  t.append(nodo("thead", {}, nodo("tr", {}, ["Medida", "Manual AIAG", "Python", "Excel", ""].map((e, i) => nodo("th", { scope: "col", class: i === 4 ? "izq" : "", text: e })))));
  const cuerpo = nodo("tbody");
  let grupo = null;
  for (const r of v.aiag) {
    if (r.estudio !== grupo) {
      grupo = r.estudio;
      const nota = v.aiag.find((x) => x.estudio === grupo && x.nota)?.nota;
      cuerpo.append(nodo("tr", { class: "grupo" }, nodo("th", { colspan: 5, scope: "colgroup" }, [grupo, nota ? nodo("span", { class: "nota", text: nota }) : null])));
    }
    const dec = r.decimales === 0 ? 0 : r.decimales + 2;
    cuerpo.append(nodo("tr", {}, [
      nodo("td", { text: r.medida }),
      nodo("td", { text: f(r.publicado, r.decimales) }),
      nodo("td", { text: f(r.python, dec) }),
      nodo("td", { text: r.excel == null ? "—" : f(r.excel, dec) }),
      nodo("td", { class: "izq" }, [
        nodo("span", { class: r.coincide ? "ok" : "falla", text: r.coincide ? "Coincide" : "Difiere" }),
      ]),
    ]));
  }
  t.append(cuerpo);
}

// ------------------------------------------------------------------ analiza tu estudio

function herramienta() {
  const form = $("#form-estudio"), area = $("#csv"), errores = $("#errores"), salida = $("#resultado-propio");
  $("#archivo").addEventListener("change", async (e) => {
    const archivo = e.target.files[0];
    if (archivo) area.value = await archivo.text();
  });
  $("#cargar-ejemplo").addEventListener("click", async () => {
    area.value = await (await fetch("datos/ejemplo_aiag.csv")).text();
    $("#tolerancia").value = "";
    area.focus();
  });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    errores.hidden = true;
    const tol = Number($("#tolerancia").value) > 0 ? Number($("#tolerancia").value) : null;
    try {
      if (!area.value.trim()) throw new EstudioInvalido(["pega los datos o sube un CSV"]);
      const resumen = analizar(leerCsv(area.value), tol);
      const { piezas, operadores, replicas } = resumen.diseno;
      renderEstudio(salida, resumen, `Tu estudio: ${piezas.length} piezas, ${operadores.length} operadores, ${replicas} réplicas`);
      salida.hidden = false;
      salida.scrollIntoView({ block: "start" });
    } catch (error) {
      salida.hidden = true;
      const problemas = error instanceof EstudioInvalido ? error.problemas : [error.message];
      errores.replaceChildren(nodo("strong", { text: "No se pudo analizar el estudio. Corrige esto y vuelve a intentar:" }), nodo("ul", {}, problemas.map((p) => nodo("li", { text: p }))));
      errores.hidden = false;
      errores.focus?.();
    }
  });
}

// ------------------------------------------------------------------ inicio

async function iniciar() {
  herramienta();
  const caso = await (await fetch("datos/caso.json")).json();
  const espec = caso.especificacion;
  const filas = ["calibrador", "micrometro"].map((k) => {
    const c = caso.capacidad[k];
    return {
      nombre: caso.instrumentos[k].nombre, valores: c.subgrupos.flat(), media: c.media, sigma: c.sigma_dentro, cpk: c.cpk,
      color: c.cpk >= 1.33 ? "var(--acero)" : "var(--no-conforme)",
    };
  });
  g.regla($("#regla"), filas, espec);
  pestañas(caso);
  seccionCpk(caso);
  seccionLinealidad(caso);
  seccionValidacion(caso);
}

iniciar().catch((error) => {
  console.error(error);
  $("#regla").textContent = "No se pudieron cargar los resultados del caso. Abre la página desde un servidor (python -m http.server) y no como archivo.";
});
