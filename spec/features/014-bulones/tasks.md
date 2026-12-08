# Tareas — Spec 014, bulones

> **Hechas el 2026-12-07** (v0.0.49 a v0.0.52); **cerrada el 2026-12-08** por la propietaria, que
> aprobó las decisiones pendientes y aceptó el hallazgo del caso 029 sin cambiar su banda. **Escritas el 2026-12-07** con D1–D16 de `spec.md` y el plan de
> `plan.md`.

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
  día en la fila y la sección de la 014.
- [x] T0b. **Los casos 027, 028 y 029 escritos antes de medir** (D15): `caso.md` y `esperado.json`
  con la fuente, los valores (`comprobaciones/barra_interfaz.py`, `comprobaciones/carranza_torres.py`),
  las tolerancias y su porqué; las mallas por fijar.

  *Hecho cuando:* los casos están en un commit propio, antes de cualquier medida.

## Parte A — v0.0.49: el motor

- [x] T1. **El bulón en la referencia** (`engine/reference/bolt.py`): la sección, las filas de un
  punto (propio o atado), la barra, la interfaz, las leyes (acero con capacidad y marca, fuerza
  constante, interfaz perfectamente plástica), `SystemBolt` y `Bolts`.

  *Hecho cuando:* las filas de un punto atado reparten como una fuerza puntual; la rigidez es
  simétrica; un sólido rígido no da fuerzas; la barra con interfaz sobre roca rígida converge a su
  solución cerrada.
- [x] T2. **La entrada del motor** (D2, D8, D9, D12): `Bolt`, `BoltLoad`; `EngineModel.bolt_sections`,
  `bolts`; `Stage.bolts_active`, `bolt_loads`; las reglas (incluida la del elemento activo de cada
  punto atado y de cada interfaz); `docs/motor/entrada.md`. Empieza `CHANGELOG_v0.0.49.md`.
- [x] T3. **El solver y las fases** (D4, D5, D8, D11, D13): el grupo compuesto de vigas y bulones en
  `solve_stage`; la marca y la repetición; `_stages` con lo que entra y sale, las piezas y las
  cargas; `StageOutcome` con los bulones; `stage_from` y el SSR con bulones.

  *Hecho cuando:* sin bulones, los mismos bits; el anclado entre dos bloques; el adherido en
  deformación homogénea (T3 y T6); la rotura frágil y la perfectamente plástica; los dos
  pretensados; instalar y retirar; las piezas con bulones.
- [x] T4. **Regla 7 en el motor y Rust = referencia** (capacidad, residual, k, q_max, pretensado y su
  modo, separación por las cifras por metro).
- [x] T5. **Cierre de la parte A**: el changelog, la versión 0.0.49, la suite entera.

  *Hecho (2026-12-07, v0.0.49)*, T1 a T5 en un commit: `tests/test_bolts_engine_v0049.py` (6 tests),
  `tests/test_bolts_stages_v0049.py` (13), las seis reglas en `tests/test_engine_input_v002.py`;
  `docs/motor/bulones.md`; `model/bolts.py` (los cruces y los cuatro tipos, que los tests necesitan
  ya). Mutaciones, 17 de 17 detectadas (15 a la primera; las dos que se escaparon ganaron su test):
  la interfaz sin el término de la roca; la residual olvidada (siempre la capacidad); la fuerza
  constante olvidada; la interfaz sin límite; los pesos de Gauss sin L/2; la plástica sin marcar;
  sin pretensado; la fila atada sin su componente y; la fuerza de arranque perdida; la fuerza
  constante en todas las fases; sin la repetición del escalón; el deslizamiento del cierre de la
  fase; la rigidez elástica sin los bulones; la regla del elemento activo apagada; el estado de los
  bulones sin pasar a la fase siguiente; los grados propios que no vuelven a cero al entrar (se
  escapó: el bulón de la prueba no se había movido antes; ahora entra, sale y vuelve con carga) y los
  bulones que no unen piezas (se escapó: no había test; ahora, dos bloques unidos solo por tres
  anclados).

  **Encontrado** (regla 6; changelog 0.0.49): un anclado que cruzaba un hueco se rechazaba al buscar
  sus cruces (un puntal salva un vacío): solo se buscan sus extremos; el «desliza» del final de la
  fase se toma del último escalón convergido.

## Parte B — v0.0.50: el modelo, el archivo, la traducción, las operaciones y los resultados

- [x] T6. **El modelo** (D14): `BoltProperty`, `Bolt`; sus reglas; las ediciones.
- [x] T7. **El archivo** versión 9, que lee la 8; la huella; `docs/modelo/formato.md`.
- [x] T8. **La traducción**: cruces con la malla (lados rectos y curvos, nudos, lados recorridos),
  puntos y grados por tipo, candidatos, secciones por metro, fases, la fuerza de arranque;
  `deciding_values` (la separación y los modos, regla 12); los errores con el nombre del bulón.
