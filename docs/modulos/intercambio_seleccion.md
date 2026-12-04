# Ficha: `red/intercambio_seleccion.py`

## Para qué existe
Variante pedida en la sustentación: después del voraz de la Parte 2, intenta mejorar el equipo cambiando un nodo por otro (búsqueda local por intercambio 1 a 1, «subir la colina»). Es opcional: solo corre con `--intercambio` y solo sobre la solución base. No está en el informe entregado.

## Funciones públicas
| Función | Recibe | Devuelve | Complejidad (tiempo · espacio) |
|---|---|---|---|
| `intercambiar(oraculo, V, S, max_pasadas=50, tolerancia=1e-9, traza=None)` | oráculo con `valor(S)`, V en orden creciente de id, S ⊆ V sin repetidos (k = \|S\|), P_máx ≥ 1 (si no, `ValueError`), ε y traza opcional. **No modifica** la lista S | `ResultadoIntercambio` | O(P·k·(N − k)·(N + A)) con influencia · Θ(N + k), más O(P) por la lista de cambios |

`ResultadoIntercambio`: `S`, `valor`, `valor_inicial` (f del S que llegó, desde cero), `pasadas`, `pruebas`, `cambios` (lista de `Cambio`: pasada, prueba, sale, entra, valor_antes, valor_despues) y `por_limite`.

## Pseudocódigo
```
INTERCAMBIO-SELECCION(S, V, f, P_máx)
1  valorS ← f(S)                                   // f calculada desde cero
2  pasadas ← 0; pruebas ← 0
3  repetir
4      pasadas ← pasadas + 1; mejoró ← falso
5      para i ← 1 hasta k                          // posición en S, en el orden de selección
6          para cada w ∈ V \ S, en orden creciente de id
7              S' ← S con S[i] reemplazado por w; pruebas ← pruebas + 1
8              si f(S') > valorS + ε entonces
9                  S ← S'; valorS ← f(S'); mejoró ← verdadero
10                 salir de los dos ciclos         // primera mejora
11 hasta que mejoró = falso o pasadas = P_máx
12 devolver S, valorS, pasadas, pruebas
```

