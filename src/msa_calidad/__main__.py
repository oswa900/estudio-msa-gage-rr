"""Línea de comandos: ``python -m msa_calidad <comando>``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from msa_calidad import caso, pipeline
from msa_calidad.datos import EstudioInvalido, leer_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="msa", description=__doc__)
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser(
        "grr", help="analiza un estudio Gage R&R en CSV (pieza, operador, replica, medicion)"
    )
    p.add_argument("csv", type=Path)
    p.add_argument("--tolerancia", type=float, help="LSE − LIE de la característica")

    sub.add_parser("generar", help="regenera los datos sintéticos del caso del buje")
    sub.add_parser("caso", help="analiza el caso y escribe resultados/ y web/datos/")
    args = parser.parse_args(argv)

    if args.comando == "grr":
        try:
            estudio = leer_csv(args.csv)
        except EstudioInvalido as error:
            print(error, file=sys.stderr)
            return 2
        imprimir(pipeline.resumen_grr(estudio, args.tolerancia))
    elif args.comando == "generar":
        for ruta in caso.generar(pipeline.RAIZ / "data" / "caso").values():
            print(f"escrito {ruta.relative_to(pipeline.RAIZ)}")
    elif args.comando == "caso":
        for ruta in pipeline.escribir_resultados(pipeline.resumen_caso()):
            print(f"escrito {ruta.relative_to(pipeline.RAIZ)}")
    return 0


def imprimir(resumen: dict) -> None:
    d = resumen["diseno"]
    a = resumen["anova"]
    print(
        f"Estudio: {len(d['piezas'])} piezas × {len(d['operadores'])} operadores × "
        f"{d['replicas']} réplicas"
    )
    agrupada = "agrupada con repetibilidad" if a["interaccion_agrupada"] else "en el modelo"
    print(f"Interacción operador × pieza: p = {a['p_interaccion']:.3f} ({agrupada})\n")
    encabezado = f"{'Componente':<24}{'%Contrib':>10}{'Desv. est.':>12}{'%Var.est.':>11}"
    con_tol = d["tolerancia"] is not None
    print(encabezado + (f"{'%Tol':>9}" if con_tol else ""))
    for fila in a["componentes"]:
        linea = (
            f"{fila['componente']:<24}{fila['pct_contribucion']:>9.2f}%"
            f"{fila['desv_est']:>12.5f}{fila['pct_variacion_estudio']:>10.2f}%"
        )
        if con_tol:
            linea += f"{fila['pct_tolerancia']:>8.2f}%"
        print(linea)
    print(f"\nCategorías distintas (ndc): {a['ndc']}")
    if resumen["xbar_r"]:
        x = resumen["xbar_r"]
        print(
            f"Método X̄-R: %GRR {x['pct_variacion_estudio']['grr']:.2f} %, ndc {x['ndc']}, "
            f"{len(x['rangos_fuera'])} rangos fuera de la carta R"
        )
    print(f"\nDictamen: {resumen['dictamen']['nivel'].upper()}")
    for razon in resumen["dictamen"]["razones"]:
        print(f"  · {razon}")


if __name__ == "__main__":
    raise SystemExit(main())
