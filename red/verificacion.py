"""Comprobación de las restricciones de entrada y de salida (informe 6.6).

Cada función devuelve una lista de Verificacion; ninguna lanza excepciones,
para que TODAS las comprobaciones queden en la traza aunque alguna falle.
"""

import math

TOLERANCIA = 1e-9  # para comparar números con decimales (sumas de logaritmos y raíces)


class Verificacion:
    """Una comprobación: su nombre, si se cumple y un detalle legible."""

    def __init__(self, nombre, cumple, detalle):
        self.nombre = nombre
        self.cumple = cumple
        self.detalle = detalle

    def a_diccionario(self):
        """La comprobación como diccionario, listo para escribirlo en JSON."""
        return {"nombre": self.nombre, "cumple": self.cumple, "detalle": self.detalle}


def _iguales(a, b):
    """True si a y b coinciden salvo el error de redondeo de los decimales."""
    return math.isclose(a, b, rel_tol=TOLERANCIA, abs_tol=TOLERANCIA)


def _ids_repetidos(ids):
    """Los ids que aparecen más de una vez, en orden. Tiempo O(N) esperado (usa un set)."""
    vistos = set()
    repetidos = set()
    for i in ids:
        if i in vistos:
            repetidos.add(i)
        vistos.add(i)
    return sorted(repetidos)


def verificar_entrada(instancia):
    """Restricciones de la entrada: k < N, B ≥ 0, ids únicos, cada u_i creciente y cóncava.

    Cada familia revisa su forma en {0, …, B}: log y raíz en O(1) mirando a > 0; tabla
    recorriendo su lista (Δ(x) ≥ 0 si x < B; Δ(x + 1) ≤ Δ(x) si x + 1 < B).
    Tiempo O(N + Σ_i min(L_i, B)) esperado, con L_i = largo de la tabla del nodo i
    (0 en log y raíz). NO se incluye en los tiempos medidos.
    """
    resultado = []
    N, k, B = instancia.N, instancia.k, instancia.B

    resultado.append(Verificacion("1 ≤ k < N", 1 <= k < N, f"k = {k}, N = {N}"))
    resultado.append(Verificacion("B ≥ 0", B >= 0, f"B = {B}"))

    repetidos = _ids_repetidos(instancia.ids())
    resultado.append(Verificacion("ids únicos", not repetidos,
                                  "sin repetidos" if not repetidos else f"repetidos: {repetidos}"))

    malos = []
    for nodo in instancia.nodos:
        problema = nodo.utilidad.revisar_forma(B, TOLERANCIA)
        if problema is not None:
            malos.append(f"nodo {nodo.id}: {problema}")
    resultado.append(Verificacion("cada u_i creciente y cóncava en {0, …, B}", not malos,
                                  "todas cumplen" if not malos else "; ".join(malos)))

    if instancia.vecinos is not None:   # solo el oráculo de influencia tiene pesos
        resultado.append(_verificar_pesos(instancia.vecinos))
    return resultado


def _verificar_pesos(vecinos):
    """Cada peso de influencia en [0, 1]; fuera de ahí f deja de ser monótona y submodular.

    Recibe id → {vecino: peso}. Cada arista está en sus dos puntas: se reporta una sola vez.
    Tiempo O(N + A), con A = número de aristas.
    """
    malos = []
    for v, adyacentes in vecinos.items():
        for w, peso in adyacentes.items():
            if v < w and not 0 <= peso <= 1:
                malos.append(f"{{{v}, {w}}}: {peso}")
    return Verificacion("cada peso de influencia en [0, 1]", not malos,
                        "todos cumplen" if not malos else "; ".join(malos))


