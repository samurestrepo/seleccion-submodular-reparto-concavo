### Cambio: búsqueda local por intercambio después del voraz de selección

Borrador. Sigue la plantilla de `docs/agente/SUSTENTACION.md`, sección 5.

**Qué pidió la profesora:** en la sustentación pidió hacer una variación al proyecto. (Samuel: poner aquí sus palabras.)

**Qué variación se eligió:** después del voraz de la Parte 2, mejorar el equipo cambiando un nodo por uno de la banca. Si f sube, se acepta y empieza otra pasada. Se para cuando ninguna prueba mejora o al llegar a 50 pasadas.

**Archivo(s) tocado(s) y por qué:**

- `red/intercambio_seleccion.py` (nuevo): el algoritmo, `intercambiar`, con una línea de código por línea del pseudocódigo.
- `red/ronda.py` (`ejecutar_ronda`): parámetro `intercambio`. Corre la búsqueda entre las dos partes, con su propio oráculo y su propio reloj, y reparte sobre el equipo final.
- `red/verificacion.py` (`verificar_intercambio`): comprobaciones del equipo final.
- `red/traza.py`: la sección «Búsqueda local por intercambio» de `traza.txt`.
- `ejecutar.py`: opciones `--intercambio` y `--max-pasadas`.
- `scripts/sustentacion.py`: opción `--intercambio`, con el antes y el después.
- `scripts/comparar_intercambio.py` (nuevo): el experimento de 20 instancias.
- `red/metricas.py`: solo su documentación.

El voraz (`red/seleccion.py`) y el reparto (`red/reparto.py`) no cambiaron. Sin `--intercambio` las salidas son las de antes.

**Pseudocódigo:**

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

ε = 1e-9: un empate por redondeo no cuenta como mejora. El nodo que entra queda en la posición del que sale.

**Efecto en la complejidad** (N nodos, A aristas, k elegidos, d(S) = suma de los grados de S, P pasadas):

- Una prueba recalcula f desde cero: Θ(N + k + d(S)), a lo sumo O(N + A).
- Una pasada completa hace k·(N − k) pruebas: Θ(k·(N − k)·(N + d(S))).
- Mejor caso: el voraz ya está en un óptimo local y basta una pasada completa.
- Peor caso: O(P_máx·k·(N − k)·(N + A)). Sin límite no hay una cota polinomial sencilla para P.
- Selección completa: antes O(k·(N + A)); después O(k·(N + A)) + O(P·k·(N − k)·(N + A)) = O((1 + P·(N − k))·k·(N + A)).
- Espacio adicional: Θ(N) para recalcular f y Θ(k) para la copia de S. La lista de cambios aceptados suma O(P).
- El reparto no cambia: recibe k nodos, como antes.
- Con el formato propio (cobertura) no hay aristas: una prueba cuesta O(k + Σ_{v∈S} |C_v|).

**Efecto en la garantía:**

Solo se aceptan cambios que suben f, así que nunca queda peor que el voraz. Por eso conserva 1 − (1 − 1/k)^k ≥ 1 − 1/e.

No garantiza el óptimo. Se detiene cuando ningún cambio de **un** nodo mejora, y a veces hay que cambiar dos a la vez. Ejemplo con k = 2: nodos {1,2,3,4,5,6}, {1,2,3,7,8}, {4,5,6,9,10} y {11,12,13}. El voraz toma el 1 y el 4 (9 elementos); ningún cambio solo mejora; el óptimo es el 2 y el 3 (10).

En el contraejemplo de la Parte 2 del informe sí llega al óptimo: de 5 a 6 en 3 pruebas.

**Pruebas agregadas** (`pruebas/test_intercambio_seleccion.py`, 64 casos):

- Caso de la profesora con k = 5 y con k = 4.
- 30 instancias: f(voraz) ≤ f(intercambio) ≤ óptimo.
- Los dos ejemplos de arriba, calculados a mano.
- La tolerancia ε y el límite de pasadas.
- Sin `--intercambio`, el resultado es el de las evidencias entregadas.
- `--intercambio` con `--variante` da error.
- La verificación nueva detecta cada falla.
- La traza, la línea de comandos, el runner y el experimento.

`python -m pytest`: 887 en verde (823 antes).

**Resultados en el caso de la profesora**

Comandos: `python ejecutar.py casos/profesora --intercambio` y `python scripts/sustentacion.py casos/profesora --intercambio --k 4 5`.

| k | | S | f(S) | f/OPT | U del reparto | pasadas | pruebas |
|---|---|---|---|---|---|---|---|
| 5 | antes (voraz) | N11, N14, N09, N15, N13 | 145.57952 | 0.997754 | 88.5640 | | |
| 5 | después | N11, N12, N09, N15, N13 | 145.90718 | 1.000000 | 92.1669 | 2 | 70 |
| 4 | antes (voraz) | N11, N14, N09, N15 | 143.23160 | 1.000000 | 79.6070 | | |
| 4 | después | N11, N14, N09, N15 | 143.23160 | 1.000000 | 79.6070 | 1 | 44 |

Con k = 5 hay un solo cambio: en la pasada 1, prueba 20, sale N14 y entra N12. La pasada 2 hace las 50 pruebas sin mejora.

