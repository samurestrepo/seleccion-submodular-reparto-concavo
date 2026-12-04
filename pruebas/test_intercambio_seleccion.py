"""Búsqueda local por intercambio (red/intercambio_seleccion.py), su integración y el script que la compara.

Los números del caso de la profesora (k = 5 y k = 4) se verificaron antes con el oráculo del repositorio.
Todo lo que se escribe va a tmp_path.
"""

import csv
import json
import math
import sys
from pathlib import Path

import pytest

import ejecutar
from red.cobertura import OraculoCobertura
from red.entrada import instancia_desde_diccionario, leer_instancia
from red.exacto import seleccionar_exacto
from red.generador import generar_instancia_influencia
from red.intercambio_seleccion import MAX_PASADAS, Cambio, ResultadoIntercambio, intercambiar
from red.ronda import SOLO_BASE, ejecutar_ronda
from red.seleccion import seleccionar_nodos
from red.traza import a_texto
from red.verificacion import verificar_intercambio

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import comparar_intercambio  # noqa: E402
import sustentacion  # noqa: E402

PROFESORA = RAIZ / "casos" / "profesora" / "entrada_G2_red_15_nodos.json"
SOLO_BASE_MENSAJE = "el intercambio solo se aplica a la solución base"


def voraz_e_intercambio(instancia, k, **opciones):
    """(S del voraz, f del voraz, resultado del intercambio, oráculo del intercambio)."""
    S, f = seleccionar_nodos(instancia.crear_oraculo(), instancia.ids(), k)
    oraculo = instancia.crear_oraculo()
    return S, f, intercambiar(oraculo, instancia.ids(), S, **opciones), oraculo


def cobertura(conjuntos, k, B=4):
    """Instancia del formato propio con esos conjuntos (ids 1, 2, …) y u_i = ln(1 + x)."""
    nodos = [{"id": i, "cubre": sorted(c), "utilidad": {"tipo": "log", "a": 1}}
             for i, c in enumerate(conjuntos, start=1)]
    return instancia_desde_diccionario({"k": k, "B": B, "nodos": nodos}, "mano")


# ---------------------------------------------------------------- 1 y 2: el caso de la profesora

def test_profesora_k5_cambia_N14_por_N12():
    instancia = leer_instancia(PROFESORA)
    S, f, r, oraculo = voraz_e_intercambio(instancia, 5)
    assert S == ["N11", "N14", "N09", "N15", "N13"]
    assert r.S == ["N11", "N12", "N09", "N15", "N13"]      # N12 queda en la posición de N14
    assert math.isclose(r.valor, 145.90718, abs_tol=5e-6)
    assert math.isclose(r.valor_inicial, f, rel_tol=1e-12)
    assert (r.pasadas, r.pruebas, r.por_limite) == (2, 70, False)
    (cambio,) = r.cambios
    assert (cambio.pasada, cambio.prueba, cambio.sale, cambio.entra) == (1, 20, "N14", "N12")
    assert math.isclose(cambio.valor_antes, 145.57952, abs_tol=5e-6)
    assert math.isclose(cambio.valor_despues, r.valor, rel_tol=1e-12)
    assert oraculo.llamadas_valor == 1 + r.pruebas          # f(S) de la línea 1 y una por prueba
    assert oraculo.llamadas_ganancia == 0
    assert S == ["N11", "N14", "N09", "N15", "N13"]         # la lista del voraz no se modificó
    S_opt, OPT, _ = seleccionar_exacto(instancia.crear_oraculo(), instancia.ids(), 5)
    assert sorted(r.S) == S_opt and math.isclose(r.valor, OPT, rel_tol=1e-12)


def test_profesora_k4_el_voraz_ya_es_optimo_local():
    S, f, r, _ = voraz_e_intercambio(leer_instancia(PROFESORA), 4)
    assert r.S == S
    assert math.isclose(r.valor, 143.23160, abs_tol=5e-6) and math.isclose(r.valor, f, rel_tol=1e-12)
    assert (r.pasadas, r.pruebas, r.cambios, r.por_limite) == (1, 44, [], False)   # 4·(15 − 4) = 44


