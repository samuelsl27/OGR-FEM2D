# Tareas — Spec 024, endurecimiento y ablandamiento

> **Escritas el 2026-12-13** con D1–D24 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [ ] T0. **Spec, plan y tareas**, con D1–D24, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila de la 024.
- [ ] T0b. **El caso 066 escrito antes de medir el programa** (D15): `caso.md` y `esperado.json`
  con la fuente, la tolerancia y su porqué, y el protocolo del estudio de los escalones; la
  referencia (`tests/_strain_hardening_024.py`) y sus dos comprobaciones (`comprobaciones/
  figura_73.py`, la lectura de la fuente; `comprobaciones/error_a_priori.py`, la tolerancia).

## Parte A — v0.0.102: el motor

- [ ] T1. **La ley**: `engine/reference/strain_hardening.py` (las funciones de κ, el escalón, la
  tangente, el estado inicial, `strain_hardening_problems`), `SOFTENING` en `laws.py`, el tipo 8
  (`interface.py`, `solver.LAWS`), `mohr_coulomb._tangent` con la P de fuera.

  *Hecho cuando:* la tangente igual a la derivada numérica en el lado, las dos aristas y el vértice,
  con la ley de la fuente y con tabla, endureciendo y ablandando; una tabla de una fila y la ley con
  εf = 0 sin εc dan el Mohr-Coulomb de la 008 a redondeo (RF-3); el triaxial endurece, contrae con
  φ* < φcv y dilata después (el signo); el punto del banco reproduce el Euler implícito reducido de
  `tests/_strain_hardening_024.py` a 1e-9 en el triaxial, el biaxial y el de volumen constante, y
  converge a la forma cerrada con orden uno; el estado inicial (dentro, fuera y marcado, imposible);
  la descarga elástica tras el pico; cada parámetro y cada tabla mal formada rechazados con su
  frase.
- [ ] T2. **El motor**: la tabla con la ley (`Geometry.laws`), las reglas (`engine/model.py`: la
  rama de la ley, `VALIDATED`, la regla `strain_hardening`), el SSR que la rechaza.

  *Hecho cuando:* un modelo con la ley (de la fuente y con tabla) se calcula con la referencia y con
  la variante de Rust (que delega: los mismos bits); el punto y la probeta iguales a 1e-8 con T3,
  T6, Q4 y Q8 en los dos análisis; las reglas, cada una con su test.
- [ ] T3. **Regla 7 y cierre de la parte A**: la forma, εc y la dilatancia mueven el número;
  `docs/motor/leyes.md` y `entrada.md`; el changelog, la versión 0.0.102, la suite entera.

## Parte B — v0.0.103: el modelo, el archivo, los resultados

- [ ] T4. **El material del usuario**: la ley `strain_hardening` y sus campos, `complete`, las
  reglas, el archivo 20 (`ogr_file`, `formato.md`), la traducción.
- [ ] T5. **El informe y las operaciones**: la ley, la tabla, φcv, la integración en Python, en el
  informe y en el «decidiendo»; `material_set` y el catálogo.
- [ ] T6. **Los resultados**: el tipo `strain_hardening` y sus cuatro magnitudes, el factor de
  resistencia, lo que dice el cálculo (los puntos marcados y los que ablandan, el aviso de la
  malla); el banco del modelo con la ley; el changelog, la versión 0.0.103, la suite entera.

  *Hecho cuando:* un modelo con la ley se guarda, se abre, se traduce y se calcula; las magnitudes
  valen lo que el estado en los puntos y NaN fuera del material; el informe lo dice.

## Parte C — v0.0.104: la ventana

- [ ] T7. **La ley en Materiales** (con la tabla) y **los puntos que ablandan y las magnitudes en la
  interpretación**; la traducción; la lista por componente de la guía; el changelog, la versión
  0.0.104, la suite entera.

## Parte D — v0.0.105: el caso y el cierre

- [ ] T8. **066**: el estudio de los escalones (`comprobaciones/estudio_066.py`), la medida, el
  test.
- [ ] T9. **Cierre**: «Los RF, uno a uno» en `spec.md`; la ficha `VER-CNS-01` con su «Seguimiento»;
  el plan de desarrollo; el changelog, la versión 0.0.105, la suite entera.
