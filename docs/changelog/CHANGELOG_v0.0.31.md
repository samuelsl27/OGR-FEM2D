# OGR FEM2D v0.0.31

**Spec 010, parte A: el agua en el motor.** En `main`, con la spec revisada y sus decisiones D1–D17,
el plan y las tareas aprobados por la propietaria el 2026-12-06. Ese mismo día decidió también que la
010 va antes que la robustez de la 011 con ψ < φ.

## Antes de la parte A (2026-12-06)

- **T0**: la revisión de la spec contra el código de la v0.0.30, el núcleo v0.2.22, OGR Slip2D y las
  fuentes, con su plan y sus tareas. **Lo que se encontró**: las reglas del agua del núcleo
  (`pore_pressure_at`, el agua embalsada, la columna de Ru) piden un proyecto de Slip2D. Por eso se
  pidió a OGR-Core una capa sin proyecto
  (`spec/completed/010-presiones-hidrostaticas/pedido_ogr_core_agua.md`), que la parte B necesita.
  Las anomalías de las fichas (SLP-104 distinta del USACE, SLP-07 sin su rejilla, SLP-14 con dos
  referencias que difieren un 7 %), anotadas en la spec.
- **T0b**: los casos 022 (el talud sumergido de Duncan, Wright y Brandon 2014) y 023 (Arai y Tagyo,
  ej. 3), escritos antes de medir y en `PENDING`.

## T1 y T2: la presión y el peso por punto en el motor

`docs/motor/agua.md`; `engine/model.py`, `engine/analysis.py`, `engine/reference/loads.py`.

- **La entrada**: cada fase puede llevar una presión intersticial por punto de integración
  (`Stage.pore_pressures`, positiva en compresión) y un peso específico por punto
  (`Stage.unit_weights`). Dos reglas nuevas, `pore_pressures` y `unit_weights`: el número de valores
  y que sean finitos (y el peso, ≥ 0).
- **Las tensiones del motor son efectivas** (D1): σ = σ′ − p m, m = (1, 1, 1, 0) (Zienkiewicz y
  Taylor 2000, ec. 4.44). La fuerza de la presión, f_int(p m) = ∫ Bᵀ m p dV (ec. 4.46), entra en la
  carga total de la fase. Es la rutina de fuerzas internas de la referencia sobre la tensión
  (p, p, p, 0), una vez por fase y la misma para las dos variantes: **no se toca `rust/`**.
- **El estado inicial**: las tensiones iniciales que recibe el motor son efectivas, y no les suma
  nada. El campo total del usuario lo convierte el preproceso (parte B). Así lo decidió la
  propietaria en la T3, por lo que se encontró allí (abajo).
- **Un cambio de p es carga de su fase**, y `same_data` mira el agua: una fase que solo cambia el
  agua se resuelve.
- **El peso de cada punto** (`body_forces_at`), con los mismos bits que el del material cuando todos
  son el suyo.
- `StageOutcome.pore_pressures`: la presión de la fase, None en los puntos de elementos inactivos y
  sin agua.

### Tests

- `test_engine_input_v002.py`: las dos reglas nuevas en el censo.
- `test_water_engine_v0031.py`:
  - sin agua, igual bit a bit: p = 0 y el peso del material en cada punto dan, ==, los mismos
    desplazamientos, tensiones y reacciones en el talud plástico de la 009, con la referencia y con
    Rust, y en axisimetría;
  - con p uniforme, f_int(p m) es la presión sobre el contorno a 1e-12, en deformación plana y en
    axisimetría (fuera del eje y tocándolo), y solo sobre los elementos activos;
  - el motor no suma nada a las tensiones iniciales: sin ellas, p carga el esqueleto; con σ₀ + p m
    convertido por quien llama, nada se mueve si σ₀ es nulo, y con un campo y el peso salen los
    desplazamientos del seco y las efectivas, las totales más p;
  - un cambio de p se resuelve y mueve; la misma p, no;
  - el peso de cada punto;
  - la presión en el resultado.
- Mutaciones (8 de 8 detectadas): el signo de p m; sin σzz; el motor sumando p m a la tensión
  inicial; el peso del material en lugar del de cada punto; `same_data` sin el agua; sin la regla de
  longitud; el peso del primer punto para todos; la presión sobre los elementos inactivos.

## T3: las identidades del motor

`tests/test_water_identities_v0031.py`. La presión, dada por el test en cada punto: p = γw (L − y)
bajo un nivel L que no corta ningún elemento. Las tolerancias, escritas antes de medir: 1e-9
relativo en tensiones, desplazamientos y reacciones, y la misma tabla de pruebas en el SSR.

### Lo que se encontró

**La regla del estado inicial del plan dejaba el esqueleto traccionado.** El plan decía que el
campo de tensión era total y que el motor arrancaba de σ′₀ = σ₀ + p₁ m. Con el peso desde cero
(σ₀ = 0), como cargan los taludes, el esqueleto empezaba con una tracción p. En la columna de la
identidad 1 (γ = 20, γw = 10, ν = 0.3, nivel en la superficie) la base daba σ′v = −100 kPa y
**σ′h = +14.3 kPa, en tracción**, en lugar de K σ′v = −42.9 (Davis y Selvadurai 2002, ec. 2.29). Es
lo que hacen Griffiths y Lane (1999, pág. 397), que restan p de las totales del peso total.
Zienkiewicz y Taylor (2000, ecs. 4.45–4.46), con σ′₀ = 0, dan σ′h = K σ′v: el esqueleto lleva el peso
sumergido.

**Se reportó antes de corregirlo** (regla 6). **La propietaria decidió que el motor recibe la tensión
inicial en efectivas y no le suma nada**, y que el campo total del usuario lo convierta el preproceso
(parte B, T7), solo en los materiales que empiezan con campo. Con esa regla la identidad 1 queda como
la escribió la spec.

### Lo medido (el talud grueso de la 009, `_slope.py`, 130 T6; γsat = 20, γw = 10)

| Identidad | Error |
|---|---|
| 1, la columna: σ′ frente a la analítica | 2.6e-15 de γH |
| 2, sumergido frente a seco con γ′, elástico: desplazamientos / tensiones | 9.9e-16 / 2.1e-15 |
| 3, 2 m o 12 m de agua sobre la coronación: tensiones | 2.1e-15 |
| 2 y 3 en el SSR asociado (tolerancia 0.01, Rust) | **la misma tabla**: 9 pruebas, [1.8516, 1.8594] en las tres |

**Sin criterio, como dato**: el talud es el del ej. 1 de Griffiths y Lane (2:1, φ = 20°, c/γH =
0.05), aquí con D = 1.5 y una malla gruesa. Con γ/γw = 2, sumergido, da 1.85, el valor de Morgenstern
(1963) que citan para L/H = 0 (pág. 398). No es una validación: G&L no dicen γ/γw, Morgenstern no
está, y la malla y el dominio no son los de ningún caso.

### Tests

- Identidad 1: las efectivas de la columna y las reacciones de las totales (la base lleva γH y cada
  lado el empuje de la horizontal total, (K(γ − γw) + γw) H²/2).
- Identidades 2 y 3, elásticas y en el SSR.
- Identidad 8: las pruebas ven la presión de la fase, y la tabla es la misma con uno y con dos
  procesos.
- Identidad 9: Rust frente a la referencia, la misma tabla.
- La identidad 4 (p = 0, bit a bit), en `test_water_engine_v0031.py`.
- Mutaciones (4 de 4 detectadas): el motor sumando p m al empezar; las pruebas del SSR sin el agua;
  el signo de p m; la presión a medias.
