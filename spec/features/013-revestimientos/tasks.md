# Tareas — Spec 013, revestimientos

> **Escritas el 2026-12-07** con D1–D16 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D16, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila y la sección de la 013.
- [x] T0b. **Los casos 025 y 026 escritos antes de medir** (D15): `caso.md` y `esperado.json` con la
  fuente, los valores esperados (`comprobaciones/einstein_schwartz.py`,
  `comprobaciones/vigas_clasicas.py`), las tolerancias y su porqué; la malla y el número de vigas
  por fijar.

  *Hecho cuando:* los casos están en un commit propio, antes de cualquier medida.

## Parte A — v0.0.45: el motor

- [x] T1. **La viga en la referencia** (`engine/reference/beam.py`): componentes y sección (elástica
  y por capas), los elementos de Euler-Bernoulli y de Timoshenko (2 y 3 nudos), sus fuerzas, su
  rigidez, sus cargas consistentes y los esfuerzos en los extremos.

  *Hecho cuando:* sólido rígido sin fuerzas; la rigidez de Euler-Bernoulli es la de Cr91 (7.87) con
  el axil; Timoshenko tiende a Euler-Bernoulli; la sección elástica, la de capas (1 − 1/n²), la
  plástica total y la compuesta, contra sus valores.
- [x] T2. **La entrada del motor** (D3, D7, D9, D10, D12): `Component`, `Section`, `Beam`,
  `BeamLoad`; `EngineModel.sections`, `beams`; `Stage.beams_active`, `rotation_restraints`,
  `beam_loads`; las reglas; modelos sin triángulos; `docs/motor/entrada.md`. Empieza
  `CHANGELOG_v0.0.45.md`.
- [x] T3. **El solver y las fases** (D9, D11, D13): `solve_stage` con vigas y giros; `_stages` con
  lo que entra y sale, las piezas, las cargas y el peso; `StageOutcome` con giros, estados y
  esfuerzos; `stage_from` y el SSR con vigas.

  *Hecho cuando:* sin vigas, los mismos bits; la estática de las vigas solas (voladizo, biapoyada,
  rótula, giro impedido) en las dos formulaciones; instalar y retirar; las piezas con vigas.
- [x] T4. **Las identidades con terreno**: el anillo en campo hidrostático, rigidez → 0 es Kirsch,
  P20 (la mitad con la mitad retenida), instalar y retirar sin más; el voladizo que agota en Mp;
  regla 7 en el motor (formulación, capas, resistencias, peso, rótula, extremos); Rust =
  referencia.
- [x] T5. **Cierre de la parte A**: `docs/motor/vigas.md`, el changelog, la versión 0.0.45, la suite
  entera.

  *Hecho (2026-12-07, v0.0.45)*, T1 a T5 en un commit: `tests/test_beams_engine_v0045.py` (12 tests),
  `tests/test_beams_stages_v0045.py` (11), las siete reglas en `tests/test_engine_input_v002.py`;
  `docs/motor/vigas.md`. Mutaciones, 24 de 24 detectadas (22 a la primera; las dos que se escaparon
  ganaron su test): el signo de α en la curvatura; el del giro en γ; E sin 1 − ν²; el sitio de las
  capas; el signo de M de las capas; la tangente de una capa en su límite; sin límite a compresión;
  el signo de V en el primer extremo; las cargas sin momentos; κ = 1; el EI de un componente
  elástico con su A; los giros que entran con su valor de antes; sin peso; las piezas sin vigas; el
  giro rígido sin los grados de giro; el solver que olvida el escalón; f_start sin las vigas y el
  primer residuo sin ellas (se escaparon: una fase solo cambia el camino, y Newton se corrige; ahora
  un revestimiento cargado sin nada nuevo no tiene carga y una fase elástica con él converge en una
  corrección); la rigidez elástica sin vigas; la plastificación leída de una actualización sin
  deformación; los extremos sin quitar la carga de la viga. **No se puede escribir** «la viga que
  entra con su estado de antes»: una viga fuera de una fase no tiene estado en su resultado (las
  líneas que lo ponían a cero eran redundantes y se quitaron).

  **Encontrado** (regla 6, sin corregir; changelog 0.0.45): el caso 025 converge en M a −12.6 % de
  la fuente (con N a −0.41 %), como el programa de referencia; una errata del esperado del caso 026
  (V(L) de la viga 1), corregida antes de medir; el suelo de redondeo con vigas (la tolerancia de fase
  de los dos casos, de 10⁻¹⁰ a 10⁻⁸ antes de medir).

