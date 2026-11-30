"""Pruebas del runner de sustentación (scripts/sustentacion.py) y del registro de métricas (red/metricas.py).

Todas escriben en tmp_path (nunca en resultados/) y usan --repeticiones 1 para ir rápido.
"""

import csv
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import sustentacion  # noqa: E402
from red import metricas  # noqa: E402

PROFESORA = str(RAIZ / "casos" / "profesora" / "entrada_G2_red_15_nodos.json")
INVALIDO = str(RAIZ / "casos" / "invalidos" / "k_igual_a_N.json")


def correr(tmp_path, capsys, *opciones):
    """Corre el runner con salida en tmp_path. Devuelve (código, consola, filas del csv, líneas del .md, .txt)."""
    codigo = sustentacion.main([*opciones, "--repeticiones", "1", "--salida", str(tmp_path)])
    consola = capsys.readouterr().out
    (csv_ruta,) = tmp_path.glob("*.csv")
    with open(csv_ruta, encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    md = csv_ruta.with_suffix(".md").read_text(encoding="utf-8").splitlines()
    txt = csv_ruta.with_suffix(".txt").read_text(encoding="utf-8")
    return codigo, consola, filas, md, txt


def filas_md(md):
    """Las filas de datos de la tabla Markdown (sin encabezado ni separador)."""
    return [linea for linea in md if linea.startswith("| ") and not linea.startswith("| n |")]


# ---------------------------------------------------------------- el caso de la docente

def test_caso_de_la_docente_sin_tiempos(tmp_path, capsys):
    codigo, consola, filas, _, txt = correr(tmp_path, capsys, PROFESORA, "--sin-tiempos")
    assert codigo == 0
    assert "S, en el orden de selección = N11, N14, N09, N15, N13" in consola
    assert "f(S) = 145.57952" in consola
    assert "U total = 88.5640" in consola
    assert "reparto óptimo (PD, pd_reparto.py): U* = 88.5640 [COINCIDE]" in consola
    assert "llamadas a Δ = 65; esperado k·N − k(k−1)/2 = 5·15 − 10 = 65 [COINCIDE]" in consola
    assert "OPT = 145.90718" in consola                # el exacto: el voraz queda en 0.997754
    assert "Tiempos" not in consola and "t_sel" not in consola
    (fila,) = filas
    assert fila["S"] == "N11 N14 N09 N15 N13"
    assert float(fila["f(S)"]) == pytest.approx(145.57952)
    assert fila["reparto"] == "COINCIDE" and fila["cumple"] == "True"
    assert txt in consola                              # el .txt es la consola (sin la línea «Escrito:»)


def test_todas_las_lineas_caben_en_100_caracteres(tmp_path, capsys):
    _, consola, _, _, _ = correr(tmp_path, capsys, PROFESORA, "--k", "3", "4", "5",
                                 "--metricas", *metricas.METRICAS)
    lineas = [l for l in consola.splitlines() if not l.startswith(("Comando:", "Escrito:"))]
    assert max(len(l) for l in lineas) <= sustentacion.ANCHO


def test_sin_tiempos_es_determinista(tmp_path, capsys):
    _, _, _, md1, txt1 = correr(tmp_path, capsys, PROFESORA, "--k", "4", "5", "--sin-tiempos")
    _, _, _, md2, txt2 = correr(tmp_path, capsys, PROFESORA, "--k", "4", "5", "--sin-tiempos")
    assert txt1 == txt2 and md1 == md2


# ---------------------------------------------------------------- barridos

def test_barrido_de_tres_k_da_tres_bloques_y_tres_filas(tmp_path, capsys):
    codigo, consola, filas, md, _ = correr(tmp_path, capsys, PROFESORA, "--k", "3", "4", "5", "--sin-tiempos")
    assert codigo == 0
    assert [f"Corrida {n} de 3" in consola for n in (1, 2, 3)] == [True] * 3
    assert consola.count(sustentacion.SEPARADOR) == 4  # uno antes de cada bloque y uno antes del resumen
    assert [f["k"] for f in filas] == ["3", "4", "5"]
    assert len(filas_md(md)) == 3
    assert filas[2]["S"] == "N11 N14 N09 N15 N13"      # k = 5 es el caso de la docente


def test_valor_invalido_se_reporta_y_el_barrido_sigue(tmp_path, capsys):
    codigo, consola, filas, _, _ = correr(tmp_path, capsys, PROFESORA, "--k", "4", "15", "5", "--sin-tiempos")
    assert codigo == 1                                 # hubo una corrida rechazada
    assert "[RECHAZADA] no se ejecuta: 1 ≤ k < N: k = 15, N = 15" in consola
    assert [f["k"] for f in filas] == ["4", "15", "5"]
    assert filas[1]["S"].startswith("RECHAZADA") and filas[1]["cumple"] == "False"
    assert filas[0]["cumple"] == filas[2]["cumple"] == "True"


def test_barrido_de_B_y_archivo_invalido(tmp_path, capsys):
    codigo, consola, filas, _, _ = correr(tmp_path, capsys, PROFESORA, INVALIDO, "--B", "0", "10",
                                          "--sin-tiempos")
    assert codigo == 1
    assert len(filas) == 4                             # 2 casos × 2 valores de B
    assert [f["B"] for f in filas] == ["0", "10", "0", "10"]
    assert filas[0]["U"] == "0.0" and filas[0]["reparto"] == "COINCIDE"
    assert all(f["S"].startswith("RECHAZADA") for f in filas[2:])


def test_variante_b_da_un_bloque_por_ronda(tmp_path, capsys):
    codigo, consola, filas, _, _ = correr(tmp_path, capsys, PROFESORA, "--variante", "b", "--modo-fallo",
                                          "permanente", "--semilla-fallos", "3", "--sin-tiempos")
    assert codigo == 0
    assert [f["ronda"] for f in filas] == ["1", "2", "3"]
    assert [f["S"] for f in filas] == ["N11 N14 N09 N15 N13", "N09 N14 N12 N15 N10", "N14 N05 N12 N15 N10"]
    assert all(f["reparto"] == "COINCIDE" for f in filas)
    assert "ronda 3 de 3" in consola


@pytest.mark.parametrize("variante, S, U", [
    ("a", "N05 N09 N14 N11 N15 N01", "95.9552"),       # resultados/variantes/a_profesora/resumen.csv
    ("c1", "N11 N14 N09 N15 N13", "91.5670"),          # resultados/variantes/c1_profesora/resumen.csv
    ("c2", "N11 N14 N09 N15 N13", "99.2470"),          # resultados/variantes/c2_profesora/resumen.csv
])
def test_variantes_por_el_runner_dan_lo_de_sus_evidencias(tmp_path, capsys, variante, S, U):
    codigo, consola, filas, _, _ = correr(tmp_path, capsys, PROFESORA, "--variante", variante, "--sin-tiempos")
    assert codigo == 0
    assert filas[0]["S"] == S and f"{float(filas[0]['U']):.4f}" == U
    if variante == "c2":    # 302792 repartos: la enumeración no corre con el límite por omisión
        assert "exacto no calculado: 302792 repartos > 200000" in consola
    else:
        assert filas[0]["reparto"] == "COINCIDE"
    if variante == "a":
        assert "[CUMPLE]" in consola                   # el conteo de (a) es una cota, no una fórmula


# ---------------------------------------------------------------- --generar

def test_generar_es_determinista(tmp_path, capsys):
    opciones = ["--generar", "12", "--semilla", "7", "--k", "3", "--B", "20", "--sin-tiempos"]
    uno, dos = tmp_path / "uno", tmp_path / "dos"
    uno.mkdir()
    dos.mkdir()
    _, _, filas1, _, txt1 = correr(uno, capsys, *opciones)
    _, _, filas2, _, txt2 = correr(dos, capsys, *opciones)
    (json1,), (json2,) = uno.glob("*.json"), dos.glob("*.json")
    assert json1.name == json2.name == "generada_N12_k3_B20_s7_influencia_d0.5.json"
    assert json1.read_bytes() == json2.read_bytes()
    assert filas1 == filas2
    def sin_carpeta(txt, carpeta):   # la carpeta de salida aparece en el comando y en la ruta del .json
        return txt.replace(str(carpeta), "X").replace(carpeta.as_posix(), "X")
    assert sin_carpeta(txt1, uno) == sin_carpeta(txt2, dos)


def test_generar_sin_k_o_sin_B_es_error_de_uso(tmp_path):
    with pytest.raises(SystemExit) as salida:
        sustentacion.main(["--generar", "12", "--k", "3", "--salida", str(tmp_path)])
    assert salida.value.code == 2


# ---------------------------------------------------------------- métricas

def test_una_metrica_registrada_aparece_sola_en_el_bloque_y_en_la_tabla(tmp_path, capsys, monkeypatch):
    monkeypatch.setitem(metricas.METRICAS, "doble_de_U", lambda corrida: 2 * corrida["U"])
    _, consola, filas, md, _ = correr(tmp_path, capsys, PROFESORA, "--metricas", "doble_de_U", "--sin-tiempos")
    U = float(filas[0]["U"])                           # 88.5640 (con todos sus decimales en el .csv)
    assert f"  doble_de_U = {2 * U:.4f}" in consola
    assert float(filas[0]["doble_de_U"]) == pytest.approx(2 * U)
    assert "doble_de_U" in md[4]                       # encabezado de la tabla Markdown


def test_sin_metricas_no_hay_columnas_de_metricas(tmp_path, capsys):
    _, consola, filas, _, _ = correr(tmp_path, capsys, PROFESORA, "--sin-tiempos")
    assert "Métricas" not in consola
    assert not set(metricas.METRICAS) & set(filas[0])


def test_las_metricas_de_ejemplo_en_la_docente(tmp_path, capsys):
    _, consola, filas, _, _ = correr(tmp_path, capsys, PROFESORA, "--metricas", *metricas.METRICAS,
                                     "--sin-tiempos")
    assert "fraccion_B_del_mayor = 0.2333" in consola  # máx x_i = 7 de B = 30
    assert "nodos_sin_presupuesto = 0" in consola
    assert "razon_f_opt = 0.9978" in consola
    assert filas[0]["nodos_sin_presupuesto"] == "0"


def test_metrica_desconocida_es_error_de_uso(tmp_path):
    with pytest.raises(SystemExit) as salida:
        sustentacion.main([PROFESORA, "--metricas", "no_existe", "--salida", str(tmp_path)])
    assert salida.value.code == 2


def test_metricas_de_ejemplo_en_los_bordes():
    corrida = {"B": 0, "S": [1, 2], "x": {1: 0, 2: 0}, "f": 3.0, "OPT": None}
    assert metricas.fraccion_B_del_mayor(corrida) == "B = 0"
    assert metricas.nodos_sin_presupuesto(corrida) == 2
    assert metricas.razon_f_opt(corrida) == "no calculado"
    corrida.update({"B": 4, "x": {1: 3, 2: 1}, "OPT": 4.0})
    assert metricas.fraccion_B_del_mayor(corrida) == 0.75
    assert metricas.nodos_sin_presupuesto(corrida) == 0
    assert metricas.razon_f_opt(corrida) == 0.75
    assert metricas.a_texto(0.75) == "0.7500" and metricas.a_texto(2) == "2"


# ---------------------------------------------------------------- formato

def test_tabla_texto_se_parte_si_no_cabe():
    encabezado = ["n"] + [f"columna_{j}" for j in range(12)]
    lineas = sustentacion.tabla_texto(encabezado, [[1] + [123456789] * 12])
    assert max(len(l) for l in lineas) <= sustentacion.ANCHO
    assert sum(1 for l in lineas if l.startswith("n ")) >= 2   # cada parte repite la columna n


def test_ayuda_sale_con_cero(capsys):
    with pytest.raises(SystemExit) as salida:
        sustentacion.main(["--help"])
    assert salida.value.code == 0
    assert "ejemplos:" in capsys.readouterr().out