## Cómo funciona
- **Línea 1:** evalúa f(S) desde cero con `oraculo.valor`. El valor acumulado del voraz no se reutiliza, para que las comparaciones sean entre números calculados de la misma forma.
- **Líneas 5 a 7:** recorre las posiciones de S en el orden en que el voraz las eligió y, para cada una, los nodos de la banca en orden de id. El que entra queda **en la misma posición** del que sale, así que el orden de S se conserva.
- **Línea 8:** acepta solo si f sube **más** que ε = 1e-9. Una diferencia menor es redondeo de punto flotante: sin ε, dos equipos iguales en valor podrían alternarse.
- **Líneas 9 y 10:** primera mejora. Toma el primer cambio que sirve (no busca el mejor de la pasada) y empieza otra pasada desde la posición 1. En la línea 9, f(S') ya se calculó en la línea 8, así que no se evalúa dos veces: el oráculo recibe exactamente 1 + pruebas llamadas.
- **Línea 11:** para cuando una pasada completa no mejora (S es un **óptimo local**) o al llegar a P_máx.
- **`por_limite`:** es `True` solo si la pasada P_máx todavía mejoró. Si la pasada P_máx fue completa y sin mejora, es `False`: S sí es un óptimo local.
- **`Cambio.prueba`:** número de la prueba **dentro de su pasada** (empieza en 1). La última pasada no tiene cambio, así que sus pruebas son `pruebas − Σ cambio.prueba`.

## Complejidad
Notación: N nodos, A aristas, k = \|S\|, d(S) = suma de los grados de los nodos de S, P = pasadas hechas (P ≤ P_máx).

`OraculoInfluencia.valor(S)` crea q (Θ(N)), actualiza los vecinos de cada v ∈ S (Θ(k + d(S))) y suma los N términos (Θ(N)).

| Qué | Tiempo |
|---|---|
| Una prueba (S es el equipo probado) | Θ(N + k + d(S)), acotada por O(N + A) |
| Una pasada completa | Θ(k·(N − k)·(N + d(S))) |
| Mejor caso (el voraz ya está en un óptimo local) | una sola pasada completa |
| Peor caso | O(P_máx·k·(N − k)·(N + A)) |
| Selección completa (voraz + intercambio) | O(k·(N + A)) + O(P·k·(N − k)·(N + A)) = O((1 + P·(N − k))·k·(N + A)) |
| Espacio adicional | Θ(N) para recalcular f y Θ(k) para la copia de S |

- **Por qué la pasada usa d(S) y no d(S'):** S' = S con un nodo cambiado. El grafo es simple, así que d(w) ≤ N − 1 y d(S') ≤ d(S) + N − 1: queda dentro de O(N + d(S)). Y con k ≥ 2, sumando las k posiciones, cada grado de S aparece al menos k − 1 veces, así que tampoco es menos. Con k = 1, d(S) ≤ N − 1 y N + d(S) = Θ(N).
- Recorrer V para cada posición cuesta O(k·N) por pasada: queda absorbido por k·(N − k)·N, porque k < N.
- El término k de una prueba queda absorbido por N.
- **Mejor caso:** vale para las corridas que terminan sin tocar el límite. Con P_máx = 1 y una mejora en la primera prueba, se haría una sola prueba (parar por límite no certifica nada).
- **Sin límite** no hay una cota polinomial sencilla para P. Termina de todos modos, porque f sube en cada cambio y ningún equipo se repite (P ≤ C(N, k)).
- **Espacio:** además de lo anterior, la lista `cambios` guarda O(P) entradas.
- **Con cobertura** (formato propio) las fórmulas con A no aplican: una prueba cuesta O(k + Σ_{v∈S} \|C_v\|) esperado, y el total O(P·k·(N − k)·(k + M)), con M = Σ \|C_v\|. El código es el mismo.
- **Por qué cuesta más que el voraz:** el voraz evalúa Δ sobre un estado ya calculado, en O(1 + grado(v)); aquí cada prueba recalcula f desde cero. No se optimizó para que el código siga el pseudocódigo.

## Garantía
- **Nunca empeora al voraz:** solo acepta cambios que suben f. Por eso conserva f(S) ≥ (1 − (1 − 1/k)^k)·OPT ≥ (1 − 1/e)·OPT.
- **No garantiza el óptimo:** puede quedarse en un óptimo local. Ejemplo con cobertura y k = 2: los nodos {1,2,3,4,5,6}, {1,2,3,7,8}, {4,5,6,9,10} y {11,12,13}. El voraz toma 1 y 4 (9 elementos) y ningún cambio de un nodo sube; el óptimo es 2 y 3 (10), que está a dos cambios.

## Por qué así
Decisión 64 de `docs/agente/DECISIONES.md`: primera mejora, ε, P_máx = 50, oráculo propio y reparto sobre el S final.

## Cómo modificarlo
- **Mejor mejora en vez de primera:** quitar los dos `break` de la línea 10, recordar el mejor candidato de la pasada y aplicar el cambio al final. Cada pasada pasa a hacer siempre k·(N − k) pruebas; cambian los conteos de las pruebas y la verificación de la traza.
- **Otro límite:** `--max-pasadas` en `ejecutar.py`, sin tocar código.
- **Intercambio 2 a 2:** dos ciclos más sobre posiciones y banca: cada pasada pasa a C(k, 2)·C(N − k, 2) pruebas.

## Pruebas
`pruebas/test_intercambio_seleccion.py`: la docente con k = 5 (sale N14, entra N12, 2 pasadas, 70 pruebas, igual al óptimo) y k = 4 (1 pasada, 44 pruebas); 30 instancias de influencia con f(voraz) ≤ f(intercambio) ≤ OPT y el conteo de la última pasada; el contraejemplo de la Parte 2 del informe (el voraz da 5 y el intercambio llega a 6 en 3 pruebas); el ejemplo del óptimo local; la tolerancia; `max_pasadas` y `por_limite`; la ronda, la línea de comandos y el runner.

## Preguntas probables en la sustentación
- **¿Puede dar peor que el voraz?** No: solo acepta un cambio si f sube. Por eso hereda la garantía del voraz.
- **¿Llega siempre al óptimo?** No: se detiene cuando ningún cambio de un solo nodo mejora; puede hacer falta cambiar dos a la vez.
- **¿Cuánto cuesta una pasada?** k·(N − k) pruebas (50 en la docente con k = 5), cada una recalculando f en O(N + A).
- **¿Para qué sirve ε?** Para que un empate por redondeo no cuente como mejora y la búsqueda no dé vueltas.

_Última actualización: 2026-12-04 · creación (P-9)_
