"""Métricas enchufables del runner de sustentación (scripts/sustentacion.py). Ficha: docs/modulos/metricas.md.

Una métrica es una función que recibe UNA corrida ya terminada y devuelve un número o un texto.
No corre ningún algoritmo: solo mira lo que la corrida ya calculó.

Para agregar una métrica nueva:
  1. escribir la función (con su docstring: qué mide y cuánto cuesta);
  2. agregar UNA línea en METRICAS: "nombre": funcion.
El runner la ofrece en --metricas, la imprime en cada bloque y le abre una columna en la tabla.

La corrida es un diccionario con estas claves (las arma scripts/sustentacion.py):
    instancia  la Instancia de red/entrada.py, ya con el k y el B de esta corrida
    caso, variante, N, k, B     datos de la corrida (variante: "base", "a", "b", "c1" o "c2")
    ronda, T   número de ronda y total de rondas (solo variante b; si no, None)
    S          lista de ids en el orden en que los eligió el voraz
    f          f(S)
    x          diccionario id → unidades x_i (enteros)
    u          diccionario id → u_i(x_i) (en c2, el término a_j·ln(1 + z_j) del nodo)
    U          utilidad total del reparto
    llamadas   llamadas a Δ (o evaluaciones de f, en la variante a) que contó el oráculo
    OPT, S_opt el óptimo de la selección y su S* (None si no se calculó)
    U_ref      utilidad del reparto de referencia (PD o enumeración; None si no se calculó)
    intercambio   sección "intercambio" de ronda.py (solo con --intercambio; entonces S y f son los
                  finales de la búsqueda local); si no, None o ausente
"""


def fraccion_B_del_mayor(corrida):
    """Fracción de B que recibe el nodo con más presupuesto: máx x_i / B.

    Con B = 0 no hay nada que repartir y devuelve el texto "B = 0". Tiempo O(|S|).
    """
    if corrida["B"] == 0:
        return "B = 0"
    return max(corrida["x"].values(), default=0) / corrida["B"]


def nodos_sin_presupuesto(corrida):
    """Cuántos nodos de S reciben x_i = 0 (elegidos en la Parte 2 pero sin unidades en la Parte 1). Tiempo O(|S|)."""
    return sum(1 for i in corrida["S"] if corrida["x"][i] == 0)


def razon_f_opt(corrida):
    """f(S)/OPT de la selección, si el exacto se calculó; si no, el texto "no calculado". Tiempo O(1).

    Con OPT = 0 (ningún S aporta) el voraz también da 0 y la razón es 1.
    """
    if corrida["OPT"] is None:
        return "no calculado"
    if corrida["OPT"] == 0:
        return 1.0
    return corrida["f"] / corrida["OPT"]


# Registro: nombre que se escribe en --metricas → función. Una métrica nueva es una línea más aquí.
METRICAS = {
    "fraccion_B_del_mayor": fraccion_B_del_mayor,
    "nodos_sin_presupuesto": nodos_sin_presupuesto,
    "razon_f_opt": razon_f_opt,
}


def calcular_metricas(nombres, corrida):
    """Evalúa las métricas pedidas sobre una corrida. Devuelve una lista de (nombre, valor) en el orden pedido.

    Lee el registro en el momento de la llamada (no al importar), así una métrica agregada después
    también se usa. Lanza KeyError si un nombre no está registrado. Tiempo: la suma de las métricas.
    """
    return [(nombre, METRICAS[nombre](corrida)) for nombre in nombres]


def a_texto(valor):
    """Cómo se muestra el valor de una métrica: flotante con 4 decimales, entero y texto tal cual. O(1)."""
    if isinstance(valor, float):
        return f"{valor:.4f}"
    return str(valor)