# ---------------------------------------------------------------- 3: entre el voraz y el óptimo

INSTANCIAS = [(8 + i % 7, 2 + i % 4, (0.3, 0.6, 1.0)[i % 3], 100 + i) for i in range(30)]


@pytest.mark.parametrize("N, k, densidad, semilla", INSTANCIAS)
def test_nunca_empeora_al_voraz_ni_pasa_del_optimo(N, k, densidad, semilla):
    instancia = instancia_desde_diccionario(generar_instancia_influencia(N, k, 20, densidad, semilla))
    S, _, r, oraculo = voraz_e_intercambio(instancia, k)
    _, OPT, _ = seleccionar_exacto(instancia.crear_oraculo(), instancia.ids(), k)
    f_voraz = instancia.crear_oraculo().valor(S)
    assert f_voraz <= r.valor + 1e-9 and r.valor <= OPT + 1e-9
    assert len(set(r.S)) == len(r.S) == k and set(r.S) <= set(instancia.ids())
    assert math.isclose(instancia.crear_oraculo().valor(r.S), r.valor, rel_tol=1e-12)
    assert not r.por_limite and oraculo.llamadas_valor == 1 + r.pruebas
    ultima = r.pruebas - sum(c.prueba for c in r.cambios)
    assert ultima == k * (N - k) and r.pasadas == len(r.cambios) + 1


# ---------------------------------------------------------------- ejemplos calculados a mano

def test_contraejemplo_de_la_parte_2_llega_al_optimo():
    # El voraz toma [1, 2] (5). Prueba 1: el nodo 3 en la posición 1 cubre 6. Pasada 2: 2 pruebas sin mejora.
    instancia = cobertura([{1, 2, 3, 4}, {1, 2, 5}, {3, 4, 6}], k=2)
    S, f, r, _ = voraz_e_intercambio(instancia, 2)
    assert (S, f) == ([1, 2], 5)
    assert (r.S, r.valor, r.pasadas, r.pruebas) == ([3, 2], 6, 2, 3)
    assert r.cambios == [Cambio(1, 1, 1, 3, 5, 6)]


def test_puede_quedarse_en_un_optimo_local():
    # El voraz toma {1, 4} (9); el óptimo {2, 3} (10) está a DOS cambios y ningún cambio solo mejora.
    instancia = cobertura([{1, 2, 3, 4, 5, 6}, {1, 2, 3, 7, 8}, {4, 5, 6, 9, 10}, {11, 12, 13}], k=2)
    S, f, r, _ = voraz_e_intercambio(instancia, 2)
    _, OPT, _ = seleccionar_exacto(instancia.crear_oraculo(), instancia.ids(), 2)
    assert (S, f, OPT) == ([1, 4], 9, 10)
    assert (r.S, r.valor, r.pasadas, r.pruebas, r.cambios) == ([1, 4], 9, 1, 4, [])


class OraculoFijo:
    """f dada por una tabla, para probar la tolerancia sin depender del redondeo."""

    def __init__(self, valores):
        self.valores = valores

    def valor(self, S):
        return self.valores[S[0]]


@pytest.mark.parametrize("mejora, cambia", [(5e-10, False), (1e-9, False), (2e-9, True)])
def test_una_diferencia_dentro_de_la_tolerancia_no_es_mejora(mejora, cambia):
    r = intercambiar(OraculoFijo({1: 0.0, 2: mejora}), [1, 2], [1])
    assert (r.S == [2]) is cambia


# ---------------------------------------------------------------- 4: el límite de pasadas

def test_una_sola_pasada_con_mejora_para_por_el_limite():
    _, _, r, _ = voraz_e_intercambio(leer_instancia(PROFESORA), 5, max_pasadas=1)
    assert (r.pasadas, r.pruebas, r.por_limite) == (1, 20, True)
    assert r.S == ["N11", "N12", "N09", "N15", "N13"]