def verificar_seleccion(instancia, oraculo, S, valorS):
    """Parte 2: S ⊆ V, sin repetidos, |S| ≤ k, y valorS = f(S) recalculada desde cero.

    valorS se compara con tolerancia: con influencia f es real y lleva error de redondeo.
    """
    resultado = []
    V = set(instancia.ids())
    resultado.append(Verificacion("S ⊆ V", set(S) <= V, f"S = {S}"))
    resultado.append(Verificacion("S sin repetidos", len(set(S)) == len(S), f"|S| = {len(S)}"))
    resultado.append(Verificacion("|S| ≤ k", len(S) <= instancia.k, f"|S| = {len(S)}, k = {instancia.k}"))
    recalculado = oraculo.valor([v for v in S if v in V])   # un id ajeno ya falló arriba; no debe lanzar KeyError
    resultado.append(Verificacion("valor acumulado = f(S) recalculada", _iguales(recalculado, valorS),
                                  f"acumulado = {valorS}, recalculado = {recalculado}"))
    return resultado


def verificar_conteo_llamadas(N, k, llamadas):
    """Las llamadas a Δ deben ser exactamente k·N − k(k−1)/2 (informe 6.3)."""
    esperado = k * N - k * (k - 1) // 2
    return [Verificacion("llamadas a Δ = k·N − k(k−1)/2", llamadas == esperado,
                         f"contadas = {llamadas}, fórmula = {esperado}")]


def verificar_intercambio(instancia, oraculo, resultado, valor_voraz):
    """Búsqueda local: S final ⊆ V, sin repetidos y |S| = k; f(S final) recalculada = valor reportado;
    f(S final) ≥ f(S del voraz); y, si no paró por límite, la última pasada hizo k·(N − k) pruebas.

    resultado: un ResultadoIntercambio. valor_voraz: f del S del voraz. La última pasada no tiene cambio,
    así que sus pruebas son el total menos las de las pasadas anteriores (cada una terminó en su cambio).
    Tiempo O(N + k + pasadas) más `valor(S)`.
    """
    S, k, N = resultado.S, instancia.k, instancia.N
    V = set(instancia.ids())
    recalculado = oraculo.valor([v for v in S if v in V])
    lista = [
        Verificacion("S final ⊆ V", set(S) <= V, f"S = {S}"),
        Verificacion("S final sin repetidos", len(set(S)) == len(S), f"|S| = {len(S)}"),
        Verificacion("|S final| = k", len(S) == k, f"|S| = {len(S)}, k = {k}"),
        Verificacion("f(S final) recalculada = valor reportado", _iguales(recalculado, resultado.valor),
                     f"reportado = {resultado.valor}, recalculado = {recalculado}"),
        Verificacion("f(S final) ≥ f(S del voraz)", recalculado >= valor_voraz or _iguales(recalculado, valor_voraz),
                     f"final = {recalculado}, voraz = {valor_voraz}"),
    ]
    if not resultado.por_limite:
        ultima = resultado.pruebas - sum(cambio.prueba for cambio in resultado.cambios)
        lista.append(Verificacion("última pasada sin mejora = k·(N − k) pruebas", ultima == k * (N - k),
                                  f"contadas = {ultima}, fórmula = {k * (N - k)}"))
    return lista


