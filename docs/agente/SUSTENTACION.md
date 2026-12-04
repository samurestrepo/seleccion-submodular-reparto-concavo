# Guía del día de la sustentación

Se lee **primero** en modo sustentación. Todo se trabaja en la rama `sustentacion`; `main` y la etiqueta `entrega-final` quedan como se entregaron.
Herramienta principal: `scripts/sustentacion.py` (ficha: `docs/modulos/sustentacion.md`). Métricas: `red/metricas.py` (ficha: `docs/modulos/metricas.md`). Recetas de cambios: `docs/agente/GUIA_CAMBIOS.md`.

## 0. Antes de empezar (2 minutos)
```bash
git checkout sustentacion
git pull
python -m pytest -q          # debe decir «passed» sin ningún «failed» (887 el 2026-12-04, rama variante-intercambio-seleccion)
python scripts/sustentacion.py casos/profesora --sin-tiempos --repeticiones 1
```
La última orden debe mostrar S = N11, N14, N09, N15, N13; f(S) = 145.57952; U = 88.5640 y `[COINCIDE]` en el reparto.

**Consola de Windows.** El runner pone la salida en UTF-8 (Δ, ≤, tildes). Si aun así la terminal muestra símbolos raros, en PowerShell: `[Console]::OutputEncoding = [Text.UTF8Encoding]::new()` (o `chcp 65001` en cmd) y volver a correr. El `.txt` que se escribe siempre está en UTF-8.

## 1. Comandos más comunes
| Pedido | Comando |
|---|---|
| Correr el caso de la docente | `python scripts/sustentacion.py casos/profesora` |
| Otros k o B (uno o varios) | `python scripts/sustentacion.py casos/profesora --k 3 4 5 --B 20 30` (6 corridas) |
| Un archivo que ella entregue | guardarlo (por ejemplo en `resultados/sustentacion/`) y `python scripts/sustentacion.py <ruta.json>`; formatos válidos: `MANUAL_TECNICO.md` |
| Una red generada | `python scripts/sustentacion.py --generar 12 --semilla 7 --k 3 --B 20` (formato de la docente; `--densidad 0.3`, `--formato cobertura`) |
| Agregar métricas | `... --metricas fraccion_B_del_mayor nodos_sin_presupuesto razon_f_opt` |
| Costos de participación | `... --variante a` (Σ c(S) ≤ L reemplaza a \|S\| ≤ k) |
| Rondas con fallos | `... --variante b --modo-fallo permanente --prob-fallo 0.2 --semilla-fallos 3 [--rondas 3]` (un bloque por ronda) |
| Vecinos | `... --variante c1 --beta 0.2` o `--variante c2` |
| Mejorar el voraz por intercambio (rama `variante-intercambio-seleccion`) | `... --intercambio` (solo solución base); con `ejecutar.py`: `--intercambio --max-pasadas 50`; experimento: `python scripts/comparar_intercambio.py` |
| Salida comparable (sin reloj) | `... --sin-tiempos` |
| Instancias grandes | `... --sin-exacto` (el exacto cuesta C(N, k) evaluaciones; la PD, Θ(k·B²)) |
| Medir con menos repeticiones | `... --repeticiones 1` (por omisión 21, se reporta la mediana) |

Cada orden escribe en `resultados/sustentacion/` (git la ignora) `<nombre>.txt` (igual a la consola), `<nombre>.md` (la tabla, lista para pegar) y `<nombre>.csv`. El nombre depende de los parámetros, no de la hora: repetir la orden reemplaza los archivos.

