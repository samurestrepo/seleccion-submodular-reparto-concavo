"""Experimento pequeño: voraz de selección contra voraz + intercambio contra el óptimo exacto.

20 instancias de influencia fijadas por una regla (ver instancias()), sin escoger semillas por el resultado.
Escribe comparacion.csv (números completos) y comparacion.md (tabla y resumen) en
resultados/variantes/intercambio/. Ficha: docs/modulos/comparar_intercambio.md.

Uso (desde la raíz del repositorio):
    python scripts/comparar_intercambio.py [--salida CARPETA]
"""

import argparse
import csv
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from red.entrada import instancia_desde_diccionario  # noqa: E402
from red.exacto import seleccionar_exacto  # noqa: E402
from red.generador import generar_instancia_influencia  # noqa: E402
from red.ronda import ejecutar_ronda  # noqa: E402

SALIDA = RAIZ / "resultados" / "variantes" / "intercambio"
REPETICIONES = 5      # el tiempo reportado es la mediana de estas repeticiones
B = 30                # solo hace falta para que la ronda sea válida; no afecta a la selección
TOLERANCIA = 1e-9     # dos valores de f que difieren menos que esto (relativo) son el mismo
COLUMNAS = ["instancia", "N", "k", "densidad", "semilla", "f_voraz", "f_intercambio", "OPT",
            "razon_antes", "razon_despues", "pasadas", "pruebas", "t_voraz_s", "t_intercambio_s"]


def instancias():
    """Las 20 combinaciones (N, k, densidad, semilla): N de 10 a 16, k de 3 a 6, semillas 1 a 20. O(1)."""
    return [(10 + i % 7, 3 + i % 4, (0.3, 0.6, 1.0)[i % 3], i + 1) for i in range(20)]


def medir(numero, N, k, densidad, semilla):
    """Una fila de la tabla: corre la ronda con intercambio y el exacto sobre la misma instancia.

    Tiempo: REPETICIONES rondas más C(N, k) evaluaciones de f del exacto (a lo sumo 8008).
    """
    instancia = instancia_desde_diccionario(
        generar_instancia_influencia(N, k, B, densidad, semilla), f"intercambio_{numero:02d}")
    resultado = ejecutar_ronda(instancia, REPETICIONES, intercambio=True)
    if not resultado["todas_cumplen"]:
        raise RuntimeError(f"la instancia {numero} no cumple sus verificaciones")
    _, OPT, _ = seleccionar_exacto(instancia.crear_oraculo(), instancia.ids(), k)
    r, t = resultado["intercambio"], resultado["tiempos_segundos"]
    return {"instancia": numero, "N": N, "k": k, "densidad": densidad, "semilla": semilla,
            "f_voraz": r["valor_voraz"], "f_intercambio": r["valor_final"], "OPT": OPT,
            "razon_antes": r["valor_voraz"] / OPT, "razon_despues": r["valor_final"] / OPT,
            "pasadas": r["pasadas"], "pruebas": r["pruebas"],
            "t_voraz_s": t["seleccion"]["mediana"], "t_intercambio_s": t["intercambio"]["mediana"]}


def es_optimo(razon):
    """True si la razón f/OPT es 1 salvo el redondeo de punto flotante. O(1)."""
    return math.isclose(razon, 1.0, rel_tol=TOLERANCIA)


def texto_razon(razon):
    """La razón con 6 decimales SIN redondear a favor: se trunca; solo un óptimo se escribe 1.000000. O(1)."""
    if es_optimo(razon):
        return "1.000000"
    return f"{math.floor(razon * 1_000_000) / 1_000_000:.6f}"


def resumen(filas):
    """Las cifras del resumen como lista de líneas de Markdown. Tiempo O(filas)."""
    n = len(filas)
    antes = sum(es_optimo(f["razon_antes"]) for f in filas)
    despues = sum(es_optimo(f["razon_despues"]) for f in filas)
    mejoradas = sum(f["f_intercambio"] > f["f_voraz"] + TOLERANCIA for f in filas)
    return [
        f"- Instancias en las que el voraz ya era óptimo: {antes} de {n}.",
        f"- Instancias en las que el intercambio mejoró al voraz: {mejoradas} de {n}.",
        f"- Instancias en las que el voraz con intercambio llegó al óptimo: {despues} de {n}.",
        f"- Peor razón f/OPT antes (voraz): {texto_razon(min(f['razon_antes'] for f in filas))}.",
        f"- Peor razón f/OPT después (con intercambio): {texto_razon(min(f['razon_despues'] for f in filas))}.",
        f"- Promedio de pruebas: {sum(f['pruebas'] for f in filas) / n:.2f}.",
    ]


def tabla_markdown(filas):
    """El contenido de comparacion.md: cómo se generó, la tabla y el resumen. Tiempo O(filas)."""
    lineas = [
        "# Voraz contra voraz + intercambio contra el óptimo", "",
        "Generado por `python scripts/comparar_intercambio.py`. Instancias de `generar_instancia_influencia` "
        f"con N de 10 a 16, k de 3 a 6, densidad 0.3, 0.6 o 1.0 y semillas 1 a 20. Tiempos: mediana de "
        f"{REPETICIONES} repeticiones, en segundos. OPT: `red/exacto.py`. Las razones se truncan a 6 decimales "
        "(no se redondean a favor); los números completos están en `comparacion.csv`.", "",
        "| # | N | k | densidad | f voraz | f intercambio | OPT | razón antes | razón después | pasadas "
        "| pruebas | t voraz (s) | t intercambio (s) |",
        "|" + "---|" * 13,
    ]
    for f in filas:
        lineas.append(
            f"| {f['instancia']} | {f['N']} | {f['k']} | {f['densidad']} | {f['f_voraz']:.5f} "
            f"| {f['f_intercambio']:.5f} | {f['OPT']:.5f} | {texto_razon(f['razon_antes'])} "
            f"| {texto_razon(f['razon_despues'])} | {f['pasadas']} | {f['pruebas']} "
            f"| {f['t_voraz_s']:.6f} | {f['t_intercambio_s']:.6f} |")
    return lineas + ["", "## Resumen", ""] + resumen(filas)


def main(argumentos=None):
    """Corre las 20 instancias, escribe comparacion.csv y comparacion.md e imprime el resumen. Devuelve 0."""
    p = argparse.ArgumentParser(description="Compara el voraz, el voraz con intercambio y el optimo exacto.")
    p.add_argument("--salida", default=str(SALIDA), help="carpeta de salida (por omision: "
                   "resultados/variantes/intercambio)")
    salida = Path(p.parse_args(argumentos).salida)

    filas = [medir(numero, *combinacion) for numero, combinacion in enumerate(instancias(), start=1)]
    salida.mkdir(parents=True, exist_ok=True)
    with open(salida / "comparacion.csv", "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, COLUMNAS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    with open(salida / "comparacion.md", "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write("\n".join(tabla_markdown(filas)) + "\n")
    print("\n".join(resumen(filas)))   # solo tildes: se pueden imprimir también en una consola cp1252
    print(f"Escrito: {salida / 'comparacion.csv'} y comparacion.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