def verificar_reparto(S, B, utilidades, resultado_reparto, topes=None):
    """Parte 1: x_i entero en [0, B] y ≤ c_i, Σ x_i = mín(B, Σ c_i), y la utilidad coincide con Σ u_i(x_i).

    topes: id → c_i; un nodo que no aparece no tiene tope (y entonces mín(B, Σ c_i) = B).
    Las extracciones deben ser Σ x_i; las inserciones, Σ x_i menos los nodos que llegaron a su tope,
    porque esos no vuelven al montículo. Un nodo con tope 0 nunca entró, así que no se descuenta.
    La línea "x_i ≤ c_i" solo aparece si la instancia tiene topes. Tiempo O(|S|).
    """
    topes = topes or {}
    resultado = []
    x = resultado_reparto.x
    fuera = [i for i in S if not (isinstance(x[i], int) and 0 <= x[i] <= B)]
    resultado.append(Verificacion("cada x_i entero con 0 ≤ x_i ≤ B", not fuera,
                                  "todos cumplen" if not fuera else f"fallan: {fuera}"))
    if topes:
        pasados = [i for i in S if i in topes and x[i] > topes[i]]
        topes_de_S = {str(i): topes[i] for i in S if i in topes}
        resultado.append(Verificacion("cada x_i ≤ c_i", not pasados,
                                      f"c = {topes_de_S}" if not pasados else f"fallan: {pasados}"))
    suma = sum(x[i] for i in S)
    esperado = min(B, sum(topes.get(i, B) for i in S))
    resultado.append(Verificacion("Σ x_i = mín(B, Σ c_i)", suma == esperado,
                                  f"Σ x_i = {suma}, mín(B, Σ c_i) = {esperado}, B = {B}"))
    # Un x_i fuera de rango ya falló arriba; evaluar u_i con él no tendría sentido o lanzaría una excepción
    recalculada = sum(utilidades[i].valor(x[i]) for i in S if i not in fuera)
    resultado.append(Verificacion("utilidad acumulada = Σ u_i(x_i) recalculada",
                                  math.isfinite(recalculada) and _iguales(recalculada, resultado_reparto.utilidad),
                                  f"acumulada = {resultado_reparto.utilidad:.6f}, recalculada = {recalculada:.6f}"))
    en_su_tope = sum(1 for i in S if i in topes and 0 < topes[i] == x[i])
    resultado.append(Verificacion("extracciones = Σ x_i e inserciones = Σ x_i − nodos en su tope",
                                  resultado_reparto.extracciones == suma
                                  and resultado_reparto.inserciones == suma - en_su_tope,
                                  f"extracciones = {resultado_reparto.extracciones}, "
                                  f"inserciones = {resultado_reparto.inserciones}, "
                                  f"Σ x_i = {suma}, nodos en su tope = {en_su_tope}"))
    return resultado


def verificar_variante_a(instancia):
    """Variante (a): cada nodo tiene costo c(v) > 0 y existe el presupuesto L ≥ 0 (decisión 35).

    Solo se llama cuando se pide la variante. Un costo ausente o ≤ 0, o un L ausente o < 0, es una
    falla de entrada: la ronda no corre. Tiempo O(N).
    """
    costos = instancia.costos()
    malos = [str(nodo.id) for nodo in instancia.nodos
             if nodo.id not in costos or not costos[nodo.id] > 0]
    L = instancia.presupuesto_costos
    return [
        Verificacion("variante (a): cada costo de participación c(v) > 0", not malos,
                     "todos cumplen" if not malos else f"sin costo o con costo ≤ 0: {malos}"),
        Verificacion("variante (a): presupuesto de participación L ≥ 0", L is not None and L >= 0,
                     f"L = {L}" if L is not None else "falta presupuesto_costos"),
    ]


def verificar_seleccion_costos(instancia, oraculo, S, valorS, costos, L):
    """Variante (a): S ⊆ V, sin repetidos, Σ c(S) ≤ L (en lugar de |S| ≤ k) y valorS = f(S) recalculada.

    Supuesto ❓: la restricción de costos reemplaza a |S| ≤ k (decisión 35). Tiempo O(|S|) más `valor(S)`.
    """
    resultado = []
    V = set(instancia.ids())
    resultado.append(Verificacion("S ⊆ V", set(S) <= V, f"S = {S}"))
    resultado.append(Verificacion("S sin repetidos", len(set(S)) == len(S), f"|S| = {len(S)}"))
    costo = sum(costos[v] for v in S if v in costos)
    resultado.append(Verificacion("Σ c(S) ≤ L (reemplaza a |S| ≤ k; Supuesto ❓)", costo <= L,
                                  f"Σ c(S) = {costo}, L = {L}, |S| = {len(S)}, k = {instancia.k}"))
    recalculado = oraculo.valor([v for v in S if v in V])
    resultado.append(Verificacion("valor acumulado = f(S) recalculada", _iguales(recalculado, valorS),
                                  f"acumulado = {valorS}, recalculado = {recalculado}"))
    return resultado


