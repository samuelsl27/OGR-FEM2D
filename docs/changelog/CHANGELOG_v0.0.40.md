# OGR FEM2D v0.0.40

**Spec 012, parte A: las fases de construcción en el motor** (D1, D2, D3, D7, D12). En `main`; no
toca `rust/` (D9).

## Lo que se decidió antes de programar (2026-12-07)

La spec se revisó contra el código, el núcleo y las fuentes, y la propietaria aprobó D1–D13. Lo
que pesó:

- **La relajación retiene la fuerza de excavación, no reparte la tensión de campo** (D1). Las
  fuentes que tenemos (Alcoverro 2009, que cita a Panet 1995 y a Hoek y Brown 1980; Clausen 2007,
  §6.7.1) simulan la excavación bajando la presión de la pared desde la inicial. El programa de
  referencia reparte el campo; en elástico es lo mismo, en plástico no.
- **Las condiciones y las cargas por fase ya estaban** (spec 004): aquí solo sus identidades (D6).
- **Fuera**: las propiedades por fase de un material (D4: se hacen con el cambio de material) y la
  instalación de soportes, que no existen todavía (D5: a cada spec de soporte, con el convenio de
  `docs/motor/fases.md`).
- **El caso 024** (Salençon con 6 MPa en la pared y luego sin ella), escrito antes de medir.

## T1: la entrada

`Stage.element_material` (el material de cada elemento en la fase) y `Stage.held` (la fracción
retenida de la fuerza de excavación de cada elemento, en totales), con sus reglas
(`stage_material`, `held`): held de 0 a 1, solo en un elemento fuera, que no sube mientras sigue
fuera y que vale 0 antes de que el elemento vuelva.

## T2: lo que entra

El motor deja de rechazar un elemento que vuelve (y, con ello, el relleno de una región que no
estaba al empezar, que también rechazaba). Un elemento que entra empieza sin tensión y con las
variables a cero; un nudo que entra, con desplazamiento cero. `StageOutcome.entered_nodes` y
`entered_elements`.

## T3: el material por fase

Un elemento que cambia de material conserva la tensión, pone las variables a cero, y sus puntos
se devuelven a la superficie nueva al empezar la fase: `solve_stage` acepta `project_start` como
una máscara por punto (los demás puntos, bit a bit como estaban). El peso es el del material de la
fase. `strength_reduction.trial_model` y `reducible` miran también el material de cada fase.

## T4: la fuerza retenida

E = f_int(σ′) − f_masa − f_presión del elemento, con el estado al empezar la fase en que sale y la
carga de la anterior (en la primera, la que tendría en ella), una vez y solo si alguna fase la
retiene; la carga de la fase resta Σ held·E. Viaja con el estado (`excavation_forces`), para el SSR.

## T5: las piezas

Las restricciones se comprueban pieza a pieza; una pieza suelta da `InsufficientRestraintError`
con sus elementos. Un modelo de una pieza, con el mensaje de siempre.

## Las pruebas

`tests/test_stages_engine_v0040.py` (13 tests), con la referencia y con Rust: la columna
rellenada (edométrica, exacta), la zanja rellenada (los nudos vuelven en cero), el cambio de
material (sin carga, con otro peso, a una ley más débil, las variables), la fuerza retenida (toda,
una fracción, en dos fases, en la primera y en una posterior, con peso), excavar en una fase o en
dos, soltar un apoyo = su reacción, la pieza suelta, y el SSR con fuerzas retenidas y cambio de
material con 1 y 2 procesos. **Mutaciones: 15 de 15 detectadas** (en `tasks.md`); dos se escaparon
a la primera versión de los tests (E con el peso de la fase en que sale; `trial_model` sin el
material de la fase), y los tests se completaron.

Cambiados: `test_engine_input_v002` (las dos reglas nuevas en su censo) y `test_analysis_v002`
(el elemento que vuelve se resuelve).

## Lo encontrado

- **Que el motor rechazaba también el relleno**, no solo la reactivación: un elemento inactivo en la
  primera fase y activo en la segunda caía en la misma regla.
