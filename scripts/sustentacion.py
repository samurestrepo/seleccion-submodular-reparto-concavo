"""Runner de sustentación: corre casos o barridos de k y B y deja una salida legible para pantallazo.

No implementa ningún algoritmo: llama a los de red/ (ronda.py y las variantes) y a sus referencias
exactas (exacto.py, variante_costos.py, pd_reparto.py, variante_vecinos.py). Ficha: docs/modulos/sustentacion.md.

Uso (desde la raíz del repositorio; más ejemplos con --help):
    python scripts/sustentacion.py casos/profesora --k 3 4 5
    python scripts/sustentacion.py --generar 12 --semilla 7 --k 3 --B 20
    python scripts/sustentacion.py casos/profesora --metricas razon_f_opt --sin-tiempos
    python scripts/sustentacion.py casos/profesora --intercambio --k 4 5

Por cada combinación (caso, k, B) hay una corrida y un bloque en la consola (con la variante b, un
bloque por ronda). Escribe en --salida <nombre>.txt (lo mismo que la consola), <nombre>.md (tabla
resumen) y <nombre>.csv; <nombre> depende de los parámetros, no de la hora.
"""

import argparse
import copy
import csv
import json
import math
import os
import sys
import textwrap
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ejecutar import _beta, _entero_positivo, _probabilidad, buscar_casos  # noqa: E402
from red import metricas  # noqa: E402
from red.entrada import ErrorDeFormato, leer_instancia, nombre_del_caso  # noqa: E402
from red.exacto import LIMITE_COMBINACIONES, DemasiadasCombinaciones, seleccionar_exacto  # noqa: E402
from red.generador import generar_instancia, generar_instancia_influencia  # noqa: E402
from red.intercambio_seleccion import MAX_PASADAS  # noqa: E402
from red.pd_reparto import repartir_pd  # noqa: E402
from red.ronda import REPETICIONES, SOLO_BASE, ejecutar_ronda  # noqa: E402
from red.utilidades import UtilidadLog  # noqa: E402
from red.variante_costos import seleccionar_exacto_costos  # noqa: E402
from red.variante_rondas import MODOS, PROBABILIDAD_FALLO, SEMILLA_FALLOS, ejecutar_rondas  # noqa: E402
from red.variante_vecinos import (BETA, LIMITE_REPARTOS, MODELOS, ejecutar_variante_c,  # noqa: E402
                                  utilidad_c2, vecinos_en_S)
from red.verificacion import TOLERANCIA  # noqa: E402

ANCHO = 100                                   # ninguna línea de la consola pasa de aquí
SEPARADOR = "=" * ANCHO                       # entre bloques
GUION = "-" * ANCHO                           # dentro de un bloque
SALIDA = "resultados/sustentacion"
LIMITE_PD = 5_000_000   # candidatos de la PD, |S|·(B + 1)(B + 2)/2; por encima no se calcula (Θ(|S|·B²))
COTA_A = 0.405          # garantía del voraz modificado de la variante (a) (decisión 35)
LARGO_METRICAS = 40     # nombres de métricas más largos que esto se resumen en el nombre del archivo

EJEMPLOS = """
ejemplos:
  python scripts/sustentacion.py casos/profesora
      el caso de la docente con sus k y B, verificado contra el exacto
  python scripts/sustentacion.py casos/profesora --k 3 4 5 --B 20 30
      barrido: 6 corridas (cada k con cada B)
  python scripts/sustentacion.py casos/profesora --metricas fraccion_B_del_mayor razon_f_opt
      agrega esas metricas a cada bloque y como columnas de la tabla
  python scripts/sustentacion.py --generar 12 --semilla 7 --k 3 --B 20
      genera una instancia (formato de la docente) y la guarda junto a la salida
  python scripts/sustentacion.py casos/profesora --variante b --modo-fallo permanente --semilla-fallos 3
      variante b: un bloque por ronda
  python scripts/sustentacion.py casos/profesora --intercambio --k 4 5
      busqueda local por intercambio despues del voraz (solo la solucion base)
  python scripts/sustentacion.py casos/profesora --sin-tiempos
      salida sin tiempos: dos corridas iguales dan archivos iguales

salidas (en --salida): <nombre>.txt = la consola; <nombre>.md = tabla resumen; <nombre>.csv.
Guia del dia: docs/agente/SUSTENTACION.md
"""


# ---------------------------------------------------------------- argumentos

