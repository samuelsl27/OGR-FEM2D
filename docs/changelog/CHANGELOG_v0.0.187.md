# v0.0.187 — El banco escribe el resultado del caso 056 (anomalía 038-10)

Fecha: 2026-12-29.

## Qué hay

- **La corrección de la anomalía 038-10**, con el OK de la propietaria («Sí, arréglalo», 2026-12-29). La ficha del
  056 dice ahora con cuál de sus tres modelos se compara (`"modelo_del_caso": "llena"`, la grieta llena de agua, que
  es el que resuelve el caso) y `noted`, en `validacion/banco.py`, toma los valores de ese modelo.
- No cambian ni el valor esperado del 056, ni su tolerancia, ni su veredicto: la comparación que se caía va sin
  criterio, solo se anota. El motor no se toca.

## Qué se encontró

- La ficha guarda los factores de OGR Slip2D por modelo (con agua, seca y sin grieta) desde la v0.0.82, y el banco
  esperaba un número por método: se caía con un `TypeError` después de calcular el factor, y contaba el caso como que
  no cumple. Ningún test pasaba las fichas por esa función; solo se veía al correr el banco entero.
- **Una anomalía nueva, sin corregir (038-11; regla 6)**. La primera corrida del 056 paró porque el equipo no tenía
  memoria libre, y el error decía «the LU is singular: Generic(OutOfMemory)». Esa vez faltó en la rigidez elástica y
  el cálculo se paró. Leyendo el código, si falta dentro de una iteración se toma por una tangente singular, y el
  SSR podría contar ese ensayo como que no converge y dar un factor más bajo. No se ha reproducido.

## Tests

`tests/test_bench_noted_v0187.py`: 2 tests, sin calcular nada (ninguna ficha de reducción de resistencia del banco
hace caer la función; el 056 se compara con la grieta llena, y con ninguna otra). Sin la corrección fallan
los dos, con el `TypeError`. **Mutaciones**: dos, no leer el modelo de la ficha y tomar otro; las dos hacen fallar un
test.

## Banco

El 056 (`validacion/banco.py`, con 6 procesos): **cumple**, F en [1,5625, 1,5645] frente a 1,584 (−1,4 y −1,2 %;
tolerancia 5 %), el mismo intervalo que en la v0.0.186. Frente al equilibrio límite del mismo modelo, sin criterio:
−1,3 % (Spencer circular) y −0,3 % (no circular).

## Suite

La suite entera (`--jobs 4`, sobre la instantánea en un worktree): **3040/3043**, sin fugas ni tramos muertos. Los
tres que fallan piden cancelar un trabajo y lo encuentran terminado: `test_edited_while_meshing_and_cancelled`,
`test_asks_once_and_stops_it` y `test_a_shared_session_has_it_stopped_too`. Repetidos solos, fallan también; el
primero, igual en la v0.0.186.

La causa no está en este programa: el núcleo mata el trabajo con `taskkill /T`, que en este equipo, con 1471 procesos
abiertos, tardó 2,8 s, y esos trabajos acaban antes. Con una parada directa del proceso, puesta solo para comprobarlo,
los tres pasan (3 de 3 cada uno). Queda en el pedido a OGR-Core (11 ter), sin enviar.