- [x] T9. **El patrón** (D7) y **las operaciones**: `bolt_property_set`, `bolt_property_delete`,
  `bolt_add`, `bolt_pattern_add`, `bolt_edit`, `bolt_delete`, `bolt_ungroup`; el catálogo.
- [x] T10. **Los resultados**: por fase en el `.h5`, por bulón; `bolt_forces`; el informe. Cierre de
  la parte B (changelog, 0.0.50).

  *Hecho (2026-12-07, v0.0.50)*, T6 a T10 en un commit: `tests/test_bolts_model_v0050.py` (14
  tests). Mutaciones, 19 de 19 detectadas (17 a la primera; las dos que se escaparon ganaron su
  test): las dos tandas de fases; la residual sobre la capacidad; la fuerza de arranque con placa;
  las tablas de fase sin los bulones; el anillo con el bulón de cierre repetido; sin el lado del
  terreno; sin la bisectriz; EA y la fuerza de arranque sin dividir por la separación; el archivo sin
  bulones; la huella con el patrón; la huella con las claves de los bulones aunque no los haya (se
  escapó: el test comparaba dos modelos sin bulones; ahora, con la huella de la v0.0.49); los
  resultados sin multiplicar por la separación; el `.h5` sin bulones; lo que decide sin ellos; el
  informe sin su sección; los nombres de los problemas; un bulón fuera de la malla sin nombre; el
  tramo adherido del anclaje (se escapó: el test traducía con la misma función; ahora, el punto
  donde acaba el tramo libre).

## Parte C — v0.0.51: la interfaz

- [x] T11. **Las propiedades de bulón** (diálogo y menú).
- [x] T12. **Colocar y editar bulones** (dos clics; el patrón sobre un tramo; editar, desagrupar,
  borrar) y **su dibujo** en cada fase.
- [x] T13. **La tabla y el gráfico** del axil (y de τ) en la interpretación; las traducciones; la
  lista de la guía. Cierre de la parte C (changelog, 0.0.51).

  *Hecho (2026-12-07, v0.0.51)*, T11 a T13 en un commit: `tests/test_gui_bolts_v0051.py` (7
  tests); `gui/dialogs/bolts.py`, `gui/interpret/bolts.py`. Mutaciones, 13 de 13 detectadas (12 a la
  primera): el menú Soporte sin bulones; los campos de la interfaz siempre deshabilitados; los
  valores sin pasar de las unidades del modelo; la instalación en la fase 1 y no en la que se ve; la
  cabeza que no vuelve a empezar; el mismo vértice dos veces sin dar el contorno entero; el
  desagrupar que no hace nada; el dibujo sin atenuar; la fuerza de arranque sin escribir; el gráfico
  sin capacidades; los resultados obsoletos sin decirlo; la cola escrita ignorada; la interfaz que no
  se quita al cambiar a un tipo sin ella (se escapó: el test no volvía a un tipo sin interfaz; ahora
  sí). La lista de la guía, en el changelog.

## Parte D — v0.0.52: los casos y el cierre

- [x] T14. **Los casos 027 y 028** (STR-12, STR-20): estudio de malla, medidos y en la suite.
- [x] T15. **El caso 029** (STR-21): medido con dos mallas y en la suite como comparación.
- [x] T16. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/bulones.md`, el plan de
  desarrollo, la hoja de ruta, las fichas VER-STR-12, -20 y -21, S06 y el changelog 0.0.52.

  *Hecho (2026-12-07, v0.0.52)*, T14 a T16 en un commit: `tests/test_cases_027_029_v0052.py` (3).

  **T14.** Caso 027: 4 × 12, 8 × 24, 16 × 48; N a 0.015, 0.006 y 0.006 % de F y la cabeza a +0.03 a
  +0.05 % (la cesión de la roca); el caso, 8 × 24. Caso 028: cuatro mallas más finas hacia la
  superficie, q y la cabeza a 0.078, 0.104, 0.148 y 0.151 % (la cesión de la roca, al resolver mejor la
  cabeza); el caso, 16 × 48 (crecimiento 1.08). Cómo se lee N y q, decidido antes de medir (en sus
  `esperado.json`).

  **T15.** Caso 029, comparación, con 24 × 36 y 48 × 72. **Encontrado** (regla 6, sin tocar la banda):
  los anclados quedan por debajo del repartido con el signo y la causa estimados, pero menos que la
  banda escrita (T −1.4 % y −5.3 %, ur(a) +0.4 % y +2.4 %); los adheridos tienden al repartido dentro
  del bulón y caen en sus extremos al refinar. Para la propietaria.

  **T16.** Los RF uno a uno, en la spec; `docs/motor/bulones.md` (desde la parte A); las fichas
  VER-STR-12, -20 y -21 con su «Seguimiento» y S06 (duda 1, resuelta); el plan de desarrollo y la hoja
  de ruta. Mutaciones de la parte D, 3 de 3.