def leer_argumentos(argumentos=None):
    """Lee la línea de comandos. Devuelve el Namespace de argparse. Tiempo O(argumentos)."""
    p = argparse.ArgumentParser(
        prog="sustentacion.py",
        description="Corre el Proyecto Red sobre casos o barridos de k y B, verifica contra el exacto "
                    "y deja una salida legible (consola, .txt, .md y .csv).",
        epilog=EJEMPLOS, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rutas", nargs="*", help="archivos .json o carpetas con casos (como ejecutar.py)")
    g = p.add_argument_group("instancia generada (red/generador.py)")
    g.add_argument("--generar", type=int, metavar="N", help="genera una instancia de N nodos (pide --k y --B)")
    g.add_argument("--semilla", type=int, default=0, help="semilla del generador (por omision: 0)")
    g.add_argument("--formato", choices=["influencia", "cobertura"], default="influencia",
                   help="influencia = formato de la docente (por omision); cobertura = formato propio")
    g.add_argument("--densidad", type=float, default=0.5,
                   help="influencia: probabilidad de arista entre cada par (por omision: 0.5)")
    g.add_argument("--universo", type=int, default=None, help="cobertura: tamano del universo (por omision 2N)")
    g.add_argument("--max-cubre", type=int, default=None, help="cobertura: maximo de elementos por nodo (5)")
    b = p.add_argument_group("barrido")
    b.add_argument("--k", type=int, nargs="+", help="uno o varios k (por omision: el del caso)")
    b.add_argument("--B", type=int, nargs="+", help="uno o varios B (por omision: el del caso)")
    v = p.add_argument_group("variantes (las mismas opciones de ejecutar.py)")
    v.add_argument("--variante", choices=["a", "b"] + list(MODELOS), default=None,
                   help="a = costos (suma de costos <= L); b = T rondas con fallos; c1 / c2 = vecinos "
                        "(por omision: la solucion base)")
    v.add_argument("--modo-fallo", choices=list(MODOS), default=MODOS[0], help="variante b (transitorio)")
    v.add_argument("--prob-fallo", type=_probabilidad, default=PROBABILIDAD_FALLO, help="variante b: q (0.2)")
    v.add_argument("--semilla-fallos", type=int, default=SEMILLA_FALLOS, help="variante b: semilla (0)")
    v.add_argument("--rondas", type=_entero_positivo, default=None, help="variante b: T (por omision, el caso)")
    v.add_argument("--beta", type=_beta, default=BETA, help=f"variantes c1 y c2: beta ({BETA})")
    v.add_argument("--limite-repartos", type=_entero_positivo, default=LIMITE_REPARTOS,
                   help=f"variante c2: maximo de repartos del exacto por enumeracion ({LIMITE_REPARTOS})")
    i = p.add_argument_group("busqueda local (red/intercambio_seleccion.py)")
    i.add_argument("--intercambio", action="store_true",
                   help="intercambio 1 a 1 despues del voraz de seleccion (solo solucion base)")
    s = p.add_argument_group("salida")
    s.add_argument("--metricas", nargs="+", default=[], metavar="NOMBRE",
                   help="metricas de red/metricas.py: " + ", ".join(metricas.METRICAS))
    s.add_argument("--repeticiones", type=_entero_positivo, default=REPETICIONES,
                   help=f"veces que se mide cada corrida; se reporta la mediana (por omision: {REPETICIONES})")
    s.add_argument("--sin-exacto", action="store_true", help="no compara contra el exacto ni la PD")
    s.add_argument("--sin-tiempos", action="store_true", help="no muestra tiempos: salida determinista")
    s.add_argument("--salida", default=SALIDA, help=f"carpeta de salida (por omision: {SALIDA})")
    a = p.parse_args(argumentos)
    desconocidas = [m for m in a.metricas if m not in metricas.METRICAS]
    if desconocidas:
        p.error(f"metricas desconocidas: {desconocidas}; las registradas son {list(metricas.METRICAS)}")
    if not a.rutas and a.generar is None:
        p.error("falta la entrada: una ruta (archivo o carpeta) o --generar N")
    if a.intercambio and a.variante is not None:
        p.error(SOLO_BASE)
    if a.generar is not None and (a.k is None or a.B is None):
        p.error("con --generar hay que dar --k y --B")
    return a


# ---------------------------------------------------------------- entrada

def generar(a):
    """Genera la instancia de --generar, la guarda en --salida y devuelve su ruta. Tiempo O(N²) (influencia).

    Con la misma semilla y los mismos parámetros, el mismo archivo. El k guardado es el primero válido
    de --k (1 ≤ k < N) y el B, el mayor de --B: así el tope de cada nodo (presupuesto_total_nodo = B)
    no limita ninguna corrida del barrido. Lanza ValueError si N < 2.
    """
    N = a.generar
    k = next((k for k in a.k if 1 <= k < N), 1)
    B = max(max(a.B), 0)
    if a.formato == "influencia":
        datos = generar_instancia_influencia(N, k, B, a.densidad, a.semilla)
        nombre = f"generada_N{N}_k{k}_B{B}_s{a.semilla}_influencia_d{a.densidad}"
    else:
        datos = generar_instancia(N, k, B, a.universo, a.max_cubre, a.semilla)
        nombre = f"generada_N{N}_k{k}_B{B}_s{a.semilla}_cobertura"
    os.makedirs(a.salida, exist_ok=True)
    ruta = os.path.join(a.salida, nombre + ".json")
    with open(ruta, "w", encoding="utf-8", newline="\n") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    return ruta


def instancia_con(instancia, k, B):
    """Una copia superficial de la instancia con otro k y otro B; la original no cambia. Tiempo O(1)."""
    otra = copy.copy(instancia)
    otra.k = k
    otra.B = B
    return otra


# ---------------------------------------------------------------- correr

def correr_variante(instancia, a):
    """Corre la variante pedida con las funciones de red/ (las mismas que usa ejecutar.py). Devuelve su resultado."""
    if a.variante == "b":
        return ejecutar_rondas(instancia, a.modo_fallo, a.prob_fallo, a.semilla_fallos, a.rondas,
                               a.repeticiones, exacto=not a.sin_exacto)
    if a.variante in MODELOS:
        limite = 0 if a.sin_exacto else a.limite_repartos   # límite 0: la enumeración no corre
        return ejecutar_variante_c(instancia, a.variante, a.beta, a.repeticiones, limite)
    return ejecutar_ronda(instancia, a.repeticiones, a.variante, a.intercambio, MAX_PASADAS)


def texto_variante(a):
    """El nombre de la variante con sus parámetros, para el bloque y el nombre del archivo. O(1)."""
    if a.variante is None:
        return "base"
    if a.variante == "a":
        return "a (costos, suma c(S) <= L)"
    if a.variante == "b":
        return f"b ({a.modo_fallo}, q = {a.prob_fallo}, semilla {a.semilla_fallos})"
    return f"{a.variante} (beta = {a.beta})"


def motivo_rechazo(resultado):
    """Las verificaciones de entrada que fallaron, en una sola línea. Tiempo O(verificaciones)."""
    return "; ".join(f"{v['nombre']}: {v['detalle']}"
                     for v in resultado["verificaciones"]["entrada"] if not v["cumple"])


def corrida_vacia(instancia, caso, k, B, a, rechazo):
    """Una corrida que no se ejecutó (entrada inválida o archivo malo), con su motivo. O(1)."""
    N = None if instancia is None else instancia.N
    return {"instancia": instancia, "caso": caso, "variante": a.variante or "base", "N": N, "k": k, "B": B,
            "ronda": None, "T": None, "rechazo": rechazo}


def referencia_seleccion(instancia, a, variante):
    """OPT de la selección con el exacto que corresponde. Devuelve (OPT, S*, texto) o (None, None, motivo).

    Base, c1 y c2: exacto.py, C(N, k) evaluaciones. Variante a: fuerza bruta con presupuesto, ≤ 2^N.
    Ninguno corre si pasa de 200000 (DemasiadasCombinaciones).
    """
    if a.sin_exacto:
        return None, None, "exacto no calculado (--sin-exacto)"
    N, k = instancia.N, instancia.k
    try:
        if variante == "a":
            S_opt, OPT, _ = seleccionar_exacto_costos(instancia.crear_oraculo(), instancia.ids(),
                                                      instancia.costos(), instancia.presupuesto_costos)
            return OPT, S_opt, f"fuerza bruta con presupuesto (variante_costos.py, a lo sumo 2^{N} subconjuntos)"
        S_opt, OPT, _ = seleccionar_exacto(instancia.crear_oraculo(), instancia.ids(), k)
        return OPT, S_opt, f"exacto.py, C({N}, {k}) = {math.comb(N, k)} subconjuntos"
    except DemasiadasCombinaciones:
        total = f"2^{N} = {2 ** N}" if variante == "a" else f"C({N}, {k}) = {math.comb(N, k)}"
        return None, None, f"exacto no calculado: {total} > {LIMITE_COMBINACIONES}"


def referencia_pd(S, B, utilidades, topes):
    """Utilidad del reparto óptimo por PD (pd_reparto.py). Devuelve (U*, texto) o (None, motivo).

    Cuesta Θ(|S|·B²) candidatos: si |S|·(B + 1)(B + 2)/2 > LIMITE_PD no corre.
    """
    if not S:
        return 0.0, "sin nodos: U* = 0"
    candidatos = len(S) * (B + 1) * (B + 2) // 2
    if candidatos > LIMITE_PD:
        return None, f"PD no calculada: |S|·(B + 1)(B + 2)/2 = {candidatos} > {LIMITE_PD}"
    return repartir_pd(S, B, utilidades, topes).utilidad, "PD, pd_reparto.py"


def _base_de_corrida(instancia, caso, a, S, f, x, u, U, llamadas):
    """El diccionario común de una corrida ejecutada (las claves que documenta red/metricas.py). O(1)."""
    return {"instancia": instancia, "caso": caso, "variante": a.variante or "base", "N": instancia.N,
            "k": instancia.k, "B": instancia.B, "ronda": None, "T": None, "rechazo": None,
            "S": S, "f": f, "x": x, "u": u, "U": U, "llamadas": llamadas, "extra": []}


def corrida_de_una_ronda(instancia, caso, resultado, a):
    """Convierte el resultado de la base o de las variantes a, c1, c2 en una corrida. Tiempo O(|S|) más el exacto."""
    sel, rep = resultado["seleccion"], resultado["reparto"]
    S = sel["S"]
    x = {i: rep["x"][str(i)] for i in S}
    topes = instancia.topes()
    if a.variante == "c1":
        a_prima = resultado["variante_c"]["a_prima"]
        utilidades = {i: UtilidadLog(a_prima[str(i)]) for i in S}
    else:
        utilidades = instancia.utilidades()
    if a.variante == "c2":   # no separable: el término a_j·ln(1 + z_j) de cada j, con utilidad_c2 de un solo a_j
        grafo_S = vecinos_en_S(S, instancia.vecinos)
        a_de = {n.id: n.utilidad.a for n in instancia.nodos}
        # con a_i = 0 para todo i ≠ j, U(x) se reduce al término de j. Tiempo O(|S|·(|S| + A_S))
        u = {j: utilidad_c2(x, {i: (a_de[i] if i == j else 0.0) for i in S}, grafo_S, a.beta) for j in S}
    else:
        u = {i: utilidades[i].valor(x[i]) for i in S}
    c = _base_de_corrida(instancia, caso, a, S, sel["valor"], x, u, rep["utilidad"], sel["llamadas_ganancia"])

    # Conteo de la Parte 2 contra su fórmula
    if a.variante == "a":
        v = next(v for v in resultado["verificaciones"]["seleccion"] if v["nombre"].startswith("evaluaciones"))
        c["llamadas"] = sel["evaluaciones"]
        c["conteo"] = (f"evaluaciones de f = {sel['evaluaciones']}; {v['detalle']}", v["cumple"])
        c["extra"].append(f"L = {instancia.presupuesto_costos}, costo(S) = {sel['costo']}, "
                          f"origen = {sel['origen']}")
        c["cota"] = (COTA_A, "del voraz modificado")
    else:
        N, k = instancia.N, instancia.k
        esperado = k * N - k * (k - 1) // 2
        c["conteo"] = (f"llamadas a Δ = {sel['llamadas_ganancia']}; esperado k·N − k(k−1)/2 = "
                       f"{k}·{N} − {k * (k - 1) // 2} = {esperado}", sel["llamadas_ganancia"] == esperado)
        c["cota"] = (1 - (1 - 1 / k) ** k, "1 − (1 − 1/k)^k")
    c["OPT"], c["S_opt"], c["texto_opt"] = referencia_seleccion(instancia, a, a.variante)
    c["intercambio"] = resultado.get("intercambio")   # con él, S y f de la corrida son los finales

    # Reparto de referencia
    if a.sin_exacto:
        c["U_ref"], c["texto_ref"] = None, "reparto óptimo no calculado (--sin-exacto)"
    elif a.variante == "c2":
        ex = resultado["exacto"]
        if ex["disponible"]:
            c["U_ref"], c["texto_ref"] = ex["OPT"], f"enumeración de {ex['repartos']} repartos (variante_vecinos.py)"
        else:
            c["U_ref"], c["texto_ref"] = None, (f"exacto no calculado: {ex['repartos']} repartos > "
                                                f"{ex['limite']} (--limite-repartos)")
    else:
        c["U_ref"], c["texto_ref"] = referencia_pd(S, instancia.B, utilidades, topes)
    if a.variante in MODELOS:
        c["extra"].append(f"beta = {a.beta}; aristas dentro de S = {resultado['variante_c']['aristas_en_S']}")
    t = resultado["tiempos_segundos"]
    c["tiempos"] = (t["repeticiones"], t["seleccion"]["mediana"], t["reparto"]["mediana"])
    c["tiempo_intercambio"] = t["intercambio"]["mediana"] if "intercambio" in t else None
    c["todas_cumplen"] = resultado["todas_cumplen"]
    c["fallas"] = _fallas(resultado["verificaciones"])
    return c


def corridas_de_rondas(instancia, caso, resultado, a):
    """Convierte el resultado de la variante b en una corrida por ronda. Tiempo O(T·|S|) más la PD de cada ronda."""
    corridas = []
    utilidades = instancia.utilidades()
    T = resultado["entrada"]["T"]
    for r in resultado["rondas"]:
        S = r["seleccion"]["S"]
        x = {i: r["reparto"]["x"][str(i)] for i in S}
        u = {i: utilidades[i].valor(x[i]) for i in S}
        c = _base_de_corrida(instancia, caso, a, S, r["seleccion"]["valor"], x, u, r["reparto"]["utilidad"],
                             r["seleccion"]["llamadas_ganancia"])
        c["ronda"], c["T"] = r["ronda"], T
        n_r, k_r = len(r["candidatos"]), r["k_ronda"]
        esperado = k_r * n_r - k_r * (k_r - 1) // 2
        c["conteo"] = (f"llamadas a Δ = {c['llamadas']}; esperado k_r·n_r − k_r(k_r−1)/2 con n_r = {n_r}, "
                       f"k_r = {k_r}: {esperado}", c["llamadas"] == esperado)
        c["cota"] = (r["cota"], "1 − (1 − 1/k_r)^k_r") if r["cota"] is not None else (0.0, "sin candidatos")
        c["extra"].append(f"fallados = {', '.join(map(str, r['fallados'])) or 'ninguno'}; "
                          f"candidatos = {n_r}; k_r = {k_r}")
        ex = r["exacto"]
        if a.sin_exacto:
            c["OPT"], c["S_opt"], c["texto_opt"] = None, None, "exacto no calculado (--sin-exacto)"
        elif ex["disponible"]:
            c["OPT"], c["S_opt"] = ex["OPT"], ex["S"]
            c["texto_opt"] = f"exacto.py sobre los candidatos, C({n_r}, {k_r}) = {math.comb(n_r, k_r)} subconjuntos"
        else:
            c["OPT"], c["S_opt"], c["texto_opt"] = None, None, f"exacto no calculado: {ex['motivo']}"
        if a.sin_exacto:
            c["U_ref"], c["texto_ref"] = None, "reparto óptimo no calculado (--sin-exacto)"
        else:   # el tope de la ronda es el restante ANTES de la ronda: el de después más lo que recibió
            topes_r = {i: r["presupuesto_restante"][str(i)] + x[i] for i in S}
            c["U_ref"], c["texto_ref"] = referencia_pd(S, instancia.B, utilidades, topes_r)
        t = r["tiempos_segundos"]
        c["tiempos"] = (t["repeticiones"], t["seleccion"]["mediana"], t["reparto"]["mediana"])
        c["todas_cumplen"] = r["todas_cumplen"]
        c["fallas"] = _fallas(r["verificaciones"])
        corridas.append(c)
    return corridas


def _fallas(verificaciones):
    """Los nombres de las verificaciones del código que no se cumplieron. Tiempo O(verificaciones)."""
    return [v["nombre"] for lista in verificaciones.values() for v in lista if not v["cumple"]]


def corridas_del_caso(ruta, a):
    """Todas las corridas de un caso: una por cada (k, B) (y por ronda, con la variante b).

    Un archivo malo da una sola corrida rechazada; un (k, B) inválido da su corrida rechazada y
    el barrido sigue. Tiempo: la suma de las corridas.
    """
    caso = nombre_del_caso(ruta)
    try:
        original = leer_instancia(ruta)
    except (OSError, ErrorDeFormato) as error:
        return [corrida_vacia(None, caso, None, None, a, f"no se pudo leer {ruta}: {error}")]
    corridas = []
    for k in a.k or [original.k]:
        for B in a.B or [original.B]:
            instancia = instancia_con(original, k, B)
            resultado = correr_variante(instancia, a)
            if "seleccion" not in resultado and "rondas" not in resultado:
                corridas.append(corrida_vacia(instancia, caso, k, B, a, motivo_rechazo(resultado)))
            elif "rondas" in resultado:
                corridas += corridas_de_rondas(instancia, caso, resultado, a)
            else:
                corridas.append(corrida_de_una_ronda(instancia, caso, resultado, a))
    return corridas


# ---------------------------------------------------------------- formato

def _ids(S):
    """Los ids separados por comas (nunca posiciones). O(|S|)."""
    return ", ".join(str(i) for i in S)


def _marca(iguales):
    """[COINCIDE] o [DIFIERE]. O(1)."""
    return "[COINCIDE]" if iguales else "[DIFIERE]"


def _iguales(x, y):
    """Dos números iguales salvo el redondeo de punto flotante (la TOLERANCIA de verificacion.py). O(1)."""
    return abs(x - y) <= TOLERANCIA * max(1.0, abs(x), abs(y))


def ajustar(lineas):
    """Parte las líneas que pasan de ANCHO caracteres, con sangría en la continuación. O(caracteres)."""
    salida = []
    for linea in lineas:
        if len(linea) <= ANCHO:
            salida.append(linea)
        else:
            sangria = " " * (len(linea) - len(linea.lstrip()) + 4)
            salida += textwrap.wrap(linea, ANCHO, subsequent_indent=sangria, break_on_hyphens=False)
    return salida


def tabla_texto(encabezado, filas, fijas=1):
    """Tabla de texto alineada «a | b | c». Si no cabe en ANCHO, se parte en varias tablas por columnas.

    Las primeras `fijas` columnas (por ejemplo, el número de corrida) se repiten en cada parte.
    Devuelve la lista de líneas. Tiempo O(celdas).
    """
    anchos = [max(len(str(f[j])) for f in [encabezado] + filas) for j in range(len(encabezado))]
    partes, actual = [], list(range(fijas))
    for j in range(fijas, len(encabezado)):
        largo = sum(anchos[c] + 3 for c in actual + [j]) - 3
        if largo > ANCHO and len(actual) > fijas:
            partes.append(actual)
            actual = list(range(fijas))
        actual.append(j)
    partes.append(actual)
    lineas = []
    for numero, cols in enumerate(partes):
        if numero:
            lineas.append("")
        lineas.append(" | ".join(str(encabezado[c]).ljust(anchos[c]) for c in cols).rstrip())
        lineas.append("-+-".join("-" * anchos[c] for c in cols))
        for f in filas:
            lineas.append(" | ".join(str(f[c]).rjust(anchos[c]) if c >= fijas else str(f[c]).ljust(anchos[c])
                                     for c in cols).rstrip())
    return lineas


def linea_razon(c, f, etiqueta):
    """«etiqueta = f/OPT [COINCIDE|DIFIERE]; garantía …» para un valor f de la selección. O(1)."""
    razon = metricas.razon_f_opt({"OPT": c["OPT"], "f": f})
    garantia = "cumple" if razon >= c["cota"][0] - TOLERANCIA else "NO cumple"
    return (f"  {etiqueta} = {razon:.6f} {_marca(_iguales(f, c['OPT']))}; garantía "
            f"{c['cota'][1]} = {c['cota'][0]:.4f}: {garantia}")


def lineas_intercambio(c):
    """La parte del bloque de la búsqueda local: cambios, S final, f, razón y contadores. O(k + cambios)."""
    r = c["intercambio"]
    L = ["Búsqueda local por intercambio (después del voraz)"]
    for cambio in r["cambios"]:
        L.append(f"  pasada {cambio['pasada']}, prueba {cambio['prueba']}: sale {cambio['sale']}, entra "
                 f"{cambio['entra']}; f = {cambio['valor_antes']:.5f} → {cambio['valor_despues']:.5f}")
    if not r["cambios"]:
        L.append("  ningún intercambio mejora: se queda el S del voraz")
    L.append(f"  S final (el que se reparte) = {_ids(c['S'])}")
    L.append(f"  f(S) del voraz = {r['valor_voraz']:.5f}; f(S) con intercambio = {c['f']:.5f}")
    if c["OPT"] is not None:
        L.append(linea_razon(c, c["f"], "razón después, f(S)/OPT"))
    limite = f" (paró por el límite de {r['max_pasadas']})" if r["por_limite"] else ""
    L.append(f"  pasadas = {r['pasadas']}, pruebas = {r['pruebas']}{limite}")
    return L


def bloque(c, numero, total, a):
    """Las líneas del bloque de una corrida, listas para pantallazo (≤ ANCHO caracteres). O(|S| + métricas)."""
    titulo = f"Corrida {numero} de {total} | caso {c['caso']} | variante {texto_variante(a)}"
    datos = f"N = {c['N']}, k = {c['k']}, B = {c['B']}"
    if c["ronda"] is not None:
        datos += f" | ronda {c['ronda']} de {c['T']}"
    L = [SEPARADOR, titulo, datos, GUION]
    if c["rechazo"] is not None:
        L.append(f"[RECHAZADA] no se ejecuta: {c['rechazo']}")
        return ajustar(L)
    L += c["extra"]
    L.append("Parte 2, selección (voraz)")
    r = c.get("intercambio")
    S_voraz, f_voraz = (c["S"], c["f"]) if r is None else (r["S_voraz"], r["valor_voraz"])
    L.append(f"  S, en el orden de selección = {_ids(S_voraz)}")
    L.append(f"  f(S) = {f_voraz:.5f}")
    texto, cumple = c["conteo"]
    if c["variante"] == "a":   # en (a) el conteo es una cota, no una fórmula exacta
        L.append(f"  {texto} {'[CUMPLE]' if cumple else '[NO CUMPLE]'}")
    else:
        L.append(f"  {texto} {_marca(cumple)}")
    if c["OPT"] is None:
        L.append(f"  {c['texto_opt']}")
    else:
        L.append(f"  exacto ({c['texto_opt']}): OPT = {c['OPT']:.5f}, S* = {_ids(c['S_opt'])}")
        L.append(linea_razon(c, f_voraz, "f(S)/OPT" if r is None else "razón antes, f(S)/OPT"))
    if r is not None:
        L += lineas_intercambio(c)
    L.append("Parte 1, reparto" + (" (voraz unidad por unidad; u = a_j·ln(1 + z_j))" if c["variante"] == "c2"
                                   else " (voraz con montículo)"))
    filas = [[str(i), c["x"][i], f"{c['u'][i]:.4f}"] for i in c["S"]]
    filas.append(["total", sum(c["x"].values()), f"{c['U']:.4f}"])
    L += ["  " + linea for linea in tabla_texto(["nodo", "x_i", "u_i(x_i)"], filas)]
    L.append(f"  U total = {c['U']:.4f}")
    if c["U_ref"] is None:
        L.append(f"  {c['texto_ref']}")
    else:
        L.append(f"  reparto óptimo ({c['texto_ref']}): U* = {c['U_ref']:.4f} {_marca(_iguales(c['U'], c['U_ref']))}")
    if not a.sin_tiempos:
        R, ts, tr = c["tiempos"]
        extra = "" if r is None else f", intercambio {c['tiempo_intercambio']:.6f} s"
        L.append(f"Tiempos (mediana de {R}): selección {ts:.6f} s, reparto {tr:.6f} s{extra}")
    if a.metricas:
        L.append("Métricas")
        L += [f"  {nombre} = {metricas.a_texto(valor)}" for nombre, valor in c["metricas"]]
    estado = "todas cumplen [OK]" if c["todas_cumplen"] else "FALLAN: " + "; ".join(c["fallas"])
    L.append(f"Verificaciones del código: {estado}")
    return ajustar(L)


# ---------------------------------------------------------------- tabla resumen

def columnas(a, con_ronda):
    """Las columnas de la tabla resumen (.md y .csv), en orden. O(métricas).

    Lo más pedido va primero (en la consola, si la tabla no cabe en 100 caracteres, el resto pasa a
    una segunda tabla): resultado, si coincide con el exacto, si cumple, y las métricas pedidas.
    """
    comunes = ["n", "caso", "variante"] + (["ronda"] if con_ronda else []) + ["N", "k", "B", "S"]
    if a.intercambio:   # antes (voraz) y después, con el OPT junto a las dos razones
        cols = comunes + ["f voraz", "f interc.", "OPT", "razón antes", "razón después", "pasadas", "pruebas",
                          "U", "reparto", "cumple"] + list(a.metricas) + ["llamadas", "U*"]
    else:
        cols = comunes + ["f(S)", "f/OPT", "U", "reparto", "cumple"] + list(a.metricas) + ["llamadas", "OPT", "U*"]
    if not a.sin_tiempos:
        cols += ["t_sel (s)", "t_rep (s)"] + (["t_int (s)"] if a.intercambio else [])
    return cols


def fila(c, numero, a, con_ronda, exacta):
    """La fila de la tabla resumen de una corrida. exacta = True da números con repr (para el .csv). O(|S|)."""
    def num(v, decimales):
        if v is None:
            return ""
        return repr(v) if exacta else f"{v:.{decimales}f}"
    f = {"n": numero, "caso": c["caso"], "variante": c["variante"], "ronda": c["ronda"] or "",
         "N": c["N"] if c["N"] is not None else "", "k": c["k"] if c["k"] is not None else "",
         "B": c["B"] if c["B"] is not None else ""}
    if c["rechazo"] is not None:
        f.update({col: "" for col in columnas(a, con_ronda) if col not in f})
        f["S"] = "RECHAZADA: " + c["rechazo"]
        f["cumple"] = False
        return [f[col] for col in columnas(a, con_ronda)]
    razon = metricas.razon_f_opt(c)
    f.update({"S": " ".join(map(str, c["S"])), "f(S)": num(c["f"], 5), "OPT": num(c["OPT"], 5),
              "f/OPT": num(razon, 6) if c["OPT"] is not None else "",
              "U": num(c["U"], 4), "U*": num(c["U_ref"], 4),
              "reparto": "" if c["U_ref"] is None else ("COINCIDE" if _iguales(c["U"], c["U_ref"]) else "DIFIERE"),
              "llamadas": c["llamadas"], "cumple": c["todas_cumplen"]})
    if not a.sin_tiempos:
        f["t_sel (s)"], f["t_rep (s)"] = num(c["tiempos"][1], 6), num(c["tiempos"][2], 6)
    r = c.get("intercambio")
    if r is not None:
        hay_opt = c["OPT"] is not None
        antes = metricas.razon_f_opt({"OPT": c["OPT"], "f": r["valor_voraz"]}) if hay_opt else None
        f.update({"f voraz": num(r["valor_voraz"], 5), "f interc.": f["f(S)"], "razón antes": num(antes, 6),
                  "razón después": num(razon if hay_opt else None, 6),
                  "pasadas": r["pasadas"], "pruebas": r["pruebas"]})
        if not a.sin_tiempos:
            f["t_int (s)"] = num(c["tiempo_intercambio"], 6)
    for nombre, valor in c["metricas"]:
        f[nombre] = repr(valor) if exacta and isinstance(valor, float) else metricas.a_texto(valor)
    return [f[col] for col in columnas(a, con_ronda)]


def tabla_consola(corridas, a, con_ronda):
    """La tabla resumen de la consola: sin caso ni S (ya están en los bloques), partida si no cabe. O(celdas)."""
    cols = columnas(a, con_ronda)
    quitar = {"caso", "S", "variante"}
    indices = [j for j, col in enumerate(cols) if col not in quitar]
    filas = [fila(c, n, a, con_ronda, exacta=False) for n, c in enumerate(corridas, start=1)]
    filas = [[("RECHAZADA" if c["rechazo"] is not None and cols[j] in ("f(S)", "f voraz") else f[j])
              for j in indices]
             for f, c in zip(filas, corridas)]
    return tabla_texto([cols[j] for j in indices], filas)


def tabla_markdown(corridas, a, con_ronda):
    """La tabla resumen en Markdown, una fila por corrida. O(celdas)."""
    cols = columnas(a, con_ronda)
    lineas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for n, c in enumerate(corridas, start=1):
        celdas = [str(v).replace("|", "\\|") for v in fila(c, n, a, con_ronda, exacta=False)]
        lineas.append("| " + " | ".join(celdas) + " |")
    return lineas


# ---------------------------------------------------------------- salida

def nombre_de_salida(casos, a):
    """El nombre (sin extensión) de los archivos de salida: depende de los parámetros, no de la hora. O(casos)."""
    if len(casos) <= 2:
        etiqueta = "+".join(casos)
    else:
        etiqueta = f"{casos[0]}_y_{len(casos) - 1}_mas"
    partes = [etiqueta,
              "k" + ("-".join(map(str, a.k)) if a.k else "caso"),
              "B" + ("-".join(map(str, a.B)) if a.B else "caso")]
    if a.variante is None:
        partes.append("base")
    elif a.variante == "b":
        partes.append(f"b-{a.modo_fallo}-q{a.prob_fallo}-s{a.semilla_fallos}" + (f"-T{a.rondas}" if a.rondas else ""))
    elif a.variante in MODELOS:
        partes.append(f"{a.variante}-beta{a.beta}")
    else:
        partes.append(a.variante)
    if a.metricas:
        nombres = "-".join(a.metricas)
        if len(nombres) > LARGO_METRICAS:   # Windows limita la ruta a 260 caracteres: se resume con un crc32
            nombres = f"{len(a.metricas)}-{zlib.crc32(nombres.encode('utf-8')):08x}"
        partes.append("m-" + nombres)
    if a.intercambio:
        partes.append("intercambio")
    if a.sin_exacto:
        partes.append("sin-exacto")
    if a.sin_tiempos:
        partes.append("sin-tiempos")
    return "_".join(partes)


def escribir(ruta, lineas):
    """Escribe las líneas en UTF-8 con fin de línea LF. O(caracteres)."""
    with open(ruta, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write("\n".join(lineas) + "\n")


def escribir_csv(ruta, corridas, a, con_ronda):
    """El .csv: las columnas de la tabla resumen, con los números completos (repr). O(celdas)."""
    with open(ruta, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, lineterminator="\n")
        escritor.writerow(columnas(a, con_ronda))
        for n, c in enumerate(corridas, start=1):
            escritor.writerow(fila(c, n, a, con_ronda, exacta=True))


def consola_utf8():
    """Pone la consola en UTF-8 (en Windows suele ser cp1252 y Δ o ≤ no se pueden imprimir). O(1)."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure") and (flujo.encoding or "").lower().replace("-", "") != "utf8":
            flujo.reconfigure(encoding="utf-8")


def comando(argumentos):
    """La línea de comandos que produjo la salida (se imprime arriba, para poder repetirla). O(argumentos)."""
    partes = [f'"{x}"' if " " in x else x for x in argumentos]
    return "python scripts/sustentacion.py " + " ".join(partes)


def main(argumentos=None):
    """Corre todas las corridas, imprime los bloques y la tabla, y escribe .txt, .md y .csv.

    Devuelve 0 si todas las corridas se ejecutaron y sus verificaciones cumplen; 1 si alguna se
    rechazó o falló; 2 si la instancia no se pudo generar. Tiempo: la suma de las corridas.
    """
    consola_utf8()
    if argumentos is None:
        argumentos = sys.argv[1:]
    a = leer_argumentos(argumentos)
    lineas = [f"Comando: {comando(argumentos)}"]
    rutas = list(a.rutas)
    if a.generar is not None:
        try:
            ruta = generar(a)
        except ValueError as error:
            print(f"[ERROR] no se pudo generar la instancia: {error}")
            return 2
        lineas.append(f"Instancia generada (semilla {a.semilla}): {ruta.replace(os.sep, '/')}")
        rutas.append(ruta)
    casos = buscar_casos(rutas)
    if not casos:
        print("No se encontró ningún caso .json.")
        return 1

    corridas = []
    for ruta in casos:
        corridas += corridas_del_caso(ruta, a)
    for c in corridas:
        c["metricas"] = [] if c["rechazo"] is not None else metricas.calcular_metricas(a.metricas, c)
    con_ronda = a.variante == "b"

    for numero, c in enumerate(corridas, start=1):
        lineas += bloque(c, numero, len(corridas), a)
    lineas += [SEPARADOR, f"Resumen: {len(corridas)} corrida(s)"
               + ("" if a.sin_tiempos else "; tiempos en segundos (mediana)"), GUION]
    lineas += tabla_consola(corridas, a, con_ronda)
    print("\n".join(lineas))

    os.makedirs(a.salida, exist_ok=True)
    base = os.path.join(a.salida, nombre_de_salida([nombre_del_caso(r) for r in casos], a))
    escribir(base + ".txt", lineas)
    escribir(base + ".md", [f"# Resumen: {nombre_de_salida([nombre_del_caso(r) for r in casos], a)}", "",
                            f"`{comando(argumentos)}`", ""] + tabla_markdown(corridas, a, con_ronda))
    escribir_csv(base + ".csv", corridas, a, con_ronda)
    print(f"Escrito: {base.replace(os.sep, '/')}.txt, .md y .csv")
    ok = all(c["rechazo"] is None and c["todas_cumplen"] for c in corridas)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
