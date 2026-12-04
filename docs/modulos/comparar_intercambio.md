# Ficha: `scripts/comparar_intercambio.py`

## Para qué existe
Experimento pequeño de la variante de intercambio: en 20 instancias compara el voraz, el voraz con intercambio y el óptimo exacto. No implementa ningún algoritmo.

## Funciones públicas
| Función | Recibe | Devuelve | Complejidad (tiempo · espacio) |
|---|---|---|---|
| `instancias()` | — | las 20 combinaciones (N, k, densidad, semilla) | O(1) |
| `medir(numero, N, k, densidad, semilla)` | una combinación | la fila de la tabla | 5 rondas con intercambio más C(N, k) evaluaciones (a lo sumo 8008) · O(N + A + k) |
| `texto_razon(razon)` | f/OPT | texto con 6 decimales, truncado | O(1) |
| `main(argumentos=None)` | `--salida` | 0; escribe `comparacion.csv` y `comparacion.md` | la suma de las 20 filas |

## Cómo funciona
1. La regla fija las instancias: N = 10 + i mod 7, k = 3 + i mod 4, densidad 0.3, 0.6 o 1.0 por turnos y semilla i + 1, para i = 0 a 19. Se escribió antes de ver resultados.
2. Cada fila corre `ejecutar_ronda(..., repeticiones=5, intercambio=True)`: los tiempos del voraz y del intercambio son las medianas que ya mide la ronda, sin traza ni lectura. El OPT sale de `exacto.py`.
3. Escribe el CSV con los números completos y el Markdown con la tabla y el resumen, en `resultados/variantes/intercambio/`.

## Por qué así
- **Sin redondear a favor:** las razones se truncan; solo se escribe 1.000000 si f = OPT (tolerancia relativa 1e-9, como la decisión 55).
- Los tiempos cambian entre corridas y máquinas; los demás números no.

## Cómo modificarlo
Más instancias o tamaños: `instancias()`. Ojo con C(N, k): `exacto.py` se niega por encima de 200000. La prueba exige 20 filas y compara contra el CSV guardado.

## Pruebas
`pruebas/test_intercambio_seleccion.py`: 20 filas con f voraz ≤ f intercambio ≤ OPT, columnas iguales al CSV del repositorio (salvo tiempos), truncado de la razón y `--help` sin ejecutar.

## Preguntas probables en la sustentación
- **¿Escogieron las instancias?** No: salen de una regla fija con semillas 1 a 20.
- **¿Cuánto más cuesta?** En estas 20 instancias el intercambio tardó entre unas 3 y 9 veces lo que el voraz (corrida guardada).

_Última actualización: 2026-12-04 · creación (P-9)_