## Parte B — v0.0.46: el modelo, el archivo, las operaciones y los resultados

- [x] T6. **El modelo** (D14): `LinerComponent`, `LinerProperty`, `Liner`; sus reglas; las ediciones;
  las fases al insertar y borrar.
- [x] T7. **El archivo** versión 8, que lee la 7; la huella; `docs/modelo/formato.md`.
- [x] T8. **La traducción**: tramo → vigas en orden, giros, rótulas, extremos, fases, secciones;
  `deciding_values` (formulación y capas, regla 12); los errores con el nombre del revestimiento.
- [x] T9. **Las operaciones**: `liner_property_set`, `liner_property_delete`, `liner_add`,
  `liner_edit`, `liner_delete`; el catálogo.
- [x] T10. **Los resultados**: los esfuerzos por fase en el `.h5`; `liner_forces`; el informe.
  Cierre de la parte B (changelog, 0.0.46).

  *Hecho (2026-12-07, v0.0.46)*, T6 a T10 en un commit: `tests/test_liners_model_v0046.py` (14
  tests). Las fases de un revestimiento son una bandera por fase en una sola tanda (como las
  condiciones), así que insertar y borrar fases las conserva sin nada propio. Mutaciones, 21 de 22
  detectadas: la rótula en cualquier vértice; dos tandas; los revestimientos en axisimetría; el
  componente plástico sin espesor; las tablas de fase sin los revestimientos; un contorno sin sus
  revestimientos; la rótula que no se mueve con su vértice; el archivo sin revestimientos; la huella
  sin ellos o con sus nombres; el tramo sin orientar; Timoshenko por parejas; la rótula compartida;
  los extremos sin empotrar; siempre instalado; N sin convertir; el `.h5` sin las vigas; la
  distancia sin longitudes; lo que decide sin los revestimientos; el informe sin su sección; el
  problema de una viga sin su revestimiento. **Equivalente** (no se puede escribir): la retirada en
  la misma fase que la instalación, que sin la comprobación propia rechaza igual la regla de la tanda.

## Parte C — v0.0.47: la interfaz

- [x] T11. **Las propiedades de revestimiento** (diálogo y menú).
- [x] T12. **Colocar y editar revestimientos** (herramienta sobre un tramo; diálogo con propiedad,
  fases, rótulas y extremos) y **su dibujo** en cada fase.
- [x] T13. **La tabla y los diagramas** de N, V y M en la interpretación; las traducciones; la lista
  de la guía. Cierre de la parte C (changelog, 0.0.47).

  *Hecho (2026-12-07, v0.0.47)*, T11 a T13 en un commit: `tests/test_gui_liners_v0047.py` (6
  tests); `gui/dialogs/liners.py`, `gui/interpret/liners.py`. Mutaciones, 11 de 11 detectadas: el
  menú Soporte sin revestimientos; el dibujo sin atenuar; la instalación de la fase 1 en el dibujo;
  las propiedades sin sus componentes; los valores sin pasar de las unidades del modelo (se escapó
  a la primera: el test usaba kPa; ahora MPa); el revestimiento que no se alarga; la instalación en
  la fase 1 y no en la que se ve (se escapó: el test no comprobaba la acción); las fases del diálogo
  sin escribir; el diagrama con el mismo valor en los dos extremos (se escapó con N, constante en una
  viga de Euler-Bernoulli; ahora también M); los resultados obsoletos sin decirlo; la fase sin
  revestimientos sin decirlo. La lista de la guía, en el changelog.

## Parte D — v0.0.48: los casos y el cierre

- [ ] T14. **El caso 026** (STR-16) medido y en la suite.
- [ ] T15. **El caso 025** (STR-07): estudio de malla, medido y en la suite.
- [ ] T16. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/vigas.md`, el plan de
  desarrollo, la hoja de ruta, las fichas VER-STR-07 y VER-STR-16 y el changelog 0.0.48.
