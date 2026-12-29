# Spec 047 — Cam-Clay con la consolidación acoplada

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla.
>
> Recoge **una entrada** de `spec/pendientes.md`, la de su tabla en `spec/plan-de-cierre.md`, §1:
> [023-03](../../pendientes.md#p-023-03), Cam-Clay con otras funciones. El plan la aprobó así: «acoplamiento de la
> 019 sí (uso típico, con caso); SSR y el resto, cerrar». Esta spec hace el acoplamiento. El SSR, los elementos
> infinitos, las variaciones con la profundidad y los valores por punto se cierran sin hacer al cerrarla.
>
> La reproducción de los ejemplos del programa de referencia (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`,
> fuera del repositorio) no trae nada para esta spec: ningún caso suyo combina Cam-Clay con consolidación.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: solo lo caducado (la ruta, la versión y
> «Lo que hay hoy», a revisar al abrir). La reproducción terminada no cambia lo de arriba: en sus comparaciones, el
> único caso con Cam-Clay sigue siendo STR-13, el triaxial drenado.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Este apartado es de la v0.0.178. Entre medias
solo han entrado la v0.0.180 (Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (el núcleo pasa a
`ogr-core` v0.2.36, el mismo que fija OGR Slip2D); nada de aquí depende del núcleo. Se vuelve a mirar al abrir.

- **Cam-Clay modificado** (spec 023): `engine/reference/cam_clay.py`, `ModifiedCamClay`, tipo 7.
  - **Solo en Python** (`PYTHON_ONLY`, 023, D1): la variante compilada delega en la referencia. Llevarla a Rust
    es la spec 045.
  - La elástica no lineal K = v p′/κ, con G o ν constantes (023, D2).
  - El volumen específico v, por punto (023, D5).
  - El bit `DRY` y su aviso del ablandamiento del lado seco (023, D12).
- **El acoplamiento se niega con esta ley.** `engine/model.py`, en la lista de reglas del acoplamiento: `cam_clay`,
  «an element of a modified Cam-Clay material coupled to its pore water: the law is validated drained only (spec
  023, D14)». La misma negativa la tienen Duncan-Chang (022, D29), la roca diaclasada (025, D15), Hardening Soil
  (026, D15) y la ley con endurecimiento y ablandamiento (024, D14). Esas no son de esta spec.
  - Tests de la negativa: `test_cam_clay_engine_v0098.py` (el material `wet`, no drenado) y
    `test_cam_clay_model_v0099.py::TestTheRules` (un material no drenado, una consolidación).
- **El acoplamiento no depende de la ley.** `engine/reference/coupling.py` monta Q, H y S con la geometría, la
  movilidad k/γw y 1/M = n/Kw (019, D1, D2). La ley solo ve la tensión efectiva, como en cualquier fase. Por eso
  la negativa es de validación («validated drained only»), no de formulación.
- **El no drenado de Cam-Clay ya está validado en el banco**: `test_cam_clay_engine_v0098.py::TestTheUndrainedTest`,
  a volumen constante, contra la solución cerrada (VII.29)–(VII.30) de Potts y Zdravković (1999)
  (`cam_clay.undrained_q`). El caso 065 (STR-13) es el drenado.
- **Con agua estática funciona** (023, D14): la ley ve σ′.
- **La fase acoplada** (019): T6 con presión lineal (D3; el T3 se niega); sin búsqueda lineal ni camino
  regularizado (D12); el SSR no va sobre una fase acoplada (D14).

### Las fuentes

- **Potts y Zdravković (1999)**, *Theory*, en `09_Suelos_elasticidad_no_lineal` (dos páginas del libro por
  página del PDF):
  - la ley, ecs. (7.35)–(7.40) y (7.51), y las soluciones cerradas del triaxial, ap. VII.2: el drenado,
    (VII.14)–(VII.28), y el no drenado, (VII.29)–(VII.30). Leídas en la 023;
  - **cap. 10, consolidación** (§10.3, la formulación acoplada). **Mirado aquí, el §10.9**, su ejemplo de
    validación (págs. 322–323, PDF 170): una carga sobre un semiespacio **elástico** contra Schiffman et al.
    (1969). No es de Cam-Clay y no sirve para esta spec. El resto del capítulo, **por leer en T1**.
- **Zienkiewicz y Taylor (2000)**, §19.3 (la 019): el acoplamiento y su límite no drenado, ec. (19.90).
- **Terzaghi**, a través de `spec/completed/019-…/comprobaciones/terzaghi.py`.
- **No hay en la carpeta un caso publicado de consolidación con Cam-Clay** con sus números. No se busca uno: no está
  en las listas A ni B del plan de cierre (§4). La validación va por identidades y por Terzaghi en su límite (D3).

### Decisiones

- **D1. El alcance: Cam-Clay en las fases acopladas**, el instante no drenado (019, D6) y la consolidación (019, D5),
  con todo lo demás de la 019 igual.
  - El SSR (023, D13), los elementos infinitos, las variaciones con la profundidad y los valores por punto, que
    023-03 también nombraba, **se cierran sin hacer** al cerrarla, como decidió el plan.
  - Las otras leyes negadas en el acoplamiento (Duncan-Chang, roca diaclasada, Hardening Soil, endurecimiento y
    ablandamiento) **no entran**: ninguna entrada abierta las pide.
- **D2. Se quita la negativa `cam_clay` del acoplamiento.** No cambia nada más del motor: ni la ley ni el
  acoplamiento.
  - Con la variante compilada, la ley sigue en Python (`PYTHON_ONLY`). T1 comprueba que una fase acoplada con
    Cam-Clay da los mismos bits con las dos variantes.
  - El T3 sigue negado en una fase acoplada (019, D3).
  - p′ > 0 en el estado inicial, como pide hoy la ley.
- **D3. La validación** (regla 1), sin caso publicado:
  - **El instante no drenado contra la solución cerrada.** Una probeta axisimétrica de T6, con agua incompresible,
    en un estado homogéneo, cargada en un instante no drenado (019, D6). Debe seguir la trayectoria
    (VII.29)–(VII.30), como el banco.
  - **La consolidación con k = 0 es el no drenado** (la identidad de la 019, D17), con Cam-Clay.
  - **Terzaghi en el límite de la carga pequeña.** Una columna muy sobreconsolidada, que no sale de la zona
    elástica, con una carga q ≪ p′₀. Eoed sale de K = v p′₀/κ y de G (o ν). El exceso y U deben ser los de
    Terzaghi con cv = k Eoed/γw, con un error del orden de q/p′₀. La tolerancia se escribe antes de medir.
  - **El final de la consolidación en la zona elástica** es el del drenado con la misma carga, si la trayectoria
    no importa. T1 comprueba si lo es con la elástica no lineal; si no, no se usa.
  - Un caso nuevo con esas comprobaciones (número al abrirla).
  - *Alternativa*: conseguir un caso publicado de consolidación con Cam-Clay. No hay ninguno nombrado ni buscado.
- **D4. Lo que se dice** (regla 12): nada nuevo. El aviso `DRY` (023, D12) ya sale una vez si un punto plastifica
  en el lado seco. En una carga no drenada de una arcilla muy sobreconsolidada puede pasar; se dice como hoy.
- **D5. El solver sin búsqueda lineal** (019, D12) con una elástica no lineal. Si T1 enseña que la fase acoplada
  con Cam-Clay necesita escalones mucho más pequeños que el drenado, se dice en la ayuda. No se cambia el solver.
- **D6. Versiones**: una sola, **v0.0.N**: la negativa, los tests, el caso y el cierre. No toca `rust/` ni el
  archivo (no hay campos nuevos).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Regla nueva: **las versiones se numeran
    al abrir la spec, a partir de la que tenga `main` ese día** (hoy, v0.0.182).
- **D7. Lo que no se toca**: OGR-Core, OGR-GUI y OGR Slip2D. Llevar Cam-Clay a Rust es de la spec 045.

## Contexto y objetivo

Cam-Clay es la ley de las arcillas blandas, y su uso típico es una carga rápida y la consolidación que la sigue:
terraplenes y cimentaciones sobre arcilla. Hoy el programa tiene la ley (023) y la consolidación (019), pero no
deja juntarlas porque no se validó. La formulación no lo impide: el acoplamiento no depende de la ley.

## Usuarios / actores

El ingeniero de terraplenes y cimentaciones sobre arcilla blanda; el investigador que contrasta con soluciones
cerradas.

## Historias de usuario

- H1: Como ingeniero quiero cargar sin drenaje una arcilla de Cam-Clay y ver el exceso de presión que se genera.
- H2: Como ingeniero quiero dejarla consolidar y ver el asiento y la presión en el tiempo.

## Requisitos funcionales (EARS)

- RF-1: CUANDO un material de Cam-Clay modificado está en una fase acoplada (un instante no drenado o una
  consolidación), EL SISTEMA lo calcula como los de las demás leyes admitidas (D2).
- RF-2: EL SISTEMA da el mismo resultado con las dos variantes del motor en esa fase (D2).
- RF-3: SI una fase acoplada con Cam-Clay usa T3, ENTONCES EL SISTEMA la niega, como hoy (019, D3).
- RF-4: EL SISTEMA sigue negando con Cam-Clay el SSR, los elementos infinitos, las variaciones y los valores por
  punto, con su regla (D1).

## Validación numérica

- **El instante no drenado**: la trayectoria de tensiones efectivas de (VII.29)–(VII.30) (Potts y Zdravković 1999),
  exacta en un estado homogéneo con agua incompresible (D3).
- **k = 0 = no drenado**: identidad de las ecuaciones (019, D17).
- **Terzaghi** en el límite de la carga pequeña con la columna sobreconsolidada (D3), con la tolerancia escrita
  antes de medir.
- Sin un caso publicado de consolidación con Cam-Clay: no se afirma más que eso.

## Requisitos no funcionales

- Un modelo sin Cam-Clay en una fase acoplada da los mismos bits que hoy.

## Casos límite

- p′ que tiende a cero en una descarga no drenada: la ley ya lo trata (o lo niega) como en el drenado.
- El lado seco en una carga no drenada: el aviso `DRY` (D4).
- Agua compresible (Kw): como con las demás leyes.

## Fuera de alcance

- El SSR, los infinitos, las variaciones y los valores por punto con Cam-Clay (se cierran: 023-03).
- Las otras leyes negadas en el acoplamiento.
- Cam-Clay en Rust (spec 045) y sus variantes (023-01, spec 042).

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] El caso nuevo dentro de tolerancia, con su malla y su paso fijados
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; 023-03, marcada (el acoplamiento hecho y el resto
      cerrado con su porqué)
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] **D1–D7**, para su OK. La de fondo es D3: sin un caso publicado, la validación son dos
  identidades y Terzaghi en un límite. ¿Basta para levantar la negativa?
- [NECESITA ACLARACIÓN] ¿Se cierran ya las demás partes de 023-03 (SSR, infinitos, variaciones, valores por
  punto) al abrirla, o al cerrarla? *Recomiendo*: al cerrarla, en el mismo commit que marca el acoplamiento.