El reparto pasa de x = 5, 7, 7, 6, 5 a x = 5, 8, 6, 6, 5 (en el orden de S).

Ojo con dos cosas:

- U sube aquí porque N12 tiene un coeficiente de utilidad mayor que el de N14 (11.8 contra 10.1). El intercambio solo busca subir f: **no promete** que U suba.
- El costo de participación del equipo pasa de 23 a 25, y L = 24. En la solución base es solo informativo; no se aplica. El intercambio no mira costos, así que con la variante (a) no serviría tal como está.

**Tabla del experimento** (`python scripts/comparar_intercambio.py`; copia de `resultados/variantes/intercambio/comparacion.md`; tiempos: mediana de 5, en segundos)

| # | N | k | f voraz | f intercambio | OPT | razón antes | razón después | pasadas | pruebas | t voraz | t intercambio |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 10 | 3 | 30.21312 | 30.21312 | 30.21312 | 1.000000 | 1.000000 | 1 | 21 | 0.000031 | 0.000104 |
| 2 | 11 | 4 | 67.91104 | 69.57533 | 69.57533 | 0.976079 | 1.000000 | 4 | 53 | 0.000063 | 0.000421 |
| 3 | 12 | 5 | 52.92158 | 52.92158 | 53.23300 | 0.994149 | 0.994149 | 1 | 35 | 0.000123 | 0.000461 |
| 4 | 13 | 6 | 61.77374 | 61.77374 | 61.85298 | 0.998718 | 0.998718 | 1 | 42 | 0.000256 | 0.001085 |
| 5 | 14 | 3 | 56.90779 | 56.90779 | 56.90779 | 1.000000 | 1.000000 | 1 | 33 | 0.000071 | 0.000265 |
| 6 | 15 | 4 | 84.42742 | 84.42742 | 84.50394 | 0.999094 | 0.999094 | 1 | 44 | 0.000317 | 0.001208 |
| 7 | 16 | 5 | 53.69679 | 54.64201 | 54.64201 | 0.982701 | 1.000000 | 3 | 97 | 0.000161 | 0.001441 |
| 8 | 10 | 6 | 39.04100 | 39.34482 | 39.42975 | 0.990140 | 0.997846 | 3 | 37 | 0.000213 | 0.000986 |
| 9 | 11 | 3 | 50.18556 | 51.62840 | 51.62840 | 0.972053 | 1.000000 | 2 | 36 | 0.000196 | 0.000833 |
| 10 | 12 | 4 | 49.93553 | 49.93553 | 49.93553 | 1.000000 | 1.000000 | 1 | 32 | 0.000158 | 0.000713 |
| 11 | 13 | 5 | 60.16312 | 60.94945 | 60.94945 | 0.987098 | 1.000000 | 3 | 63 | 0.000203 | 0.000812 |
| 12 | 14 | 6 | 70.30875 | 70.44264 | 70.44264 | 0.998099 | 1.000000 | 2 | 50 | 0.000539 | 0.001831 |
| 13 | 15 | 3 | 50.58150 | 50.58150 | 51.45648 | 0.982995 | 0.982995 | 1 | 36 | 0.000156 | 0.000637 |
| 14 | 16 | 4 | 61.27003 | 62.41397 | 62.41397 | 0.981671 | 1.000000 | 3 | 85 | 0.000127 | 0.000965 |
| 15 | 10 | 5 | 51.67003 | 51.74533 | 51.75249 | 0.998406 | 0.999861 | 2 | 31 | 0.000252 | 0.000927 |
| 16 | 11 | 6 | 51.29958 | 51.29958 | 51.37672 | 0.998498 | 0.998498 | 1 | 30 | 0.000065 | 0.000258 |
| 17 | 12 | 3 | 55.13560 | 55.13560 | 55.13560 | 1.000000 | 1.000000 | 1 | 27 | 0.000194 | 0.000617 |
| 18 | 13 | 4 | 58.26473 | 58.52858 | 58.52858 | 0.995491 | 1.000000 | 3 | 65 | 0.000118 | 0.000736 |
| 19 | 14 | 5 | 56.15636 | 56.15636 | 59.43587 | 0.944822 | 0.944822 | 1 | 45 | 0.000192 | 0.001021 |
| 20 | 15 | 6 | 71.22931 | 71.67563 | 72.46204 | 0.982987 | 0.989147 | 4 | 124 | 0.000248 | 0.001908 |

- Instancias en las que el voraz ya era óptimo: 4 de 20.
- Instancias en las que el intercambio mejoró al voraz: 10 de 20.
- Instancias en las que el voraz con intercambio llegó al óptimo: 11 de 20.
- Peor razón f/OPT antes (voraz): 0.944822.
- Peor razón f/OPT después (con intercambio): 0.944822.
- Promedio de pruebas: 49.30.

En estas 20 instancias el intercambio tardó entre unas 3 y 9 veces lo que el voraz. La peor razón no cambió: en la instancia 19 el voraz ya estaba en un óptimo local.

**Uso de IA:** el cambio se hizo con apoyo de IA (Claude, agente `ingeniero-red`) para el código, las pruebas, el experimento y este borrador. El pseudocódigo lo revisó Samuel. (Samuel: confirmar que revisó el código y corrió las pruebas antes de entregar.) Samuel responde por el resultado.
