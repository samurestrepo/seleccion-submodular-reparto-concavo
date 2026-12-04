# Ficha: `red/metricas.py`

## Para qué existe
Es el registro de **métricas enchufables** del runner de sustentación (`scripts/sustentacion.py`). Una métrica es una función que recibe una corrida ya terminada y devuelve un número o un texto. Sirve para responder en vivo pedidos como «muéstreme también cuántos nodos quedaron sin presupuesto» sin tocar el runner ni ningún algoritmo. P-7, decisión 62.

## Funciones públicas
| Función | Recibe | Devuelve | Complejidad (tiempo · espacio) |
|---|---|---|---|
| `fraccion_B_del_mayor(corrida)` | una corrida | máx x_i / B (flotante); el texto `"B = 0"` si B = 0 | O(\|S\|) · O(1) |
| `nodos_sin_presupuesto(corrida)` | una corrida | cuántos i ∈ S tienen x_i = 0 (entero) | O(\|S\|) · O(1) |
| `razon_f_opt(corrida)` | una corrida | f(S)/OPT (flotante); 1.0 si OPT = 0; `"no calculado"` si no hubo exacto | O(1) · O(1) |
| `calcular_metricas(nombres, corrida)` | lista de nombres registrados y la corrida | lista de (nombre, valor) en el orden pedido; `KeyError` si un nombre no existe | la suma de las métricas |
| `a_texto(valor)` | el valor de una métrica | flotante con 4 decimales; entero y texto tal cual | O(1) |
| `METRICAS` | — | diccionario nombre → función (el registro) | — |

**La corrida** es un diccionario que arma el runner; las claves están en el docstring del módulo: `instancia` (con el k y el B de la corrida), `caso`, `variante`, `N`, `k`, `B`, `ronda`, `T`, `S` (ids en el orden de selección), `f`, `x` (id → x_i), `u` (id → u_i(x_i)), `U`, `llamadas`, `OPT`, `S_opt`, `U_ref`. Una métrica solo lee: no corre algoritmos.

## Cómo funciona
1. `scripts/sustentacion.py` valida `--metricas a b` contra `METRICAS` (si un nombre no está, error de uso con la lista de los registrados).
2. Después de cada corrida ejecutada llama `calcular_metricas(nombres, corrida)`; las corridas rechazadas no tienen métricas.
3. Cada valor se imprime en el bloque («Métricas», una línea por métrica, con `a_texto`) y ocupa una columna en la tabla de consola, en el `.md` y en el `.csv` (en el `.csv`, los flotantes con `repr`).

`calcular_metricas` lee `METRICAS` en el momento de la llamada, no al importar: por eso una métrica agregada al registro (o con `monkeypatch` en una prueba) aparece sin cambiar nada más.

## Por qué así
- **Un diccionario nombre → función** es el registro más simple que permite «una función y una línea». No hay clases ni decoradores que explicar.
- **Las métricas no recalculan nada:** reciben lo que la corrida ya tiene (S, x, f, U, OPT). Así su costo es el de leer, O(\|S\|) como mucho, y no cambian el tiempo medido (se calculan fuera del reloj, después de la ronda).
- **Pueden devolver texto** para los casos borde (B = 0, exacto no calculado) en vez de inventar un número.

## Cómo modificarlo
Agregar una métrica (el pedido más probable en la sustentación):
```python
def utilidad_por_unidad(corrida):
    """U / B: utilidad promedio por unidad repartida. Texto si B = 0. Tiempo O(1)."""
    if corrida["B"] == 0:
        return "B = 0"
    return corrida["U"] / corrida["B"]

METRICAS = {
    ...,
    "utilidad_por_unidad": utilidad_por_unidad,   # la línea nueva
}
```
Luego: `python scripts/sustentacion.py casos/profesora --metricas utilidad_por_unidad`. Agregar una prueba en `pruebas/test_sustentacion.py` con su valor esperado en la docente o en un caso pequeño calculado a mano.

Si la métrica necesita algo que la corrida no trae (por ejemplo, f de otro conjunto), se calcula con `corrida["instancia"].crear_oraculo().valor(...)`, y su costo se declara en el docstring.

## Pruebas
`pruebas/test_sustentacion.py`: una métrica de prueba agregada con `monkeypatch.setitem(METRICAS, ...)` aparece sola en el bloque y como columna del `.csv` y del `.md`; sin `--metricas` no hay columnas de métricas; las tres de ejemplo en la docente (0.2333, 0 y 0.9978); bordes (B = 0, sin exacto, x conocidos); una métrica desconocida es error de uso (código 2).

## Preguntas probables en la sustentación
- *¿Cuánto cuesta agregar una métrica?* Lo que cueste leer la corrida, O(\|S\|) en las de ejemplo; no cambia la complejidad de la ronda porque se calcula después y fuera del reloj.
- *¿Por qué `razon_f_opt` puede dar menos de 1?* Porque el voraz es aproximado: en la docente da 0.9978 (f = 145.57952, OPT = 145.90718), por encima de la garantía 1 − (1 − 1/5)^5 = 0.6723.
- *¿Dónde se toca para agregar una?* Solo aquí: una función y una línea en `METRICAS`.

Con `--intercambio` (P-9) la corrida trae además la clave `intercambio` (la sección de `ronda.py`); entonces `S` y `f` son los finales, y `razon_f_opt` es la razón después de la búsqueda.

_Última actualización: 2026-12-04 · clave `intercambio` de la corrida (P-9)_
