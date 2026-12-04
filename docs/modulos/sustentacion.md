# Ficha: `scripts/sustentacion.py`

## Para qué existe
Es el **runner de la sustentación**: corre uno o varios casos (o una instancia generada) con uno o varios valores de k y de B, los verifica contra los exactos y deja una salida pensada para pantallazo, con líneas de 100 caracteres como máximo. **No implementa ningún algoritmo:** llama a `ronda.py`, a las variantes y a sus referencias exactas. P-7, decisión 62. Guía del día: `docs/agente/SUSTENTACION.md`.

## Funciones públicas
c = número de corridas (casos × valores de k × valores de B, por T rondas con la variante b).

| Función | Recibe | Devuelve | Complejidad (tiempo · espacio) |
|---|---|---|---|
| `main(argumentos=None)` | la línea de comandos | 0 si todas las corridas se ejecutaron y cumplen; 1 si alguna se rechazó o falló; 2 si no se pudo generar la instancia | la suma de las corridas · O(c·(k + métricas)) para la tabla |
| `leer_argumentos(argumentos)` | la línea de comandos | `Namespace`; error de uso (código 2) sin entrada, con métrica desconocida o con `--generar` sin `--k` y `--B` | O(argumentos) |
| `generar(a)` | argumentos | ruta del `.json` generado en `--salida` | O(N²) con influencia, O(N·max_cubre) con cobertura |
| `corridas_del_caso(ruta, a)` | un archivo de caso | lista de corridas (diccionarios, claves en `docs/modulos/metricas.md`) | lo de la ronda (o T rondas) por cada (k, B), más los exactos |
| `referencia_seleccion(instancia, a, variante)` | instancia, argumentos | (OPT, S*, texto) o (None, None, motivo) | C(N, k) evaluaciones (`exacto.py`); ≤ 2^N en la variante a |
| `referencia_pd(S, B, utilidades, topes)` | el S y el B de la corrida | (U*, texto) o (None, motivo) | Θ(\|S\|·B²) candidatos; no corre si \|S\|·(B + 1)(B + 2)/2 > 5·10⁶ |
| `bloque(c, numero, total, a)` | una corrida | las líneas de su bloque | O(\|S\| + métricas) |
| `tabla_texto(encabezado, filas, fijas=1)` | celdas | tabla «a \| b» alineada; si pasa de 100 caracteres se parte en varias, repitiendo la columna n | O(celdas) |
| `nombre_de_salida(casos, a)` | nombres de casos, argumentos | nombre de los archivos, sin la hora | O(casos) |

