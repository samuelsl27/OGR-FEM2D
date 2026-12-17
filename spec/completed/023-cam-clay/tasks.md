# Tareas — Spec 023, Cam-Clay modificado

> **Escritas el 2026-12-13** con D1–D22 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D22, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila de la 023.
- [x] T0b. **El caso 065 escrito antes de medir el programa** (D15): `caso.md` y `esperado.json`
  con la fuente, la tolerancia y su porqué, y el protocolo del estudio de los escalones; la
  referencia (`tests/_cam_clay_023.py`) y sus dos comprobaciones (`comprobaciones/
  tabla_del_manual.py`, D4; `comprobaciones/error_a_priori.py`, la tolerancia).

  *Hechas el 2026-12-13*, con la comparación de la §9.7.2 de la fuente (`comprobaciones/
  potts_972.py`): las tres salidas, en los `.txt` de al lado.

## Parte A — v0.0.98: el motor

- [x] T1. **La ley**: `engine/reference/cam_clay.py` (el escalón, la tangente, el estado inicial,
  `cam_clay_problems`), `DRY` en `laws.py`, el tipo 7 (`interface.py`, `solver.LAWS`).

  *Hecho cuando:* la tangente igual a la derivada numérica en las ramas elástica, húmeda y seca, con
  G y con ν; la compresión isótropa sigue la línea virgen (pendiente λ) y la descarga la de
  hinchamiento (κ), elástica (el signo, D8); el no drenado (volumen constante) sigue la trayectoria
  de la fuente (VII.30) a 1e-9 con cualquier escalón; el drenado converge a la solución cerrada
  con orden uno; con un corte grande q/p′ → M y εv se para; el estado inicial (OCR, pc0, la
  superficie agrandada y marcada, p′0 ≤ 0 y v ≤ 1 rechazados); las unidades (kPa y MPa); cada
  parámetro rechazado con su frase.
- [x] T2. **El motor**: las reglas (`engine/model.py`: la rama de la ley, `VALIDATED`, la regla
  `cam_clay`), el SSR que la rechaza, la probeta que reanuda (`laboratory.element_test`).

  *Hecho cuando:* un modelo de Cam-Clay se calcula con la referencia y con la variante de Rust
  (que delega: los mismos bits); el punto y la probeta iguales a 1e-8 con T3, T6, Q4, Q8 en los dos
  análisis; la probeta reanudada da los mismos números que calculándolo todo (Mohr-Coulomb y
  Cam-Clay); las reglas, cada una con su test.
- [x] T3. **Regla 7 y cierre de la parte A**: G o ν, OCR o pc0, p_ref mueven el número;
  `docs/motor/leyes.md` y `entrada.md`; el changelog, la versión 0.0.98, la suite entera.

  *Hechas el 2026-12-13* (CHANGELOG_v0.0.98). Lo encontrado: la tabla 13.1 del manual con λ y κ
  cambiados (D4); la errata de la (IX.83); el banco con T3 y Q4 no corre la ley (D16). La probeta
  del banco reanuda cada tramo (coste lineal). Mutaciones, 12 de 12.

## Parte B — v0.0.99: el modelo, el archivo, los resultados

- [x] T4. **El material del usuario**: la ley `cam_clay` y sus campos, `complete`, las reglas, el
  archivo 19 (`ogr_file`, `formato.md`), la traducción.
- [x] T5. **El informe y las operaciones**: los parámetros, N con p_ref, el OCR, la integración en
  Python, en el informe y en el «decidiendo»; `material_set` y el catálogo.
- [x] T6. **Los resultados**: el tipo `cam_clay` y sus cinco magnitudes, el factor de resistencia,
  lo que dice el cálculo (los puntos agrandados y los del lado seco); el banco del modelo con
  Cam-Clay; el changelog, la versión 0.0.99, la suite entera.

  *Hecho cuando:* un modelo de Cam-Clay se guarda, se abre, se traduce y se calcula; las
  magnitudes valen lo que el estado en los puntos y NaN fuera del material; el informe lo dice.

  *Hechas el 2026-12-13* (CHANGELOG_v0.0.99).

## Parte C — v0.0.100: la ventana

- [x] T7. **Cam-Clay en Materiales** y **el lado seco y las magnitudes en la interpretación**; la
  traducción; la lista por componente de la guía; el changelog, la versión 0.0.100, la suite
  entera.

  *Hecha el 2026-12-13* (CHANGELOG_v0.0.100).

## Parte D — v0.0.101: el caso y el cierre

- [x] T8. **065**: el estudio de los escalones (`comprobaciones/estudio_065.py`), la medida, el
  test.
- [x] T9. **Cierre**: «Los RF, uno a uno» en `spec.md`; S06 y la ficha con su «Seguimiento»; el
  plan de desarrollo; el changelog, la versión 0.0.101, la suite entera.

  *T8 y T9 hechas el 2026-12-13* (CHANGELOG_v0.0.101): 065 cumple con 16 subescalones por fila (el
  peor, 0.97 %; con 8, 1.96 %), en la suite. Las partes A a D van en un commit, con la suite
  entera.

*Cerrada el 2026-12-13 por la propietaria*, con D1–D22 aprobadas y los hallazgos aceptados.