### Salida real: el caso de la docente con las tres métricas de ejemplo
`python scripts/sustentacion.py casos/profesora --metricas fraccion_B_del_mayor nodos_sin_presupuesto razon_f_opt --sin-tiempos`
```
Comando: python scripts/sustentacion.py casos/profesora --metricas fraccion_B_del_mayor nodos_sin_presupuesto razon_f_opt --sin-tiempos
====================================================================================================
Corrida 1 de 1 | caso entrada_G2_red_15_nodos | variante base
N = 15, k = 5, B = 30
----------------------------------------------------------------------------------------------------
Parte 2, selección (voraz)
  S, en el orden de selección = N11, N14, N09, N15, N13
  f(S) = 145.57952
  llamadas a Δ = 65; esperado k·N − k(k−1)/2 = 5·15 − 10 = 65 [COINCIDE]
  exacto (exacto.py, C(15, 5) = 3003 subconjuntos): OPT = 145.90718, S* = N09, N11, N12, N13, N15
  f(S)/OPT = 0.997754 [DIFIERE]; garantía 1 − (1 − 1/k)^k = 0.6723: cumple
Parte 1, reparto (voraz con montículo)
  nodo  | x_i | u_i(x_i)
  ------+-----+---------
  N11   |   5 |  13.6174
  N14   |   7 |  21.0024
  N09   |   7 |  20.5865
  N15   |   6 |  18.4861
  N13   |   5 |  14.8716
  total |  30 |  88.5640
  U total = 88.5640
  reparto óptimo (PD, pd_reparto.py): U* = 88.5640 [COINCIDE]
Métricas
  fraccion_B_del_mayor = 0.2333
  nodos_sin_presupuesto = 0
  razon_f_opt = 0.9978
Verificaciones del código: todas cumplen [OK]
====================================================================================================
Resumen: 1 corrida(s)
----------------------------------------------------------------------------------------------------
n | N  | k | B  | f(S)      | f/OPT    | U       | reparto  | cumple | fraccion_B_del_mayor
--+----+---+----+-----------+----------+---------+----------+--------+---------------------
1 | 15 | 5 | 30 | 145.57952 | 0.997754 | 88.5640 | COINCIDE |   True |               0.2333

n | nodos_sin_presupuesto | razon_f_opt | llamadas | OPT       | U*
--+-----------------------+-------------+----------+-----------+--------
1 |                     0 |      0.9978 |       65 | 145.90718 | 88.5640
Escrito: resultados/sustentacion/entrada_G2_red_15_nodos_kcaso_Bcaso_base_m-3-e157d84a_sin-tiempos.txt, .md y .csv
```
**Cómo leerla:** la selección dice `[DIFIERE]` porque el voraz de la Parte 2 es aproximado (0.997754 del óptimo, muy por encima de la garantía 0.6723); el reparto dice `[COINCIDE]` porque el voraz de la Parte 1 es óptimo. Las llamadas a Δ son exactamente k·N − k(k−1)/2. «Verificaciones del código» resume todas las verificaciones de `verificacion.py`.

### Salida real: tabla de un barrido de k (`--k 3 4 5 --repeticiones 1`)
```
n | N  | k | B  | f(S)      | f/OPT    | U       | reparto  | cumple | llamadas | OPT
--+----+---+----+-----------+----------+---------+----------+--------+----------+----------
1 | 15 | 3 | 30 | 137.70099 | 1.000000 | 66.3970 | COINCIDE |   True |       42 | 137.70099
2 | 15 | 4 | 30 | 143.23160 | 1.000000 | 79.6070 | COINCIDE |   True |       54 | 143.23160
3 | 15 | 5 | 30 | 145.57952 | 0.997754 | 88.5640 | COINCIDE |   True |       65 | 145.90718

n | U*      | t_sel (s) | t_rep (s)
--+---------+-----------+----------
1 | 66.3970 |  0.001116 |  0.000146
2 | 79.6070 |  0.000486 |  0.000130
3 | 88.5640 |  0.000870 |  0.000133
```
Un valor inválido (por ejemplo `--k 4 15 5` con N = 15) da un bloque `[RECHAZADA] no se ejecuta: 1 ≤ k < N: k = 15, N = 15` y una fila «RECHAZADA»; las demás corridas se hacen igual (código de salida 1).

## 2. Cómo agregar una métrica (3 minutos)
1. En `red/metricas.py`, una función que recibe la corrida y devuelve un número o un texto (claves disponibles: `S`, `x`, `u`, `U`, `f`, `OPT`, `U_ref`, `B`, `k`, `N`, `llamadas`, `instancia`…; lista completa en el docstring del módulo):
   ```python
   def utilidad_por_unidad(corrida):
       """U / B: utilidad promedio por unidad repartida. Texto si B = 0. Tiempo O(1)."""
       if corrida["B"] == 0:
           return "B = 0"
       return corrida["U"] / corrida["B"]
   ```
