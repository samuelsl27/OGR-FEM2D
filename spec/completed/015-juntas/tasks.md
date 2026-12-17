# Tareas — Spec 015, juntas

> **Hechas el 2026-12-08** (v0.0.53 a v0.0.57); **cerrada el mismo día** por la propietaria, que
> aprobó D3, D5–D10 y D12–D17. **Escritas el 2026-12-08** con D1–D17 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D17, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila y la sección de la 015.
- [x] T0b. **Los casos 030 a 033 escritos antes de medir** (D16): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/kirsch_junta.py`, `plano_debilidad.py`, `corte_uniforme.py`,
  `columna_en_serie.py`), las tolerancias y su porqué; las mallas por fijar.

  *Hecho cuando:* los casos están en un commit propio, antes de cualquier medida.

## Parte A — v0.0.53: el motor

- [x] T1. **La junta en la referencia** (`engine/reference/joint.py`): `JointLaw`, las tres leyes
  (elástica, Mohr-Coulomb con sus tres modos, Barton-Bandis), el par, `SystemJoint` y `Joints`.

  *Hecho cuando:* cada ley da la de su fuente en un par (L96, BC77); la tangente coincide con
  diferencias finitas; el elemento: parche exacto, sólido rígido sin fuerzas.
- [x] T2. **La entrada del motor** (D3, D7, D14): `JointLaw`, `Joint`; `EngineModel.joint_laws`,
  `joints`; `Stage.joints_active`; las reglas (incluidas `joint_axisymmetric` y `joint_water`);
  `docs/motor/entrada.md`. Empieza `CHANGELOG_v0.0.53.md`.
- [x] T3. **El solver y las fases** (D5, D7, D8): las juntas en `_Structures`; la marca y la
  repetición; los alias por fase en `_stages`; lo que entra en equilibrio y lo que sale; las piezas;
  `StageOutcome` con las juntas; `stage_from` y el SSR con juntas (D11).

  *Hecho cuando:* sin juntas, los mismos bits; una junta sin instalar da la malla sin partir; la
  junta que entra no mueve nada; el bloque que desliza; la residual; «desliza desde»; excavar un lado;
  las piezas; el SSR reduce o no según la casilla.
- [x] T4. **Regla 7 en el motor y Rust = referencia** (kn, ks, c, φ, ψ, σt, la residual, JRC, JCS,
  φr, φmáx, «desliza desde», la casilla del SSR).
- [x] T5. **Cierre de la parte A**: `docs/motor/juntas.md`, el changelog, la versión 0.0.53, la suite
  entera.

  *Hecho (2026-12-08, v0.0.53)*, T1 a T5 en un commit: `tests/test_joints_engine_v0053.py` (15
  tests), `tests/test_joints_stages_v0053.py` (13), las cinco reglas en `tests/test_engine_input_v002.py`;
  `docs/motor/juntas.md`; `mesh/joints.py` (los nudos partidos, adelantado de la T8: los tests del
  motor lo necesitan). Mutaciones, 22 de 22 detectadas (21 a la primera; la que se escapó ganó su
  test): Coulomb con la dilatancia al revés; la (4.18) sin su término cruzado; el corte a tracción que
  no devuelve; la esquina sin σt tan φ; Barton-Bandis sin su tope; la residual de Barton-Bandis
  olvidada (se escapó: ningún test marcaba un par de Barton-Bandis; ahora sí); los pesos de Simpson
  iguales; las caras cambiadas en el salto; «desliza desde» ignorado; la caída nunca alcanzada; el
  SSR que no mira la casilla; Barton-Bandis sin reducir; sin alias; la junta que entra sin tracción;
  las juntas fuera de las piezas; una carga sobre una copia que no va a su raíz; la fase en que
  empieza a deslizar, saltada; el modo de la actualización de cierre; el campo del T6 en un nudo
  intermedio; la fase de solo impuestos sin resolver; el sólido rígido resuelto; las juntas sin
  contar en el SSR.

  **Encontrado** (regla 6; changelog 0.0.53): una fase cuyos desplazamientos impuestos solo mueven
  grados impuestos no se resolvía (desde la spec 002); dicho a la propietaria antes de corregirlo y
  corregido con su OK. El reparto en los nudos de un campo lineal no desequilibra nada con T3 ni con
  T6 (D5 lo dejaba por medir).

## Parte B — v0.0.54: la malla con juntas

- [x] T6. **La entrada del mallador** (`MeshInput.joints`) y sus reglas; `docs/malla/entrada.md`.
- [x] T7. **El grafo**: los tramos de junta y sus semillas (`pslg.py`).
- [x] T8. **Partir** (`mesh/joints.py`, hecho en la parte A): los sectores, los extremos, las copias,
  los elementos junta; `Mesh.joints` y `Mesh.copies`; con T3 y T6.
- [x] T9. **Cierre de la parte B**: el changelog, la versión 0.0.54, la suite entera.

  *Hecho cuando:* una junta que cruza una región, una que acaba dentro, T y X, extremos abiertos y
  cerrados, sobre un contorno de material, con T3 y T6, y la misma malla dos veces.

  *Hecho (2026-12-08, v0.0.54)*, T6 a T9 en un commit: `tests/test_mesh_joints_v0054.py` (9 tests),
  las tres reglas en `tests/test_mesh_input_v008.py`, la huella en `tests/test_model_translate_v009.py`.
  Mutaciones, 7 de 7 detectadas a la primera: sin semillas junto a las juntas; la semilla de una
  región sobre una junta, conservada; el extremo cerrado que no cierra; las caras cambiadas; el nudo
  intermedio sin partir; un extremo abierto dentro de un material, aceptado; la huella con las
  juntas vacías. **Encontrado**: la semilla de una región sobre una junta (se quita); la huella de
  las mallas guardadas habría cambiado con el campo nuevo (sin juntas, la de antes).

## Parte C — v0.0.55: el modelo, el archivo, la traducción, las redes, las operaciones y los resultados

- [x] T10. **El modelo** (D9): `JointProperty`, `Joint`, `JointNetwork`, la clase de contorno
  `joint`; sus reglas; `regions` y `cuts` con juntas; las ediciones.
- [x] T11. **El archivo** versión 10, que lee la 9; la huella; `docs/modelo/formato.md`.
- [x] T12. **La traducción**: las juntas a la malla y al motor; las condiciones sobre las copias;
  `deciding_values` (los valores por defecto, la regla, φmáx, los extremos, el SSR; regla 12); los
  errores con el nombre de la junta.
- [x] T13. **Las redes** (D10) y **las operaciones**: `joint_property_set`, `joint_property_delete`,
  `joint_add`, `joint_edit`, `joint_delete`, `joint_network_add`, `joint_network_edit`,
  `joint_ungroup`; el catálogo.
- [x] T14. **Los resultados**: por fase en el `.h5`; `joint_values`; el informe. Cierre de la parte C
  (changelog, 0.0.55).

  *Hecho (2026-12-08, v0.0.55)*, T10 a T14 en un commit: `tests/test_joints_model_v0055.py` (13
  tests); `model/joints.py`, `model/networks.py`, `results/joints.py`. Mutaciones, 11 de 11 (10 a la
  primera; la condición en un vértice partido se escapó y ganó su test); la lista, en el changelog.
  **Encontrado**: una junta dibujada más allá del exterior (ahora se recorta); la residual por
  defecto por encima del pico.

## Parte D — v0.0.56: la interfaz

- [x] T15. **Las propiedades de junta** (diálogo y menú).
- [x] T16. **Dibujar y editar juntas** (polilínea; editar, borrar), **las redes** (diálogo, editar,
  desagrupar) y **su dibujo** en cada fase.
- [x] T17. **La tabla y el gráfico** a lo largo de la junta en la interpretación; los pares que
  deslizan o están abiertos en el dibujo; las traducciones; la lista de la guía. Cierre de la parte D
  (changelog, 0.0.56).

  *Hecho (2026-12-08, v0.0.56)*, T15 a T17 en un commit: `tests/test_gui_joints_v0056.py` (6 tests);
  `gui/dialogs/joints.py`, `gui/interpret/joints.py`. Las acciones, en Contornos y Propiedades (no hay
  menú Juntas en la barra: la spec 006, RF-13, la fija). Mutaciones, 10 de 10 a la primera; la lista
  de la guía, en el changelog.

## Parte E — v0.0.57: los casos y el cierre

- [x] T18. **Los casos 032 y 033** (JNT-23, STR-26): medidos y en la suite.
- [x] T19. **Los casos 030 y 031** (STR-28; STR-06 y STR-27): estudio de malla, medidos y en la suite.
- [x] T20. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/juntas.md`, el plan de
  desarrollo, la hoja de ruta, las fichas VER-STR-06, -26, -27 y -28 y VER-JNT-23, S06 y el
  changelog 0.0.57.

  *Hecho (2026-12-08, v0.0.57)*, T18 a T20 en un commit: `tests/test_cases_030_033_v0057.py` (6
  tests). **032**: exacto (3·10⁻¹⁵) en cualquier malla, una vez corregida la búsqueda lineal sobre
  un residuo de redondeo (anomalía de antes de la spec, regla 6, corregida con el OK de la
  propietaria). **033**: 3·10⁻¹² con el mallador general. **030**: 60 × 90; la casi rígida dentro de
  su 1 %, la de la ficha con τ en la pared al 3.44 % (hallazgo: la perturbación de la junta flexible;
  la propietaria decidió no cambiar la tolerancia y admitir el 4 % en el par de la pared). **031**:
  h = 0.5 m; STR-06 por carga, como la ficha (con desplazamiento impuesto no era robusto: la vuelta
  al vértice con ψ = 0 en la iteración 0; decisión de la propietaria), STR-27 por la meseta. De paso,
  dos fallos corregidos: la carga repartida sobre un tramo al que llega una junta (`model/loads.py`,
  de la parte C) y el camino regularizado con la referencia (`solver.py`, de la spec 011, con el OK
  de la propietaria). Los RF, uno a uno:

  | RF | Estado |
  |---|---|
  | RF-1 malla con juntas, extremos, cortes | Hecho (B, C): `mesh/joints.py`, `pslg`, `cuts`; lo que el mallador no garantiza, dicho por sus reglas |
  | RF-2 elemento T3 y T6, plano | Hecho (A): Newton-Cotes, D2; axisimetría rechazada (D14) |
  | RF-3 resultados por elemento y fase | Hecho (A, C, D): `joint_values`, el `.h5`, la tabla; lo excavado sin dato |
  | RF-4 criterios | Elástico, Mohr-Coulomb (tracción, pico, residual) y Barton-Bandis; el hiperbólico, fuera (D1) |
  | RF-5 dilatancia | ψ constante (D6); con límite o direccional, fuera (D1) |
  | RF-6 junta en tracción | Abierta sin tracción, sin factor de rigidez (D4) |
  | RF-7 la ley en un ensayo uniforme | Hecho: caso 032 y los tests de la ley (A) |
  | RF-8 instalación y «desliza desde» | Hecho (A, C): sale si se excava un lado (D7) |
  | RF-9 redes | Las deterministas de juntas paralelas (D10); las estadísticas, a otra spec |
  | RF-10 bulón-junta | Aplazado (D1) |
  | RF-11 SSR | Hecho (A, C): reduce por defecto (D11) y lo dice |
  | RF-12 referencia y Rust | El elemento y las leyes, en Python para las dos variantes (D13); los casos, con las dos |