def test_una_sola_pasada_sin_mejora_no_cuenta_como_limite():
    _, _, r, _ = voraz_e_intercambio(leer_instancia(PROFESORA), 4, max_pasadas=1)
    assert (r.pasadas, r.pruebas, r.por_limite) == (1, 44, False)


def test_max_pasadas_menor_que_1_es_un_error():
    assert MAX_PASADAS == 50
    with pytest.raises(ValueError):
        intercambiar(OraculoCobertura({1: set()}), [1], [1], max_pasadas=0)
    with pytest.raises(ValueError):
        ejecutar_ronda(leer_instancia(PROFESORA), 1, intercambio=True, max_pasadas=0)


# ---------------------------------------------------------------- la ronda

def sin_tiempos(resultado):
    return {clave: valor for clave, valor in resultado.items() if clave != "tiempos_segundos"}


def test_sin_intercambio_la_ronda_es_la_de_siempre():
    instancia = leer_instancia(PROFESORA)
    resultado = ejecutar_ronda(instancia)      # R por omisión, como en las evidencias entregadas
    assert sin_tiempos(resultado) == sin_tiempos(ejecutar_ronda(instancia, intercambio=False))
    assert "intercambio" not in resultado and "intercambio" not in resultado["verificaciones"]
    assert "intercambio" not in resultado["tiempos_segundos"] and "S_repartido" not in resultado["seleccion"]
    assert "pasadas_intercambio" not in resultado["traza"]
    assert "intercambio" not in a_texto(resultado)
    # Contra las evidencias entregadas (solo lectura)
    guardado = json.loads((RAIZ / "resultados" / "profesora" / "entrada_G2_red_15_nodos" / "salida.json")
                          .read_text(encoding="utf-8"))
    assert resultado["seleccion"] == guardado["seleccion"] and resultado["reparto"] == guardado["reparto"]
    assert resultado["verificaciones"] == guardado["verificaciones"]


def test_ronda_con_intercambio_reparte_sobre_el_equipo_mejorado():
    resultado = ejecutar_ronda(leer_instancia(PROFESORA), 3, intercambio=True)
    assert resultado["todas_cumplen"]
    r = resultado["intercambio"]
    assert r["S_voraz"] == ["N11", "N14", "N09", "N15", "N13"]
    assert math.isclose(r["valor_voraz"], 145.57952, abs_tol=5e-6)
    assert r["S_final"] == resultado["seleccion"]["S"] == ["N11", "N12", "N09", "N15", "N13"]
    assert r["valor_final"] == resultado["seleccion"]["valor"]
    assert (r["pasadas"], r["pruebas"], r["por_limite"]) == (2, 70, False)
    assert resultado["seleccion"]["S_repartido"] == "S final de la búsqueda local por intercambio"
    assert resultado["seleccion"]["llamadas_ganancia"] == 65          # el conteo del voraz no cambia
    assert resultado["seleccion"]["llamadas_valor"] == 1
    assert list(resultado["reparto"]["x"]) == r["S_final"]
    assert resultado["reparto"]["utilidad"] == pytest.approx(92.1669, abs=5e-5)
    assert set(resultado["tiempos_segundos"]["intercambio"]) == {"mediana", "minimo", "maximo"}
    nombres = [v["nombre"] for v in resultado["verificaciones"]["intercambio"]]
    assert nombres == ["S final ⊆ V", "S final sin repetidos", "|S final| = k",
                       "f(S final) recalculada = valor reportado", "f(S final) ≥ f(S del voraz)",
                       "última pasada sin mejora = k·(N − k) pruebas"]

    texto = a_texto(resultado)
    assert ("== Búsqueda local por intercambio ==\n"
            "  Pasada 1, prueba 20: sale N14, entra N12; f = 145.5795 → 145.9072\n"
            "  Pasada 2: 50 pruebas, ninguna mejora\n"
            "  Resultado: S = ['N11', 'N12', 'N09', 'N15', 'N13'], f(S) = 145.9072 (voraz: 145.5795), "
            "pasadas = 2, pruebas = 70\n") in texto
    parte2 = texto.index("== Parte 2")
    seccion = texto.index("== Búsqueda local")
    assert parte2 < seccion < texto.index("== Parte 1")
    assert "Resultado: S = ['N11', 'N14', 'N09', 'N15', 'N13'], f(S) = 145.5795" in texto[parte2:seccion]