2. Una línea en `METRICAS`: `"utilidad_por_unidad": utilidad_por_unidad,`
3. `python scripts/sustentacion.py casos/profesora --metricas utilidad_por_unidad` (en la docente da 2.9521 = 88.5640 / 30).
4. Una prueba en `pruebas/test_sustentacion.py` con el valor esperado, la ficha `docs/modulos/metricas.md` y `python -m pytest`.

El runner no se toca. Costo: el de leer la corrida (O(\|S\|) o menos), fuera del reloj.

## 3. Del pedido al comando o a la receta
1. **¿Es solo correr con otros datos o parámetros?** → sección 1 (no se toca código).
2. **¿Es mostrar un número más?** → una métrica (sección 2).
3. **¿Cambia el criterio o una restricción de un algoritmo?** → buscar en `GUIA_CAMBIOS.md`:
   | Pedido | Dónde |
   |---|---|
   | Desempatar por el mayor índice | receta 1 (7 pruebas cambian lo esperado) |
   | Gastar a lo sumo B (Δ negativas) | receta 2 |
   | Tope por nodo | ya está (receta 3, `presupuesto_total_nodo`) |
   | Nueva familia de utilidad | fila «Nueva familia de utilidad» |
   | Otra f submodular | fila «Otra función f submodular» |
   | Contar llamadas o el montículo | ya está (bloque y `salida.json`) |
   | Costos con presupuesto L | ya está: `--variante a` |
   | Mejorar el equipo del voraz (búsqueda local, intercambio 1 a 1) | ya está en la rama `variante-intercambio-seleccion`: `--intercambio`; informe en `docs/cambios/INFORME_intercambio_seleccion.md` |
4. **Si no hay receta:** hacer el cambio mínimo en `red/`, anotar en un comentario la línea del pseudocódigo que se toca, actualizar la ficha del módulo y agregar una prueba con un caso calculado a mano. Correr `python -m pytest` y después el runner sobre la docente para ver el efecto.
5. Al final: mini-informe (sección 5) y commit en `sustentacion`.

## 4. Lista de chequeo antes de mostrar un resultado
- [ ] `python -m pytest -q` en verde (ningún «failed»).
- [ ] En el bloque: el reparto dice `[COINCIDE]` contra la PD (o, en c2, contra la enumeración si cupo); la selección dice `[COINCIDE]` o `[DIFIERE]` **con «cumple» la garantía**.
- [ ] Las llamadas a Δ dicen `[COINCIDE]` con k·N − k(k−1)/2.
- [ ] «Verificaciones del código: todas cumplen [OK]».
- [ ] La salida se lee sola: caso, N, k, B y variante arriba; ids de nodo (nunca posiciones); unidades (s) en los tiempos.
- [ ] Si se van a comparar dos corridas, se usó `--sin-tiempos`.
- [ ] El pantallazo incluye la línea «Comando:» (así se puede repetir).

## 5. Plantilla de mini-informe de un cambio
```markdown
### Cambio: <título corto>
**Qué pidió la profesora:** <el pedido, con sus palabras>.
**Archivo(s) tocado(s) y por qué:** `<ruta>` (<función>, `# línea N del pseudocódigo`): <qué cambió y por qué ahí>.
**Efecto en la complejidad:**
- Tiempo: antes <O(...)>, después <O(...)>; <por qué>.
- Espacio: antes <O(...)>, después <O(...)>.
**Pruebas agregadas o cambiadas:** `<pruebas/test_x.py::test_y>`: <qué comprueba>. `python -m pytest`: <n> en verde.
**Resultados:** comando `python scripts/sustentacion.py ...`
| n | k | B | f(S) | f/OPT | U | reparto | <métrica> |
|---|---|---|---|---|---|---|---|
| ... | | | | | | | |
**Uso de IA:** el cambio se hizo con apoyo de IA (Claude, agente `ingeniero-red`) para <código / pruebas / redacción>. <Autor> revisó el código, corrió las pruebas y responde por el resultado.
```

_Última actualización: 2026-12-04 · `--intercambio` (P-9)_