def verificar_conteo_evaluaciones_costos(N, S, origen, evaluaciones, llamadas_oraculo):
    """Variante (a), voraz modificado: el contador del algoritmo coincide con el del oráculo y respeta la cota.

    El voraz por cociente hace 1 evaluación (f(∅)) y en el paso j a lo sumo N − j + 1, y al menos una
    (la del elegido): 1 + |S| ≤ evaluaciones ≤ 1 + |S|·N − |S|(|S| − 1)/2, con |S| el tamaño de su S.
    Si ganó el mejor nodo solo (origen = "mejor_nodo_solo"), S no es el S del cociente y solo se exige
    la cota absoluta 1 + N(N + 1)/2 (todo entró). Tiempo O(1).
    """
    if origen == "cociente":
        inferior = 1 + len(S)
        superior = 1 + len(S) * N - len(S) * (len(S) - 1) // 2
    else:
        inferior = 1
        superior = 1 + N * (N + 1) // 2
    cumple = evaluaciones == llamadas_oraculo and inferior <= evaluaciones <= superior
    return [Verificacion("evaluaciones de f = contador del oráculo, dentro de la cota 1 + |S|·N − |S|(|S|−1)/2",
                         cumple, f"contadas = {evaluaciones}, oráculo = {llamadas_oraculo}, "
                                 f"cota [{inferior}, {superior}], origen = {origen}")]


def verificar_variante_b(T):
    """Variante (b): el número de rondas T debe ser un entero ≥ 1 (decisión 39). Tiempo O(1).

    Solo se llama cuando se pide la variante. T sale de `numero_rondas` (profesora), del campo opcional
    `rondas` (propio) o de --rondas; si no viene ninguno, vale 1.
    """
    return [Verificacion("variante (b): número de rondas T ≥ 1", isinstance(T, int) and T >= 1, f"T = {T}")]


def verificar_seleccion_ronda(candidatos, k_r, oraculo, S, valorS):
    """Variante (b), una ronda: S ⊆ candidatos, sin repetidos, |S| ≤ k_r y valorS = f(S) recalculada.

    Es `verificar_seleccion` con V = candidatos de la ronda y k = k_r = mín(k, |candidatos|).
    Tiempo O(|candidatos| + |S|) más `valor(S)`.
    """
    resultado = []
    V = set(candidatos)
    resultado.append(Verificacion("S_r ⊆ candidatos de la ronda", set(S) <= V, f"S_r = {S}"))
    resultado.append(Verificacion("S_r sin repetidos", len(set(S)) == len(S), f"|S_r| = {len(S)}"))
    resultado.append(Verificacion("|S_r| ≤ k_r = mín(k, |candidatos|)", len(S) <= k_r,
                                  f"|S_r| = {len(S)}, k_r = {k_r}, candidatos = {len(candidatos)}"))
    recalculado = oraculo.valor([v for v in S if v in V])
    resultado.append(Verificacion("valor acumulado = f(S_r) recalculada", _iguales(recalculado, valorS),
                                  f"acumulado = {valorS}, recalculado = {recalculado}"))
    return resultado


def verificar_cota_ronda(valor, OPT, k_r):
    """Variante (b): f(S_r) ≥ (1 − (1 − 1/k_r)^k_r)·OPT_r, la cota del voraz con k_r pasos, con tolerancia.

    OPT_r es el óptimo sobre los candidatos de ESA ronda (fuerza bruta); no es una cota sobre las T rondas.
    Con k_r = 0 no hay nada que elegir y la cota se cumple con 0 ≥ 0. Tiempo O(1).
    """
    cota = 1 - (1 - 1 / k_r) ** k_r if k_r >= 1 else 0.0
    minimo = cota * OPT
    cumple = valor >= minimo or _iguales(valor, minimo)
    return [Verificacion("f(S_r) ≥ (1 − (1 − 1/k_r)^k_r)·OPT_r (cota por ronda)", cumple,
                         f"f(S_r) = {valor}, OPT_r = {OPT}, cota = {cota:.6f}, cota·OPT_r = {minimo}")]


