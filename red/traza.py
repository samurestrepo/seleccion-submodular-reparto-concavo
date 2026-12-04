"""Traza de una ronda: el paso a paso de los dos voraces, en texto y en JSON.

Los algoritmos llaman a paso_seleccion y unidad_reparto (línea 9 de
SELECCIONAR-NODOS y línea 7 de REPARTIR-PRESUPUESTO). Lo demás lo agrega ronda.py.
Si un caso se rechaza, los algoritmos no corren y la traza guarda el motivo.
"""

import json


def _numero(valor):
    """Formato corto para la traza: enteros sin decimales, el resto con 4."""
    if isinstance(valor, int) or float(valor).is_integer():
        return str(int(valor))
    return f"{valor:.4f}"


class Traza:
    """Guarda los pasos de la Parte 2, las unidades de la Parte 1 y el motivo de un rechazo."""

    def __init__(self):
        self.pasos_seleccion = []
        self.unidades_reparto = []
        self.pasadas_intercambio = []   # solo con la búsqueda local por intercambio
        self.motivo_rechazo = None   # lista de textos si el caso se rechazó; None si corrió

    def paso_seleccion(self, paso, aportes, elegido, ganancia, valor):
        """Un paso del voraz de selección: Δ de cada candidato, el elegido y f(S) después."""
        self.pasos_seleccion.append({
            "paso": paso,
            "aportes": [{"nodo": v, "ganancia": d} for v, d in aportes],
            "elegido": elegido,
            "ganancia_elegido": ganancia,
            "valor_despues": valor,
        })

    def paso_seleccion_costos(self, paso, aportes, elegido, ganancia, valor, costo_despues):
        """Un paso del voraz por cociente (variante a): Δ, c y Δ/c de cada candidato que cabe, el elegido,
        f(S) y Σ c(S) después. aportes: lista de (v, Δ, c(v))."""
        self.pasos_seleccion.append({
            "paso": paso,
            "aportes": [{"nodo": v, "ganancia": d, "costo": c, "cociente": d / c} for v, d, c in aportes],
            "elegido": elegido,
            "ganancia_elegido": ganancia,
            "valor_despues": valor,
            "costo_despues": costo_despues,
        })

    def pasada_intercambio(self, pasada, pruebas, cambio):
        """Una pasada de la búsqueda local: cuántas pruebas hizo y el Cambio aceptado (None si no mejoró)."""
        self.pasadas_intercambio.append({
            "pasada": pasada,
            "pruebas": pruebas,
            "cambio": None if cambio is None else cambio._asdict(),
        })

    def unidad_reparto(self, unidad, nodo, ganancia):
        """Una unidad del reparto: qué nodo la recibe y cuánto aporta."""
        self.unidades_reparto.append({"unidad": unidad, "nodo": nodo, "ganancia": ganancia})

    def entrada_rechazada(self, motivos):
        """Anota por qué el caso no se ejecutó. motivos: lista de textos."""
        self.motivo_rechazo = motivos

    def a_diccionario(self):
        """La traza como diccionario para JSON. "motivo_rechazo" solo aparece si hubo rechazo, y
        "pasadas_intercambio" solo si se corrió la búsqueda local."""
        datos = {"pasos_seleccion": self.pasos_seleccion, "unidades_reparto": self.unidades_reparto}
        if self.pasadas_intercambio:
            datos["pasadas_intercambio"] = self.pasadas_intercambio
        if self.motivo_rechazo is not None:
            datos["motivo_rechazo"] = self.motivo_rechazo
        return datos


def escribir_json(ruta, datos):
    """Escribe cualquier diccionario como JSON legible (UTF-8, con sangría)."""
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)


def _lineas_informativo(informativo):
    """La sección "Informativo" del reporte: datos de las variantes que no son verificaciones."""
    a = informativo["variante_a"]
    b = informativo["variante_b"]
    return [
        "== Informativo (no es una verificación) ==",
        f"  Variante (a): Σ costo_participacion de S = {_numero(a['suma_costos_de_S'])} frente a "
        f"presupuesto_costos_participacion_por_ronda = "
        f"{_numero(a['presupuesto_costos_participacion_por_ronda'])}; {a['nota']}",
        f"  Variante (b): numero_rondas = {b['numero_rondas']}; {b['nota']}",
        "",
    ]


def _lineas_intercambio(resultado):
    """La sección de la búsqueda local: una línea por pasada y el resultado. Tiempo O(pasadas + k)."""
    r = resultado["intercambio"]
    lineas = ["== Búsqueda local por intercambio =="]
    for p in resultado["traza"]["pasadas_intercambio"]:
        c = p["cambio"]
        if c is None:
            lineas.append(f"  Pasada {p['pasada']}: {p['pruebas']} pruebas, ninguna mejora")
        else:
            lineas.append(f"  Pasada {p['pasada']}, prueba {c['prueba']}: sale {c['sale']}, entra {c['entra']}; "
                          f"f = {_numero(c['valor_antes'])} → {_numero(c['valor_despues'])}")
    limite = f"; paró por el límite de {r['max_pasadas']} pasadas" if r["por_limite"] else ""
    lineas.append(f"  Resultado: S = {r['S_final']}, f(S) = {_numero(r['valor_final'])} "
                  f"(voraz: {_numero(r['valor_voraz'])}), pasadas = {r['pasadas']}, pruebas = {r['pruebas']}{limite}")
    lineas.append("")
    return lineas


