# Tareas — Spec 016, interfaz estructural, elementos infinitos y resultados de soporte

> **Escritas el 2026-12-08** con D1–D18 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D18, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila y la sección de la 016.
- [x] T0b. **Los casos 034 a 037 escritos antes de medir** (D16): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/kirsch_lame.py`, `einstein_schwartz_deslizamiento.py`,
  `fuste_coulomb.py`), las tolerancias y su porqué; las mallas por fijar.

  *Hecho cuando:* los casos están en un commit propio, antes de cualquier medida.

## Parte A — v0.0.58: el motor

- [x] T1. **El elemento infinito en la referencia** (`engine/reference/infinite.py`): la
  transformación, las funciones, el jacobiano, la rigidez por Gauss, el grupo con su estado (sus
  fuerzas) y su actualización.

  *Hecho cuando:* la rigidez coincide con una cuadratura adaptativa independiente (T3 y T6, polo
  descentrado); simétrica y semidefinida; el lado que no ve el polo, error.
- [x] T2. **El enlace axial** (`engine/reference/link.py`): elástico, holgura, tope y residual; el
  grupo con su marca.

  *Hecho cuando:* en un ensayo uniforme da la ley de dSN Box 6.1 con la holgura; la tangente
  coincide con diferencias finitas.
- [x] T3. **La entrada del motor** (D1, D2, D4, D6, D7): `em.Infinite`, `em.Link`,
  `em.Joint.elements` con `None` y `em.Joint.scale`; `EngineModel.infinites`, `links`;
  `Stage.links_active`; las reglas; `docs/motor/entrada.md`. Empieza `CHANGELOG_v0.0.58.md`.
- [x] T4. **El solver y las fases** (D3, D9): los dos grupos en `_Structures`; la reacción del
  contorno infinito; la junta con una cara de revestimiento (actividad, entrada); la escala; el
  aviso; `StageOutcome` con los enlaces; el SSR (D10).

  *Hecho cuando:* sin lo nuevo, los mismos bits; un modelo con contorno infinito sin carga no se
  mueve; Lamé con el contorno cerca converge; la interfaz con juntas rígidas = el adherido; la
  junta de la pared sigue al excavar el hueco; el fuste da su suma.
- [x] T5. **Regla 7 en el motor y Rust = referencia**; cierre de la parte A:
  `docs/motor/infinitos.md` e `interfaz.md`, el changelog, la versión 0.0.58, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.58). Lo encontrado: la entrada de una junta con una cara de
  revestimiento (D9, precisada: con la tracción del otro, con la media o sin ninguna) y la junta
  curva (la pared de un túnel); `tests/_lined.py` sin los rodillos del abanico (no se toca).
  Medido: Lamé con el contorno a 2a, −0.44 %, −0.056 % y −0.007 % (fijo, −47 %); la interfaz del
  túnel del 025, rígida = adherido y con ks = 0 a 0.2 % del deslizamiento total. Mutaciones, 15 de
  15 atrapadas (una cambiada: Gauss de un punto en ξ es exacto, grado 1; dos en η no):
  Gauss en η; el signo de d/dη; la fuerza de partida a cero; la resultante sin R₀; la pieza con un
  infinito tomada por libre; el revestimiento frente al hueco con la tracción del terreno; la parte
  de un solo elemento a 0.5; la tangente curva de la cuerda; el peso curvo sin |x′|; la escala fuera
  de los pesos; la holgura plástica; el lado del tope cambiado; la marca sin la residual; el signo
  de la fuerza en b; los enlaces fuera de `same_data`.

## Parte B — v0.0.59: la malla

- [x] T6. **El anillo** en `mesh/joints.split` (una línea cerrada sin extremos).
- [x] T7. **Las copias del revestimiento** (`mesh/interfaces.py`): una, dos o ninguna junta; los
  extremos; la punta; T3 y T6; la entrada del mallador y `StoredMesh`.
- [x] T8. **Cierre de la parte B**: el changelog, la versión 0.0.59, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.59). La huella de la malla no cambia para las juntas de
  la 015 (sin `sides`). Mutaciones: el revestimiento de «plus» en la cara ⁺; las copias de «both»
  fuera; el anillo cortado como una línea abierta; el intermedio fuera del revestimiento.

## Parte C — v0.0.60: el modelo, el archivo, la traducción, las operaciones y los resultados

- [x] T9. **El modelo** (D13): `Interface`, `Pile`, la formulación `geosynthetic`, la condición
  `infinite`, `infinite_pole`; las reglas (D2, D5, D14).
- [x] T10. **El archivo** versión 11, que lee la 10; la huella; `docs/modelo/formato.md`.
- [x] T11. **La traducción**: interfaces, pilotes, geosintéticos e infinitos al motor; las
  condiciones y las cargas sobre las copias y en la cabeza del pilote.
- [x] T12. **Las operaciones**: interfaz, pilote, la condición infinita y el polo, con deshacer;
  `docs/operaciones/catalogo.md`.
- [x] T13. **Los resultados** (D8, D12): el `.h5`; las filas con el motivo del que no está; las
  consultas de la interfaz y del pilote; **el CSV de soporte**; **la evolución por fases**; el
  informe (lo de la regla 12: el contorno infinito y el polo, S, J). Cierre de la parte C: el
  changelog, la versión 0.0.60, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.60). Lo encontrado: los nudos propios del revestimiento
  entre dos juntas pasan a ser copias de su nudo (las condiciones los sujetan). Mutaciones, 5 de 5:
  el fuste sin su escala; la carga en cabeza sin dividir por S; el polo por defecto en el origen; las
  filas de lo que no está fuera; el propietario de las juntas, la línea.

## Parte D — v0.0.61: la ventana

- [x] T14. **Las propiedades**: la formulación geosintética en el diálogo de revestimientos; el
  diálogo de pilotes.
- [x] T15. **Dibujar y editar** interfaces (con sus lados, que se ven) y pilotes; **la condición
  infinita** y el polo (herramienta y diálogo).
- [x] T16. **Los resultados de soporte**: exportar; juntas frente a x e y; magnitud frente a
  magnitud; varios soportes; la evolución por fases; los diagramas sobre el modelo. Cierre de la
  parte D: censos, la lista por componente, el changelog, la versión 0.0.61, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.61): los diálogos del modelo, la interpretación (tablas con
  motivo, gráficos, evolución, exportación, diagrama), los textos traducidos y las acciones en
  menús.

## Parte E — v0.0.62: los casos y el cierre

- [x] T17. **Los casos 034 y 035**: estudio de malla, medidos y en la suite.
- [x] T18. **Los casos 036 y 037**: medidos y en la suite (el 037, con el número de OGR Slip2D).
- [x] T19. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/`, el plan de
  desarrollo y la hoja de ruta, las fichas con su «Seguimiento», S06 (duda 13), el changelog de la
  v0.0.62, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.62). 034, 035 y 036 en la suite con sus estudios de malla;
  037, por decisión de la propietaria, una comparación en los círculos A y B (OGR Slip2D, Spencer,
  1.231 y 1.222; Slide2, 1.23 y 1.22; sin el geosintético, 1.176 y 1.167) y el SSR, un hallazgo sin
  medir: la cara sin equilibrio en F = 1 (0.875); en elementos finitos, el relleno sin cohesión en la
  superficie libre (sin rigidez en el vértice) y las juntas del geosintético sin cohesión (tangente
  singular), para una spec posterior. La escala del fuste, solo en el corte (decisión de la propietaria, caso 036).
  La identidad de STR-21 (D16): el caso 029 con el contorno a 6 m e infinito, a 0.1–0.3 % del de 50 m
  fijo. Las fichas con su «Seguimiento» y S06, duda 13.
  Los RF, uno a uno: RF-1 (malla, `test_mesh_interfaces_v0059`), RF-2 (`test_interfaces_model_v0060`),
  RF-3 y RF-3 bis (`test_interfaces_model_v0060`, caso 036, `test_links_engine_v0058`), RF-4 y RF-5
  (`test_infinite_engine_v0058`, casos 034 y 035), RF-6 y RF-7 (`test_gui_interfaces_v0061`,
  `test_interfaces_model_v0060`), RF-8 (censos de la suite), RF-9 (Rust = referencia).

*Cerrada el 2026-12-08 por la propietaria*, que aprobó D2–D4, D6, D8–D11, D13, D14 y D16–D18.
