"""Variante: búsqueda local por intercambio 1 a 1 después del voraz de la Parte 2 («subir la colina»).

Se prueba cambiar un nodo del equipo S por uno de la banca V \\ S. Si f sube más que la tolerancia,
se acepta el cambio y empieza otra pasada (primera mejora). Se para cuando una pasada completa no
mejora o al llegar a max_pasadas. Nunca empeora a S, así que conserva la garantía del voraz.
No está en el informe entregado: el pseudocódigo (INTERCAMBIO-SELECCION) está en la ficha
docs/modulos/intercambio_seleccion.md, y los comentarios «# línea N» se refieren a él.
"""

from typing import NamedTuple

MAX_PASADAS = 50     # P_máx por omisión
TOLERANCIA = 1e-9    # ε: una diferencia menor o igual es redondeo de punto flotante, no una mejora


class Cambio(NamedTuple):
    """Un intercambio aceptado. prueba es el número de la prueba DENTRO de su pasada (empieza en 1)."""

    pasada: int
    prueba: int
    sale: object          # id del nodo que deja el equipo
    entra: object         # id del nodo que entra, en la misma posición
    valor_antes: float
    valor_despues: float


class ResultadoIntercambio(NamedTuple):
    """Lo que devuelve la búsqueda local: el equipo final y los contadores."""

    S: list               # equipo final, en las posiciones del orden de selección
    valor: float          # f(S) final, calculada desde cero
    valor_inicial: float  # f del S que llegó, calculada desde cero
    pasadas: int
    pruebas: int          # equipos S' evaluados en total
    cambios: list         # lista de Cambio, en orden
    por_limite: bool      # True si paró por llegar a max_pasadas cuando todavía estaba mejorando


def intercambiar(oraculo, V, S, max_pasadas=MAX_PASADAS, tolerancia=TOLERANCIA, traza=None):
    """Mejora S cambiando un nodo por otro mientras f suba (primera mejora). No modifica la lista S.

    Entradas: un oráculo con valor(S), V (ids en orden creciente), S ⊆ V sin repetidos (k = |S|),
    max_pasadas ≥ 1, la tolerancia ε y una traza opcional. Devuelve un ResultadoIntercambio.
    Tiempo con influencia (d(S) = suma de grados, A = aristas): una prueba Θ(N + k + d(S)) ⊆ O(N + A); una
    pasada completa Θ(k·(N − k)·(N + d(S))); en total O(P·k·(N − k)·(N + A)), con P ≤ max_pasadas. Con
    cobertura, una prueba cuesta O(k + Σ_{v∈S} |C_v|). Espacio: Θ(N + k), más O(P) por la lista de cambios.
    """
    if max_pasadas < 1:
        raise ValueError(f"se necesita al menos una pasada; llegó max_pasadas = {max_pasadas}")
    S = list(S)                        # copia: la lista del voraz no se toca
    en_S = set(S)                      # para preguntar «¿w está en S?» en O(1)
    valorS = oraculo.valor(S)          # línea 1 del pseudocódigo: f(S) desde cero
    valor_inicial = valorS
    pasadas = 0                        # línea 2 del pseudocódigo
    pruebas = 0
    cambios = []

    while True:                        # línea 3 del pseudocódigo: repetir
        pasadas += 1                   # línea 4 del pseudocódigo
        mejoro = False
        pruebas_antes = pruebas        # para numerar las pruebas dentro de la pasada
        cambio = None
        for i in range(len(S)):        # línea 5 del pseudocódigo: posiciones de S, en orden de selección
            for w in V:                # línea 6 del pseudocódigo: w ∈ V \ S en orden creciente de id
                if w in en_S:
                    continue
                candidato = list(S)    # línea 7 del pseudocódigo: S' es S con S[i] reemplazado por w
                candidato[i] = w
                pruebas += 1
                valor_candidato = oraculo.valor(candidato)
                if valor_candidato > valorS + tolerancia:      # línea 8 del pseudocódigo
                    cambio = Cambio(pasadas, pruebas - pruebas_antes, S[i], w, valorS, valor_candidato)
                    en_S.remove(S[i])
                    en_S.add(w)
                    S = candidato                              # línea 9 del pseudocódigo
                    valorS = valor_candidato   # ya es f(S): no se vuelve a evaluar
                    mejoro = True
                    cambios.append(cambio)
                    break                                      # línea 10 del pseudocódigo: sale del ciclo de w
            if mejoro:
                break                                          # línea 10 del pseudocódigo: y del ciclo de i
        if traza is not None:
            traza.pasada_intercambio(pasadas, pruebas - pruebas_antes, cambio)
        if not mejoro or pasadas == max_pasadas:               # línea 11 del pseudocódigo
            break

    # línea 12 del pseudocódigo; si la última pasada todavía mejoró, solo pudo parar por el límite
    return ResultadoIntercambio(S, valorS, valor_inicial, pasadas, pruebas, cambios, por_limite=mejoro)