def a_texto(resultado):
    """Convierte el resultado de una ronda (ver ronda.py) en un reporte de texto.

    Sirve también para un caso rechazado: ese reporte trae la entrada y el motivo.
    Tiempo O(tamaño del resultado).
    """
    lineas = []
    e = resultado["entrada"]
    lineas.append(f"CASO: {resultado['caso']}")
    if e["N"] is None:
        lineas.append("N, k y B: no se pudieron leer del archivo")
    else:
        lineas.append(f"N = {e['N']}, k = {e['k']}, B = {e['B']}")
    if "variante" in resultado:   # variante (a): L reemplaza a k (Supuesto ❓, decisión 35)
        va = resultado["variante"]
        lineas.append(f"VARIANTE ({va['nombre']}): costos de participación, L = {_numero(va['L'])}; "
                      f"{va['algoritmo']}. Supuesto ❓: L reemplaza a k")
    lineas.append("")

    lineas.append("== Verificación de la entrada ==")
    for v in resultado["verificaciones"]["entrada"]:
        lineas.append(f"  [{'OK' if v['cumple'] else 'FALLA'}] {v['nombre']}: {v['detalle']}")
    lineas.append("")

    if "seleccion" not in resultado:
        lineas.append("== Caso rechazado: los algoritmos no se ejecutaron ==")
        for motivo in resultado["traza"]["motivo_rechazo"]:
            lineas.append(f"  Motivo: {motivo}")
        lineas.append("")
        lineas.append("TODAS LAS VERIFICACIONES: HAY FALLAS")
        return "\n".join(lineas) + "\n"

    s = resultado["seleccion"]
    if "variante" in resultado:
        lineas.append("== Parte 2: selección de nodos (variante a: voraz por cociente Δ/c entre los que caben) ==")
    else:
        lineas.append("== Parte 2: selección de nodos (voraz) ==")
    for p in resultado["traza"]["pasos_seleccion"]:
        if "costo_despues" in p:   # paso del voraz por cociente: se muestra Δ/c
            aportes = ", ".join(f"Δ/c({a['nodo']}) = {_numero(a['ganancia'])}/{_numero(a['costo'])} = "
                                f"{_numero(a['cociente'])}" for a in p["aportes"])
            lineas.append(f"  Paso {p['paso']}: {aportes}")
            lineas.append(f"    → elige el nodo {p['elegido']} (Δ = {_numero(p['ganancia_elegido'])}); "
                          f"f(S) = {_numero(p['valor_despues'])}; Σ c(S) = {_numero(p['costo_despues'])}")
        else:
            aportes = ", ".join(f"Δ({a['nodo']}) = {_numero(a['ganancia'])}" for a in p["aportes"])
            lineas.append(f"  Paso {p['paso']}: {aportes}")
            lineas.append(f"    → elige el nodo {p['elegido']} (Δ = {_numero(p['ganancia_elegido'])}); "
                          f"f(S) = {_numero(p['valor_despues'])}")
    if "variante" in resultado:
        lineas.append(f"  Resultado: S = {s['S']}, f(S) = {_numero(s['valor'])}, Σ c(S) = {_numero(s['costo'])} "
                      f"≤ L = {_numero(resultado['variante']['L'])}; origen = {s['origen']}; "
                      f"evaluaciones de f = {s['evaluaciones']}")
    else:
        voraz = s   # con la búsqueda local, "seleccion" trae el S final: el del voraz está en "intercambio"
        if "intercambio" in resultado:
            voraz = {"S": resultado["intercambio"]["S_voraz"], "valor": resultado["intercambio"]["valor_voraz"]}
        lineas.append(f"  Resultado: S = {voraz['S']}, f(S) = {_numero(voraz['valor'])}, "
                      f"llamadas a Δ = {s['llamadas_ganancia']}")
    lineas.append("")
    if "intercambio" in resultado:
        lineas.extend(_lineas_intercambio(resultado))

    lineas.append("== Parte 1: reparto del presupuesto (voraz con montículo) ==")
    for u in resultado["traza"]["unidades_reparto"]:
        lineas.append(f"  Unidad {u['unidad']}: al nodo {u['nodo']} (Δ = {_numero(u['ganancia'])})")
    r = resultado["reparto"]
    reparto = ", ".join(f"x_{i} = {x}" for i, x in r["x"].items())
    lineas.append(f"  Resultado: {reparto}; utilidad total = {r['utilidad']:.6f}")
    lineas.append("")

    for parte, titulo in (("seleccion", "Parte 2"), ("intercambio", "Búsqueda local"), ("reparto", "Parte 1"),
                          ("ejecucion", "Ejecución")):
        if parte not in resultado["verificaciones"]:   # "intercambio" solo existe con la búsqueda local
            continue
        lineas.append(f"== Verificación: {titulo} ==")
        for v in resultado["verificaciones"][parte]:
            lineas.append(f"  [{'OK' if v['cumple'] else 'FALLA'}] {v['nombre']}: {v['detalle']}")
        lineas.append("")

    if "informativo" in resultado:
        lineas.extend(_lineas_informativo(resultado["informativo"]))

    t = resultado["tiempos_segundos"]
    lineas.append(f"== Tiempos: mediana de {t['repeticiones']} repeticiones "
                  "(solo los algoritmos, sin lectura ni escritura) ==")
    lineas.append(f"  Parte 2 (selección): {t['seleccion']['mediana']:.9f} s")
    if "intercambio" in t:
        lineas.append(f"  Búsqueda local:      {t['intercambio']['mediana']:.9f} s")
    lineas.append(f"  Parte 1 (reparto):   {t['reparto']['mediana']:.9f} s")
    lineas.append("")
    lineas.append(f"TODAS LAS VERIFICACIONES: {'CUMPLEN' if resultado['todas_cumplen'] else 'HAY FALLAS'}")
    return "\n".join(lineas) + "\n"
