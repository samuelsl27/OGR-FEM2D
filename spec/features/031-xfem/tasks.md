# Tareas — Spec 031, juntas no conformes con la malla (XFEM)

> **Escritas el 2026-12-15** con D1–D24 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D24; las fuentes, bajadas y anotadas en el índice de la
  bibliografía (§12); el borrador 036; las filas en `plan_de_desarrollo.md`.
- [x] T0b. **Los casos 081 a 083 escritos antes de medir** (D21): `caso.md` y `esperado.json`, con
  las tolerancias de sus casos de la 015.

## Parte A — v0.0.139: el motor

- [x] T1. **La geometría del corte** (`mesh/xfem.py`): caras, trozos, astillas, copias, cortados y
  tramos (D2–D6).

  *Hecho cuando:* la punta acaba en el lado; el cruce en X da tres copias en el nudo del cruce; una
  junta por un nudo y por un lado; la astilla; Σ pesos = área; Σ N_a = 1 en cada punto.
- [x] T2. **Los puntos variables** (`engine/model.py`, `solver.py`, `analysis.py`,
  `initial_stress.py`): `point_offsets`, los cortados como puntos normales; sin cortados, los mismos
  bits.
- [x] T3. **Los tramos** (`joint.py`, `analysis.py`): el tramo interpolado en `Joints`, su estado
  inicial (D8), sus fases y alias (D9), la fuerza de excavación de un cortado; las reglas del motor
  (D1).
- [x] T4. **Cierre de la parte A**: las identidades (parche T3 y T6, en X, peso propio, por los
  lados = 015, no instalada), Rust = referencia, la regla 7 (τ) (el corte plástico, en el 083),
  `docs/motor/xfem.md`, el changelog, la suite entera.

  *T0 a T4 hechas el 2026-12-15* (CHANGELOG_v0.0.139): 19 tests; el parche exacto (oblicua, en X,
  hasta el lado cargado, peso propio con T6), la junta por los lados = la de la 015, la no instalada = la
  malla sin ella, Rust = referencia; mutaciones 8 de 8. Encontrado: las condiciones de contorno sobre
  las copias (D25), la junta muy rígida no es la malla sin ella, la tensión de la astilla.

## Parte B — v0.0.140: la malla, el modelo, el archivo y los resultados

- [x] T5. **El modelo y el mallador** (D16, D17): `xfem` en `Joint` y `JointNetwork`, las reglas, las
  juntas XFEM fuera del grafo, el enriquecimiento al mallar.
- [x] T6. **La traducción** y **el archivo 28** con su huella (D18).
- [x] T7. **Los resultados** (D13): los tramos en el `.h5`, la tabla a lo largo de la junta, la
  longitud representada; `recovery.py` y `probabilistic.py` con puntos variables; las operaciones y el
  informe; el SSR (D15); el cierre de la parte B.

## Parte C — v0.0.141: la ventana

- [x] T8. **La casilla XFEM** en los diálogos de juntas y redes, **el dibujo** (D14), la traducción, la
  lista por componente; el cierre de la parte C.

## Parte D — v0.0.142: los casos y el cierre

- [x] T9. **081 a 083**: los modelos, los estudios de malla y los tests; la medida de una red (D19).
- [x] T10. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas; el plan de desarrollo; el
  borrador 036; el changelog, la versión 0.0.142, la suite entera.

  *T5 a T10 hechas el 2026-12-15* (CHANGELOG_v0.0.140 a v0.0.142, un commit): el 082 y el 083 cumplen;
  el 081 cumple con la junta de la ficha y, con la casi rígida, en σn y no en τ (1.09 % frente a 1 %:
  hallazgo). Investigado a petición de la propietaria (v0.0.143): el error está en el punto medio de los
  tramos y converge al refinar en ángulo; con 100 × 352 el 081 cumple todo. Encontrado además: el tramo que no partía su elemento (Shapely), el extremo en un contorno
  curvo y el extremo cerrado por defecto de la red conforme. Queda el OK de la propietaria a D1–D25.