def test_ronda_que_para_por_el_limite():
    resultado = ejecutar_ronda(leer_instancia(PROFESORA), 1, intercambio=True, max_pasadas=1)
    assert resultado["todas_cumplen"] and resultado["intercambio"]["por_limite"]
    assert len(resultado["verificaciones"]["intercambio"]) == 5     # no se exige la última pasada completa
    assert "paró por el límite de 1 pasadas" in a_texto(resultado)


@pytest.mark.parametrize("cambios, falla", [
    ({"S": ["N11", "N12", "N09", "N15", "XX"]}, "S final ⊆ V"),
    ({"S": ["N11", "N12", "N09", "N15", "N15"]}, "S final sin repetidos"),
    ({"S": ["N11", "N12"]}, "|S final| = k"),
    ({"valor": 150.0}, "f(S final) recalculada = valor reportado"),
    ({"S": ["N01", "N02", "N03", "N04", "N05"]}, "f(S final) ≥ f(S del voraz)"),
    ({"pruebas": 69}, "última pasada sin mejora = k·(N − k) pruebas"),
])
def test_la_verificacion_detecta_cada_falla(cambios, falla):
    instancia = leer_instancia(PROFESORA)
    _, f, r, _ = voraz_e_intercambio(instancia, 5)
    assert isinstance(r, ResultadoIntercambio)
    lista = verificar_intercambio(instancia, instancia.crear_oraculo(), r._replace(**cambios), f)
    assert falla in [v.nombre for v in lista if not v.cumple]


# ---------------------------------------------------------------- 6: línea de comandos y runner

@pytest.mark.parametrize("variante", ["a", "b", "c1", "c2"])
def test_intercambio_con_variante_es_un_error_claro(variante, tmp_path, capsys):
    assert SOLO_BASE == SOLO_BASE_MENSAJE
    with pytest.raises(ValueError, match=SOLO_BASE_MENSAJE):
        ejecutar_ronda(leer_instancia(PROFESORA), 1, "a", intercambio=True)
    for principal in (ejecutar.main, sustentacion.main):
        with pytest.raises(SystemExit) as salida:
            principal([str(PROFESORA), "--intercambio", "--variante", variante, "--salida", str(tmp_path)])
        assert salida.value.code == 2
        assert SOLO_BASE_MENSAJE in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_ejecutar_con_intercambio_escribe_las_evidencias(tmp_path, capsys):
    codigo = ejecutar.main([str(PROFESORA), "--intercambio", "--repeticiones", "1", "--salida", str(tmp_path)])
    consola = capsys.readouterr().out
    assert codigo == 0 and "pasadas = 2, pruebas = 70" in consola
    carpeta = tmp_path / "entrada_G2_red_15_nodos"
    assert "== Búsqueda local por intercambio ==" in (carpeta / "traza.txt").read_text(encoding="utf-8")
    traza = json.loads((carpeta / "traza.json").read_text(encoding="utf-8"))
    assert [p["pruebas"] for p in traza["pasadas_intercambio"]] == [20, 50]
    with open(tmp_path / "resumen.csv", encoding="utf-8", newline="") as archivo:
        (fila,) = list(csv.DictReader(archivo))
    assert fila["S"] == "N11 N12 N09 N15 N13"