## Cómo funciona
1. **Consola en UTF-8** (`consola_utf8`): si `sys.stdout` no es UTF-8 (en Windows, al redirigir, es cp1252 y `print("Δ")` lanza `UnicodeEncodeError`), se reconfigura.
2. **Entrada:** rutas como en `ejecutar.py` (`buscar_casos`, archivos o carpetas) y/o `--generar N --semilla s` con `generador.py` (formato de la docente por omisión; `--formato cobertura` para el propio). El `.json` generado queda en `--salida` con un nombre que incluye N, k, B, semilla y formato.
3. **Barrido:** por cada caso, por cada k de `--k` (o el del caso) y por cada B de `--B` (o el del caso), una **copia superficial** de la instancia con ese k y ese B (`instancia_con`, O(1)); la original no cambia.
4. **Corrida:** la misma función que usa `ejecutar.py` según la variante: `ejecutar_ronda` (base y a), `ejecutar_rondas` (b, una corrida por ronda) o `ejecutar_variante_c` (c1, c2). Si la entrada no cumple (por ejemplo k ≥ N), la función devuelve el rechazo y el bloque dice `[RECHAZADA]` con el motivo; el barrido sigue.
5. **Verificación contra el exacto** (se apaga con `--sin-exacto`):
   - Selección: `seleccionar_exacto` de `exacto.py` (base, c1, c2; en b, el OPT_r que la variante ya calcula sobre los candidatos) o `seleccionar_exacto_costos` (variante a). Si lanza `DemasiadasCombinaciones`: «exacto no calculado: C(N, k) = …». Se imprime f(S)/OPT, `[COINCIDE]` si f(S) = OPT (con la tolerancia 1e-9 de `verificacion.py`) o `[DIFIERE]`, y si cumple la garantía (1 − (1 − 1/k)^k; 0,405 en a).
   - Reparto: `repartir_pd` con las mismas utilidades y topes (en c1, u_i = a'_i·ln(1 + x); en b, topes = restante antes de la ronda); en c2, que no es separable, la enumeración que ya hace la variante. `[COINCIDE]` si U = U*.
6. **Bloque por corrida:** caso, variante, N, k, B; S en orden de selección (ids, nunca posiciones); f(S); llamadas a Δ contra k·N − k(k−1)/2 (en a, evaluaciones contra su cota); la tabla «nodo \| x_i \| u_i(x_i)» con su total; U; tiempos (mediana de R); métricas; y el estado de las verificaciones del código.
7. **Métricas:** `calcular_metricas` de `red/metricas.py` sobre cada corrida ejecutada.
8. **Salidas** en `--salida` (por omisión `resultados/sustentacion/`, que git ignora): `<nombre>.txt` = la consola (sin la última línea «Escrito: …»), `<nombre>.md` (comando y tabla resumen, una fila por corrida) y `<nombre>.csv` (las mismas columnas, números con `repr`). `<nombre>` = casos + `k…` + `B…` + variante + métricas + `sin-exacto`/`sin-tiempos`.

**`--intercambio`** (P-9): pasa `intercambio=True` a `ejecutar_ronda` (P_máx = 50); no tiene algoritmo propio. Con `--variante` es error de uso (código 2). El bloque muestra el S y f del voraz con la razón **antes**, luego los cambios, el S final, la razón **después**, las pasadas y las pruebas; el reparto es sobre el S final. La tabla cambia `f(S)` y `f/OPT` por `f voraz`, `f interc.`, `OPT`, `razón antes`, `razón después`, `pasadas`, `pruebas` (y `t_int (s)`). El nombre de los archivos agrega `intercambio`. Con `--sin-exacto` las razones quedan vacías. Sin la opción, la salida es la de antes.

## Por qué así
- **Reutilizar, no duplicar:** las corridas pasan por las mismas funciones que `ejecutar.py`, así que lo que se muestra en la sustentación es lo mismo que se entregó. Los validadores de argumentos (`_beta`, `_probabilidad`, `_entero_positivo`) y `buscar_casos` se importan de `ejecutar.py`.
- **Copia superficial para el barrido:** cambiar k y B no toca nodos ni grafo; la copia cuesta O(1) y no altera la instancia leída.
- **Columnas en orden de importancia** (resultado, coincide, cumple, métricas; después llamadas, OPT, U* y tiempos): si la tabla de consola no cabe en 100 caracteres, lo secundario pasa a una segunda tabla.
- **Nombre sin hora:** la misma orden escribe el mismo archivo; con `--sin-tiempos` el contenido también es idéntico (prueba `test_sin_tiempos_es_determinista`). Si los nombres de las métricas pasan de 40 caracteres se resumen con `crc32` para no chocar con el límite de 260 caracteres de ruta de Windows.
- **u_i en c2:** U no es separable, así que la columna muestra el término a_j·ln(1 + z_j) de cada j; se obtiene con `utilidad_c2` poniendo a_i = 0 para i ≠ j (O(\|S\|·(\|S\| + A_S)), sin reescribir la fórmula). La suma de la columna es U.
- **`--generar` guarda el B mayor del barrido** como `presupuesto_total_nodo`, para que el tope de cada nodo no limite ninguna corrida.

## Cómo modificarlo
- **Métrica nueva:** solo `red/metricas.py` (ver su ficha). El runner no cambia.
- **Otro parámetro de barrido** (por ejemplo L de la variante a): `nargs="+"` en `leer_argumentos`, un `for` más en `corridas_del_caso` y fijarlo en `instancia_con`; agregar la columna en `columnas` y `fila`.
- **Otra columna fija:** `columnas` y `fila` (mismo nombre en los dos).
Pruebas a revisar: `pruebas/test_sustentacion.py`.

## Pruebas
`pruebas/test_sustentacion.py` (19, todas en `tmp_path`): la docente con `--sin-tiempos` (S, f(S) = 145.57952, U = 88.5640, `[COINCIDE]` en el reparto, 65 llamadas; el `.txt` es la consola); todas las líneas ≤ 100; `--sin-tiempos` determinista; barrido de 3 k → 3 bloques y 3 filas; k = 15 inválido en medio de un barrido se reporta y las otras dos corren; barrido de B con un archivo inválido; variante b (3 rondas, los S de la semilla 3); variantes a, c1 y c2 con los valores de sus evidencias; `--generar` determinista (mismo nombre, mismos bytes, mismas filas); `--generar` sin `--B` es error de uso; registro de métricas (una de prueba aparece sola en el bloque y en la tabla; sin `--metricas` no hay columnas; las de ejemplo; desconocida → código 2); `tabla_texto` se parte; `--help` sale con 0.

## Preguntas probables en la sustentación
- *¿Este script cambia los algoritmos?* No: llama a las mismas funciones que `ejecutar.py`; lo nuevo es el formato y la comparación contra los exactos.
- *¿Por qué la selección dice `[DIFIERE]` con k = 5?* Porque el voraz es aproximado: f(S)/OPT = 0.997754, por encima de la garantía 0.6723. El reparto sí coincide: el voraz de la Parte 1 es óptimo.
- *¿Cuánto cuesta verificar contra el exacto?* C(N, k) evaluaciones de f (3003 en la docente) y Θ(k·B²) candidatos de la PD; por eso tienen límite y `--sin-exacto`.

_Última actualización: 2026-12-04 · opción `--intercambio` (P-9)_