def verificar_variante_c(instancia):
    """Variante (c): la instancia trae grafo y todas las u_i son de la familia log (decisión 43). Tiempo O(N).

    Solo se llama cuando se pide la variante. Sin grafo (formato propio) no hay vecinos ni w_ij: el caso
    se rechaza. Los pesos en [0, 1] ya los revisa verificar_entrada.
    """
    con_grafo = instancia.vecinos is not None
    no_log = [nodo.id for nodo in instancia.nodos if nodo.utilidad.tipo != "log"]
    return [Verificacion("variante (c): la instancia trae grafo", con_grafo,
                         "formato de la profesora" if con_grafo else "el formato propio no trae grafo"),
            Verificacion("variante (c): cada u_i es a_i·ln(1 + x_i)", not no_log,
                         "todas cumplen" if not no_log else f"no son log: {no_log}")]


def verificar_reparto_c2(S, B, reparto, valor_U, topes=None):
    """Variante (c), modelo c2: x_i entero en [0, B] y ≤ c_i, Σ x_i = mín(B, Σ c_i), U(x) recalculada
    con valor_U, y pasos = Σ x_i (una unidad por paso). Tiempo O(|S|) más una evaluación de valor_U.
    """
    topes = topes or {}
    x = reparto.x
    fuera = [i for i in S if not (isinstance(x[i], int) and 0 <= x[i] <= min(B, topes.get(i, B)))]
    suma = sum(x[i] for i in S)
    esperado = min(B, sum(topes.get(i, B) for i in S))
    resultado = [
        Verificacion("cada x_i entero con 0 ≤ x_i ≤ mín(B, c_i)", not fuera,
                     "todos cumplen" if not fuera else f"fallan: {fuera}"),
        Verificacion("Σ x_i = mín(B, Σ c_i)", suma == esperado, f"Σ x_i = {suma}, mín(B, Σ c_i) = {esperado}"),
        Verificacion("pasos del voraz = Σ x_i", reparto.pasos == suma, f"pasos = {reparto.pasos}, Σ x_i = {suma}"),
    ]
    if not fuera:
        recalculada = valor_U(x)
        resultado.append(Verificacion("U(x) acumulada = U(x) recalculada", _iguales(recalculada, reparto.utilidad),
                                      f"acumulada = {reparto.utilidad:.6f}, recalculada = {recalculada:.6f}"))
    return resultado


def verificar_reparto_contra_exacto(modelo, utilidad, OPT, cota):
    """Variante (c): el voraz contra el óptimo de la enumeración. Tiempo O(1).

    c1: U = OPT (el voraz es exacto por §7.1.1; cota = 1). c2: U ≤ OPT y U ≥ cota·OPT, con
    cota = 1 − (1 − 1/B)^B (decisión 45). Con tolerancia, porque U lleva error de redondeo.
    """
    if modelo == "c1":
        return [Verificacion("c1: U del voraz = OPT de la enumeración", _iguales(utilidad, OPT),
                             f"U = {utilidad}, OPT = {OPT}")]
    minimo = cota * OPT
    return [Verificacion("c2: U del voraz ≤ OPT de la enumeración", utilidad <= OPT or _iguales(utilidad, OPT),
                         f"U = {utilidad}, OPT = {OPT}"),
            Verificacion("c2: U ≥ (1 − (1 − 1/B)^B)·OPT", utilidad >= minimo or _iguales(utilidad, minimo),
                         f"U = {utilidad}, cota = {cota:.6f}, cota·OPT = {minimo}")]