def test_ejecutar_respeta_max_pasadas(tmp_path):
    assert ejecutar.main([str(PROFESORA), "--intercambio", "--max-pasadas", "1", "--repeticiones", "1",
                          "--salida", str(tmp_path)]) == 0
    salida = json.loads((tmp_path / "entrada_G2_red_15_nodos" / "salida.json").read_text(encoding="utf-8"))
    assert (salida["intercambio"]["pasadas"], salida["intercambio"]["por_limite"]) == (1, True)


def test_runner_con_intercambio_muestra_antes_y_despues(tmp_path, capsys):
    codigo = sustentacion.main([str(PROFESORA), "--intercambio", "--k", "4", "5", "15", "--repeticiones", "1",
                                "--salida", str(tmp_path)])
    consola = capsys.readouterr().out
    assert codigo == 1                                   # k = 15 se rechaza y las otras dos corren
    assert "razón antes, f(S)/OPT = 0.997754 [DIFIERE]" in consola
    assert "razón después, f(S)/OPT = 1.000000 [COINCIDE]" in consola
    assert "pasada 1, prueba 20: sale N14, entra N12" in consola
    assert "ningún intercambio mejora" in consola
    assert max(len(l) for l in consola.splitlines() if not l.startswith(("Comando:", "Escrito:"))) <= 100
    (ruta,) = tmp_path.glob("*.csv")
    assert "intercambio" in ruta.name                    # no pisa la salida de la base
    with open(ruta, encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert [f["pasadas"] for f in filas] == ["1", "2", ""]
    assert [f["pruebas"] for f in filas] == ["44", "70", ""]
    assert float(filas[1]["f voraz"]) == pytest.approx(145.57952)
    assert float(filas[1]["f interc."]) == pytest.approx(145.90718, abs=5e-6)
    assert float(filas[1]["OPT"]) == pytest.approx(145.90718, abs=5e-6)
    assert float(filas[1]["razón antes"]) == pytest.approx(0.997754, abs=5e-7)
    assert float(filas[1]["razón después"]) == pytest.approx(1.0)


# ---------------------------------------------------------------- el experimento

def test_comparar_intercambio_20_instancias(tmp_path):
    assert comparar_intercambio.main(["--salida", str(tmp_path)]) == 0
    with open(tmp_path / "comparacion.csv", encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert len(filas) == 20
    for f in filas:
        assert 10 <= int(f["N"]) <= 16 and 3 <= int(f["k"]) <= 6
        assert float(f["f_voraz"]) <= float(f["f_intercambio"]) + 1e-9 <= float(f["OPT"]) + 2e-9
        assert float(f["t_voraz_s"]) > 0 and float(f["t_intercambio_s"]) > 0
    texto = (tmp_path / "comparacion.md").read_text(encoding="utf-8")
    assert "## Resumen" in texto and "Promedio de pruebas" in texto
    # Los CSV del repositorio coinciden en todo lo que no es reloj
    with open(RAIZ / "resultados" / "variantes" / "intercambio" / "comparacion.csv",
              encoding="utf-8", newline="") as archivo:
        guardadas = list(csv.DictReader(archivo))
    for nueva, vieja in zip(filas, guardadas, strict=True):
        for columna, valor in nueva.items():
            if columna.startswith("t_"):
                continue
            if columna in ("f_voraz", "f_intercambio", "OPT", "razon_antes", "razon_despues"):
                assert float(valor) == pytest.approx(float(vieja[columna]), rel=1e-12)
            else:
                assert valor == vieja[columna]


@pytest.mark.parametrize("razon, esperado", [(1.0, "1.000000"), (1.0 + 2e-16, "1.000000"),
                                             (0.9999999999, "1.000000"), (0.9999999, "0.999999"),
                                             (0.9977539, "0.997753")])
def test_la_razon_no_se_redondea_a_favor(razon, esperado):
    assert comparar_intercambio.texto_razon(razon) == esperado


@pytest.mark.parametrize("opcion", ["--help", "-h"])
def test_comparar_intercambio_ayuda_no_ejecuta(opcion, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as salida:
        comparar_intercambio.main([opcion])
    assert salida.value.code == 0 and not list(tmp_path.iterdir())
