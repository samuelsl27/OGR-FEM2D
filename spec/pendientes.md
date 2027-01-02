<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Copyright (C) 2026 Samuel Sáez López -->

# Lo pendiente de OGR FEM2D

> **El registro central de lo que falta**: todo lo que una spec dejó fuera, aplazó o dejó sin
> terminar, lo que depende del núcleo (OGR-Core), de OGR-GUI, de Rust, de una fuente, de un caso o de
> una decisión de la propietaria, y lo operativo que quedó abierto. **Creado el 2026-12-16** (v0.0.165, a
> petición de la propietaria: «todo lo que anotas como que queda fuera o que falta … lo dejas anotado en
> algún sitio para poder hacerlo más adelante»), recorriendo enteros los `spec.md`, `plan.md` y
> `tasks.md` de las specs 001 a 037 (los borradores 035 y 036 incluidos), los changelogs v0.0.1 a
> v0.0.165, los ADR, los pedidos a OGR-Core, la memoria de trabajo, el índice de la bibliografía y las
> 274 fichas de `Referencias/Ejemplos/Casos_por_problema`.

## Cómo se usa y cómo se mantiene

- **Cada entrada tiene un identificador fijo**, `NNN-xx` (la spec que la anotó y su número), `INF-xx`
  (infraestructura de las versiones intermedias) `TRA-xx` (transversal) o `REP-xx` (de la reproducción de los ejemplos del programa de referencia,
  2026-12-17; REP-31 a REP-39, del 2026-12-29). Los índices de abajo enlazan
  a su detalle. **Un identificador no se reutiliza**: lo resuelto se queda, marcado.
- **Cada entrada dice**: qué falta, por qué quedó fuera (con la cita), de qué depende, lo que ya hay,
  los casos o fichas que lo piden y **dónde está anotado** (archivo y decisión). **Antes de abrir una
  spec con algo de aquí, se lee su origen**: este registro resume, y la spec manda.
- **Al cerrar una spec**, lo que deje fuera se añade aquí, en su sección, con el mismo formato; y lo que
  resuelva de aquí se marca «(resuelto en spec NNN, vX.Y.Z)» en su título, sin borrarlo.
- **Al abrir una spec**, se buscan aquí sus pendientes (por el área, por la ficha o por la dependencia)
  y se dice en su revisión cuáles recoge.
- **Una entrada se cierra de dos maneras** (2026-12-17): «(resuelto en spec NNN, vX.Y.Z)» o «(cerrado sin
  hacer: decisión de la propietaria, fecha)», con una línea del porqué. Las specs cerradas están en
  `spec/completed/` y no se reabren: lo de aquí se resuelve en specs nuevas (`AGENTS.md`).
- **El plan para cerrarlo todo**: [`plan-de-cierre.md`](plan-de-cierre.md) (2026-12-17, borrador), con la
  acción propuesta para cada entrada abierta (hacer, decidir, fuente, núcleo o cerrar) y las specs nuevas.
- Lo marcado «(resuelto en spec NNN)» lo está según el texto de una spec posterior; lo que se cita de una
  ficha (§«Fichas») se copia como lo dice la ficha, que puede estar desfasada.

## Resumen

**531 entradas**, **127 abiertas**, 170 resueltas y 234 cerradas sin hacer (todas se conservan). **199 de las
274 fichas** no tienen todavía caso de validación (§«Fichas»).

**El plan de cierre, aprobado por la propietaria el 2026-12-17** ([`plan-de-cierre.md`](plan-de-cierre.md)): cada
entrada abierta lleva una línea «**Plan**» con su destino, sea una de las specs 038 a 051, una fuente que se busca
(lista A, de acceso abierto, o B, por la biblioteca) o un pedido de `spec/pedidos/`; cada una cerrada ese día lleva
una línea «**Cierre**» con su porqué. Los índices de abajo ya no listan las cerradas. Las 201 fichas sin caso se
reparten en la spec 043, con el criterio de la §2.c del plan.

### Lo más importante, ordenado por lo que bloquea

> Es el retrato del 2026-12-16, anterior al plan de cierre: algunas de las entradas que cita ya están cerradas
> (lo dice su línea «Cierre»).

> De los fallos del motor del punto 1, la spec 038 (v0.0.184 a v0.0.186) resolvió todos menos el 017-14; lo que
> deja abierto, en su sección (038-01 a 038-09; la 038-10 y la 038-11, resueltas en la v0.0.187 y la v0.0.188).

**1. Fallos conocidos del motor, sin corregir** (regla 6: se reportaron antes de corregir y se dejaron
para una spec posterior):

- [016-01](#p-016-01) — **Mohr-Coulomb con c′ = 0 en una superficie libre no converge con el peso**
  (tensión nula en el vértice del cono, sin rigidez; con c′ = 1 kPa converge) y **las juntas de c = 0
  sin tracción alrededor del geosintético dan una tangente singular**. Encontrados con el caso 037.
- [012-08](#p-012-08) — un elemento que entra en plástico con σ = 0 y c = 0 no tiene rigidez a
  cortante (la misma raíz que el primero de 016-01).
- [011-12](#p-011-12) — el Mohr-Coulomb de Rust se cae con un NaN; [002-06](#p-002-06) — un
  pánico de Rust tumba la suite.
- [015-13](#p-015-13) — STR-06 con desplazamiento impuesto no es robusto (la vuelta al vértice con
  ψ = 0).
- [017-14](#p-017-14) — la sección de descarga con superficie libre no conserva la masa.

**2. Lo que hay que pedir a OGR-Core** (nada de esto se rodea aquí; se pide a su sesión con la
evidencia, AGENTS.md). Ninguno está redactado como pedido todavía:

- [034-02](#p-034-02) — **una permeabilidad relativa por elemento dada desde fuera** en el flujo
  (para el bloqueo de los poros por el hielo, McKenzie et al. 2007, ecs. 11–12) y el acoplamiento en las
  dos direcciones; [034-01](#p-034-01) — **el término de flotabilidad** (convección natural);
  [034-08](#p-034-08) — la velocidad dentro de una fase transitoria (hoy, solo al final).
- [017-11](#p-017-11) y [034-09](#p-034-09) — **el flujo con cuadriláteros** (hoy, solo
  triángulos lineales: con Q4 y Q8 se niegan el flujo y la advección).
- [017-07](#p-017-07), [018-09](#p-018-09), [018-08](#p-018-08) y [018-02](#p-018-02) —
  condiciones de flujo que el núcleo no tiene, condiciones que cambian dentro de una fase, el campo
  inicial por material y el balance de masa integrado en el tiempo.
- [010-08](#p-010-08) — el desembalse rápido y el exceso de presión por carga (funciones del núcleo
  que leen un proyecto de Slip2D).
- [003-07](#p-003-07), [009-09](#p-009-09), [006-08](#p-006-08)/[032-12](#p-032-12), [032-10](#p-032-10) —
  el mallador por debajo de su suelo, los límites del pool de procesos, el programa congelado como hijo
  de un trabajo, y publicar las ruedas.
- En OGR-GUI: [037-02](#p-037-02) (la propuesta, por llevar) y [006-06](#p-006-06) (el
  ángulo del enganche ortogonal no hace nada).
- Lo administrativo: [TRA-04](#p-tra-04) y [017-17](#p-017-17) — la fila de FEM2D en
  `docs/consumidores.md` de OGR-Core y OGR-GUI en cada subida de fijación.

**3. Bloques enteros por abrir** (cada uno sería una spec):

- **Lo que la 035 dejó fuera** (contornos térmicos especiales): [035-08](#p-035-08) a [035-13](#p-035-13)
  (la nieve, Haynes y Zarling, la vegetación, la evaporación calculada, la T_f del factor n y los casos
  que no se montan).
- **Lo que la 036 dejó fuera** (juntas con agua; XFEM con agua y dinámico): los drenes ([036-02](#p-036-02)), la junta seca, el flujo y la presión propia en la junta ([036-06](#p-036-06) a [036-08](#p-036-08)) y la anomalía del térmico con XFEM, ya corregida ([036-12](#p-036-12), v0.0.173).
- **Lo que la 034 dejó fuera** (el agua y el calor en las dos direcciones): [034-01](#p-034-01) a [034-05](#p-034-05).
- **Licuefacción y lo demás del dinámico**: [028-02](#p-028-02) y siguientes.
- **Las leyes que solo existen en Python**, a Rust: [020-01](#p-020-01), [022-07](#p-022-07), [023-05](#p-023-05), [024-05](#p-024-05), [025-05](#p-025-05), [026-05](#p-026-05)
  (curva potencial, anisótropa y Duncan-Chang, Cam-Clay, endurecimiento, roca diaclasada, Hardening Soil).
- **Geosintéticos** con su caso SLP-48: [010-01](#p-010-01) y [016-02](#p-016-02).
- **Consolidación**: CON-03 de Booker, [019-01](#p-019-01); y lo demás de la 019.
- **XFEM**: propagación, axisimetría, cuadriláteros, bulones y revestimientos cortados ([031-04](#p-031-04) a [031-12](#p-031-12)).

**4. Decisiones de la propietaria pendientes** (el índice completo, abajo):

- [031-01](#p-031-01) y [031-02](#p-031-02) — el OK a D1–D25 de la 031 (XFEM) y a D25.
- [032-01](#p-032-01) y [032-02](#p-032-02) — el OK a D1–D22 de la 032 y los instaladores, en pausa.
- [028-01](#p-028-01) — si se añade un test dinámico con bulones (las juntas ya lo tienen: caso 093).
- [033-01](#p-033-01) y [037-09](#p-037-09) — los dos tests que comparan con el reloj: resueltos en la
  spec 039, los dos en el tramo en serie.
- [022-01](#p-022-01) y [032-08](#p-032-08) — las zapatas 063 y 064 y los casos 037, 063 y 064 sin
  malla fijada; VER-STR-14 y -15, «la estrategia de cálculo con la ley de la fuente».

**5. Lo operativo** (ver §«Operativo»): commits sin subir, la CI de Linux y macOS (resuelto: en
verde, [032-05](#p-032-05)), el `.msi` ([032-03](#p-032-03)), el banco sin correr ([032-07](#p-032-07)),
el plan de desarrollo desfasado y la columna «Estado» del índice de fichas, que nunca se actualiza.

## Índices de lo abierto, por lo que depende

Una entrada puede estar en varios. Lo resuelto no se lista aquí (sí en el detalle).

### Núcleo (OGR-Core) u OGR-GUI (22)

Desde la v0.2.42 (FEM2D v0.0.199) el núcleo ya da lo de INF-05, 004-08, 006-08, 006-11, 009-09, 017-07, 017-11, 017-14,
017-15, 032-12, 034-08 y 034-09, y desde la v0.2.41 lo de 018-09: falta usarlo aquí. Lo de 011-15 está medido.

| Id | Qué | Depende de |
|---|---|---|
| [003-07](#p-003-07) | `generate_mesh` del núcleo cae por debajo de su propio suelo | núcleo (OGR-Core). |
| [INF-05](#p-inf-05) | La lista de carpetas ocultas del censo de licencias | núcleo (OGR-Core). |
| [004-05](#p-004-05) | Lo que la apertura de un `.ogr` de Slip2D no trae | decisión de la propietaria; núcleo (OGR-Core). |
| [004-08](#p-004-08) | Límites del lector DXF y de las regiones del núcleo | núcleo (OGR-Core). |
| [006-06](#p-006-06) | El ángulo del enganche ortogonal no hace nada | núcleo (el paquete hermano OGR-GUI, no OGR-Core). |
| [006-08](#p-006-08) | El programa congelado no puede ser el hijo de un trabajo del núcleo | núcleo (OGR-Core). |
| [006-11](#p-006-11) | El informe del DXF no dice de qué capa era lo que no se leyó | núcleo (OGR-Core). |
| [009-09](#p-009-09) | Límites del pool de procesos del núcleo | núcleo (OGR-Core). |
| [TRA-04](#p-tra-04) | Las filas de este programa en otros repositorios | núcleo (OGR-Core); decisión de la propietaria. |
| [010-08](#p-010-08) | Desembalse rápido y exceso de presión por carga | núcleo, cuyas funciones (`drawdown_levels`, `drawdown_envelopes`, `excess_pore_pressure`) son de equilibrio límite segú… |
| [011-15](#p-011-15) | El rendimiento del flujo del núcleo y del mallador | núcleo. |
| [017-07](#p-017-07) | Condiciones de flujo que el núcleo no tiene | núcleo. |
| [017-11](#p-017-11) | Flujo con cuadriláteros | núcleo. |
| [017-14](#p-017-14) | La sección de descarga con superficie libre no conserva la masa | nada; núcleo (kr por elemento). |
| [017-15](#p-017-15) | Las condiciones de filtración de Slip2D no se traen | núcleo; Slip2D. |
| [018-09](#p-018-09) | Condiciones que cambian dentro de una fase | núcleo (solo etapas). |
| [027-05](#p-027-05) | Las estimas puntuales al núcleo | núcleo (OGR-Core); decisión de la propietaria. |
| [027-08](#p-027-08) | Fuentes no presentes | fuente. La de `correlate_pair`, del núcleo. |
| [032-12](#p-032-12) | El hijo de un trabajo en el programa congelado | núcleo (OGR-Core). |
| [034-08](#p-034-08) | Con flujo transitorio, la velocidad es la del final de la fase | núcleo (OGR-Core), que solo da la velocidad al final de cada fase. |
| [034-09](#p-034-09) | Advección con cuadriláteros | núcleo (OGR-Core: el flujo solo admite triángulos lineales). |
| [037-02](#p-037-02) | La propuesta a OGR-GUI, por llevar | OGR-GUI (biblioteca compartida, que no es OGR-Core); decisión de la propietaria. |

### Rust (`rust/`) (10)

| Id | Qué | Depende de |
|---|---|---|
| [011-01](#p-011-01) | Retorno al vértice con viscosidad, y retornos con más superficies activas que sin ella | fuente (Rosati y Valoroso 2004; Simo, Kennedy y Govindjee 1988); Rust (`mohr_coulomb.rs`) además de la referencia. |
| [020-01](#p-020-01) | La curva potencial en Rust | Rust; decisión de la propietaria. |
| [022-07](#p-022-07) | La anisótropa y Duncan-Chang en Rust | Rust; decisión de la propietaria. |
| [023-05](#p-023-05) | Cam-Clay en Rust | Rust; decisión de la propietaria. |
| [024-05](#p-024-05) | La ley en Rust y la tabla | Rust; decisión de la propietaria. |
| [025-05](#p-025-05) | La ley en Rust | Rust; decisión de la propietaria. |
| [026-05](#p-026-05) | La ley en Rust y el rendimiento | Rust; decisión de la propietaria. |
| [038-01](#p-038-01) | El vértice de Drucker-Prager, de Hoek-Brown y de la curva potencial | Rust (Drucker-Prager y Hoek-Brown); nada (solo tiempo). |
| [038-03](#p-038-03) | Un terreno con c = 0 y ψ = 0 no llega al final de su peso | fuente (la de 011-01); Rust. |
| [038-09](#p-038-09) | Quedarse sin memoria en Rust cierra el proceso | Rust (`faer`). |

### Plataforma o CI (2)

| Id | Qué | Depende de |
|---|---|---|
| [032-03](#p-032-03) | El `.msi` tiene dos comprobaciones pendientes | plataforma/CI; decisión de la propietaria (el idioma). |
| [032-04](#p-032-04) | macOS y Linux sin correr en la CI | plataforma/CI; decisión de la propietaria (subir una etiqueta o lanzarlo a mano). |

### Decisión de la propietaria (34)

| Id | Qué | Depende de |
|---|---|---|
| [004-01](#p-004-01) | Exportar una fase a OGR Slip2D | decisión de la propietaria (abrir la spec). |
| [004-05](#p-004-05) | Lo que la apertura de un `.ogr` de Slip2D no trae | decisión de la propietaria; núcleo (OGR-Core). |
| [007-01](#p-007-01) | Longitud de arco | decisión de la propietaria. |
| [007-04](#p-007-04) | No converge sobre la meseta de colapso con flujo asociado y mallas finas | decisión de la propietaria; fuente. |
| [TRA-04](#p-tra-04) | Las filas de este programa en otros repositorios | núcleo (OGR-Core); decisión de la propietaria. |
| [010-04](#p-010-04) | VER-SLP-14 (Ru = 0.5), medido sin criterio | fuente (Spencer 1969; Baker 1980); decisión de la propietaria. |
| [010-05](#p-010-05) | VER-SLP-104 no sirve como validación | decisión de la propietaria (la ficha está fuera del repositorio); caso de validación. |
| [013-04](#p-013-04) | El momento del caso 025 es solo informativo | fuente (Einstein y Schwartz 1979; Flügge 1966); decisión de la propietaria (ya tomada). |
| [016-02](#p-016-02) | El SSR del caso 037, sin medir | decisión de la propietaria; caso de validación (la ficha no da la rigidez J); fuente (Borges y Cardoso 2002, copia bajo… |
| [019-01](#p-019-01) | CON-03 (Booker), por deducir | fuente (Booker 1974); caso de validación (deducir la solución); decisión de la propietaria. |
| [020-01](#p-020-01) | La curva potencial en Rust | Rust; decisión de la propietaria. |
| [022-01](#p-022-01) | Las zapatas 063 y 064 fuera de tolerancia | caso de validación; fuente (las mallas de Duncan y Chang 1970, y la tensión inicial que la fuente no da); decisión de l… |
| [022-07](#p-022-07) | La anisótropa y Duncan-Chang en Rust | Rust; decisión de la propietaria. |
| [023-02](#p-023-02) | T3 y Q4, y ningún caso de contorno | caso de validación; decisión de la propietaria. |
| [023-05](#p-023-05) | Cam-Clay en Rust | Rust; decisión de la propietaria. |
| [024-05](#p-024-05) | La ley en Rust y la tabla | Rust; decisión de la propietaria. |
| [025-05](#p-025-05) | La ley en Rust | Rust; decisión de la propietaria. |
| [026-01](#p-026-01) | HS-Small (pequeñas deformaciones) | decisión de la propietaria. La fuente ya es local. |
| [026-05](#p-026-05) | La ley en Rust y el rendimiento | Rust; decisión de la propietaria. |
| [026-06](#p-026-06) | Comparación con los internos de Benz (068 F) | fuente (el código de Benz, o HS-Small); decisión de la propietaria. |
| [027-05](#p-027-05) | Las estimas puntuales al núcleo | núcleo (OGR-Core); decisión de la propietaria. |
| [032-02](#p-032-02) | Instaladores en pausa | decisión de la propietaria. |
| [032-03](#p-032-03) | El `.msi` tiene dos comprobaciones pendientes | plataforma/CI; decisión de la propietaria (el idioma). |
| [032-04](#p-032-04) | macOS y Linux sin correr en la CI | plataforma/CI; decisión de la propietaria (subir una etiqueta o lanzarlo a mano). |
| [032-06](#p-032-06) | Página del caso 037 retenida | decisión de la propietaria. |
| [032-08](#p-032-08) | Casos 037, 063 y 064 pendientes | caso de validación (fijar una malla); decisión de la propietaria. |
| [037-02](#p-037-02) | La propuesta a OGR-GUI, por llevar | OGR-GUI (biblioteca compartida, que no es OGR-Core); decisión de la propietaria. |
| [REP-39](#p-rep-39) | EJ-UNS-01: la cota superior del SRF en los modelos 1-2, 1-4 y 1-8 | decisión de la propietaria (la licencia y el tiempo de máquina). |
| [038-02](#p-038-02) | La membrana entre dos juntas que deslizan se queda sin rigidez | fuente; decisión de la propietaria. |
| [038-05](#p-038-05) | Una resistencia residual a tracción nula con cohesión residual nula se rechaza | decisión de la propietaria. |
| [040-03](#p-040-03) | Lo que se pide a OGR-GUI: Enter vacío, el error de una casilla y las cifras | decisión de la propietaria (enviar el pedido). |
| [042-02](#p-042-02) | La placa de un clavo es una fuerza en un solo nudo | decisión de la propietaria; fuente (el ancho de la placa de Pockoski y Duncan 2000). |
| [042-06](#p-042-06) | Un `.ogr` de OGR Slip2D se abre con los laterales fijos también en y | decisión de la propietaria. |
| [053-01](#p-053-01) | La roca diaclasada: un plano abierto conserva la cohesión y no recuerda su hueco | decisión de la propietaria. |

### Una fuente que falta (57)

| Id | Qué | Depende de |
|---|---|---|
| [001-04](#p-001-04) | El posible bloqueo del T6 con flujo plástico, sin fuente | fuente (Sloan y Randolph 1982, *IJNAMG* 6, 47–76, «por conseguir» en la 007 y en la 009). |
| [001-06](#p-001-06) | El resultado de Mohr-Coulomb depende del número de escalones | fuente. |
| [002-04](#p-002-04) | Leyes plásticas con T3, y Drucker-Prager en axisimetría | caso de validación; fuente sobre el bloqueo del T3 (Sloan y Randolph 1982). |
| [007-04](#p-007-04) | No converge sobre la meseta de colapso con flujo asociado y mallas finas | decisión de la propietaria; fuente. |
| [007-05](#p-007-05) | El criterio de escalones no se cumple en el caso 002 con ψ = 0 | fuente. |
| [008-12](#p-008-12) | Fuentes de la 008 sin conseguir | fuente. |
| [009-01](#p-009-01) | Hoek-Brown en el SSR | fuente (Benz, Schwab, Kauther y Vermeer 2008, *IJRMMS* 45(2)). |
| [009-07](#p-009-07) | Las fichas de SSR que no se convirtieron en casos | fuente; caso de validación. |
| [009-08](#p-009-08) | Fuentes del SSR por conseguir | fuente. |
| [010-01](#p-010-01) | Geosintéticos (RF-7) | fuente (Leshchinsky y Han 2004; Borges y Cardoso 2002); caso de validación. |
| [010-03](#p-010-03) | VER-SLP-07 (ACADS 5, rejilla de alturas totales) | fuente (Giam y Donald 1989); caso de validación. |
| [010-04](#p-010-04) | VER-SLP-14 (Ru = 0.5), medido sin criterio | fuente (Spencer 1969; Baker 1980); decisión de la propietaria. |
| [010-12](#p-010-12) | La curva F–L/H del ej. 5 de Griffiths y Lane (1999), sin referencia | fuente (Morgenstern 1963). |
| [011-01](#p-011-01) | Retorno al vértice con viscosidad, y retornos con más superficies activas que sin ella | fuente (Rosati y Valoroso 2004; Simo, Kennedy y Govindjee 1988); Rust (`mohr_coulomb.rs`) además de la referencia. |
| [011-02](#p-011-02) | El término viscoso de las aristas y de los planos de Rankine, programado sin fuente | fuente. Por conseguir, en el orden de la spec: Rosati y Valoroso (2004), Simo et al. (1988), Zienkiewicz, Humpheson y L… |
| [011-06](#p-011-06) | La meseta de colapso con flujo asociado | fuente. |
| [013-01](#p-013-01) | Vigas en axisimetría | fuente (Zingoni 1997); caso de validación. |
| [013-04](#p-013-04) | El momento del caso 025 es solo informativo | fuente (Einstein y Schwartz 1979; Flügge 1966); decisión de la propietaria (ya tomada). |
| [014-03](#p-014-03) | Clavos en el SSR | fuente (Pockoski y Duncan 2000); caso de validación. |
| [016-02](#p-016-02) | El SSR del caso 037, sin medir | decisión de la propietaria; caso de validación (la ficha no da la rigidez J); fuente (Borges y Cardoso 2002, copia bajo… |
| [016-03](#p-016-03) | Los demás casos GEOSINT | fuente (Leshchinsky y Han 2004); caso de validación. |
| [017-02](#p-017-02) | VER-GW-04 (presa con dren de pie) deja de ser caso de cierre | fuente (Harr 1990; Raudkivi y Callander 1976); caso de validación. |
| [017-03](#p-017-03) | VER-GW-12, -13 y -16, sin hacer | fuente (Vedernikov 1934, en Harr 1990; Davis y DeWiest 1966, Dupuit); caso de validación. |
| [019-01](#p-019-01) | CON-03 (Booker), por deducir | fuente (Booker 1974); caso de validación (deducir la solución); decisión de la propietaria. |
| [020-05](#p-020-05) | El dominio del pseudoestático | caso de validación; fuente (Kontoe, Pelecanos y Potts 2013, leído solo por su resumen). |
| [020-09](#p-020-09) | Fichas de la familia no cerradas | fuente; caso de validación. |
| [020-14](#p-020-14) | Fuentes no conseguidas | fuente. |
| [022-01](#p-022-01) | Las zapatas 063 y 064 fuera de tolerancia | caso de validación; fuente (las mallas de Duncan y Chang 1970, y la tensión inicial que la fuente no da); decisión de l… |
| [023-03](#p-023-03) | Cam-Clay con otras funciones | fuente; caso de validación. |
| [024-01](#p-024-01) | El modelo de Pietruszczak y VER-CNS-01 | fuente (Pietruszczak 2010; Schanz y Vermeer 1996); caso de validación. |
| [024-08](#p-024-08) | Fuentes no conseguidas | fuente. |
| [026-01](#p-026-01) | HS-Small (pequeñas deformaciones) | decisión de la propietaria. La fuente ya es local. |
| [026-06](#p-026-06) | Comparación con los internos de Benz (068 F) | fuente (el código de Benz, o HS-Small); decisión de la propietaria. |
| [026-07](#p-026-07) | Hostun (068 G, VER-CNS-01 D4 y D5) | fuente; caso de validación. |
| [026-10](#p-026-10) | Fuentes no conseguidas | fuente. |
| [027-02](#p-027-02) | Variables no admitidas | caso de validación; fuente. |
| [027-08](#p-027-08) | Fuentes no presentes | fuente. La de `correlate_pair`, del núcleo. |
| [029-08](#p-029-08) | Dispersividad | fuente; caso de validación. |
| [033-03](#p-033-03) | La ley de Lu et al. (2007) | fuente (Lu, Ren, Gong y Horton, 2007, de pago). |
| [033-04](#p-033-04) | de Vries y Johansen para turbas | fuente (Farouki, 1981, por conseguir); caso de validación. |
| [033-10](#p-033-10) | Capacidad constante helada y sin helar con un salto | fuente. |
| [033-12](#p-033-12) | VER-THM-06 | fuente (Coutts y Konrad, 1994, de pago); caso de validación. |
| [033-15](#p-033-15) | Constantes del agua y del hielo que no dependen de la temperatura | fuente. |
| [033-18](#p-033-18) | Kersten (1949) sin leer a fondo | nada (la fuente ya está; solo tiempo). |
| [033-20](#p-033-20) | Fuentes por conseguir | fuente. |
| [034-03](#p-034-03) | Dispersividad térmica (duda 4) | caso de validación; fuente: el manual de SUTRA (Voss y Provost, 2002, USGS WRI 02-4231), por conseguir. |
| [034-07](#p-034-07) | Sin estabilización de la advección dominante | fuente (Zienkiewicz, Taylor y Nithiarasu, 2005, vol. 3, cap. 2; o Brooks y Hughes, 1982). |
| [035-09](#p-035-09) | El termosifón de Haynes y Zarling | fuente; caso de validación. |
| [035-10](#p-035-10) | La vegetación por su altura | fuente. |
| [038-02](#p-038-02) | La membrana entre dos juntas que deslizan se queda sin rigidez | fuente; decisión de la propietaria. |
| [038-03](#p-038-03) | Un terreno con c = 0 y ψ = 0 no llega al final de su peso | fuente (la de 011-01); Rust. |
| [038-04](#p-038-04) | STR-06 con desplazamiento impuesto y buzamientos de 30° y 0° | fuente. |
| [040-04](#p-040-04) | Valores típicos de la pérdida de volumen | fuente (Peck 1969; Mair et al. 1993). |
| [042-02](#p-042-02) | La placa de un clavo es una fuerza en un solo nudo | decisión de la propietaria; fuente (el ancho de la placa de Pockoski y Duncan 2000). |
| [042-04](#p-042-04) | Una junta XFEM que llega a un contorno infinito o a un lateral de campo libre | fuente; caso de validación. |
| [042-05](#p-042-05) | La adherencia de los clavos del caso 101: 11.00 o 22.01 kN/m | fuente (Pockoski y Duncan 2000). |
| [053-03](#p-053-03) | Lo demás que la junta abierta dejó fuera | fuente; decisión de la propietaria. |

### Un caso de validación (35)

| Id | Qué | Depende de |
|---|---|---|
| [002-04](#p-002-04) | Leyes plásticas con T3, y Drucker-Prager en axisimetría | caso de validación; fuente sobre el bloqueo del T3 (Sloan y Randolph 1982). |
| [002-05](#p-002-05) | Caso 003 a lo largo del radio, contra el medio infinito | caso de validación. |
| [009-07](#p-009-07) | Las fichas de SSR que no se convirtieron en casos | fuente; caso de validación. |
| [010-01](#p-010-01) | Geosintéticos (RF-7) | fuente (Leshchinsky y Han 2004; Borges y Cardoso 2002); caso de validación. |
| [010-03](#p-010-03) | VER-SLP-07 (ACADS 5, rejilla de alturas totales) | fuente (Giam y Donald 1989); caso de validación. |
| [010-05](#p-010-05) | VER-SLP-104 no sirve como validación | decisión de la propietaria (la ficha está fuera del repositorio); caso de validación. |
| [010-08](#p-010-08) | Desembalse rápido y exceso de presión por carga | núcleo, cuyas funciones (`drawdown_levels`, `drawdown_envelopes`, `excess_pore_pressure`) son de equilibrio límite segú… |
| [013-01](#p-013-01) | Vigas en axisimetría | fuente (Zingoni 1997); caso de validación. |
| [014-03](#p-014-03) | Clavos en el SSR | fuente (Pockoski y Duncan 2000); caso de validación. |
| [016-02](#p-016-02) | El SSR del caso 037, sin medir | decisión de la propietaria; caso de validación (la ficha no da la rigidez J); fuente (Borges y Cardoso 2002, copia bajo… |
| [016-03](#p-016-03) | Los demás casos GEOSINT | fuente (Leshchinsky y Han 2004); caso de validación. |
| [017-02](#p-017-02) | VER-GW-04 (presa con dren de pie) deja de ser caso de cierre | fuente (Harr 1990; Raudkivi y Callander 1976); caso de validación. |
| [017-03](#p-017-03) | VER-GW-12, -13 y -16, sin hacer | fuente (Vedernikov 1934, en Harr 1990; Davis y DeWiest 1966, Dupuit); caso de validación. |
| [017-05](#p-017-05) | El caso 041 (SLP-36), comparación incompleta | caso de validación (k, k(ψ) y las condiciones no están documentados); nada (solo tiempo). |
| [018-13](#p-018-13) | El caso 047 (SLP-67), en `PENDING` | caso de validación (Huang y Jia 2009 no publican ks, θ(ψ) ni Ss). |
| [019-01](#p-019-01) | CON-03 (Booker), por deducir | fuente (Booker 1974); caso de validación (deducir la solución); decisión de la propietaria. |
| [020-05](#p-020-05) | El dominio del pseudoestático | caso de validación; fuente (Kontoe, Pelecanos y Potts 2013, leído solo por su resumen). |
| [020-09](#p-020-09) | Fichas de la familia no cerradas | fuente; caso de validación. |
| [021-01](#p-021-01) | Plasticidad con cuadriláteros | caso de validación. |
| [021-10](#p-021-10) | Casos del índice que nombran cuadriláteros | caso de validación. |
| [022-01](#p-022-01) | Las zapatas 063 y 064 fuera de tolerancia | caso de validación; fuente (las mallas de Duncan y Chang 1970, y la tensión inicial que la fuente no da); decisión de l… |
| [023-02](#p-023-02) | T3 y Q4, y ningún caso de contorno | caso de validación; decisión de la propietaria. |
| [023-03](#p-023-03) | Cam-Clay con otras funciones | fuente; caso de validación. |
| [024-01](#p-024-01) | El modelo de Pietruszczak y VER-CNS-01 | fuente (Pietruszczak 2010; Schanz y Vermeer 1996); caso de validación. |
| [025-07](#p-025-07) | Q8 con una matriz de Hoek-Brown | caso de validación. |
| [025-08](#p-025-08) | Comparación entre la junta difuminada y la discreta | caso de validación. |
| [026-07](#p-026-07) | Hostun (068 G, VER-CNS-01 D4 y D5) | fuente; caso de validación. |
| [027-02](#p-027-02) | Variables no admitidas | caso de validación; fuente. |
| [028-12](#p-028-12) | DYN-05, DYN-06 y DYN-07 | caso de validación. |
| [029-08](#p-029-08) | Dispersividad | fuente; caso de validación. |
| [032-08](#p-032-08) | Casos 037, 063 y 064 pendientes | caso de validación (fijar una malla); decisión de la propietaria. |
| [033-04](#p-033-04) | de Vries y Johansen para turbas | fuente (Farouki, 1981, por conseguir); caso de validación. |
| [033-12](#p-033-12) | VER-THM-06 | fuente (Coutts y Konrad, 1994, de pago); caso de validación. |
| [034-03](#p-034-03) | Dispersividad térmica (duda 4) | caso de validación; fuente: el manual de SUTRA (Voss y Provost, 2002, USGS WRI 02-4231), por conseguir. |
| [042-04](#p-042-04) | Una junta XFEM que llega a un contorno infinito o a un lateral de campo libre | fuente; caso de validación. |

### Nada: solo tiempo (23)

| Id | Qué | Depende de |
|---|---|---|
| [017-05](#p-017-05) | El caso 041 (SLP-36), comparación incompleta | caso de validación (k, k(ψ) y las condiciones no están documentados); nada (solo tiempo). |
| [017-14](#p-017-14) | La sección de descarga con superficie libre no conserva la masa | nada; núcleo (kr por elemento). |
| [032-07](#p-032-07) | El banco sin correr: 19 casos «no medidos en esta versión» | nada (solo tiempo de máquina). |
| [033-18](#p-033-18) | Kersten (1949) sin leer a fondo | nada (la fuente ya está; solo tiempo). |
| [035-07](#p-035-07) | Requisitos no funcionales del borrador | nada (solo tiempo, cuando se abra). |
| [REP-06](#p-rep-06) | Una junta XFEM que desliza en una onda armónica no termina | nada (solo tiempo). |
| [REP-32](#p-rep-32) | Los 11 SRF del programa de referencia en duda | nada (solo tiempo). |
| [REP-33](#p-rep-33) | Las causas de los avisos de convergencia del programa de referencia | nada (solo tiempo). |
| [REP-34](#p-rep-34) | STR-31: asientos del programa de referencia 1,4–1,7 veces los de FEM2D | nada (solo tiempo). |
| [REP-35](#p-rep-35) | THM-01: el 200,109 del montaje a mano y su tramo sin condición | nada (solo tiempo). |
| [REP-36](#p-rep-36) | XFM-15 con la E y la ν del modelo distribuido | nada (solo tiempo). |
| [REP-37](#p-rep-37) | Los datos del manual que no coinciden con los del modelo distribuido | nada (solo tiempo). |
| [REP-38](#p-rep-38) | El traductor de modelos: lo que falta traducir y calcular | nada (solo tiempo). |
| [038-01](#p-038-01) | El vértice de Drucker-Prager, de Hoek-Brown y de la curva potencial | Rust (Drucker-Prager y Hoek-Brown); nada (solo tiempo). |
| [038-06](#p-038-06) | Borrar un material solo mira el de la primera fase | nada (solo tiempo). |
| [038-07](#p-038-07) | Hoek-Brown frágil con m_g = 0 no termina en VER-STR-03 | nada (solo tiempo). |
| [038-08](#p-038-08) | Dibujar una red de miles de juntas crece con el cuadrado | nada (solo tiempo). |
| [040-01](#p-040-01) | El campo gravitatorio con la superficie real es lento | nada (solo tiempo). |
| [040-02](#p-040-02) | La reducción de resistencia de EJ-UNS-01, sin medir | nada (repetirlo con el equipo libre). |
| [041-02](#p-041-02) | El mv de la elasticidad con E variable con la profundidad | nada (solo tiempo). |
| [041-03](#p-041-03) | El θ del flujo cambia de golpe entre fases del calor | nada (solo tiempo). |
| [042-03](#p-042-03) | El extremo de una junta que llega a la pared de una excavación queda cerrado | nada (solo tiempo). |
| [053-02](#p-053-02) | Con ks = 0, una junta comprimida que entra con más corte del que resiste pierde la compresión | nada (solo tiempo). |

## Operativo (2026-12-16)

- **Sin subir**: la spec 034 (`d02f0b5`, v0.0.162 a v0.0.165). La 033 y su ampliación y la v0.0.161 se
  subieron el 2026-12-16; la propietaria pidió no vigilar aquí su CI.
- **La CI de Linux y macOS**: el rojo del tutorial 01 venía de origen (la última CI en verde era la de la
  v0.0.143); la v0.0.161 (`13ecde3`) comparó las notas de la malla a 10⁻¹², causa sin comprobar en Linux:
  resuelto, en verde en los tres sistemas el 2026-12-31 ([032-05](#p-032-05)). macOS se queda a veces sin máquina ([027-06](#p-027-06)).
- **Los tests que comparan con el reloj**: `test_gui_ssr_progress_v0028::TestTheStop::test_during_the_ssr`
  ([037-09](#p-037-09)) y el de cancelación de la 033 ([033-01](#p-033-01)), al tramo en serie en la spec
  039; el de tiempos del caso 005, resuelto ([017-18](#p-017-18)).
- **El banco de casos** sin correr en la versión actual ([032-07](#p-032-07)): las páginas de los casos
  dicen «no medido en esta versión».
- **El `.msi`**, dos comprobaciones fuera de la app ([032-03](#p-032-03)).
- **`spec/constitution/plan_de_desarrollo.md` está desfasado**: sus filas de la 033 y la 034 siguen como
  borradores sin fuentes, y las dos specs están cerradas (v0.0.156–0.0.160 y v0.0.162–0.0.165).
- **Muchas «Dudas abiertas» siguen escritas como [NECESITA ACLARACIÓN] en specs cerradas**: el texto no lo refleja.
  Los «Criterios de finalización» de la 010 y la 017 se marcaron en la spec 039 ([010-14](#p-010-14) y
  [017-01](#p-017-01)).
- **La columna «Estado» de `Referencias/Ejemplos/Casos_por_problema/00_INDICE.md`** está al día desde el 2026-12-31
  ([011-14](#p-011-14)): 65 fichas con su estado y 209 en PENDIENTE.
- **La memoria de trabajo** anota además: el repaso de la guía de interfaz componente a componente
  ([037-01](#p-037-01)), los avisos del motor térmico en inglés sin traducir ([029-01](#p-029-01)), la
  ventana térmica sin revisar a mano ([029-02](#p-029-02)) y la leyenda de estados sin `SOURCE_TEXT` (028).

## Los pedidos a OGR-Core, hasta hoy

| Pedido | Qué | Estado |
|---|---|---|
| `spec/completed/010-presiones-hidrostaticas/pedido_ogr_core_agua.md` | Las reglas del agua sin proyecto de Slip2D (`ogr_core.hydraulic.water_rules`) | **Resuelto** en OGR-Core v0.2.23 (FEM2D v0.0.32) |
| `spec/completed/017-flujo-estacionario/pedido_ogr_core_flujo.md` | El flujo en axisimetría | **Resuelto** en v0.2.24 (FEM2D v0.0.68) |
| `spec/completed/018-flujo-no-saturado-y-transitorio/pedido_ogr_core_018.md` | `_node_props` del transitorio, el almacenamiento por elemento | **Resuelto** en v0.2.26 (FEM2D v0.0.73) |
| (sin redactar) | Las líneas de corriente sin normalizar | **Resuelto** en v0.2.25 (FEM2D v0.0.73) |
| `spec/pedidos/pedido-ogr-core-2026-12-17.md` | El flujo con Q4 y Q8, kr por elemento, condiciones nuevas y dentro de una fase, la velocidad intermedia; el `.ogr` por contorno y el DXF; el hijo en un programa congelado, el pool; cancelar sin esperar a `taskkill /T` (11 ter); lo administrativo (plan de cierre, §3) | **Enviado** el 2026-12-30 con el OK de la propietaria; los puntos 11 bis, 11 ter y 14, **resueltos** en v0.2.40 (FEM2D v0.0.190), el 4, en v0.2.41 (v0.0.194; falta usarlo, spec 048), y el 1, 2, 3, 5, 6, 7, 9, 10, 11 y 13, en v0.2.42 (v0.0.199; falta usarlos); el 8 era una nota y el 12 es de cada subida; lo que el plan cerró (flotabilidad, campo inicial, ruedas…) ya no va |
| `spec/pedidos/pedido-ogr-gui-2026-12-17.md` | La propuesta de la 037 y el ángulo del enganche ortogonal | **Redactado, sin enviar** (2026-12-17) |
| `spec/pedidos/nota-ogr-slip2d-2026-12-17.md` | Para la sesión de Slip2D: leer el `.ogrfem2d`, la paleta y los puntos, y la pregunta de las estimas puntuales | **Redactada, sin enviar** (2026-12-17) |

## El detalle, spec a spec

Cada entrada con sus campos; las rutas, desde la raíz del repositorio.

### Spec 001 — Prueba de concepto (v0.0.1)

<a id="p-001-01"></a>
#### 001-01. Paralelismo del motor en hilos (rayon) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Con faer varios hilos van más lentos y el SSR ya reparte en procesos.
- **Qué falta**: paralelizar el motor en hilos. La prueba de concepto midió todo en un solo hilo.
- **Por qué quedó fuera**: «se mide en un hilo; el paralelo (rayon) se mira después, si la prueba sale bien».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**:
  - un hilo por proceso;
  - el SSR reparte las pruebas en varios procesos (009, D18);
  - con `faer`, varios hilos «no cambia ningún bit, pero va más lenta», así que se usa un hilo por proceso (ADR-0001, «Seguimiento»).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `spec/completed/001-prueba-de-concepto/spec.md`, «Fuera de alcance»; `docs/decisiones/ADR-0001-lenguaje-motor.md`, «Seguimiento»; `spec/completed/009-…/spec.md`, D18 («el solver en varios hilos es de la spec 011»).

<a id="p-001-02"></a>
#### 001-02. Solver lineal definitivo (resuelto en spec 011)

- **Qué falta**: nada. La 001 usaba SuperLU en las tres variantes.
- **Por qué quedó fuera**: estaba en «Fuera de alcance» de la 001.
- **Depende de**: —
- **Lo que ya hay**: la variante Rust usa `faer` (×2.5 sobre SuperLU). La referencia en Python sigue con SuperLU como oráculo.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 001 `spec.md`, «Fuera de alcance»; ADR-0001, «Seguimiento».

<a id="p-001-03"></a>
#### 001-03. Lo que la fase 0 dejó fuera (resuelto en specs 002 a 006, 008 a 010, 012 a 014 y 021)

- **Qué falta**: nada. La lista era: T3, Q4 y Q8, axisimetría, otras leyes, varias fases, SSR, agua, soporte, interfaz, `.ogr`, `.h5`, MCP e idiomas.
- **Por qué quedó fuera**: fase 0.
- **Depende de**: —
- **Lo que ya hay**: cada punto está en su spec.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 001 `spec.md`, «Fuera de alcance».

<a id="p-001-04"></a>
#### 001-04. El posible bloqueo del T6 con flujo plástico, sin fuente

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Sloan y Randolph (1982), IJNAMG 6. Si no se consigue, cerrar: la anomalía vigilada no apareció en los casos 008 a 010.
- **Qué falta**: respaldar con una fuente la «firma de bloqueo del T6 por la restricción del flujo plástico». Se vio en el anillo con diagonales alternas: las esquinas oscilan −22/+30 %.
- **Por qué quedó fuera**: «está por respaldar con una fuente».
- **Depende de**: fuente (Sloan y Randolph 1982, *IJNAMG* 6, 47–76, «por conseguir» en la 007 y en la 009).
- **Lo que ya hay**: las mesetas de los casos 008 a 010 cayeron dentro de su tolerancia. La 007 lo tenía como anomalía vigilada y no apareció.
- **Casos/fichas que lo piden**: casos 001 y 002 (VER-STR-01 y VER-STR-02).
- **Dónde está anotado**: `docs/changelog/CHANGELOG_v0.0.1.md`, T7; 007 `spec.md`, «Fuentes por conseguir»; 007 `plan.md`, «Riesgos».

<a id="p-001-05"></a>
#### 001-05. Newton no converge con ψ = 0° en mallas finas (resuelto en spec 011, salvo su D16)

- **Qué falta**: el caso 002 con ψ = 0° y malla de 16 × 64, y el anillo de 21 m con 16 × 48, no convergen. Por eso no hay una malla común para ψ = 0° y ψ = 30° en el caso 002.
- **Por qué quedó fuera**: «límite de robustez de Newton sin búsqueda lineal, que las fuentes no traen». En la 007 quedó como hallazgo aceptado de RF-8: con ψ < φ el problema pierde la elipticidad.
- **Depende de**: fuente (para el remedio). Lo que la 011 deja abierto (su D16) no tiene fuente.
- **Lo que ya hay**:
  - la 011 (cerrada) hizo la robustez con ψ < φ en sus partes E a I;
  - como hallazgo queda el retorno al vértice con viscosidad (su D16);
  - `tests/test_nonassociated_v0016.py`.
- **Casos/fichas que lo piden**: caso 002 (VER-STR-02); el anillo de 21 m.
- **Dónde está anotado**: CHANGELOG_v0.0.1, T8 y T9; 007 `spec.md`, RF-8 y D5; CHANGELOG_v0.0.16, «RF-8 — Por qué no converge con ψ = 0».

<a id="p-001-06"></a>
#### 001-06. El resultado de Mohr-Coulomb depende del número de escalones

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: un criterio de independencia de escalones. En la malla gruesa, 8 y 32 escalones se apartan un 0.31 % y un 0.17 % en ur(a).
- **Por qué quedó fuera**: la proyección de Euler implícito solo es exacta dentro de una región. La 007 (D4) dice: «Sin criterio de independencia de escalones… Ninguna fuente da uno».
- **Depende de**: fuente.
- **Lo que ya hay**: cada caso fija sus escalones en su `esperado.json`, como la malla.
- **Casos/fichas que lo piden**: casos 001, 002 y 008.
- **Dónde está anotado**: CHANGELOG_v0.0.1; 007 `spec.md`, D4.

<a id="p-001-07"></a>
#### 001-07. Desplazamiento del hueco de Salençon con dilatancia no nula (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Salençon (1966). Si no se consigue, cerrar: la integración propia coincide con la ficha a 1e-12.
- **Qué falta**: una fórmula impresa de ur con ψ ≠ 0.
- **Por qué quedó fuera**: Salençon (1969) la da solo para k = 1 y remite a su artículo de 1966. Ninguno de los textos leídos dice que ese artículo se consiguiera.
- **Depende de**: fuente (Salençon 1966).
- **Lo que ya hay**: la integración propia en pequeñas deformaciones coincide con la ficha a 1e-12. La referencia es la solución con la zona de arista (D8).
- **Casos/fichas que lo piden**: caso 002 (VER-STR-02).
- **Dónde está anotado**: 001 `plan.md`, «Formulación»; CHANGELOG_v0.0.1, T1.

### Spec 002 — Motor elástico general (v0.0.2)

<a id="p-002-01"></a>
#### 002-01. K variable con la profundidad en la tensión gravitatoria (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No hasta que un caso lo pida.
- **Qué falta**: K = a + b·zᶜ, o cualquier K(z), en el campo gravitatorio.
- **Por qué quedó fuera**: «K = a + b·zᶜ (S01) no tiene fuente; la ec. (13.10) de JCZ es otra forma» (D3).
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**:
  - `engine/initial_stress.py`, con K y Kz constantes por estrato;
  - la 020 deja las «propiedades variables» como [NECESITA ACLARACIÓN];
  - la 022 trata E variable con la profundidad, no K.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 002 `spec.md`, D3 y «Fuera de alcance»; 004 `spec.md`, «Fuera de alcance»; CHANGELOG_v0.0.2, T1.

<a id="p-002-02"></a>
#### 002-02. Tensión gravitatoria con la superficie real (`TI-GRAV`) (resuelto en spec 010, D6)

- **Qué falta**: nada.
- **Por qué quedó fuera**: la superficie irregular necesitaba la geometría. Pasó de la 002 (D3) a la 004 (D14), a la 009 (D13) y a la 010.
- **Depende de**: —
- **Lo que ya hay**: el campo de la 010.
- **Casos/fichas que lo piden**: SLP-12 y los taludes.
- **Dónde está anotado**: 002 D3; 004 D14; 009 D13; 010 `spec.md`, D6.

<a id="p-002-03"></a>
#### 002-03. El bucle global en Rust (P4) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: El perfil da como mucho un 14 % (SuperLU domina, 011 D9).
- **Qué falta**: llevar a Rust los escalones, las iteraciones, el ensamblaje y la factorización. Hoy Rust solo integra los puntos, con una llamada por iteración.
- **Por qué quedó fuera**: «Llevar el bucle global a Rust (P4: fase 2)». Las specs 007 a 009 dicen «el bucle en Rust es de la 011». La 011, en su D9: «No ahora: según el perfil gana como mucho un 14 %».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**:
  - el perfil de una fase plástica: SuperLU 51 %, montar la matriz 17 %, Rust 3.5 % (v0.0.26);
  - en elástico Rust apenas acelera (caso 004: de 9.4 s a 6.3 s, v0.0.2, T13);
  - `faer` en la 011.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 002 `spec.md`, «Fuera de alcance»; CHANGELOG_v0.0.2, T13; CHANGELOG_v0.0.15, «El motor de Rust, por defecto»; `spec/completed/011-…/spec.md`, D9.

<a id="p-002-04"></a>
#### 002-04. Leyes plásticas con T3, y Drucker-Prager en axisimetría

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Sloan y Randolph (1982) y diseñar un caso T3 plástico. Si no, mantener el rechazo y cerrar como limitación dicha. Misma fuente que 001-04.
- **Qué falta**: admitir cualquier ley plástica con T3, y Drucker-Prager en axisimetría.
- **Por qué quedó fuera**: se rechazan «hasta que un caso lo valide». El T3 tiene problemas conocidos de bloqueo en plasticidad (002 D6; 008 D12).
- **Depende de**: caso de validación; fuente sobre el bloqueo del T3 (Sloan y Randolph 1982).
- **Lo que ya hay**: con T6 se admiten Mohr-Coulomb en axisimetría (008, D12, caso 010) y Hoek-Brown en axisimetría (D12 enmendada en la v0.0.22, caso 012).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 002 `spec.md`, D6 y RF-11; 008 `spec.md`, D12 y RF-10; CHANGELOG_v0.0.22.

<a id="p-002-05"></a>
#### 002-05. Caso 003 a lo largo del radio, contra el medio infinito

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: comparar σR, σt y ur de R = a a 5 m contra Lamé en medio infinito.
- **Por qué quedó fuera**: con la esfera fija a 21 m el modelo se aparta como R³ (1.3 % en ur hacia R = 4.9 m). «Haría falta un contorno más lejano y otro caso» (T15).
- **Depende de**: caso de validación.
- **Lo que ya hay**: la 005 compara la línea del caso 007 contra la esfera finita (005, D10).
- **Casos/fichas que lo piden**: VER-STR-09.
- **Dónde está anotado**: 002 `spec.md`, «Validación numérica» (nota de la T15); CHANGELOG_v0.0.2, T15.

<a id="p-002-06"></a>
#### 002-06. Un pánico de Rust tumba la suite, y la rigidez de Rust en elástico no se vigila (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: un pánico de Rust sale como un error de Python con su texto (D9), y la rigidez elástica de Rust se compara con la de la referencia a 10⁻¹² (D10, D13). Una petición de memoria que el sistema niega no es un pánico: sigue cerrando el proceso ([038-09](#p-038-09)).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**:
  - un pánico de Rust (índice fuera de rango) tumba el runner con código 1, sin informe de los demás tests;
  - en elástico, la rigidez de Rust no llega al resultado y solo la vigilan los tests de los puntos.
- **Por qué quedó fuera**: anotado como «conviene saber», sin acción.
- **Depende de**: Rust.
- **Lo que ya hay**: los tests de identidad punto a punto.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.2, T13.

<a id="p-002-07"></a>
#### 002-07. Reactivar un elemento (relleno) (resuelto en spec 012)

- **Qué falta**: nada.
- **Por qué quedó fuera**: «se rechaza hasta que una spec defina su estado al volver».
- **Depende de**: —
- **Lo que ya hay**: la 012.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.2, T9; 004 RF-4.

<a id="p-002-08"></a>
#### 002-08. La fuente de la ficha STR-04 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Michell (Timoshenko y Goodier) da la misma solución y está comprobada contra Flamant; Poulos y Davis no bloquea. Basta citar Michell en la ficha.
- **Qué falta**: Poulos y Davis (1974), que cita la ficha.
- **Por qué quedó fuera**: no está en la bibliografía; Michell en Timoshenko y Goodier da la misma solución.
- **Depende de**: fuente (no bloquea).
- **Lo que ya hay**: Michell comprobado contra Flamant superpuesto.
- **Casos/fichas que lo piden**: VER-STR-04, casos 004 y 006.
- **Dónde está anotado**: 002 `plan.md`, «Formulación».

### Spec 003 — Malla (v0.0.8; versiones intermedias v0.0.3 a v0.0.7)

<a id="p-003-01"></a>
#### 003-01. Malla radial alrededor de un hueco elíptico (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: El mallador de calidad ya malla elipses y ningún caso lo pide.
- **Qué falta**: la malla radial para un hueco elíptico.
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: `mesh/radial.py`, para un único hueco circular.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, «Fuera de alcance».

<a id="p-003-02"></a>
#### 003-02. Refinamiento adaptativo por estimación de error (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Dos specs lo dejaron fuera y ningún caso lo pide. Si se quiere, spec propia.
- **Qué falta**: refinar la malla según el error estimado (Zienkiewicz y Taylor 2000, cap. 15).
- **Por qué quedó fuera**: «Fuera de alcance». La 021 lo vuelve a dejar fuera.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la recuperación SPR (005) serviría de estimador.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, «Fuera de alcance»; 021 `spec.md`, «Fuera de alcance».

<a id="p-003-03"></a>
#### 003-03. Suavizado y mallas anisótropas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide.
- **Qué falta**: suavizar la malla y mallar con elementos anisótropos.
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, «Fuera de alcance».

<a id="p-003-04"></a>
#### 003-04. Mallado en Rust (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La condición fijada («solo si se mide que hace falta») no se cumple: la T16 midió 16 s para 108 403 elementos. Además el mallador es del núcleo.
- **Qué falta**: el mallado en Rust (el plan nombraba `spade`).
- **Por qué quedó fuera**: «solo si se mide que hace falta». La T16 midió que no lo pide: 2.9 s el caso 005 y 16 s una malla de 108 403 elementos.
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: el mallador de OGR-Core, en Python.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md` («Fuera de alcance» y requisitos no funcionales); CHANGELOG_v0.0.8, T16.

<a id="p-003-05"></a>
#### 003-05. Garantías con B = √2 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Decisión ya tomada (D15, RF-5 enmendado): se dice en la malla y corta el tope de elementos. No hay prueba que buscar para B = √2.
- **Qué falta**: con arcos, la terminación del refinado solo está probada con B ≥ 1.77 (tramos de 10°). Con el B = √2 por defecto no hay prueba. La graduación (teorema 8) tampoco está garantizada con B = √2.
- **Por qué quedó fuera**: es una decisión tomada (D15 y la enmienda de RF-5). Se dice con la malla y, si no termina, corta el tope de elementos.
- **Depende de**: decisión de la propietaria (ya tomada); fuente.
- **Lo que ya hay**: las notas de la malla y el tope de elementos.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, RF-4, RF-5, RF-9 y D15; 003 `plan.md`, «Anomalías».

<a id="p-003-06"></a>
#### 003-06. Fuentes de mallado sin conseguir o sin leer entera (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Lo necesario se tomó de Shewchuk (2002a, 2002b) y Pav y Walkington; las pruebas sin leer son de la sesión del núcleo. Nada bloquea.
- **Qué falta**:
  - Babuška y Aziz (1976), Zlámal (1968) y Boivin y Ollivier-Gooch (2002), sin conseguir; la última es de pago;
  - Ruppert (1995), solo hojeado;
  - las pruebas de los teoremas 4 y 12 y el apéndice A de Shewchuk (2002a), sin leer (son de la sesión del núcleo).
- **Por qué quedó fuera**: no se consiguieron; lo necesario se tomó de Shewchuk (2002b) y de Pav y Walkington.
- **Depende de**: fuente.
- **Lo que ya hay**: Shewchuk (2002a y 2002b) y Pav y Walkington, leídos.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, «Otras cosas encontradas»; 003 `plan.md`, «Formulación»; CHANGELOG_v0.0.8.

<a id="p-003-07"></a>
#### 003-07. `generate_mesh` del núcleo cae por debajo de su propio suelo

- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: el generador del núcleo da 4.9° frente a su suelo de 25° (es la malla de filtración de Slip2D).
- **Por qué quedó fuera**: va como nota a OGR-Core, «sin pedir que lo cambie».
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: el mallador de calidad nuevo, `ogr_core.fem.refine`, desde la v0.2.5.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, contexto y «Otras cosas…»; CHANGELOG_v0.0.8.

<a id="p-003-08"></a>
#### 003-08. Una mutación sobrevive en `pslg` (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: la geometría existe: un hueco entre dos arcos concéntricos más delgado que la flecha de un tramo de 10° (D13).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: ningún test caza que se quiten los casquetes al buscar el punto de un vacío.
- **Por qué quedó fuera**: «no se ha encontrado un hueco de los razonables donde cambie».
- **Depende de**: caso de validación (una geometría de prueba).
- **Lo que ya hay**: la misma función, probada para la semilla.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.8, T12.

<a id="p-003-09"></a>
#### 003-09. Lo demás que la 003 dejó fuera (resuelto en specs 004, 006, 015, 016 y 021)

- **Qué falta**: nada. Eran los cuadriláteros y la malla mapeada (021), las juntas (015), los elementos infinitos (016), guardar la malla y la conectividad por fase (004) y la interfaz (006).
- **Por qué quedó fuera**: estaba en «Fuera de alcance».
- **Depende de**: —
- **Lo que ya hay**: cada punto en su spec.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 003 `spec.md`, «Fuera de alcance».

### Infraestructura (versiones intermedias v0.0.3 a v0.0.7)

<a id="p-inf-01"></a>
#### INF-01. El registro del benchmark no dice con cuántos hilos cargó NumPy (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: el benchmark apunta los hilos justo antes de importar NumPy y si ya estaba cargado, los guarda en el registro y en el `.txt`, y sin un solo hilo la medida no es válida.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que el benchmark registre los hilos con que cargó NumPy y que el veredicto lo diga (regla 12).
- **Por qué quedó fuera**: es un cambio de la herramienta de la spec 001; «va aparte, con el OK».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la cuota de CPU/reloj marca la medida como no válida.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.3, «Queda abierto».

<a id="p-inf-02"></a>
#### INF-02. En la CI, un sistema caído deja a los otros dos sin probar (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: ya estaba hecho desde el 2026-12-14: `wheels.yml` llama a `platform.yml` una vez por sistema.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que un fallo de `build` en un sistema no impida probar los otros dos.
- **Por qué quedó fuera**: «cambiarlo es otra decisión».
- **Depende de**: plataforma/CI; decisión de la propietaria.
- **Lo que ya hay**: `.github/workflows/wheels.yml`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.3, «Queda abierto».

<a id="p-inf-03"></a>
#### INF-03. `rust/Cargo.toml` sigue en 0.0.2 (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: el crate lleva la versión del programa en que cambia, el módulo la dice (`_engine.__version__`) y un test las compara (D11).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que la versión del crate siga a la del programa.
- **Por qué quedó fuera**: «ningún test ata las dos». Además, cambiarla obliga a recompilar.
- **Depende de**: Rust.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.3.

<a id="p-inf-04"></a>
#### INF-04. Restos en el entorno local (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: los 160 archivos que tenían CRLF en la copia de trabajo (14 de ellos, a medias) se reescribieron en LF, con el mismo contenido que el índice. El `dist-info` era del equipo anterior: en este PC no existe.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**:
  - borrar `~gr_slip2d-0.1.204.dist-info` del Python del sistema;
  - 35 archivos rastreados están con CRLF en la copia de trabajo de esta máquina (en el índice están en LF).
- **Por qué quedó fuera**: «se anota y no se toca aquí».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.3; CHANGELOG_v0.0.4.

<a id="p-inf-05"></a>
#### INF-05. La lista de carpetas ocultas del censo de licencias

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `ogr_core.testing.sources`. Falta retirar la lista propia de los tests de este programa.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: retirar la lista propia cuando el núcleo traiga la suya.
- **Por qué quedó fuera**: está en «Cambios en curso» de OGR-Core.
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: la lista propia en los tests de este programa.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.5.

<a id="p-inf-06"></a>
#### INF-06. Ajustes del repositorio y la receta del README sin probar (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No hace falta (commits directos en main). La receta del README, probarla en la próxima máquina limpia o cerrarla.
- **Qué falta**:
  - el ajuste `delete_branch_on_merge` está desactivado;
  - no se ha probado la receta instalando Rust y las Build Tools desde cero.
- **Por qué quedó fuera**: el ajuste lo decide la propietaria; el ensayo se hizo en un PC que ya los tenía.
- **Depende de**: decisión de la propietaria; plataforma/CI.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.6.

### Spec 004 — Modelo y proyecto `.ogrfem2d` (v0.0.9 y v0.0.10)

<a id="p-004-01"></a>
#### 004-01. Exportar una fase a OGR Slip2D

- **Plan (2026-12-17)**: spec 049, exportar una fase a OGR Slip2D (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: exportar una fase del modelo al `.ogr` de equilibrio límite.
- **Por qué quedó fuera**: «Exportar una fase a Slip2D, en una spec posterior» (D1). Ninguna spec posterior lo recoge en la búsqueda que hice.
- **Depende de**: decisión de la propietaria (abrir la spec).
- **Lo que ya hay**: abrir un `.ogr` de Slip2D convirtiéndolo (D16).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 `spec.md`, D1 y «Fuera de alcance»; ADR-0004.

<a id="p-004-02"></a>
#### 004-02. Que OGR Slip2D abra un `.ogrfem2d` (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Entregarle docs/modelo/formato.md como propuesta y cerrarlo aquí; no es trabajo de este repositorio. Se entrega a la sesión de OGR Slip2D en spec/pedidos/nota-ogr-slip2d-2026-12-17.md.
- **Qué falta**: la lectura del `.ogrfem2d` en Slip2D.
- **Por qué quedó fuera**: «cosa de su sesión».
- **Depende de**: decisión de la propietaria (otra sesión).
- **Lo que ya hay**: `docs/modelo/formato.md`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 D1; ADR-0004; CHANGELOG_v0.0.9, T19.

<a id="p-004-03"></a>
#### 004-03. Condiciones y cargas por nudo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Se perderían al remallar y ningún caso lo pide.
- **Qué falta**: poner condiciones y cargas en nudos concretos de la malla.
- **Por qué quedó fuera**: «Solo sobre la geometría… Por nudo, cuando lo pida la 006» (D7). La 006 lo deja también fuera.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: condiciones y cargas por segmento y por vértice.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 D7; 006 `spec.md`, «Fuera de alcance».

<a id="p-004-04"></a>
#### 004-04. Tensión de campo propia de cada material y tensiones residuales (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No hasta que un caso lo pida.
- **Qué falta**: un campo inicial distinto por material, y tensiones residuales.
- **Por qué quedó fuera**: «Fuera de alcance», observado en la referencia (D02 §3).
- **Depende de**: decisión de la propietaria; fuente.
- **Lo que ya hay**: el campo constante o gravitatorio común a todo el modelo.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 `spec.md`, «Fuera de alcance».

<a id="p-004-05"></a>
#### 004-05. Lo que la apertura de un `.ogr` de Slip2D no trae

- **Plan (2026-12-17)**: spec 049, exportar una fase a OGR Slip2D (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: grietas, soportes, sismo, búsquedas y curva potencial.
- **Por qué quedó fuera**: «el informe dice lo que no se trae» (D16).
- **Depende de**: decisión de la propietaria; núcleo (OGR-Core).
- **Lo que ya hay**:
  - la resistencia ya se trae (008, RF-15);
  - la 020 da el agua por traída (cita la 010);
  - en la 020 (cerrada) siguen como [NECESITA ACLARACIÓN] el sismo sobre el agua y la curva potencial.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 D16; `spec/completed/020-complementos-ssr/spec.md`.

<a id="p-004-06"></a>
#### 004-06. Un punto sobre la cuerda de un arco cuenta como fuera de la región (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: el punto es de la región del lado del arco (D10). Contar el casquete no bastaba: hubo que tratar los vértices a la misma altura.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: tratar bien un punto que cae justo sobre la cuerda de un arco.
- **Por qué quedó fuera**: «anotado, sin cambio». El arreglo propuesto es contar el casquete del lado del arco.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: `regions.region_of` (006) rechaza un punto sobre un contorno o sobre un arco.
- **Casos/fichas que lo piden**: caso 007 (su asignación se movió a otro punto).
- **Dónde está anotado**: 004 `spec.md`, «Lo que se encontró» (T17); CHANGELOG_v0.0.9, T15 a T17.

<a id="p-004-07"></a>
#### 004-07. Fuente de las caras de un grafo plano (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir de Berg et al. (2008), cap. 2. Si no se consigue, cerrar: las identidades de área y de Euler validan las caras.
- **Qué falta**: de Berg, Cheong, van Kreveld y Overmars (2008), cap. 2.
- **Por qué quedó fuera**: «no está en la bibliografía»; se valida con identidades.
- **Depende de**: fuente.
- **Lo que ya hay**: las identidades de área y de Euler.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 `spec.md`, «Fuentes por conseguir»; 004 `plan.md`, «Formulación».

<a id="p-004-08"></a>
#### 004-08. Límites del lector DXF y de las regiones del núcleo

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `read_dxf` con `ellipses=True` o `curves_as_arcs=True`, y `build_regions(..., drawn_vertices=True)`. Sin pedirlo, todo sigue como antes. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**:
  - las `SPLINE` llegan aplanadas y las `ELLIPSE` no se leen;
  - el núcleo devuelve los vértices de su subdivisión movidos unos 10⁻⁹.
- **Por qué quedó fuera**: son límites del núcleo; no se pidió nada. La extrusión negativa (OCS) quedó resuelta en la v0.2.8 del núcleo.
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: avisos en el informe de la importación; se toman los vértices dibujados.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.10; CHANGELOG_v0.0.9, T12.

<a id="p-004-09"></a>
#### 004-09. Lo demás que la 004 dejó fuera (resuelto en specs 007, 008, 010, 012 a 016 y 021)

- **Qué falta**: nada. Eran:
  - el relleno, el cambio de material por fase y la relajación (012); las propiedades por fase quedaron cubiertas con un material «tratado» (012, D4: «Fuera»);
  - la tensión gravitatoria con la superficie real (`TI-GRAV`, 010);
  - las leyes plásticas (008) y los ajustes del cálculo (007);
  - las juntas y la interfaz estructural (015, 016), los soportes (013, 014), el agua (010), los elementos infinitos (016) y los cuadriláteros (021).
- **Por qué quedó fuera**: estaba en «Fuera de alcance».
- **Depende de**: —
- **Lo que ya hay**: cada punto en su spec. «Muelles» no lo he comprobado.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 004 `spec.md`, «Fuera de alcance».

### Spec 005 — Resultados (v0.0.11)

<a id="p-005-01"></a>
#### 005-01. Datos de usuario por expresión, líneas de flujo de tensiones e isolíneas (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: las isolíneas ya estaban (`gui/interpret/drawn.py`). Las magnitudes por fórmula y las trayectorias de tensiones **se cierran sin hacer** (D30): ningún caso las pide, como recomendaba el plan de cierre. Para la revisión de la propietaria.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: esas tres salidas en la interpretación.
- **Por qué quedó fuera**: «Fuera de alcance». La 006 vuelve a dejarlas fuera.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la 033 nombra las isolíneas (no he comprobado si las hace).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 005 y 006 `spec.md`, «Fuera de alcance».

<a id="p-005-02"></a>
#### 005-02. Animación e informes en PDF o impresos (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: el informe se guarda en PDF (D31). Imprimir y animar **se cierran sin hacer**, como recomendaba el plan de cierre. Para la revisión de la propietaria.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: animar los resultados, imprimir e informes en PDF.
- **Por qué quedó fuera**: «Fuera de alcance». La 037 vuelve a dejar fuera «Imprimir y Page Setup (006 D7); animación y vídeo (otra spec si se pide)».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el informe en texto y HTML (006, D17); exportar la imagen (037, D2).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 005 `spec.md`, «Fuera de alcance»; 006 D7; `spec/completed/037-…/spec.md`, «Fuera de alcance».

<a id="p-005-03"></a>
#### 005-03. Tensiones normal y tangencial sobre la línea de una consulta (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: Consulta > Tensión normal a una línea y Tensión tangencial a lo largo de una línea (`line_sigma_n`, `line_tau`), con JCZ (2.26) y (2.27) (D32).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: esas tensiones a lo largo de una consulta (I03 §7).
- **Por qué quedó fuera**: «006, si las pide». La 006 las dejó fuera.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: las consultas por línea y por contorno. La 015 da tensiones normal y tangencial, pero en las juntas.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 005 y 006 `spec.md`, «Fuera de alcance».

<a id="p-005-04"></a>
#### 005-04. Superconvergencia de la recuperación no asegurada (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No tocar la regla del motor (002 D1); cerrar como hallazgo y no afirmar superconvergencia.
- **Qué falta**:
  - los puntos de integración del T6 en deformación plana son los medios de los lados, no los óptimos de Zienkiewicz y Taylor (fig. 14.6);
  - las tolerancias de los casos no distinguen los parches (SPR) del promedio.
- **Por qué quedó fuera**: la regla del motor no se toca (002, D1). Fue un hallazgo reportado a la propietaria.
- **Depende de**: decisión de la propietaria; caso de validación (uno que discrimine); fuente (Moan 1974, no está en la bibliografía).
- **Lo que ya hay**: las identidades de la T8 fijan el SPR.
- **Casos/fichas que lo piden**: casos 005 a 007.
- **Dónde está anotado**: 005 `spec.md`, «Lo que se encontró»; 005 `plan.md`, «Anomalías»; CHANGELOG_v0.0.11, T7 y T14 a T16.

<a id="p-005-05"></a>
#### 005-05. Definiciones propias sin fuente en los resultados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Son reglas propias dichas como tales (Z&T no trata el caso) y fijadas por tests de identidad; no hay fuente que buscar.
- **Qué falta**: fuente para dos reglas propias:
  - el valor de un nudo que no alcanza ningún parche (D5);
  - el desplazamiento de una consulta sobre un contorno a una distancia, por la bisectriz (D12).
- **Por qué quedó fuera**: son «propuesta propia: Z&T no trata el caso» y «la regla es propia».
- **Depende de**: fuente.
- **Lo que ya hay**: tests de identidad.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 005 `spec.md`, D5 y D12.

<a id="p-005-06"></a>
#### 005-06. Lo demás que la 005 dejó fuera (resuelto en specs 006, 008, 009, 025 y 037)

- **Qué falta**: nada. El dibujo (006), el factor de resistencia y la plastificación como resultado (008), los resultados del SSR (009), las juntas ubicuas (025, su postproceso) y la fase de referencia (037, D14). Agua, soportes y juntas: los resultados son de specs posteriores, no los he comprobado uno a uno.
- **Por qué quedó fuera**: estaba en «Fuera de alcance».
- **Depende de**: —
- **Lo que ya hay**: cada punto en su spec.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 005 `spec.md`, «Fuera de alcance».

### Spec 006 — Interfaz, operaciones y cálculo (v0.0.12 a v0.0.15)

<a id="p-006-01"></a>
#### 006-01. Contorno externo automático (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: *Contornos > Añadir externo alrededor*, un rectángulo con los márgenes que se den (D12). Sin valor por defecto: cambian el resultado y no hay fuente para una regla.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: crear el contorno externo de forma automática (caja, círculo o envolvente).
- **Por qué quedó fuera**: «La regla de su tamaño no tiene fuente; sería propia» (D18).
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: dibujar el externo a mano.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 006 `spec.md`, D18, «Fuera de alcance» y «Fuentes por conseguir».

<a id="p-006-02"></a>
#### 006-02. Pérdida de volumen de la excavación (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: Consulta > Pérdida de volumen y la operación `volume_loss` (D33). No se cita ningún valor típico: las fuentes no se han conseguido ([040-04](#p-040-04)).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: calcular la pérdida de volumen de una excavación.
- **Por qué quedó fuera**: «pide definir el área deformada: no es de la fase 1» (D17).
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: los desplazamientos por nudo.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 006 D17 y «Fuera de alcance».

<a id="p-006-03"></a>
#### 006-03. Mallas por regiones avanzadas, e importar o exportar de programas ajenos a la suite (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance mientras nadie pida un formato concreto.
- **Qué falta**: las mallas por regiones avanzadas, y abrir o guardar modelos de programas que no son de la suite.
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la importación de DXF y de Slip2D.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 006 `spec.md`, «Fuera de alcance».

<a id="p-006-04"></a>
#### 006-04. El servidor MCP sin OAuth (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: El servidor es local por stdio y OAuth solo tiene sentido con transporte HTTP.
- **Qué falta**: autenticación en el servidor MCP.
- **Por qué quedó fuera**: «sin OAuth en la fase 1» (D1; ADR-0005).
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el servidor por la entrada y la salida estándar, sobre una carpeta de trabajo.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 006 D1; ADR-0005.

<a id="p-006-05"></a>
#### 006-05. Un tramo en común entre dos contornos (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: el tramo queda como un lado de los dos contornos (D9).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: resolver un tramo en común como lado compartido. Hoy se rechaza, y un lado con divisiones forzadas no se corta.
- **Por qué quedó fuera**: «Propuesta para más adelante… No se ha hecho sin preguntarlo».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: `model/cuts.py`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.12, T3 y resumen (punto 6).

<a id="p-006-06"></a>
#### 006-06. El ángulo del enganche ortogonal no hace nada

- **Plan (2026-12-17)**: Pedido a OGR-GUI en `spec/pedidos/pedido-ogr-gui-2026-12-17.md`.
- **Qué falta**: el control `ortho_snap_angle_deg` del diálogo de enganche no hace nada, y por eso el diálogo no está en un menú.
- **Por qué quedó fuera**: está «pendiente en OGR-GUI»; no va en un menú hasta que se arregle (regla 7).
- **Depende de**: núcleo (el paquete hermano OGR-GUI, no OGR-Core).
- **Lo que ya hay**: las palancas del enganche en la barra de estado. La 037 encontró que esas palancas tampoco estaban conectadas, y las arregló.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 006 `plan.md`; CHANGELOG_v0.0.14, T19.

<a id="p-006-07"></a>
#### 006-07. Decisiones de la 006 que no se cumplieron (resuelto en spec 037)

- **Qué falta**: nada. La 037 encontró y resolvió:
  - las palancas SNAP, GRID, ORTHO y OSNAP sin conectar;
  - exportar la imagen y los menús contextuales de segmento, vértice y consulta (D7);
  - varias ventanas a la vez (D6);
  - la barra de herramientas y la regla;
  - los atajos distintos de los de Slip2D;
  - la selección resaltada, que la v0.0.14 dejó *pendiente*.
- **Por qué quedó fuera**: no se hicieron en la 006.
- **Depende de**: —
- **Lo que ya hay**: la 037, cerrada.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.14, «La lista de la guía»; `spec/completed/037-…/spec.md`, revisión y D18.

<a id="p-006-08"></a>
#### 006-08. El programa congelado no puede ser el hijo de un trabajo del núcleo

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `ogr_core.api.jobs.freeze_support()`, que el programa llama al empezar. Falta usarlo aquí y probarlo con el instalador: spec 051, D7.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: el núcleo lanza el hijo como `sys.executable -m ogr_core.api.jobs.worker`, y un programa congelado no entiende `-m`.
- **Por qué quedó fuera**: se resolvió en el punto de entrada de este programa y se propuso a OGR-Core. La 032 lo da como «pendiente en OGR-Core».
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: el arreglo en el punto de entrada.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.15, T36, «Para OGR-Core»; `spec/completed/032-…/spec.md`.

<a id="p-006-09"></a>
#### 006-09. El tamaño del congelado (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: lo que pesaba lo metía el *hook* de Matplotlib: PIL y, por su compatibilidad con Qt, PySide6, que en la CI están instalados. `poc/freeze/build.py` los excluye (y todo lo que `casos.py` no importa; un test lo comprueba) y cada comprobación dice las carpetas más grandes. La cifra de Linux, leída el 2027-01-01: de 527 a 232 MB ([039-01](#p-039-01)). El tamaño del programa entero es de la 051.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el congelado sin interfaz pesa en la CI mucho más que en local (519 MB en Linux frente a 120 MB). Falta un congelado más pequeño.
- **Por qué quedó fuera**: «no se ha mirado qué arrastra allí»; «Un congelado más pequeño es de la distribución (spec 032)». La 032 está abierta, sin cerrar.
- **Depende de**: plataforma/CI.
- **Lo que ya hay**: el congelado con interfaz en las tres plataformas.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.15, T36.

<a id="p-006-10"></a>
#### 006-10. La cola de cálculos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No hace falta por ahora: `job_list` y el rechazo «Busy» bastan; si un día se quiere, se pide a OGR-Core.
- **Qué falta**: una cola de verdad. El gestor de trabajos del núcleo no encola: rechaza un segundo trabajo (`Busy`), y la «cola» de la ventana es `job_list`.
- **Por qué quedó fuera**: así es el núcleo.
- **Depende de**: núcleo (OGR-Core); decisión de la propietaria.
- **Lo que ya hay**: `job_list`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 006 `tasks.md`, T13 y T30; CHANGELOG_v0.0.13, resumen.

<a id="p-006-11"></a>
#### 006-11. El informe del DXF no dice de qué capa era lo que no se leyó

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `DxfCatalogue.skipped_by_layer`. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: decir de qué capa era cada entidad saltada.
- **Por qué quedó fuera**: el núcleo cuenta lo saltado (`skipped`) en todo el dibujo, no por capa.
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: cada clave con su razón (v0.0.12).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.12, «La fijación sube a OGR-Core v0.2.8».

<a id="p-006-12"></a>
#### 006-12. Propuestas a OGR Slip2D (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Entregarlas y cerrarlo aquí; no es trabajo de FEM2D. Se entregan a la sesión de OGR Slip2D en spec/pedidos/nota-ogr-slip2d-2026-12-17.md.
- **Qué falta**: que Slip2D adopte la paleta por defecto (D5) y los puntos relativos y polares (D10).
- **Por qué quedó fuera**: son solo propuestas, entregadas a la propietaria.
- **Depende de**: decisión de la propietaria (sesión de Slip2D).
- **Lo que ya hay**: `../Promts_desarrollo/2026_11_28_propuestas_slip2d_paleta_y_puntos.md`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.15, «Para otras sesiones».

### Spec 007 — Tolerancia, colapso y escalones (v0.0.16 y v0.0.17)

<a id="p-007-01"></a>
#### 007-01. Longitud de arco

- **Plan (2026-12-17)**: spec 044, longitud de arco y meseta de colapso (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el control por longitud de arco.
- **Por qué quedó fuera**: «cambia qué es una fase en totales; hará falta con el ablandamiento (024)» (D5). En la 024 no encontré la longitud de arco.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la fuente (dSN §4.4 y §5.4.2; Crisfield cap. 9).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 007 `spec.md`, «Fuera de alcance» y D5.

<a id="p-007-02"></a>
#### 007-02. El tamaño automático del incremento no tiene valores por defecto (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Mantener el modo programado por defecto y exigir el mínimo.
- **Qué falta**: valores por defecto para el tamaño automático de Crisfield (1991), ec. (9.40).
- **Por qué quedó fuera**: «sin mínimo no termina»; «El estudio de la T7 no dio valores para el tamaño automático».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el modo programado, sin valores por defecto.
- **Casos/fichas que lo piden**: caso 008.
- **Dónde está anotado**: 007 D3; CHANGELOG_v0.0.16, «Por qué el tamaño automático no termina»; CHANGELOG_v0.0.17, T14.

<a id="p-007-03"></a>
#### 007-03. Rigidez añadida en las direcciones singulares (Clausen 2007, cap. 8) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No salvo un caso que no converja con búsqueda lineal; la fuente dice que falta trabajo.
- **Qué falta**: probar ese remedio.
- **Por qué quedó fuera**: «No se ha probado aquí». La propia fuente dice que «requires further work».
- **Depende de**: decisión de la propietaria; fuente.
- **Lo que ya hay**: la búsqueda lineal de Crisfield.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.16, «Los tres casos de RF-8».

<a id="p-007-04"></a>
#### 007-04. No converge sobre la meseta de colapso con flujo asociado y mallas finas

- **Plan (2026-12-17)**: spec 044, longitud de arco y meseta de colapso (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: llegar a la última fase en las zapatas con mallas finas. Con los valores por defecto agotan las 4 particiones en 24 δe.
- **Por qué quedó fuera**: «quedan como están»; se mandó a la 011. Al cerrar la 008 se vio que el borrador de la 011 no lo tenía. La 011, cerrada, lo deja como hallazgo (su D26).
- **Depende de**: decisión de la propietaria; fuente.
- **Lo que ya hay**: con 50 iteraciones y 8 particiones convergen las de RF-8.
- **Casos/fichas que lo piden**: casos 008 y 009 (h = 0.125); 013 (h = 0.25 y 0.125); 014 (h = 0.125).
- **Dónde está anotado**: 007 `tasks.md`, T9; CHANGELOG_v0.0.18, T8; CHANGELOG_v0.0.25, «El cierre»; `spec/completed/011-…/spec.md`, cabecera y D26.

<a id="p-007-05"></a>
#### 007-05. El criterio de escalones no se cumple en el caso 002 con ψ = 0

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: ningún número de escalones cumple el protocolo. Con 20 escalones el caso 002 con ψ = 0 se aparta un 1.0 %.
- **Por qué quedó fuera**: la referencia de 40 escalones no está convergida (flujo no asociado). Queda como hallazgo.
- **Depende de**: fuente.
- **Lo que ya hay**: 20 escalones iguales, por decisión de la propietaria.
- **Casos/fichas que lo piden**: caso 002.
- **Dónde está anotado**: 007 D3; CHANGELOG_v0.0.16, T7.

<a id="p-007-06"></a>
#### 007-06. Fuentes pendientes de la 007 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Priorizar Hill (1950) o Prandtl (1921) para D6 (zapata flexible frente a rígida) y Sloan y Randolph (1982); el resto no bloquea y puede cerrarse.
- **Qué falta**:
  - Hill (1950) o Prandtl (1921): el original de (2 + π) c, y si la zapata flexible tiene la misma carga límite que la rígida (D6, «por comprobar»);
  - van Langen y Vermeer (1990);
  - Krabbenhoft, Karim, Lyamin y Sloan (2012), leído solo el resumen;
  - Zienkiewicz y Cormeau (1974), citado de memoria; la 011 lo nombra a través de Griffiths y Lane;
  - Sloan y Randolph (1982); Vermeer (1990); Zienkiewicz y Taylor vol. 2; Bathe (1996).
- **Por qué quedó fuera**: «Por conseguir».
- **Depende de**: fuente.
- **Lo que ya hay**: Crisfield (1991), de Borst, Vermeer y de Borst (1984), Sabet y de Borst y otros, leídos.
- **Casos/fichas que lo piden**: caso 008 (VER-STR-05).
- **Dónde está anotado**: 007 `spec.md`, «Fuentes por conseguir».

<a id="p-007-07"></a>
#### 007-07. Cancelar en mitad de una fase larga, sin probar en la ventana (resuelto en spec 040, v0.0.205)

- **Hecho (v0.0.205, 2027-01-01)**: un test cancela desde la ventana a mitad de una fase plástica larga (D22).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: un test de la ventana que cancele en mitad de una fase plástica larga.
- **Por qué quedó fuera**: en la 007 el modelo de usuario era elástico. La parada solo se prueba una capa más abajo (T13).
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: `tests/test_results_increments_v0017.py`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 007 `tasks.md`, T14.

<a id="p-007-08"></a>
#### 007-08. Mutaciones en `rust/` sin hacer (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: mutaciones con `cargo-mutants` (D12): 2710 en los siete archivos, 2164 hacen fallar un test, 449 no compilan y 97 pasan; miradas por grupos, no se ha visto en ellas un resultado que cambie (tabla en el changelog).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: mutaciones del código de Rust en la 007.
- **Por qué quedó fuera**: «piden recompilar».
- **Depende de**: Rust.
- **Lo que ya hay**: la identidad con la referencia en Python.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.16, T1 y T5a.

<a id="p-007-09"></a>
#### 007-09. El `stash@{0}` sin borrar (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Git stash list está vacío en esta máquina: el stash@{0} ya no existe (PC nuevo) y su trabajo está en la T11.
- **Qué falta**: borrar `stash@{0}` («T11 en curso»). Su trabajo ya está dentro de la T11.
- **Por qué quedó fuera**: «no se borra sin el OK de la propietaria».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.17, «Sin hacer» y «El cierre».

<a id="p-007-10"></a>
#### 007-10. Una fase sin cambios después de una plástica se resolvía (resuelto en spec 008, D14)

- **Qué falta**: nada.
- **Por qué quedó fuera**: hallazgo de la T13 de la 007, sin corregir.
- **Depende de**: —
- **Lo que ya hay**: `analysis.same_data` (008, T2).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.17, T13; 008 D14.

### Spec 008 — Leyes plásticas (v0.0.18 a v0.0.25)

<a id="p-008-01"></a>
#### 008-01. Una ley de usuario cargada desde código externo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Pide ABI, frontera de seguridad y licencia, y ningún caso lo pide.
- **Qué falta**: que el usuario cargue su propia ley desde fuera del programa.
- **Por qué quedó fuera**: «pide un ABI, una frontera de seguridad y una licencia… ningún caso lo pide» (D1). La 026 lo vuelve a dejar fuera.
- **Depende de**: decisión de la propietaria; Rust.
- **Lo que ya hay**: el contrato de ley documentado en `docs/motor/leyes.md`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 008 D1 y «Fuera de alcance»; 026 `spec.md`.

<a id="p-008-02"></a>
#### 008-02. Convertir una envolvente no lineal (curva potencial) a Hoek-Brown generalizado (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La 020 dice que no sirve para el SSR. Cerrar salvo que SLP-31 lo exija.
- **Qué falta**: la conversión a GHB.
- **Por qué quedó fuera**: pasó a la 020 (D9). La 020, cerrada, lo deja como [NECESITA ACLARACIÓN] y dice que esa conversión «no sirve para el SSR».
- **Depende de**: decisión de la propietaria; núcleo (OGR-Core, si es genérico); fuente (la σ3 máxima de T07a §8).
- **Lo que ya hay**: la inversión de Balmer en `ogr_core.materials`.
- **Casos/fichas que lo piden**: SLP-31.
- **Dónde está anotado**: 008 RF-4 y D9; 020 `spec.md`.

<a id="p-008-03"></a>
#### 008-03. Drucker-Prager con residual o con corte a tracción (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar una fuente de Drucker-Prager con corte a tracción y residual. Si no aparece, cerrar como limitación dicha (D7).
- **Qué falta**: valores residuales y corte a tracción en Drucker-Prager.
- **Por qué quedó fuera**: «ninguna fuente da DP con tracción; ningún caso pide su residual» (D7).
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: Drucker-Prager perfectamente plástico con sus tres ajustes.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 008 RF-2 y D7.

<a id="p-008-04"></a>
#### 008-04. Opciones de corte a tracción en Hoek-Brown (resuelto en spec 042, v0.0.217)

- **Hecho (v0.0.217, 2027-01-02)**: un corte a tracción dado, σ1 ≤ σt (D31). La ayuda da el ajuste de Hoek y Martin (2014) para la roca intacta; el programa no lo aplica solo.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: opciones para cortar la tracción en Hoek-Brown. Hoy la tracción es la del propio criterio.
- **Por qué quedó fuera**: «Hoek y Martin 2014 no está; y el recorte silencioso a T_max de T07a va contra el RF-7» (D8). La misma spec dice después que la propietaria consiguió Hoek y Martin (2014) el 2026-12-03.
- **Depende de**: decisión de la propietaria; caso de validación.
- **Lo que ya hay**: σt = s σci / mb.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 008 D8 y «Fuentes por conseguir».

<a id="p-008-05"></a>
#### 008-05. E residual, reiniciar la plastificación por fase y «material elástico con criterio» (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar fuente para E residual, reinicio de la plastificación por fase y «elástico con criterio». Si no aparece, cerrar como fuera de alcance (D15).
- **Qué falta**: esas tres opciones del programa de referencia.
- **Por qué quedó fuera**: «sin fuente ni caso» (D15).
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 008 D15 y «Fuera de alcance».

<a id="p-008-06"></a>
#### 008-06. La caída frágil: sin algoritmo con fuente, y el resultado depende de la malla (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Regularizar sería spec propia.
- **Qué falta**:
  - un algoritmo con fuente para la caída frágil;
  - una solución única: no la hay;
  - con 256 elementos se rompe una celda de más y el frente cambia con los escalones;
  - otras formas de marcar (por elementos enteros, o el punto más cargado), que «no tienen fuente aquí ni caso que lo pida; si hace falta, es de la spec 011».
- **Por qué quedó fuera**: «Ninguna fuente… da un algoritmo de integración frágil» (D5 y D5 bis).
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: D5 bis (el solver pone la marca); el aviso de dependencia de la malla (regla 12); los casos 011 y 012 con la franja en axisimetría.
- **Casos/fichas que lo piden**: casos 011 y 012 (VER-STR-30, VER-STR-03).
- **Dónde está anotado**: 008 D5 y D5 bis; CHANGELOG_v0.0.21; CHANGELOG_v0.0.22, «con mallas muy finas…».

<a id="p-008-07"></a>
#### 008-07. Cuántos incrementos repitió la caída frágil no llega al `.h5` (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: cada fase guarda las repeticiones (`brittle_repeats`) y el informe las dice (D34).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: guardar `StageResult.repeats` con el resultado.
- **Por qué quedó fuera**: «Anotado, sin hacer». No cambia el número.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: el dato en la fase del motor.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.22, barrido de la regla 12; CHANGELOG_v0.0.25, «El cierre».

<a id="p-008-08"></a>
#### 008-08. El factor de resistencia no tiene fuente (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Es una definición del programa dicha como tal (D10, 005 D4) y validada con identidades; no hace falta fuente.
- **Qué falta**: una fuente para el cociente que define el factor de resistencia.
- **Por qué quedó fuera**: «Una definición del programa, dicha como tal (sin fuente)» (D10). Viene de 005 D4.
- **Depende de**: fuente.
- **Lo que ya hay**: `results/strength.py`, validado con identidades.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 008 D10; 005 D4.

<a id="p-008-09"></a>
#### 008-09. Avisos del cierre de la 008 (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: `test_an_edit_while_calculating` pide la edición durante un cálculo largo que él mismo cancela, así que ya no depende de lo que tarde. El primer dibujo del caso 005, con [017-18](#p-017-18). El margen del 013 y el coste de Rust ya estaban aceptados.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**:
  - el caso 013 cumple con poco margen (+1.884 % frente al 2 %);
  - dos tests de la interfaz fallan a veces por tiempo en la CI (`test_an_edit_while_calculating` y el primer dibujo del caso 005; el segundo, resuelto con [017-18](#p-017-18));
  - la llamada por iteración de Rust cuesta un 5 a 8 % más que antes de la spec. La propietaria lo aceptó, pero el requisito no funcional no se cumple entero.
- **Por qué quedó fuera**: «dichos y sin tocar»; el coste, «aceptado».
- **Depende de**: plataforma/CI (los tests); Rust (el coste).
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: caso 013.
- **Dónde está anotado**: CHANGELOG_v0.0.25, «El cierre»; 008 `spec.md`, requisitos no funcionales; CHANGELOG_v0.0.22.

<a id="p-008-10"></a>
#### 008-10. En el caso 011, u(a) solo es informativa (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: U(a) es informativa como preveía el caso; hay integración propia con los dos mecanismos de la arista. Hallazgo aceptado.
- **Qué falta**: una referencia para u(a). La de Park y Kim no aplica, porque σz no es la intermedia (el material está en la arista σz = σθ).
- **Por qué quedó fuera**: «u(a), informativa, como preveía el caso».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: una integración propia con los dos mecanismos de la arista (u(a) = 0.08755 m).
- **Casos/fichas que lo piden**: caso 011 (VER-STR-30).
- **Dónde está anotado**: CHANGELOG_v0.0.18, T9; CHANGELOG_v0.0.21.

<a id="p-008-11"></a>
#### 008-11. Caso 012: el error no baja de 32 a 64 elementos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgo con causa (frente en borde de celda); la propietaria fijó la malla de 128 elementos. Nada que hacer.
- **Qué falta**: el error no baja de 32 a 64 elementos (con causa: el frente es un borde de celda); hay inestabilidad con p_i = 0 y s_r = 0 (Park, Tontavanich y Lee 2008); la dilatancia de la ficha es ambigua («0, 30»).
- **Por qué quedó fuera**: es un hallazgo con su causa; la malla de 128 elementos la decidió la propietaria.
- **Depende de**: caso de validación.
- **Lo que ya hay**: la malla de 128 elementos.
- **Casos/fichas que lo piden**: VER-STR-03.
- **Dónde está anotado**: 008 `tasks.md`, T15; CHANGELOG_v0.0.19 a v0.0.22.

<a id="p-008-12"></a>
#### 008-12. Fuentes de la 008 sin conseguir

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir solo Reed (1986), fuente de la ficha STR-30; el resto ya no bloquea (citado vía Park y Kim y dSN) y puede cerrarse.
- **Qué falta**:
  - Reed (1986), la de la ficha STR-30;
  - Brown, Bray, Ladanyi y Hoek (1983); Cox, Eason y Hopkins (1961); Chen (1975);
  - Ottosen y Ristinmaa (2005); Owen y Hinton (1980); Pietruszczak (2010); Balmer (1952).
- **Por qué quedó fuera**: de pago; «ya no bloquean».
- **Depende de**: fuente.
- **Lo que ya hay**: se citan a través de Park y Kim (2006) y de dSN.
- **Casos/fichas que lo piden**: VER-STR-30, casos 009 y 010.
- **Dónde está anotado**: 008 `spec.md`, «Fuentes por conseguir».

<a id="p-008-13"></a>
#### 008-13. La robustez con ψ < φ: aquí solo el aviso (resuelto en spec 011, salvo su D16)

- **Qué falta**: nada en la 008, que solo pone el aviso (RF-13).
- **Por qué quedó fuera**: es de la 011.
- **Depende de**: —
- **Lo que ya hay**: el aviso con ψ < φ.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 008 RF-13 y «Fuera de alcance».

### Spec 009 — Reducción de resistencia, SSR (v0.0.26 a v0.0.28 y v0.0.30)

<a id="p-009-01"></a>
#### 009-01. Hoek-Brown en el SSR

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Benz, Schwab, Kauther y Vermeer (2008), IJRMMS 45(2). Si no se consigue, cerrar con NotReducible como limitación dicha.
- **Qué falta**: reducir la resistencia de un material de Hoek-Brown. Hoy se rechaza con su motivo.
- **Por qué quedó fuera**: «hasta conseguir Benz et al. (2008)». El ajuste de Hammah et al. (2005) depende de un rango sin regla (D9). La 020, cerrada, sigue sin reducirlo.
- **Depende de**: fuente (Benz, Schwab, Kauther y Vermeer 2008, *IJRMMS* 45(2)).
- **Lo que ya hay**: Hammah et al. (2004, 2005), leídos; `NotReducible`.
- **Casos/fichas que lo piden**: SLP-60.
- **Dónde está anotado**: 009 D9, RF-7 y «Fuera de alcance»; 020 `spec.md`.

<a id="p-009-02"></a>
#### 009-02. Con ψ < φ el SSR no da un factor (resuelto en parte en spec 011)

- **Qué falta**: un factor fiable con ψ < φ.
  - Caso 019 con ψ = 0: 0.98 y 0.96 (mallas H/20 y H/40) frente a 1.35.
  - Talud de Tschuchnigg con ψ = 0: 1.58, 1.50 y 1.14 según la malla.
  - Faltan las reglas de Davis.
- **Por qué quedó fuera**: «la regularización de ψ < φ (la 011)» (D7). La 011 cerrada deja el coste del SSR con ψ < φ (hasta 24 veces) y el vértice sin fuente (D16).
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: el aviso de D7; los casos que cierran la spec son asociados.
- **Casos/fichas que lo piden**: caso 019; talud de Tschuchnigg (Sysala et al. 2021, tabla 1).
- **Dónde está anotado**: 009 D7; CHANGELOG_v0.0.30, T21 y T22; 011 `spec.md`, cabecera.

<a id="p-009-03"></a>
#### 009-03. Reducir juntas, interfaces y soporte, y las presiones del flujo en el SSR (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Resuelto: juntas e interfaces se reducen (015 D11, 016 D10), soportes sin reducir por decisión (013/014 D10) y presiones del flujo fijas en el SSR (017 D7, RF-12).
- **Qué falta**: reducir la resistencia de juntas, interfaces y soporte (fase 3), y mantener las presiones del flujo durante el SSR (fase 4).
- **Por qué quedó fuera**: «Fuera de alcance; aquí solo queda previsto en el resultado: qué se redujo». Las presiones hidrostáticas las mantiene fijas la 010.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: no he comprobado si lo hicieron las specs 015, 016, 017 o 019.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 009 `spec.md`, «Fuera de alcance».

<a id="p-009-04"></a>
#### 009-04. Grieta de tracción, sismo, curva potencial y propiedades variables (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hecho en la 020 (grieta D2, sismo D6, curva potencial, propiedades variables D14); sus [NECESITA ACLARACIÓN] los resolvieron D1–D22. Lo que la 020 dejó fuera (D21) va en sus entradas.
- **Qué falta**: esos cuatro complementos del SSR.
- **Por qué quedó fuera**: pasaron a la spec 020. La 020, cerrada, deja la curva potencial, las propiedades variables y el sismo sobre el agua como [NECESITA ACLARACIÓN].
- **Depende de**: decisión de la propietaria; fuente.
- **Lo que ya hay**: la 020.
- **Casos/fichas que lo piden**: SLP-31.
- **Dónde está anotado**: 009 «Fuera de alcance»; 020 `spec.md`.

<a id="p-009-05"></a>
#### 009-05. SSR probabilístico (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Resuelto por la 027: SSR probabilístico con el factor de cada muestra (D12, RF-10).
- **Qué falta**: el SSR con variables aleatorias (fase 6).
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la 027 está cerrada; no he comprobado si lo incluye.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 009 «Fuera de alcance».

<a id="p-009-06"></a>
#### 009-06. Reglas propias sin fuente en el SSR (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sí y cerrar; antes mirar si Zhang et al. (2022), ya leído en la 020, sostiene D5. Antes, mirar en la spec 042 si Zhang et al. (2022) sostiene D5.
- **Mirado (2027-01-02, spec 042)**: no lo sostiene. Su ec. (36) reduce solo c y tan φ, y de σt no dice nada. La regla sigue siendo propia, y se dice con el resultado.
- **Qué falta**: fuente para tres reglas propias:
  - reducir la tracción, σt / max(F, 1) (D5);
  - reducir el residual por el mismo F (D10);
  - las áreas de búsqueda y de exclusión (D12), sin literatura.
- **Por qué quedó fuera**: «Sin fuente… decisión propia, dicha con el resultado».
- **Depende de**: fuente.
- **Lo que ya hay**: identidades y avisos.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: 009 D5, D10 y D12; 009 `plan.md`, «Formulación».

<a id="p-009-07"></a>
#### 009-07. Las fichas de SSR que no se convirtieron en casos

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Chen (1975) o Chen y Shao (1988) para SLP-20/86. Cerrar SLP-56–59, 61, 62, 65 y 74 como no validables; la anomalía de SLP-47, anotada en su ficha.
- **Qué falta**: el recuento cuenta 40 VER-SLP que se alcanzan con la 008 y la 009, y solo hay 6 casos cerrados (016 a 021).
  - SLP-20 y SLP-86 necesitan Chen (1975) o Chen y Shao (1988).
  - SLP-56 a 58 son una comparación (Pruska 2003).
  - SLP-59, 61 y 65 no dan coordenadas utilizables.
  - SLP-62: dos programas que difieren ×1.9.
  - SLP-74: un círculo prefijado.
  - SLP-47: anomalía, un 9 % por debajo de Taylor, que el caso 018 no reproduce.
- **Por qué quedó fuera**: faltan fuentes y datos en las fichas.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: los casos 016 a 021; las fichas con su «Seguimiento».
- **Casos/fichas que lo piden**: las fichas nombradas.
- **Dónde está anotado**: 009 `spec.md`, revisión («Fichas releídas»); CHANGELOG_v0.0.30, T23.

<a id="p-009-08"></a>
#### 009-08. Fuentes del SSR por conseguir

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir por la biblioteca UPCT, priorizando Chen (1975) y Tschuchnigg et al. (2015); bajar a mano Oberhollenzer (2018) y Rafiei Renani y Martin (2020), de acceso abierto. Raíz común con 009-07.
- **Qué falta**:
  - Dawson, Roth y Drescher (1999); Tschuchnigg, Schweiger y Sloan (2015, I y II); Chen (1975);
  - Zienkiewicz, Humpheson y Lewis (1975); Li, Merifield y Lyamin (2008); Cheng, Lansivaara y Wei (2007);
  - Chen y Shao (1988); Davis (1968); Sloan y Randolph (1982);
  - de acceso abierto pero con la descarga automática bloqueada: Oberhollenzer et al. (2018) y Rafiei Renani y Martin (2020);
  - Taylor (1937) y Bishop y Morgenstern (1960) solo se leyeron de segunda mano.
- **Por qué quedó fuera**: de pago, «para pedir por la biblioteca de la UPCT».
- **Depende de**: fuente.
- **Lo que ya hay**: las 13 fuentes de `Bibliografia/07_Reduccion_de_resistencia/`.
- **Casos/fichas que lo piden**: casos 018 a 021; SLP-20 y SLP-60.
- **Dónde está anotado**: 009 `spec.md`, «Fuentes por conseguir».

<a id="p-009-09"></a>
#### 009-09. Límites del pool de procesos del núcleo

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `submit_task` y `stop_task` paran una tarea sola; `workers_for_memory` con `alive` deja que el pool vuelva a crecer, y `unknown` es el tope cuando no se sabe la memoria libre. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**:
  - el evento de parada es uno para todo el pool: una prueba en marcha no se para sola;
  - el pool se recorta por memoria pero nunca crece;
  - si la memoria libre no se conoce, no se recorta.
- **Por qué quedó fuera**: son límites de `ogr_core.processes`.
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: la v0.2.22 del núcleo; un hilo de BLAS por proceso.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG_v0.0.26, T6b; CHANGELOG_v0.0.30.

<a id="p-009-10"></a>
#### 009-10. SLP-12, `TI-GRAV` y la identidad «peso como tensión inicial = peso desde cero» (pasados a spec 010) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Registro de lo que pasó a la spec 010 (D6, `TI-GRAV`); no queda nada en la 009.
- **Qué falta**: nada en la 009.
- **Por qué quedó fuera**: SLP-12 necesita el nivel freático (D13 y D16). La identidad «se escribirá allí».
- **Depende de**: —
- **Lo que ya hay**: la 010 (cerrada) recoge `TI-GRAV` en su D6. No he comprobado la identidad.
- **Casos/fichas que lo piden**: SLP-12.
- **Dónde está anotado**: 009 D13 y D16; 010 `spec.md`.

### Transversal (ADR y administrativo)

<a id="p-tra-01"></a>
#### TRA-01. Métodos explícitos (diferencias finitas, elementos discretos) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Horizonte del ADR-0001, fuera del alcance de un programa de elementos finitos implícito.
- **Qué falta**: el motor para métodos explícitos con millones de pasos.
- **Por qué quedó fuera**: es el horizonte que justificó Rust («en el futuro»).
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `docs/decisiones/ADR-0001-lenguaje-motor.md`, «Contexto».

<a id="p-tra-02"></a>
#### TRA-02. Un `.ogr` común con Slip2D (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ya descartado en el ADR-0004; la apertura del .ogr de Slip2D cubre el uso actual. Se reabre solo si los dos programas editan el mismo modelo.
- **Qué falta**: un archivo común a los dos programas.
- **Por qué quedó fuera**: descartado. «Puede volver si algún día los dos programas necesitan editar el mismo modelo».
- **Depende de**: decisión de la propietaria; núcleo (OGR-Core).
- **Lo que ya hay**: el `.ogrfem2d` propio y la apertura del `.ogr` de Slip2D.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `docs/decisiones/ADR-0004-formato-ogrfem2d.md`.

<a id="p-tra-03"></a>
#### TRA-03. Que Slip2D y OGR Data adopten las piezas comunes (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Lo deciden las sesiones de Slip2D y OGR Data, no este repositorio (Slip2D intocable desde FEM2D); no es trabajo de FEM2D.
- **Qué falta**: que Slip2D y OGR Data usen las piezas de `ogr-core` y de `ogr-gui`.
- **Por qué quedó fuera**: «cuando su sesión lo decida».
- **Depende de**: decisión de la propietaria (otras sesiones).
- **Lo que ya hay**: las piezas, ya en el núcleo y en `ogr-gui`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `docs/decisiones/ADR-0005-interfaz-comun.md`.

<a id="p-tra-04"></a>
#### TRA-04. Las filas de este programa en otros repositorios

- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: corregir la fila de FEM2D en `docs/consumidores.md` de OGR-Core y de OGR-GUI, y en `suite.toml`, en cada subida de fijación.
- **Por qué quedó fuera**: «se corrige allí, en su sesión».
- **Depende de**: núcleo (OGR-Core); decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: CHANGELOG v0.0.4, v0.0.7, v0.0.8, v0.0.10, v0.0.15 y v0.0.26.

### Spec 010 — presiones hidrostáticas (v0.0.31 a v0.0.34)

<a id="p-010-01"></a>
#### 010-01. Geosintéticos (RF-7)

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Leshchinsky y Han (2004) y Borges y Cardoso (2002) para SLP-24/48; si no llegan, cerrar con el 037 como comparación. Misma raíz que 016-01/016-02.
- **Qué falta**: un refuerzo que solo trabaja a tracción, con rigidez axial, resistencia y contacto con el suelo, y los casos VER-SLP-24 y VER-SLP-48.
- **Por qué quedó fuera**: «Necesitan un elemento de tracción y su interfaz (P22), de la fase 3. SLP-24 no da la rigidez y Leshchinsky y Han (2004) no está. Ninguno es agua».
- **Depende de**: fuente (Leshchinsky y Han 2004; Borges y Cardoso 2002); caso de validación.
- **Lo que ya hay**: resuelto en parte en la spec 016, con la formulación `geosynthetic` (016 D5) y el caso 037 solo como comparación (ver 016-01 y 016-02). SLP-48 sigue fuera.
- **Casos/fichas que lo piden**: VER-SLP-24, VER-SLP-48, la familia GEOSINT (12 casos).
- **Dónde está anotado**: `spec/completed/010-presiones-hidrostaticas/spec.md`, D14, RF-7 tachado y duda 13; `tasks.md`, T17 (RF-7 «fuera»).

<a id="p-010-02"></a>
#### 010-02. Robustez con ψ < φ (resuelto en spec 011)

- **Qué falta**: que el SSR dé un factor con flujo no asociado. Los casos de la 010 son asociados.
- **Por qué quedó fuera**: «Con ψ < φ el SSR no da un factor (009, D7)». La propietaria decidió que la 010 iba antes.
- **Depende de**: nada; lo hizo la 011.
- **Lo que ya hay**: el camino regularizado de la 011.
- **Casos/fichas que lo piden**: 019 con ψ = 0; el talud de Tschuchnigg.
- **Dónde está anotado**: `spec.md`, cabecera, D17 y «Consecuencias»; `plan.md`, «Riesgos».

<a id="p-010-03"></a>
#### 010-03. VER-SLP-07 (ACADS 5, rejilla de alturas totales)

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Giam y Donald (1989) para los valores de la rejilla; si no se consigue, cerrar SLP-07 como no construible.
- **Qué falta**: construir y medir el caso.
- **Por qué quedó fuera**: «los valores de la rejilla no están documentados en la ficha ni en el manual. No se puede construir sin Giam y Donald (1989)».
- **Depende de**: fuente (Giam y Donald 1989); caso de validación.
- **Lo que ya hay**: la rejilla con TPS e IDW (D9) y la identidad 5 (rejilla plana igual a nivel freático).
- **Casos/fichas que lo piden**: VER-SLP-07.
- **Dónde está anotado**: `spec.md`, «Las fichas releídas» y D9; `CHANGELOG_v0.0.31.md` (T0); `CHANGELOG_v0.0.34.md` (T17).

<a id="p-010-04"></a>
#### 010-04. VER-SLP-14 (Ru = 0.5), medido sin criterio

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Spencer (1969) y Baker (1980); si no llegan, dejar SLP-14 como comparación con Slip2D (Spencer 1.0170) y cerrar.
- **Qué falta**: un criterio de validación.
- **Por qué quedó fuera**: «sus dos referencias difieren un 7 % (Spencer 1969: 1.08; Baker 1980: 1.02) y no tenemos ninguna. Se mide sin criterio».
- **Depende de**: fuente (Spencer 1969; Baker 1980); decisión de la propietaria.
- **Lo que ya hay**: con H/20, [1.01953, 1.02148]; OGR Slip2D da Spencer 1.0170.
- **Casos/fichas que lo piden**: VER-SLP-14.
- **Dónde está anotado**: `spec.md`, fichas y D16; `tasks.md`, T16; `CHANGELOG_v0.0.34.md`, T16.

<a id="p-010-05"></a>
#### 010-05. VER-SLP-104 no sirve como validación

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: corregir la ficha, o buscar otro caso para PESO-SAT y AGUA-EXT.
- **Por qué quedó fuera**: «la ficha no coincide con la fuente… φ′ = 25°, no 35°… psf… 2.71 es Bishop en un círculo dado… No sirve como validación».
- **Depende de**: decisión de la propietaria (la ficha está fuera del repositorio); caso de validación.
- **Lo que ya hay**: USACE (2003), fig. 4-2, leído.
- **Casos/fichas que lo piden**: VER-SLP-104.
- **Dónde está anotado**: `spec.md`, «Las fichas releídas»; `CHANGELOG_v0.0.34.md`, T17.

<a id="p-010-06"></a>
#### 010-06. Interpoladores de Chugh y de Chugh modificado (el defecto del programa de referencia) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide y TPS e IDW bastan.
- **Qué falta**: ofrecerlos en la rejilla.
- **Por qué quedó fuera**: «ni Chugh ni Chugh modificado (sin fuente y no están en el núcleo)».
- **Depende de**: fuente (sin localizar); núcleo.
- **Lo que ya hay**: TPS (por defecto) e IDW.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D9, «Fuentes por conseguir» y la duda del interpolador.

<a id="p-010-07"></a>
#### 010-07. Succión: presión negativa sobre el nivel (u ≥ 0, `allow_suction` rechazado) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Quien quiera succión usa el método fem; u ≥ 0 es conservador.
- **Qué falta**: la succión con superficies de agua y con la rejilla.
- **Por qué quedó fuera**: «Sin la tensión efectiva no saturada (UNSAT-MEC, fase 4), una succión subiría la resistencia con χ = 1, y eso no tiene fuente».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: resuelto en parte en la spec 018, con el χ de Bishop solo en los materiales del método `fem` (018 D8). Los métodos de la 010 siguen con u ≥ 0.
- **Casos/fichas que lo piden**: UNSAT-MEC.
- **Dónde está anotado**: `spec.md`, D10 y «Fuera de alcance»; `CHANGELOG_v0.0.32.md`, T9.

<a id="p-010-08"></a>
#### 010-08. Desembalse rápido y exceso de presión por carga

- **Plan (2026-12-17)**: spec 048, desembalse rápido (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el desembalse rápido y el exceso de presión por carga en elementos finitos.
- **Por qué quedó fuera**: «están en el núcleo para equilibrio límite».
- **Depende de**: núcleo, cuyas funciones (`drawdown_levels`, `drawdown_envelopes`, `excess_pore_pressure`) son de equilibrio límite según la revisión de la 019; caso de validación.
- **Lo que ya hay**: nada en elementos finitos. No encontrado en specs posteriores: la 019 solo los cita como funciones de equilibrio límite.
- **Casos/fichas que lo piden**: VER-SLP-120 (listado en la 018 y no cerrado).
- **Dónde está anotado**: `spec.md`, «Fuera de alcance» y D3; `CHANGELOG_v0.0.32.md`, T9.

<a id="p-010-09"></a>
#### 010-09. Flujo FEM, cara de rezume, presiones del flujo en el SSR, no drenado y consolidación (resuelto en specs 017, 018 y 019)

- **Qué falta**: nada; se lista porque la 010 lo dejó fuera.
- **Por qué quedó fuera**: «fase 4, specs 017 y 018; no drenado y consolidación (spec 019)».
- **Depende de**: nada.
- **Lo que ya hay**: lo hicieron las specs 017, 018 y 019.
- **Casos/fichas que lo piden**: los de esas specs.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-010-10"></a>
#### 010-10. Lo que la apertura de un `.ogr` de Slip2D no trae (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide y D3 ya avisa de lo que no trae.
- **Qué falta**: la filtración (sus condiciones), el desembalse, B-bar, `allow_suction`, el agua transitoria, φb y el no drenado.
- **Por qué quedó fuera**: D3, «dice lo que no trae».
- **Depende de**: núcleo; los datos de Slip2D (sus condiciones van por nudo de su malla).
- **Lo que ya hay**: en parte, en la 017 D14 (el método `fem` y la propiedad hidráulica) y la 018 D16 (la retención y mv). Las condiciones por nudo, no.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D3; `tasks.md`, T9; `CHANGELOG_v0.0.32.md`, T9.

<a id="p-010-11"></a>
#### 010-11. El embalse en un lado que el nivel corta (resuelto en spec 041, v0.0.209)

- **Hecho (v0.0.209, 2027-01-02)**: el lado se parte donde el nivel lo corta y se integra exacto, también curvo, en axisimetría y cortado por XFEM (D2). La aproximación era peor de lo anotado: un lado con el punto medio seco no cargaba nada. Ningún caso se mueve.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: una integración exacta.
- **Por qué quedó fuera**: «Un lado que el nivel corta lleva la presión de sus extremos, una aproximación que la malla afina».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: la aproximación por los extremos.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.32.md`, T6.

<a id="p-010-12"></a>
#### 010-12. La curva F–L/H del ej. 5 de Griffiths y Lane (1999), sin referencia

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Morgenstern (1963) para ver qué γ/γw usa su 1.85; si no se consigue o no casa, cerrar como curva medida sin referencia.
- **Qué falta**: el 1.85 de Morgenstern como valor esperado.
- **Por qué quedó fuera**: «G&L no dan γ/γw, así que el 1.85 de Morgenstern no se puede usar como referencia».
- **Depende de**: fuente (Morgenstern 1963).
- **Lo que ya hay**: la curva medida (mínimo de 1.32 entre L/H = 0.6 y 0.8).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D16; `CHANGELOG_v0.0.31.md` y `CHANGELOG_v0.0.34.md`, T16.

<a id="p-010-13"></a>
#### 010-13. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Pedir a la UPCT solo las que desbloquean casos: Giam y Donald, Spencer, Baker, Morgenstern, Leshchinsky y Han, Borges y Cardoso. Las de interpoladores, cerrar. Duplica 010-01/03/04/12.
- **Qué falta**: Arai y Tagyo (1985); Spencer (1969); Baker (1980); Giam y Donald (1989); Morgenstern (1963); Bishop y Morgenstern (1960) en original; Shepard (1968); Harder y Desmarais (1972); Duchon (1976); Franke (1985); Borges y Cardoso (2002); Leshchinsky y Han (2004). Chugh: sin fuente localizada.
- **Por qué quedó fuera**: «ninguna bloquea con las decisiones de abajo».
- **Depende de**: fuente.
- **Lo que ya hay**: Zienkiewicz y Taylor (2000); Davis y Selvadurai (2002); Griffiths y Lane (1999); Duncan, Wright y Brandon (2014); USACE (2003).
- **Casos/fichas que lo piden**: SLP-12, SLP-14, SLP-07, SLP-24, SLP-48.
- **Dónde está anotado**: `spec.md`, «No conseguidas» y «Fuentes por conseguir».

<a id="p-010-14"></a>
#### 010-14. Criterios de finalización sin marcar (resuelto en spec 039, v0.0.198)

- **Hecho (v0.0.198, 2026-12-31)**: los cinco, marcados con su evidencia al lado: la tabla de los RF de `CHANGELOG_v0.0.34.md`, los casos 022 y 023 y sus tests. La spec no se reabre.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: marcar los cinco `[ ]`, aunque la spec está cerrada.
- **Por qué quedó fuera**: no se dice.
- **Depende de**: decisión de la propietaria (documental).
- **Lo que ya hay**: los RF uno a uno, en `CHANGELOG_v0.0.34.md`, T17.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Criterios de finalización».

<a id="p-010-15"></a>
#### 010-15. Petición a OGR-Core de la capa del agua sin proyecto (resuelto)

- **Qué falta**: nada.
- **Por qué quedó fuera**: D2.
- **Depende de**: núcleo; llegó en OGR-Core v0.2.23 (`water_rules`).
- **Lo que ya hay**: fijada en la T4.
- **Casos/fichas que lo piden**: SLP-12 (el caso 005 de Slip2D).
- **Dónde está anotado**: `pedido_ogr_core_agua.md`; `tasks.md`, T4.

### Spec 011 — rendimiento y robustez del bucle global (v0.0.29, v0.0.35 a v0.0.39)

<a id="p-011-01"></a>
#### 011-01. Retorno al vértice con viscosidad, y retornos con más superficies activas que sin ella

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Rosati y Valoroso (2004) y Simo, Kennedy y Govindjee (1988); luego programar los retornos en mohr_coulomb.rs. Fallo conocido (el camino se para). Misma raíz que 011-02.
- **Qué falta**: el retorno al vértice con viscosidad (ψ = 0) y los retornos que activan los tres planos de Mohr-Coulomb, o cuatro superficies en la esquina del corte. Hoy se rechazan y el camino se para. En el talud de Tschuchnigg el factor sigue dependiendo de la malla (1.58, 1.50 y 1.25).
- **Por qué quedó fuera**: D16, «El vértice con ψ = 0 sigue rechazado»; los trials con más superficies «Ninguno tiene fuente, y no se programan».
- **Depende de**: fuente (Rosati y Valoroso 2004; Simo, Kennedy y Govindjee 1988); Rust (`mohr_coulomb.rs`) además de la referencia.
- **Lo que ya hay**: el plano principal y las aristas, con un término por mecanismo sin fuente.
- **Casos/fichas que lo piden**: el talud de Tschuchnigg (spec 009); C5 del estudio de la G1.
- **Dónde está anotado**: `spec/completed/011-rendimiento-bucle-global/spec.md`, cabecera y D16; `CHANGELOG_v0.0.35.md` (E1, hallazgo); `CHANGELOG_v0.0.39.md` (I2); `docs/motor/convergencia.md`, «Lo que el estudio no pudo cerrar».

<a id="p-011-02"></a>
#### 011-02. El término viscoso de las aristas y de los planos de Rankine, programado sin fuente

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Rosati y Valoroso (2004), Simo et al. (1988), Zienkiewicz y Cormeau (1974); si no llegan, dejarlo como regla propia apoyada en de Souza Neto ecs. 16.91–16.92. Raíz de 011-01/03.
- **Qué falta**: una fuente para Mohr-Coulomb con varias superficies.
- **Por qué quedó fuera**: «Sin fuente para Mohr-Coulomb… el único análogo es de Souza Neto, ecs. 16.91–16.92».
- **Depende de**: fuente. Por conseguir, en el orden de la spec: Rosati y Valoroso (2004), Simo et al. (1988), Zienkiewicz, Humpheson y Lewis (1975), Zienkiewicz y Cormeau (1974), Smith y Griffiths (cap. 6). Van Langen y Vermeer (1990) y Krabbenhoft et al. (2012) «ya no hacen falta».
- **Lo que ya hay**: Hageman et al. (2021); Duretz et al. (2019); de Souza Neto (2008); Vermeer y de Borst (1984).
- **Casos/fichas que lo piden**: RF-15.
- **Dónde está anotado**: `spec.md`, «Las fuentes, comprobadas», «Por conseguir», D16 y D18; `plan.md`, «Riesgos».

<a id="p-011-03"></a>
#### 011-03. La relajación a carga constante, sin la fuente del método (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Basta la identidad de cierre (D18); Zienkiewicz y Cormeau (1974) solo se buscaría junto con 011-02.
- **Qué falta**: leer la fuente primaria del método.
- **Por qué quedó fuera**: «Nadie lo enuncia en prosa. La fuente primaria, Zienkiewicz y Cormeau (1974), no está». Se sustituyó por la identidad de cierre (D18).
- **Depende de**: fuente (Zienkiewicz y Cormeau 1974).
- **Lo que ya hay**: Griffiths y Lane (1999), Crisfield (1991) y Farnsworth (2015).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, tabla de fuentes y D18.

<a id="p-011-04"></a>
#### 011-04. El desvío de la relajación (hallazgo de la E4) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Limitación aceptada por la propietaria al corregir D18–D20; κ = 1.25 ya es el de menos desvío.
- **Qué falta**: nada que programar. Es una limitación aceptada: un punto que cambia de región al relajar acaba en otro estado admisible, no en el retorno sin viscosidad (hasta el 47 % de la corrección, con η̄ = 2G y corte).
- **Por qué quedó fuera**: es cómo es el método; «El desvío crece con η̄ y tiende a cero con η̄ → 0».
- **Depende de**: nada; la propietaria lo aprobó al corregir D18 a D20.
- **Lo que ya hay**: κ = 1.25, el de menos desvío.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D18, D19 y D20 (corregidas el 2026-12-07); `CHANGELOG_v0.0.35.md`, E4.

<a id="p-011-05"></a>
#### 011-05. Hoek-Brown y los materiales con caída frágil, sin camino regularizado (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide y el rechazo (E3) avisa; cerrar salvo que aparezca fuente viscosa de HB.
- **Qué falta**: el camino regularizado en esas dos leyes. Hoek-Brown con su m_g = 0 por defecto lo necesitaría.
- **Por qué quedó fuera**: «HB devuelve por Newton sin fuente viscosa… La caída frágil tiene su propio bucle (D5 bis), y mezclarlo con la relajación no tiene fuente ni caso».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: el rechazo, con su mensaje (E3).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D15.

<a id="p-011-06"></a>
#### 011-06. La meseta de colapso con flujo asociado

- **Plan (2026-12-17)**: spec 044, longitud de arco y meseta de colapso (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que converjan el 013 (Tresca) con h = 0.125 m y la última fase del 009 (64 δe).
- **Por qué quedó fuera**: es flujo asociado (RF-12) y no hay remedio con fuente; Clausen (2007, cap. 8) dice que «requires further work». Queda «para una spec propia si aparece una fuente».
- **Depende de**: fuente.
- **Lo que ya hay**: con los ajustes del programa llegan el 014 con 0.125 m y el 013 con 0.25 m (con 8 particiones).
- **Casos/fichas que lo piden**: los casos 008, 009, 013 y 014.
- **Dónde está anotado**: `spec.md`, D26 y «La meseta con flujo asociado»; `tasks.md`, G5; `CHANGELOG_v0.0.37.md`, G5; `docs/motor/convergencia.md`.

<a id="p-011-07"></a>
#### 011-07. La malla del caso 013, como opción (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Cumple con 0.5 m (+1.884 %) y cambiar la malla es cambiar el caso; dejar la opción anotada.
- **Qué falta**: decidir si el caso pasa a la malla de 0.25 m.
- **Por qué quedó fuera**: «cambiar la malla de un caso es cambiar el caso, regla 9: lo decide la propietaria… No se toca el caso: se anota como opción». Hoy cumple con 0.5 m, a +1.884 % frente al 2 %.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: con 0.25 m y 8 particiones, +1.096 %.
- **Casos/fichas que lo piden**: el caso 013 (VER-STR-05).
- **Dónde está anotado**: `CHANGELOG_v0.0.37.md`, G5; `tasks.md`, G5.

<a id="p-011-08"></a>
#### 011-08. El tope de relajaciones en el SSR y su coste (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Mantener 1000 (Griffiths y Lane), pues un tope menor cambia el criterio; el coste se dice con el resultado.
- **Qué falta**: decidir el tope. El camino regularizado cuesta hasta 24 veces más (019 con H/40: 2 h 20 min); en el 017 con ψ = 0 tarda 10 veces más sin cambiar el factor.
- **Por qué quedó fuera**: «Para la propietaria: dejarlo como está (el tope de Griffiths y Lane), o un tope menor… No se cambia sin su decisión».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: N_r = 1000, que se dice con el resultado.
- **Casos/fichas que lo piden**: 019 con ψ = 0.
- **Dónde está anotado**: `CHANGELOG_v0.0.39.md`, «Lo que se encontró».

<a id="p-011-09"></a>
#### 011-09. Las pruebas del 019 con H/40 que fallan, sin diagnosticar (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: diagnosticado (D16): no era el vértice, que ya tiene rigidez y no cambia el final. Las dos pruebas se paran al 45 % de la carga por la búsqueda lineal, y el camino regularizado no relaja en sus 1000 incrementos; ningún punto se niega. En 1.35156 la sobretensión aún baja (puede ser el tope de relajaciones); en 1.35938 sube.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: saber por qué fallan las pruebas de 1.35156 y 1.35938.
- **Por qué quedó fuera**: «no se ha diagnosticado. Cada una costaría más de una hora en un proceso».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: con H/40, [1.34961, 1.35156].
- **Casos/fichas que lo piden**: el caso 019.
- **Dónde está anotado**: `CHANGELOG_v0.0.39.md`.

<a id="p-011-10"></a>
#### 011-10. Un resultado único con ψ < φ, y otros modelos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance; la dependencia de la malla con ψ < φ ya se dice con el resultado.
- **Qué falta**: un resultado con ψ < φ que no dependa de la malla. Pide Cosserat, un modelo no local o endurecimiento por encima del crítico. También quedan fuera la resistencia reducida de Davis, la viscosidad como propiedad física (fluencia) y la longitud de arco.
- **Por qué quedó fuera**: «pide cambiar el modelo… y eso es otra spec»; la longitud de arco, «fuera desde la spec 007 (D5)».
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: Sysala et al. (2021) y Dhauri (2025), leídas.
- **Casos/fichas que lo piden**: el talud de Tschuchnigg.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-011-11"></a>
#### 011-11. Lo que el solver no adoptó (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Con D6–D10 (≤14 % de ganancia, cambia el criterio); reabrir si un perfil nuevo lo pide.
- **Qué falta**:
  - el bucle a Rust (RF-6);
  - el Newton modificado (reutilizar la factorización);
  - el paralelismo con hilos o `rayon` (RF-5): los hilos no cambian bits pero van más lentos, y se queda un hilo por proceso;
  - Cholesky para la tangente simétrica;
  - los solvers iterativos, GPU, PARDISO o MKL.
- **Por qué quedó fuera**:
  - D9: «No ahora: según el perfil gana como mucho un 14 %»;
  - D10: «No ahora: cambia las iteraciones… sería un cambio del criterio»;
  - D8: un hilo por proceso;
  - D6: Cholesky solo si la LU no llegaba al umbral, y llegó;
  - los solvers iterativos y los demás, «excluidos por licencia».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: `faer`, ×2.5 frente a SuperLU.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D6, D8, D9, D10 y «Fuera de alcance»; `CHANGELOG_v0.0.29.md`.

<a id="p-011-12"></a>
#### 011-12. El Mohr-Coulomb de Rust se cae con un NaN (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: un número que no es finito se rechaza con su motivo, igual en las tres variantes (D9).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que dé un error en lugar de caerse (`unwrap` de `partial_cmp`, `mohr_coulomb.rs:621`).
- **Por qué quedó fuera**: «es anterior a esta spec y queda anotado». Se rodeó tratando una solución no finita de `faer` como tangente singular.
- **Depende de**: Rust.
- **Lo que ya hay**: el rodeo en `solve_stage`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.29.md`, B2, «Lo que se encontró».

<a id="p-011-13"></a>
#### 011-13. La memoria del SSR en muchos procesos (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: medido (D14): un incremento de la zapata circular ocupa 0,5 GB por proceso con 4000 T6 y 0,9 GB con los 7696 del caso 010. El conjunto de procesos mide el pico del primer ensayo y se recorta con `workers_for_memory`: con 11 GB libres pasa de 32 procesos a 9. No hace falta pedir nada al núcleo.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que un SSR de malla fina en muchos procesos no se quede sin memoria (cada proceso tiene su factorización).
- **Por qué quedó fuera**: el caso 010 se cayó «memory allocation… failed» con el banco y la suite a la vez; «Queda anotado para el SSR en muchos procesos de una malla fina».
- **Depende de**: plataforma/CI; nada (solo tiempo).
- **Lo que ya hay**: `workers_for_memory` del núcleo v0.2.22.
- **Casos/fichas que lo piden**: el caso 010.
- **Dónde está anotado**: `CHANGELOG_v0.0.29.md`.

<a id="p-011-14"></a>
#### 011-14. El estado de las filas de `00_INDICE.md` (resuelto en spec 039, v0.0.198)

- **Hecho (v0.0.198, 2026-12-31)**: con el OK de la propietaria, el estado está escrito en el índice y en las 65 fichas: 50 VALIDADO, 12 CON DIFERENCIAS y 3 EN CURSO; las otras 209 siguen en PENDIENTE.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: pasar las filas de PENDIENTE a VALIDADO o CON DIFERENCIAS (14 fichas con «Resultados comparados»).
- **Por qué quedó fuera**: «es un juicio de cada ficha, y queda para la propietaria».
- **Depende de**: decisión de la propietaria (fuera del repositorio).
- **Lo que ya hay**: las fichas con su «Seguimiento».
- **Casos/fichas que lo piden**: las 14 fichas.
- **Dónde está anotado**: `tasks.md`, I3; `CHANGELOG_v0.0.39.md`, I3.

<a id="p-011-15"></a>
#### 011-15. El rendimiento del flujo del núcleo y del mallador

- **Medido por OGR-Core (v0.2.42)**: resolver el sistema es del 11 % al 19 % del tiempo del flujo, así que `faer` ahorraría como mucho esa parte; el mallador crece en proporción a la malla y no tiene un punto que arreglar. No cambió nada. Cerrarla es decisión de la propietaria.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: medir si el solver de filtración del núcleo ganaría con `faer`, y el rendimiento del mallador.
- **Por qué quedó fuera**: «eso se pide a OGR-Core, no se toca»; los dos, en «Fuera de alcance».
- **Depende de**: núcleo.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Antes de abrirla» y «Fuera de alcance».

<a id="p-011-16"></a>
#### 011-16. Una variante del caso 002 con 16 × 64 por el camino regularizado (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La alternativa de D20 no se eligió; RF-10 ya está en la suite (test_nonassociated_v0016).
- **Qué falta**: añadirla al `esperado.json` del 002.
- **Por qué quedó fuera**: era la alternativa de D20, «decisión de la propietaria»; no se eligió, y RF-10 va en la suite.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: RF-10 en `test_nonassociated_v0016`.
- **Casos/fichas que lo piden**: el caso 002.
- **Dónde está anotado**: `spec.md`, D20, columna «Alternativas».

### Spec 012 — fases de construcción (v0.0.40 a v0.0.44)

<a id="p-012-01"></a>
#### 012-01. Propiedades de un material por fase (RF-4) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Decidido fuera en D4: lo cubre D3 (un material tratado por fase) y ningún caso lo pide.
- **Qué falta**: factores o valores de las propiedades de un material por fase.
- **Por qué quedó fuera**: D4, «Fuera. Se cubren con D3: un material "tratado" asignado desde la fase… La rejilla de factores… no se llegó a observar con varias fases (S06)».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: un material por elemento y por fase (D3).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec/completed/012-fases-de-construccion/spec.md`, D4, RF-4 y duda 5.

<a id="p-012-02"></a>
#### 012-02. Instalación y retirada de soportes (RF-7 y RF-8) (resuelto en specs 013 a 016)

- **Qué falta**: nada con carácter general. Las juntas no se retiran (015 D7) y la interfaz y el pilote tampoco (016 D9).
- **Por qué quedó fuera**: D5, «A cada spec de soporte (013–016)».
- **Depende de**: nada.
- **Lo que ya hay**: 013 D9, 014 D8, 015 D7 y 016 D9.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D5; `CHANGELOG_v0.0.43.md`.

<a id="p-012-03"></a>
#### 012-03. La identidad de P20 (resuelto en spec 013, T4)

- **Qué falta**: nada; la mitad de los esfuerzos del revestimiento con la mitad de la fuerza retenida.
- **Por qué quedó fuera**: «espera a la 013, que tiene el revestimiento».
- **Depende de**: nada.
- **Lo que ya hay**: la identidad, en la T4 de la 013.
- **Casos/fichas que lo piden**: la variante de VER-STR-07.
- **Dónde está anotado**: `CHANGELOG_v0.0.43.md`, «Lo que queda dicho y sin hacer».

<a id="p-012-04"></a>
#### 012-04. El informe de un modelo con superficies de agua salía con `TypeError` (resuelto en v0.0.44)

- **Qué falta**: nada.
- **Por qué quedó fuera**: regla 6, a la espera del OK de la propietaria.
- **Depende de**: nada.
- **Lo que ya hay**: la corrección de la v0.0.44.
- **Casos/fichas que lo piden**: el caso 023.
- **Dónde está anotado**: `CHANGELOG_v0.0.41.md`, `CHANGELOG_v0.0.43.md` y `CHANGELOG_v0.0.44.md`.

<a id="p-012-05"></a>
#### 012-05. Fuentes de las fases (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Pedir Potts y Zdravković (1999) y Panet (1995); si no llegan, cerrar con D2 (el equilibrio) dicho con el resultado; el caso 024 ya cumple.
- **Qué falta**: una fuente para el estado con que entra un elemento (relleno) y para la relajación como representación del frente en 2D.
- **Por qué quedó fuera**: «ninguna fuente para el estado con que entra un elemento… Potts y Zdravković (1999)… no está»; D2 se apoya en el equilibrio.
- **Depende de**: fuente (Potts y Zdravković 1999; Panet 1995; AFTES 1993).
- **Lo que ya hay**: Alcoverro (2009), Hoek y Brown (1980), Clausen (2007) y Salençon (1969).
- **Casos/fichas que lo piden**: el caso 024.
- **Dónde está anotado**: `spec.md`, «No conseguidas» y «Fuentes por conseguir».

<a id="p-012-06"></a>
#### 012-06. Casos con fases que piden otras specs (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No y cerrar; EXC-01 (026 D24), XFM-16 (031) y SEE-02 (sin referencia) ya están descartados. Duplica 013-08 y 014-04.
- **Qué falta**: VER-JNT-21 (comparación con otro programa); EJ-EXC-01 (fuera también en la 026, D24: referencia de campo con parámetros incompletos); VER-XFM-16 (fuera en la 031); EJ-SEE-02 (sin referencia). Ningún caso del índice pide relleno, reactivación ni cambio de material.
- **Por qué quedó fuera**: «que esta no cierra».
- **Depende de**: caso de validación.
- **Lo que ya hay**: el caso 024 y las identidades.
- **Casos/fichas que lo piden**: los de «Qué falta».
- **Dónde está anotado**: `spec.md`, «Validación numérica».

<a id="p-012-07"></a>
#### 012-07. Una mutación sin escribir (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: escrita: renombrar un material de la tabla de una asignación no cambia la huella (D13).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: la mutación «el cambio de los ids por su lugar en la huella de `materials`».
- **Por qué quedó fuera**: «ningún test renombra un material de una tabla».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: las otras 16 de 16 mutaciones.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `tasks.md`, T11.

<a id="p-012-08"></a>
#### 012-08. Un elemento que entra en plástico con σ = 0 y c = 0 no tiene rigidez a cortante (resuelto en spec 038, v0.0.184)

- **Hecho (v0.0.184, 2026-12-29)**: el vértice tiene rigidez para iterar, con cualquier dilatancia (D2, D3).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: resolverlo. Es el mismo fallo de c = 0 que encontró la 016 (ver 016-01).
- **Por qué quedó fuera**: «Es física, no del motor; las identidades del relleno son elásticas».
- **Depende de**: Rust (la ley de Mohr-Coulomb); decisión de la propietaria.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `plan.md`, «Riesgos».

<a id="p-012-09"></a>
#### 012-09. Lo que la 012 dejó fuera y otras specs hicieron (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Registro histórico: lo hicieron 009, 010/017, 013–016, 019 y 028 (fases dinámicas, D4).
- **Qué falta**: nada, salvo lo que se indica:
  - los elementos estructurales: specs 013 a 016;
  - el agua por fase: specs 010 y 017;
  - el tiempo y la consolidación: spec 019;
  - el SSR por fase: spec 009;
  - las fases dinámicas: fase 7, spec 028, que no comprobé.
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: nada.
- **Lo que ya hay**: lo de esas specs.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

### Spec 013 — revestimientos (v0.0.45 a v0.0.48)

<a id="p-013-01"></a>
#### 013-01. Vigas en axisimetría

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Zingoni (1997) para la lámina de revolución y construir VER-STR-10; si no llega, cerrar con el rechazo.
- **Qué falta**: la lámina de revolución, con su esfuerzo circunferencial.
- **Por qué quedó fuera**: D12, «el motor rechaza vigas en axisimetría… Sin fuente (Zingoni no está) y sin caso de la fase».
- **Depende de**: fuente (Zingoni 1997); caso de validación.
- **Lo que ya hay**: el rechazo.
- **Casos/fichas que lo piden**: VER-STR-10.
- **Dónde está anotado**: `spec/completed/013-revestimientos/spec.md`, D12 y dudas 7 y 8.

<a id="p-013-02"></a>
#### 013-02. Tipos y opciones de revestimiento fuera (RF-10) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso los pide y dos no tienen fuente.
- **Qué falta**: pretensado, holgura de deslizamiento, propiedades por fase, hormigón armado y cercha de cable.
- **Por qué quedó fuera**: D8, «Ningún caso de la fase pide los otros». Además, «Hormigón armado y holgura de deslizamiento: sin fuente en el catálogo».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: el peso propio; el geosintético (resuelto en la 016, D5).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D8, RF-10 y duda 6.

<a id="p-013-03"></a>
#### 013-03. Sin residual en las capas; cortante elástico (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide y Owen y Hinton (1980) falta.
- **Qué falta**: la residual de las capas que RF-4 pedía, y la plastificación por cortante.
- **Por qué quedó fuera**: D6, «Sin residual… La caída a residual no tiene caso que la pida y es un problema frágil (spec 008)»; «El cortante, elástico».
- **Depende de**: fuente (Owen y Hinton 1980/1986, sin conseguir); caso de validación.
- **Lo que ya hay**: las capas perfectamente plásticas.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D6 y RF-4; «Fuentes por conseguir».

<a id="p-013-04"></a>
#### 013-04. El momento del caso 025 es solo informativo

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: comprobar la hipótesis de por qué M no se acerca a la fuente (−12.6 % de max|M|). La ec. (A.24b) de la fuente usaría la curvatura (u″ + u)/R² sin la parte de la extensión del anillo.
- **Por qué quedó fuera**: «hipótesis, sin comprobar». **Decidido**: el caso valida N y la cara traccionada, y M es una comparación informativa.
- **Depende de**: fuente (Einstein y Schwartz 1979; Flügge 1966); decisión de la propietaria (ya tomada).
- **Lo que ya hay**: Schwartz y Einstein (1980); el programa de referencia da −12.7 %.
- **Casos/fichas que lo piden**: el caso 025 (VER-STR-07).
- **Dónde está anotado**: `spec.md`, cabecera; `tasks.md`, T15; `CHANGELOG_v0.0.45.md` y `CHANGELOG_v0.0.48.md`.

<a id="p-013-05"></a>
#### 013-05. El contacto deslizante y los elementos infinitos para STR-07 (resuelto en spec 016, caso 035)

- **Qué falta**: nada.
- **Por qué quedó fuera**: D4, «El deslizante pide la interfaz (016)».
- **Depende de**: nada.
- **Lo que ya hay**: el caso 035.
- **Casos/fichas que lo piden**: VER-STR-07.
- **Dónde está anotado**: `spec.md`, D4 y «Fuera de alcance».

<a id="p-013-06"></a>
#### 013-06. El suelo de redondeo con vigas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Limitación dicha en docs/motor/vigas.md; los casos 025 y 026 ya van a 1e-8.
- **Qué falta**: nada que hacer; es una limitación dicha. La tolerancia de fase de 1e-10 no se alcanza con vigas, y los casos 025 y 026 pasaron a 1e-8 antes de medir.
- **Por qué quedó fuera**: regla 6.
- **Depende de**: nada.
- **Lo que ya hay**: la nota en `docs/motor/vigas.md`.
- **Casos/fichas que lo piden**: los casos 025 y 026.
- **Dónde está anotado**: `CHANGELOG_v0.0.45.md`; `tasks.md`, T5.

<a id="p-013-07"></a>
#### 013-07. El coste de las capas en Python y la rama de Rust (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: medido (D14): en el túnel del caso 025 con el revestimiento plastificable, 100 capas cuestan 0,41 s de 0,81 y 10 capas, 0,13 de 0,50. No pide una rama de Rust.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: medir el coste de las 100 capas por punto. El plan decía «se mide en la T6» y no consta medido. Si el coste lo pidiera, la rama corta de Rust.
- **Por qué quedó fuera**: D11, «Si el coste lo pidiera, se mediría y se propondría la rama corta».
- **Depende de**: Rust.
- **Lo que ya hay**: las capas en la referencia, para las dos variantes.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D11; `plan.md`, «Riesgos».

<a id="p-013-08"></a>
#### 013-08. Casos que piden vigas y son de otras specs (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Cada caso está en su spec: STR-11 fuera (016), DYN-03 en la 028, THM-16 caso 079 (030), XFM-16 (031), EXC-01 (026 D24), CON-02 (019). Comprobar que DYN-04/15 tienen entrada de la 028.
- **Qué falta**:
  - VER-STR-11: comparación con otro programa; necesita Drucker-Prager; la 016 lo deja fuera;
  - VER-DYN-03, -04 y -15, y VER-THM-16: fase 7;
  - VER-XFM-16: fuera en la 031;
  - EJ-EXC-01: fuera en la 026, D24;
  - EJ-SEE-02: sin referencia;
  - VER-CON-02: la cubre la 019 (placa de Mandel, 019 D13).
- **Por qué quedó fuera**: «son de otras fases».
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada en esta spec.
- **Casos/fichas que lo piden**: los de «Qué falta».
- **Dónde está anotado**: `spec.md`, «Validación numérica».

<a id="p-013-09"></a>
#### 013-09. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Pedir Zingoni (1997) (STR-10); Flügge (1966) solo para 013-04. Owen y Hinton y Zienkiewicz-Taylor vol. 2, cerrar si 013-03 se cierra. Duplica 013-01/03/04.
- **Qué falta**: Owen y Hinton (1980/1986); Zingoni (1997); Flügge (1966); Zienkiewicz y Taylor, vol. 2. Carranza-Torres (2004) es una nota no publicada y no se cita.
- **Por qué quedó fuera**: «ninguna bloquea».
- **Depende de**: fuente.
- **Lo que ya hay**: Crisfield (1991); de Souza Neto (2008); Schwartz y Einstein (1980).
- **Casos/fichas que lo piden**: STR-07 y STR-10.
- **Dónde está anotado**: `spec.md`, «No conseguidas» y «Fuentes por conseguir».

### Spec 014 — bulones (v0.0.49 a v0.0.52)

<a id="p-014-01"></a>
#### 014-01. El cable de cordón simple (RF-4) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide y los cuatro tipos bastan.
- **Qué falta**: el tipo de bulón de cable.
- **Por qué quedó fuera**: D1, «sin formulación en el manual ni sus fuentes… pide la ley de Moosavi (1997), que no está».
- **Depende de**: fuente (Moosavi 1997, tesis).
- **Lo que ya hay**: cuatro tipos (anclado, adherido, con interfaz y anclaje).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec/completed/014-bulones/spec.md`, D1, RF-4 y duda 3.

<a id="p-014-02"></a>
#### 014-02. Bulones en axisimetría (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Rechazo decidido en D12 (sería otro elemento, un anillo) y ningún caso lo pide.
- **Qué falta**: bulones en axisimetría (serían anillos).
- **Por qué quedó fuera**: D12, «Un bulón en axisimetría sería un anillo: otro elemento, sin caso».
- **Depende de**: caso de validación.
- **Lo que ya hay**: el rechazo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D12.

<a id="p-014-03"></a>
#### 014-03. Clavos en el SSR

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Pedir Pockoski y Duncan (2000) para VER-SLP-99; si no llega, cerrar (es una comparación y el clavo ya entra sin reducir).
- **Qué falta**: el caso VER-SLP-99. No encontrado resuelto: la spec 020 dice que los clavos «son soporte de la fase 3».
- **Por qué quedó fuera**: D10, «VER-SLP-99 (SSR, comparación) es de la 020».
- **Depende de**: fuente (Pockoski y Duncan 2000); caso de validación.
- **Lo que ya hay**: el clavo es el bulón con interfaz; en el SSR entra sin reducir.
- **Casos/fichas que lo piden**: VER-SLP-99.
- **Dónde está anotado**: `spec.md`, D10 y «Consecuencias» (spec 020).

<a id="p-014-04"></a>
#### 014-04. Puntales y forjados de EJ-EXC-01 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: EJ-EXC-01 fuera en la 026 D24 (referencia de campo incompleta); el puntal ya es el anclado. Duplica 012-06 y 013-08.
- **Qué falta**: el caso EJ-EXC-01 y decidir si los forjados son apoyos, vigas o puntales (duda 6).
- **Por qué quedó fuera**: D10, «EJ-EXC-01 (no drenado) es de la fase 5». La 026 también lo deja fuera (D24).
- **Depende de**: caso de validación (referencia de campo).
- **Lo que ya hay**: el puntal es el anclado.
- **Casos/fichas que lo piden**: EJ-EXC-01.
- **Dónde está anotado**: `spec.md`, D10 y duda 6.

<a id="p-014-05"></a>
#### 014-05. La interacción bulón-junta (Dight 1982) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Aplazado ya en 015 y 031, ningún caso lo pide y falta la fuente.
- **Qué falta**: la resistencia de pasador de un bulón que cruza una junta. Sigue aplazado en la 015 (D1) y en la 031 («el bulón-junta sigue aplazado desde la 015»).
- **Por qué quedó fuera**: «spec 015».
- **Depende de**: fuente (Dight 1982; Grasselli 2005); caso de validación.
- **Lo que ya hay**: los cruces de `model/bolts.path`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance» y «Consecuencias».

<a id="p-014-06"></a>
#### 014-06. VER-STR-21, solo comparación (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Aceptado por la propietaria como comparación; aun con Carranza-Torres el motivo sigue (carga puntual en 2D no converge a la repartida).
- **Qué falta**: validar STR-21. El caso 029 queda como comparación, y su banda escrita antes de medir no se cumplió (aceptado por la propietaria).
- **Por qué quedó fuera**: un bulón atado en un punto es una carga puntual en 2D, y la solución discreta no converge a la repartida. Además, «Carranza-Torres (2002/2009) no se ha podido conseguir».
- **Depende de**: fuente (Carranza-Torres 2002/2009).
- **Lo que ya hay**: la solución deducida aquí, con tres erratas del manual corregidas (`comprobaciones/carranza_torres.py`).
- **Casos/fichas que lo piden**: el caso 029 (VER-STR-21).
- **Dónde está anotado**: `spec.md`, cabecera y D15; `CHANGELOG_v0.0.52.md`.

<a id="p-014-07"></a>
#### 014-07. Sin residual en la interfaz; acero sin límite a compresión (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente ni caso que lo pida.
- **Qué falta**: la residual de la adherencia y un límite del acero a compresión.
- **Por qué quedó fuera**: D3, «la caída de la adherencia no tiene ni fuente ni caso»; D4, «A compresión, elástica sin límite».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: la interfaz perfectamente plástica en ±q_max.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D3 y D4.

<a id="p-014-08"></a>
#### 014-08. Un patrón de soportes común sobre polilíneas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No hasta que Slip2D lo pida.
- **Qué falta**: compartir con Slip2D el patrón sobre polilíneas.
- **Por qué quedó fuera**: «si más adelante los dos programas compartieran un patrón sobre polilíneas, sería una petición a OGR-Core con este código como evidencia».
- **Depende de**: núcleo; decisión de la propietaria.
- **Lo que ya hay**: el patrón de este programa (D7).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «El núcleo y OGR Slip2D».

<a id="p-014-09"></a>
#### 014-09. Fuentes no conseguidas y lo que quedó fuera (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Pedir solo Pockoski y Duncan (2000) (SLP-99) y Carranza-Torres si hiciera falta; las demás sin caso, cerrar. Duplica 014-01/03/05/06.
- **Qué falta**: Farmer (1975); Hyett et al. (1995, 1996); Moosavi (1997); Cook, Malkus y Plesha (la edición no casa); Pockoski y Duncan (2000); Dight (1982); la tesis de los Split Set (sin autor). También quedan fuera el bulón helicoidal y las fuerzas de equilibrio límite del núcleo.
- **Por qué quedó fuera**: «ninguna bloquea»; «Fuera de alcance».
- **Depende de**: fuente.
- **Lo que ya hay**: Crisfield (1991), Zienkiewicz y Taylor (2000), de Souza Neto (2008) y las soluciones cerradas deducidas aquí.
- **Casos/fichas que lo piden**: STR-12, STR-20 y STR-21.
- **Dónde está anotado**: `spec.md`, «No conseguidas», «Fuentes por conseguir» y «Fuera de alcance».

### Spec 015 — juntas (v0.0.53 a v0.0.57)

<a id="p-015-01"></a>
#### 015-01. La ley hiperbólica (RF-4) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Pedir Esterhuizen, Filz y Duncan (2001); si no llega, cerrar (JNT-22 es experimental).
- **Qué falta**: el criterio hiperbólico de las juntas. La 025 también lo excluye.
- **Por qué quedó fuera**: D1, «Esterhuizen et al. 2001, sin conseguir; JNT-22 es experimental».
- **Depende de**: fuente (Esterhuizen, Filz y Duncan 2001); caso de validación.
- **Lo que ya hay**: la ley elástica, Mohr-Coulomb y Barton-Bandis.
- **Casos/fichas que lo piden**: VER-JNT-22.
- **Dónde está anotado**: `spec/completed/015-juntas/spec.md`, D1 y D16; `tasks.md`, T20 (RF-4).

<a id="p-015-02"></a>
#### 015-02. La dilatancia con límite o direccional (RF-5) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar fuente de la dilatancia con límite (p. ej. en JCZ o Barton); si no aparece, cerrar con ψ constante (JNT-23 no da los datos).
- **Qué falta**: la dilatancia con límite de desplazamiento o con dmín y dmáx.
- **Por qué quedó fuera**: D1, «sin fuente: ni la ficha de JNT-23 la da».
- **Depende de**: fuente.
- **Lo que ya hay**: ψ constante (D6).
- **Casos/fichas que lo piden**: VER-JNT-23 la describe.
- **Dónde está anotado**: `spec.md`, D1 y duda 1; `tasks.md`, T20.

<a id="p-015-03"></a>
#### 015-03. La rigidez normal no lineal de Bandis (resuelto en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: el cierre máximo de Bandis en la propiedad de junta (D16), contra JCZ (2007), ecs. 12.18 a 12.20.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: la rigidez normal que depende de la tensión.
- **Por qué quedó fuera**: D1 y duda 10, «solo resistencia».
- **Depende de**: fuente (Bandis, Lumsden y Barton 1983; sus ecuaciones están en JCZ, ecs. 12.18 a 12.20).
- **Lo que ya hay**: Barton-Bandis como resistencia.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D1 y duda 10.

<a id="p-015-04"></a>
#### 015-04. Las redes estadísticas (RF-9) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Baecher, Lanney y Einstein 1978 y Dershowitz 1985 (Veneziano); luego pedir a OGR-Core distribuciones de orientación. Si no se consiguen.
- **Qué falta**: las redes estadísticas (Baecher, Veneziano, Voronoi y las cruzadas), con su semilla.
- **Por qué quedó fuera**: D1, «sin fuentes, a una spec propia»; «Spec nueva (sin número aún)».
- **Depende de**: fuente (Baecher, Lanney y Einstein 1978; Dershowitz 1985; Veneziano); núcleo (`ogr_core.statistics` necesitaría distribuciones de orientación: «una petición al núcleo, si se abre»).
- **Lo que ya hay**: las redes deterministas de juntas paralelas (D10). No encontrado en specs posteriores.
- **Casos/fichas que lo piden**: VER-JNT-01 a -21.
- **Dónde está anotado**: `spec.md`, D1, D10 y «Consecuencias».

<a id="p-015-05"></a>
#### 015-05. Bulón-junta (RF-10) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Dight 1982 (y Grasselli 2005) y un caso con referencia; si no aparecen, cerrar el bulón-junta como fuera de alcance.
- **Qué falta**: la resistencia de pasador de un bulón adherido que cruza una junta. Sigue «aplazado desde la 015» según la 031, D1.
- **Por qué quedó fuera**: D1, «Dight 1982 sin conseguir, sin caso, transcripción dudosa: aplazado».
- **Depende de**: fuente (Dight 1982; Grasselli 2005); caso de validación.
- **Lo que ya hay**: los cruces de `model/bolts.path` y las copias de los nudos.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D1 y duda 8; `tasks.md`, T20.

<a id="p-015-06"></a>
#### 015-06. El agua dentro de la junta (resuelto en spec 036, v0.0.170–v0.0.172)

- **Qué falta**: la presión de agua dentro de la junta. Hoy una junta con agua en la fase da el error `joint_water`, que la 019 (D13) mantiene; la 036 es un borrador.
- **Resuelto**: spec 036, D2 (v0.0.170): la junta lleva la presión del terreno (de Borst 2017, §3.1) y trabaja en efectivas; `joint_water` desaparece; casos 092 y, con consolidación, 094. Lo que no: 036-06 a 036-08.
- **Por qué quedó fuera**: D7, «Con agua en la fase, error (la presión dentro de la junta es de la fase 4)».
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: el rechazo.
- **Casos/fichas que lo piden**: VER-CON-02 y los VER-XFM.
- **Dónde está anotado**: `spec.md`, D7, «Consecuencias» y «Fuera de alcance».

<a id="p-015-07"></a>
#### 015-07. Juntas en axisimetría (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Limitación dicha: el rechazo ya existe. Se reabre si llega un caso.
- **Qué falta**: las juntas en axisimetría.
- **Por qué quedó fuera**: D14, «Sin caso; la referencia tampoco».
- **Depende de**: caso de validación.
- **Lo que ya hay**: el rechazo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D2 y D14.

<a id="p-015-08"></a>
#### 015-08. La «deformación inicial» de la junta del programa de referencia (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Crouch y Starfield 1983 para la «deformación inicial»; si no, cerrar: la junta ya entra en equilibrio con la tensión inicial (D5).
- **Qué falta**: la opción de la referencia que cierra la junta con la tensión inicial.
- **Por qué quedó fuera**: D5, «Sin la "deformación inicial"… su fuente, Crouch y Starfield, sin conseguir».
- **Depende de**: fuente (Crouch y Starfield).
- **Lo que ya hay**: la junta entra en equilibrio (D5).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D5 y duda 5.

<a id="p-015-09"></a>
#### 015-09. Los casos de juntas que no se cierran (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Chen 2007/2008 y Goodman y Bray 1976; JNT-01 a -21 dependen de las redes de 015-04. VER-CON-02 ya está hecho (caso 049, spec 019): quitarlo de la lista.
- **Qué falta**:
  - VER-STR-24 (Chen) y VER-JNT-22, fuera;
  - VER-JNT-01 a -21: SSR con juntas, «a la spec 020», donde no los encontré;
  - VER-CON-02 y VER-DYN-13, de otras fases.
- **Por qué quedó fuera**: D16; «Ninguno cierra la fase según el plan».
- **Depende de**: fuente (Chen 2007/2008; Goodman y Bray 1976); caso de validación.
- **Lo que ya hay**: los casos 030 a 033.
- **Casos/fichas que lo piden**: los de «Qué falta».
- **Dónde está anotado**: `spec.md`, D16, «Validación numérica» y «Consecuencias».

<a id="p-015-10"></a>
#### 015-10. Las juntas ubicuas (roca diaclasada) (resuelto en spec 025, «Roca diaclasada (juntas ubicuas)»)

- **Qué falta**: nada.
- **Por qué quedó fuera**: «fase 5».
- **Depende de**: nada.
- **Lo que ya hay**: la spec 025.
- **Casos/fichas que lo piden**: VER-STR-06 (que se quedó aquí, duda 9).
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-015-11"></a>
#### 015-11. Limitaciones que quedan dichas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Dejarlas como limitación con un aviso en la validación del modelo; ningún caso lo pide.
- **Qué falta**: que una carga puntual en un vértice que una junta parte actúe sobre todas las copias, y no solo sobre el nudo. Y que un revestimiento que cruza el extremo de una junta no quede atado a uno de sus lados (la 016 no lo cambia).
- **Por qué quedó fuera**: «Limitaciones que quedan dichas».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: la interfaz de la 016.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.57.md`, «Limitaciones que quedan dichas».

<a id="p-015-12"></a>
#### 015-12. El huelgo (gap) de una junta abierta (resuelto en spec 053, v0.0.196)

- **Hecho (v0.0.196, 2026-12-31)**: abierta no lleva nada y recuerda su hueco, con el contacto de Cerfontaine y otros (2015), ecs. 2, 5 y 6; la resistencia vuelve al cerrarse (decisión de la propietaria del 2026-12-30). Estuvo cerrada sin hacer desde el 2026-12-17.
- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar una ley de huelgo publicada (p. ej. Goodman, Taylor y Brekke 1968 o un texto de mecánica de contacto); si no aparece, cerrar como limitación documentada en docs/motor/juntas.md.
- **Qué falta**: una ley de huelgo. Hoy, abierta, es plasticidad: al cerrarse toma compresión desde la posición abierta.
- **Por qué quedó fuera**: «Un modelo de huelgo necesitaría otra ley, que ninguna fuente leída da».
- **Depende de**: fuente.
- **Lo que ya hay**: la ley de Lourenço (1996).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.53.md`; `docs/motor/juntas.md`.

<a id="p-015-13"></a>
#### 015-13. STR-06 con desplazamiento impuesto no es robusto (resuelto en spec 038, v0.0.184)

- **Hecho (v0.0.184, 2026-12-29)**: con desplazamiento impuesto da la meseta de Jaeger con buzamientos de 60, 50, 45 y 40° (D7). Lo que no llega, en [038-04](#p-038-04).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que STR-06 converja con desplazamiento impuesto. Falla por la vuelta al vértice con ψ = 0 en la iteración 0 de un escalón.
- **Por qué quedó fuera**: decisión de la propietaria: «STR-06 se acota por carga, como hace la ficha».
- **Depende de**: Rust (la ley de Mohr-Coulomb y su vértice); fuente.
- **Lo que ya hay**: el caso 031 por carga.
- **Casos/fichas que lo piden**: el caso 031 (VER-STR-06).
- **Dónde está anotado**: `CHANGELOG_v0.0.57.md`; `plan.md`, cabecera.

<a id="p-015-14"></a>
#### 015-14. El rendimiento de una red con miles de juntas (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: medido (D14): con 1040 juntas (4332 T6), 5,5 s de mallado y 2,2 de cálculo; con 4970 (20 781 T6), 94,5 y 11,4 s. Dibujarlas tarda más que las dos cosas: [038-08](#p-038-08).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: medir si una red grande se malla y se calcula en un tiempo razonable. No consta medido.
- **Por qué quedó fuera**: D13, «la 011 medirá si una red grande lo pide»; requisito no funcional.
- **Depende de**: Rust (si lo pide).
- **Lo que ya hay**: las juntas en Python, para las dos variantes.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D13 y «Requisitos no funcionales».

<a id="p-015-15"></a>
#### 015-15. La reducción de Barton-Bandis en el SSR sin fuente; el tope de 70° para Slip2D (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No desde FEM2D (es cosa de Slip2D); la reducción tan φ/F queda dicha con el resultado.
- **Qué falta**: una fuente para la reducción (tan φ total / F en cada σn). Y, si Slip2D lo quisiera, el tope de 70° de Barton-Bandis en el núcleo (que hoy usa 75°).
- **Por qué quedó fuera**: D11, «sin fuente propia, dicho con el resultado»; el tope, «sería una petición a OGR-Core… (anotado para la propietaria)».
- **Depende de**: fuente; núcleo; decisión de la propietaria.
- **Lo que ya hay**: Barton y Choubey (1977).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D11 y «El núcleo y OGR Slip2D».

<a id="p-015-16"></a>
#### 015-16. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Una sola búsqueda de las fuentes de juntas listadas (Goodman 1968, Bandis 1983, Dight, Baecher, Crouch y Starfield…); lo que no aparezca, cerrar sus entradas (015-04/05/08/09/12).
- **Qué falta**: Goodman, Taylor y Brekke (1968); Bandis et al. (1983); Deb y Das (2009, 2010); Esterhuizen et al. (2001); Chen; Dight (1982); Baecher et al. (1978); Dershowitz (1985); Veneziano; Crouch y Starfield; Goodman y Bray (1976); Jaeger y Cook (1979); Grasselli (2005).
- **Por qué quedó fuera**: «ninguna bloquea».
- **Depende de**: fuente.
- **Lo que ya hay**: en `Bibliografia/08_Juntas_e_interfaces/`.
- **Casos/fichas que lo piden**: JNT-22, STR-24 y JNT-01 a -21.
- **Dónde está anotado**: `spec.md`, «No conseguidas» y «Fuentes por conseguir».

### Spec 016 — interfaz estructural, elementos infinitos y resultados de soporte (v0.0.58 a v0.0.62)

<a id="p-016-01"></a>
#### 016-01. Dos fallos del motor encontrados en el caso 037 (resuelto en spec 038, v0.0.184)

- **Hecho (v0.0.184, 2026-12-29)**: lo primero, el vértice con c′ = 0, resuelto (D2, D3). Lo segundo no era la esquina de las juntas, y sigue abierto con su causa: [038-02](#p-038-02).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**:
  - Mohr-Coulomb con c′ = 0 en una superficie libre: con tensión nula, en el vértice del cono, sin rigidez;
  - las juntas del geosintético con c = 0 y sin tracción: la tangente es singular en el paso 5.
- **Por qué quedó fuera**: «2 y 3 son del motor y de la entrada de las juntas: no se corrigen aquí (regla 6), para una spec posterior». No resuelto: la spec 020 lo rodea con c = 0.1 kPa (020 D18 y D19, caso 054: «el fallo conocido del motor con c = 0 en una superficie libre»).
- **Depende de**: Rust (la ley de Mohr-Coulomb); decisión de la propietaria.
- **Lo que ya hay**: con c′ = 1 kPa, o con juntas elásticas o de c = 10 kPa, converge.
- **Casos/fichas que lo piden**: el caso 037 (VER-SLP-24); el caso 054 (spec 020).
- **Dónde está anotado**: `spec/completed/016-interfaz-estructural-y-contornos-infinitos/spec.md`, cabecera; `tasks.md`, T19; `CHANGELOG_v0.0.62.md`; `validacion/casos/037-terraplen-geosintetico-ssr/esperado.json` («hallazgo»); `PENDING` de `tests/test_validation_cases_v001.py`.

<a id="p-016-02"></a>
#### 016-02. El SSR del caso 037, sin medir

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: medir el SSR del 037. El caso sigue en `PENDING`, con la malla a null.
- **Por qué quedó fuera**: «La propietaria decidió comparar los círculos A y B y dejarlo como hallazgo». Además, la cara del relleno está a 39°, más que φ′ = 35° (F ≈ 0.86), y la ficha no dice cómo evita la cara.
- **Depende de**: decisión de la propietaria; caso de validación (la ficha no da la rigidez J); fuente (Borges y Cardoso 2002, copia bajo petición).
- **Lo que ya hay**: OGR Slip2D, Spencer: A 1.231 y B 1.222.
- **Casos/fichas que lo piden**: el caso 037 (VER-SLP-24).
- **Dónde está anotado**: `spec.md`, D15 y cabecera; `CHANGELOG_v0.0.62.md`.

<a id="p-016-03"></a>
#### 016-03. Los demás casos GEOSINT

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Leshchinsky y Han 2004 (y Borges y Cardoso 2002, con la rigidez J); si no, cerrar SLP-48 a -55 y SLP-88 como fuera.
- **Qué falta**: los casos con geosintéticos y SSR. SLP-24 y SLP-88 son el mismo problema y dan factores distintos; SLP-48 a 55 se comparan con Leshchinsky y Han (2004).
- **Por qué quedó fuera**: «sin rigidez ni fuente, fuera»; «Spec 020: los casos de SSR con geosintéticos… si llegan su rigidez y sus fuentes». La 020 tiene una duda abierta sobre los geosintéticos.
- **Depende de**: fuente (Leshchinsky y Han 2004); caso de validación.
- **Lo que ya hay**: la formulación `geosynthetic`.
- **Casos/fichas que lo piden**: VER-SLP-48 a -55, VER-SLP-88 y el resto de GEOSINT.
- **Dónde está anotado**: `spec.md`, «Las fichas releídas», D15 y «Consecuencias».

<a id="p-016-04"></a>
#### 016-04. Los muelles (resuelto en spec 028, D13 y RF-7)

- **Qué falta**: nada.
- **Por qué quedó fuera**: D11, «solo VER-DYN-08, dinámico».
- **Depende de**: nada.
- **Lo que ya hay**: la spec 028.
- **Casos/fichas que lo piden**: VER-DYN-08.
- **Dónde está anotado**: `spec.md`, D11 y «Fuera de alcance».

<a id="p-016-05"></a>
#### 016-05. Los contornos absorbentes y de campo libre (la spec 028, D1, dice que entran el absorbente y el campo libre) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Resuelto por la spec 028 (D1): los contornos absorbente y de campo libre entraron allí.
- **Qué falta**: nada, según la 028.
- **Por qué quedó fuera**: «fase 7».
- **Depende de**: nada.
- **Lo que ya hay**: la spec 028.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance» y «Consecuencias».

<a id="p-016-06"></a>
#### 016-06. La presión de agua en la interfaz (resuelto en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: el caso 100, deducido (D17): un anillo con agua fuera. Si la interfaz no aguanta tracción, lleva p·r.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: la presión de agua en la interfaz. Sigue sin resolver (ver 015-06).
- **Por qué quedó fuera**: «fase 4».
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: desde la spec 036 (D2, v0.0.170), el motor pone en una junta con una cara de revestimiento la presión de su cara de terreno; **sin test ni caso con un revestimiento**: falta un caso de validación.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-016-07"></a>
#### 016-07. El elemento infinito de orden superior y en axisimetría (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Zienkiewicz, Emson y Bettess 1983 o Marques y Owen 1984; si no, cerrar: el contorno lejano cubre el caso 034 con K = 0.5.
- **Qué falta**: el elemento infinito con decaimiento 1/r² o 1/r³, y en axisimetría. Hoy, con K = 0.5, el término a⁴/r³ no se representa.
- **Por qué quedó fuera**: «Fuera de alcance»; D1, «Solo en deformación plana».
- **Depende de**: fuente (Zienkiewicz, Emson y Bettess 1983; Bettess y Bettess 1984; Bettess 1977/1992; Marques y Owen 1984).
- **Lo que ya hay**: el elemento mapeado 1/r (Zienkiewicz y Taylor, §9.13).
- **Casos/fichas que lo piden**: el caso 034 (con K = 0.5).
- **Dónde está anotado**: `spec.md`, D1, «Fuentes por conseguir» y «Fuera de alcance».

<a id="p-016-08"></a>
#### 016-08. El pilote embebido y la cabeza articulada o semirrígida (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Cernica 1995 (o otra fuente del pilote embebido); si no, cerrar: STR-31 ya se resuelve como interfaz (D7).
- **Qué falta**: el pilote embebido que cruza la malla, y una cabeza articulada o semirrígida.
- **Por qué quedó fuera**: «sin el pilote embebido de la referencia (que cruza la malla: sin fuente)».
- **Depende de**: fuente (Cernica 1995, no conseguida).
- **Lo que ya hay**: el pilote como interfaz (D7).
- **Casos/fichas que lo piden**: VER-STR-31 (resuelto como interfaz).
- **Dónde está anotado**: `spec.md`, D7 y «Fuera de alcance».

<a id="p-016-09"></a>
#### 016-09. La interfaz hiperbólica del geosintético (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Esterhuizen, Filz y Duncan 2001; si no aparece.
- **Qué falta**: la interfaz hiperbólica del geosintético.
- **Por qué quedó fuera**: «Esterhuizen, Filz y Duncan 2001, sin conseguir».
- **Depende de**: fuente.
- **Lo que ya hay**: las juntas de la 015.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-016-10"></a>
#### 016-10. Limitaciones dichas de la interfaz (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Limitaciones dichas: el cruce de interfaces da un error explícito, el anillo con ks = 0 es un mecanismo físico y _lined.py es un auxiliar de test; reabrir si un caso lo pide.
- **Qué falta**:
  - dos interfaces que se cortan dan un error («sin caso», D14);
  - un anillo con ks = 0 gira como un sólido rígido, sin solución única;
  - `tests/_lined.py` no pone los rodillos en los nudos del abanico («no se toca»).
- **Por qué quedó fuera**: D14; `CHANGELOG_v0.0.60.md`; `CHANGELOG_v0.0.58.md`.
- **Depende de**: nada (solo tiempo); caso de validación.
- **Lo que ya hay**: el cuarto de corona con los rodillos de simetría (caso 035).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D14; `tasks.md`, T5; `CHANGELOG_v0.0.58.md` y `CHANGELOG_v0.0.60.md`.

<a id="p-016-11"></a>
#### 016-11. Casos con contornos infinitos que se dejaron fuera (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: STR-03/-30 ya validadas; CON-02 hecho (caso 049, spec 019); XFM-16 queda fuera por la 031 (D1) y se sigue allí; STR-11 y THM-08 sin referencia.
- **Qué falta**:
  - VER-STR-11: comparación con otro programa, sin fuente;
  - VER-STR-03 y -30: ya validadas con contorno lejano;
  - VER-CON-02: fase 4;
  - VER-XFM-16: fase 7;
  - EJ-THM-08: sin referencia.
- **Por qué quedó fuera**: «Fuera, con su porqué en el "Seguimiento" de su ficha».
- **Depende de**: caso de validación.
- **Lo que ya hay**: los casos 034 y 035, y la identidad de STR-21.
- **Casos/fichas que lo piden**: los de «Qué falta».
- **Dónde está anotado**: `spec.md`, «Validación numérica».

<a id="p-016-12"></a>
#### 016-12. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Una búsqueda conjunta con 015-16 (Bettess, Zienkiewicz-Emson-Bettess, Cernica, Borges y Cardoso, Leshchinsky y Han, Day y Potts); lo que no aparezca, cerrar sus entradas.
- **Qué falta**: Bettess (1977, 1992); Zienkiewicz, Emson y Bettess (1983); Marques y Owen (1984); Pande, Beer y Williams (1990); Cernica (1995); Borges y Cardoso (2002); Leshchinsky y Han (2004); Day y Potts (1994).
- **Por qué quedó fuera**: «Ninguna tiene copia abierta legítima (búsqueda del 2026-12-08)».
- **Depende de**: fuente.
- **Lo que ya hay**: Zienkiewicz y Taylor (2000), §9.13; Schwartz y Einstein (1980).
- **Casos/fichas que lo piden**: SLP-24, STR-31 y GEOSINT.
- **Dónde está anotado**: `spec.md`, «No conseguidas» y «Fuentes por conseguir».

### Spec 017 — flujo estacionario (v0.0.63 a v0.0.68)

<a id="p-017-01"></a>
#### 017-01. Criterios de finalización sin marcar (resuelto en spec 039, v0.0.198)

- **Hecho (v0.0.198, 2026-12-31)**: los seis, marcados con su evidencia al lado: `CHANGELOG_v0.0.66.md`, «El cierre», los casos 038 a 041 y la etiqueta v0.2.24 del núcleo.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: marcar los seis `[ ]`, aunque la spec está cerrada.
- **Por qué quedó fuera**: no se dice.
- **Depende de**: decisión de la propietaria (documental).
- **Lo que ya hay**: los RF uno a uno, en `CHANGELOG_v0.0.66.md`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec/completed/017-flujo-estacionario/spec.md`, «Criterios de finalización».

<a id="p-017-02"></a>
#### 017-02. VER-GW-04 (presa con dren de pie) deja de ser caso de cierre

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Harr 1990 y Raudkivi y Callander 1976; si no, cerrar GW-04 como comparación aproximada (la superficie libre ya se valida con el 040).
- **Qué falta**: el caso GW-04.
- **Por qué quedó fuera**: D15, «referencia aproximada, errata, k(ψ) sin documentar».
- **Depende de**: fuente (Harr 1990; Raudkivi y Callander 1976); caso de validación.
- **Lo que ya hay**: la superficie libre, validada con Charnyi (caso 040).
- **Casos/fichas que lo piden**: VER-GW-04.
- **Dónde está anotado**: `spec.md`, D15 y duda 5.

<a id="p-017-03"></a>
#### 017-03. VER-GW-12, -13 y -16, sin hacer

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Harr 1990 (Vedernikov) y Davis y DeWiest 1966; la parte de Dupuit de GW-13/-16 podría deducirse como Thiem si la fuente no llega.
- **Qué falta**: estos tres casos. La 018 (D17) eligió otros, así que siguen sin hacer.
- **Por qué quedó fuera**: D15, «a la 018 o a una spec posterior».
- **Depende de**: fuente (Vedernikov 1934, en Harr 1990; Davis y DeWiest 1966, Dupuit); caso de validación.
- **Lo que ya hay**: la axisimetría del flujo (núcleo v0.2.24), que GW-16 necesita.
- **Casos/fichas que lo piden**: VER-GW-12, -13 y -16.
- **Dónde está anotado**: `spec.md`, D15 y «Consecuencias».

<a id="p-017-04"></a>
#### 017-04. Otros casos de agua de la tabla, sin tratar (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Harr 1990, Streeter 1948 y Duncan y Wright 2005; cerrar GW-05, -09 y -11 (solo comparación con otro programa).
- **Qué falta**:
  - VER-GW-01 (Harr 1990) y VER-GW-02 (Streeter 1948);
  - VER-SLP-37, -40 y -114 (SSR con flujo; Duncan y Wright 2005);
  - GW-05, -09 y -11, que serían comparaciones.
- **Por qué quedó fuera**: están en «Validación numérica» sin decisión; las comparaciones, «solo tienen otro programa».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: los de «Qué falta».
- **Dónde está anotado**: `spec.md`, «Validación numérica».

<a id="p-017-05"></a>
#### 017-05. El caso 041 (SLP-36), comparación incompleta

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el F de OGR Slip2D en el mismo modelo, y la malla de 8 ft. Con 8 ft el pool de procesos murió (`BrokenProcessPool`).
- **Por qué quedó fuera**: «OGR Slip2D, sin medir (su ventana no estaba abierta)»; «Sin investigar más: para una spec del rendimiento o para cuando se mida el 041 más fino».
- **Depende de**: caso de validación (k, k(ψ) y las condiciones no están documentados); nada (solo tiempo).
- **Lo que ya hay**: SSR F = 1.145, frente a 1.138 de Duncan y Wright.
- **Casos/fichas que lo piden**: el caso 041 (VER-SLP-36 = -110).
- **Dónde está anotado**: `CHANGELOG_v0.0.66.md`; `tasks.md`, T15.

<a id="p-017-06"></a>
#### 017-06. La permeabilidad variable en el espacio (PERM-VAR) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Los materiales por capas lo cubren; cerrar EJ-SEE-03/04 por esa vía.
- **Qué falta**: un campo de permeabilidad que varía en el espacio.
- **Por qué quedó fuera**: D17, «sin referencia; un campo por capas es lo mismo que materiales por capas».
- **Depende de**: caso de validación.
- **Lo que ya hay**: materiales por capas.
- **Casos/fichas que lo piden**: EJ-SEE-03 y EJ-SEE-04.
- **Dónde está anotado**: `spec.md`, D17 y duda 12.

<a id="p-017-07"></a>
#### 017-07. Condiciones de flujo que el núcleo no tiene

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `vertical=True` en la infiltración, `assign_total_head_along` y `assign_pore_pressure`. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: la infiltración vertical, la altura total que varía linealmente a lo largo de un contorno y la presión intersticial impuesta.
- **Por qué quedó fuera**: D17, «ningún caso».
- **Depende de**: núcleo.
- **Lo que ya hay**: las seis condiciones de D5.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D17 y «Lo que no tiene, visto».

<a id="p-017-08"></a>
#### 017-08. Juntas permeables o impermeables (JUNTA-HID) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Dependía de abrir XFM-13, y ninguna spec lo abre (plan de cierre, §1).
- **Qué falta**: que una junta corte el agua o la conduzca. Solo la 019 (D13) hace impermeable una junta entre elementos acoplados.
- **Por qué quedó fuera**: D1 y D17, «la junta no corta el agua»; ningún caso.
- **Depende de**: caso de validación; fuente.
- **Lo que ya hay**: las copias de una junta son un solo nudo del flujo.
- **Casos/fichas que lo piden**: ninguno; los XFM de la 036, que es un borrador.
- **Dónde está anotado**: `spec.md`, D1, D17 y «Fuera de alcance».

<a id="p-017-09"></a>
#### 017-09. El modelo k(ψ) *Simple* (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar la definición del modelo Simple en la documentación del programa de referencia; si no hay fuente, cerrar: llega como k(ψ) constante y se dice.
- **Qué falta**: el modelo *Simple*, que es el defecto de la referencia.
- **Por qué quedó fuera**: D4, «el núcleo lo declara convención sin fuente».
- **Depende de**: fuente.
- **Lo que ya hay**: al abrir un `.ogr`, llega como k(ψ) constante, dicho.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D4 y D14.

<a id="p-017-10"></a>
#### 017-10. Drenes y pozos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide salvo XFM-13, que no se abre; con esta se cierran 019-09 y 036-02.
- **Qué falta**: drenes y pozos. La 019 (D18) deja los drenes fuera; la 031 dice «DREN, que ninguna spec tiene».
- **Por qué quedó fuera**: «DREN solo lo pide VER-XFM-13… POZO, ningún caso».
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-XFM-13.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-017-11"></a>
#### 017-11. Flujo con cuadriláteros

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `ogr_core.fem.quads.flow_triangles` parte un elemento de 4 u 8 nodos en triángulos sobre sus propios nudos (no son elementos bilineales ni cuadráticos). Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: el flujo sobre una malla de cuadriláteros. En la 021 (D12) se niega, porque el flujo del núcleo sigue en triángulos.
- **Por qué quedó fuera**: «flujo con cuadriláteros (spec 021)».
- **Depende de**: núcleo.
- **Lo que ya hay**: el T6 partido en cuatro T3.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance»; spec 021, D12.

<a id="p-017-12"></a>
#### 017-12. Permeabilidad función de la deformación (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso con referencia lo pide.
- **Qué falta**: una permeabilidad que depende de la deformación.
- **Por qué quedó fuera**: «EJ-SEE-02, sin referencia».
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: EJ-SEE-02.
- **Dónde está anotado**: `spec.md`, «Fuera de alcance».

<a id="p-017-13"></a>
#### 017-13. `TI-GRAV` con un material de flujo que pesa saturado (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Mantener la negativa con su motivo y cerrar (ningún caso lo pide).
- **Qué falta**: el campo gravitatorio con la superficie real cuando un material de flujo pesa saturado. Hoy se niega.
- **Por qué quedó fuera**: «habría que resolver el flujo antes y seguir su isolínea p = 0… Se niega con su motivo, sin inventar un criterio. Ningún caso… lo pide».
- **Depende de**: decisión de la propietaria; caso de validación.
- **Lo que ya hay**: la negativa con su motivo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.63.md`.

<a id="p-017-14"></a>
#### 017-14. La sección de descarga con superficie libre no conserva la masa

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `discharge_across`, el caudal por una sección con el flujo consistente de Galerkin, coincide con las reacciones de contorno a contorno; el factor por elemento es `SeepageSolver(conductivity_factor=…)`. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: una integral de sección conservativa donde la superficie libre corta un triángulo (hasta un 10 % de diferencia entre verticales).
- **Por qué quedó fuera**: el caso 040 se mide por las reacciones, que es la medida conservativa.
- **Depende de**: nada; núcleo (kr por elemento).
- **Lo que ya hay**: el balance por las reacciones, que cierra a 1e-13.
- **Casos/fichas que lo piden**: el caso 040.
- **Dónde está anotado**: `CHANGELOG_v0.0.66.md`.

<a id="p-017-15"></a>
#### 017-15. Las condiciones de filtración de Slip2D no se traen

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `ogr_core.fem.bc_geometry`, `conditions_by_boundary` y `apply_conditions`; el `.ogr` no cambia. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: traer las condiciones de filtración de un `.ogr`.
- **Por qué quedó fuera**: D14, «van por nudo de su malla».
- **Depende de**: núcleo; Slip2D.
- **Lo que ya hay**: el método `fem` y la propiedad hidráulica.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D14.

<a id="p-017-16"></a>
#### 017-16. Lo pedido a OGR-Core (resuelto)

- **Qué falta**: nada.
- **Por qué quedó fuera**: la axisimetría (D2) y el hallazgo de las líneas de corriente.
- **Depende de**: núcleo. La axisimetría llegó en v0.2.24 (v0.0.67 y v0.0.68); las líneas de corriente, en v0.2.25 (v0.0.73, que quitó la normalización).
- **Lo que ya hay**: el caso 039 en la suite.
- **Casos/fichas que lo piden**: el caso 039 (VER-GW-15).
- **Dónde está anotado**: `pedido_ogr_core_flujo.md`; `CHANGELOG_v0.0.68.md` y `CHANGELOG_v0.0.73.md`.

<a id="p-017-17"></a>
#### 017-17. La fila de FEM2D en `docs/consumidores.md` de OGR-Core (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La fila de FEM2D en docs/consumidores.md de OGR-Core ya dice v0.2.26 (su v0.0.73), la etiqueta vigente; nada que corregir hoy.
- **Qué falta**: poner al día esa fila.
- **Por qué quedó fuera**: «la corrige la sesión de OGR-Core».
- **Depende de**: núcleo.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `tasks.md` (cierre); `CHANGELOG_v0.0.68.md` («Pendiente»); `CHANGELOG_v0.0.73.md`.

<a id="p-017-18"></a>
#### 017-18. El test de reloj del caso 005 falla (resuelto en spec 039, T2, 2026-12-30)

- **Hecho (2026-12-30)**: el umbral del primer dibujo, a 1.5 s, con el OK de la propietaria. El programa no es más lento: el código del 2026-11-28 tarda ese día lo mismo que el de la v0.0.190.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que pase `test_gui_interpret_v0015::test_case_005` (primera apertura ≤ 1 s); mide 1.03–1.39 s. Sigue fallando en la 020 (tasks) y en v0.0.153.
- **Por qué quedó fuera**: «la máquina… No se toca su umbral; se dice».
- **Depende de**: plataforma/CI.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: el caso 005.
- **Dónde está anotado**: `CHANGELOG_v0.0.65.md` y `CHANGELOG_v0.0.66.md`; `tasks.md`, T12.

<a id="p-017-19"></a>
#### 017-19. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Una búsqueda de fuentes del agua (Harr 1990, Davis y DeWiest 1966, Duncan y Wright 2005, Fredlund y Rahardjo 1993…); unir con 018-16; lo que no aparezca, cerrar sus casos.
- **Qué falta**: Rushton y Redshaw (1979); Davis y DeWiest (1966); Harr (1990); Raudkivi y Callander (1976); Vedernikov (1934); Streeter (1948); Duncan y Wright (2005); Fredlund y Rahardjo (1993); Neuman (1973); Bathe y Khoshgoftaar (1979); las de k(ψ). En `Bibliografia` no hay ninguna fuente de agua.
- **Por qué quedó fuera**: «Ninguna bloquea».
- **Depende de**: fuente.
- **Lo que ya hay**: las soluciones deducidas aquí (DLMF, Thiem, Charnyi).
- **Casos/fichas que lo piden**: GW-03, GW-04, GW-12, GW-13, GW-15 y GW-16; SLP-36.
- **Dónde está anotado**: `spec.md`, «Las fuentes» y «Fuentes por conseguir».

### Spec 018 — no saturado y transitorio (v0.0.69 a v0.0.73)

<a id="p-018-01"></a>
#### 018-01. La gráfica de k(ψ) y θ(ψ) (RF-1) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La propietaria ya decidió dejarlo como está (sin la gráfica de k(ψ) y θ(ψ)).
- **Qué falta**: la gráfica en el diálogo de la propiedad hidráulica.
- **Por qué quedó fuera**: «no se hizo (para el OK de la propietaria: la 017 tampoco la tiene)». La propietaria la deja como está.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: los parámetros en `gui/dialogs/flow.py`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec/completed/018-flujo-no-saturado-y-transitorio/spec.md`, cabecera y «Los RF, uno a uno» (RF-1); `tasks.md` (cierre).

<a id="p-018-02"></a>
#### 018-02. El balance de masa integrado en el tiempo (RF-5) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La propietaria ya decidió dejarlo como está; el núcleo da solo el último paso y la identidad de un paso está en los tests.
- **Qué falta**: el balance integrado en el tiempo.
- **Por qué quedó fuera**: D13, «fuera (el núcleo da solo el último paso)». La propietaria lo deja como está.
- **Depende de**: núcleo.
- **Lo que ya hay**: la identidad de un paso, en los tests.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D13 y RF-5.

<a id="p-018-03"></a>
#### 018-03. `_node_props` del núcleo (resuelto en núcleo v0.2.26, fijado en v0.0.73)

- **Qué falta**: nada.
- **Por qué quedó fuera**: un hallazgo del núcleo (regla 6).
- **Depende de**: núcleo.
- **Lo que ya hay**: el caso 044 da 0.34 %.
- **Casos/fichas que lo piden**: el caso 044 (VER-GW-18).
- **Dónde está anotado**: `pedido_ogr_core_018.md`; `CHANGELOG_v0.0.73.md`.

<a id="p-018-04"></a>
#### 018-04. El almacenamiento derivado de la elasticidad (resuelto en spec 041, v0.0.210)

- **Hecho (v0.0.210, 2027-01-02)**: mv = 1/Eoed + n/Kw con el E y el ν del material (D5). El caso 099 (CON-07) cumple frente a Terzaghi. Con E variable con la profundidad se niega ([041-02](#p-041-02)).
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: la consolidación desacoplada. La 019 lo dejó fuera también (019 D18: «sin un caso con referencia, sigue fuera»).
- **Por qué quedó fuera**: D10, «a la 019. Es consolidación».
- **Depende de**: caso de validación.
- **Lo que ya hay**: la consolidación acoplada de la 019.
- **Casos/fichas que lo piden**: CON-07, CON-08, el modelo desacoplado de CON-10 y los enfoques 2a y 3a de STR-32.
- **Dónde está anotado**: `spec.md`, D10 y duda 6; spec 019, D18.

<a id="p-018-05"></a>
#### 018-05. La resistencia no saturada con φb (Fredlund) y Vanapalli (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Fredlund, Morgenstern y Widger 1978 y Vanapalli et al. 1996; luego la ley en rust/; si no, cerrar con Bishop-χ.
- **Qué falta**: la resistencia no saturada de Fredlund y la de Vanapalli.
- **Por qué quedó fuera**: D8, «cambiarían la ley del motor (Rust)».
- **Depende de**: Rust; fuente (Fredlund, Morgenstern y Widger 1978; Vanapalli et al. 1996).
- **Lo que ya hay**: la tensión efectiva de Bishop con χ.
- **Casos/fichas que lo piden**: UNSAT-MEC.
- **Dónde está anotado**: `spec.md`, D8 y D18.

<a id="p-018-06"></a>
#### 018-06. Los χ de Aitchison y de Kohgo, y las tablas de χ (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Aitchison 1961 legible y Kohgo et al. 1993; si no, cerrar: CON-09 se cerró con Bishop, Bolzon, Gudehus y Khalili.
- **Qué falta**: esos métodos de χ.
- **Por qué quedó fuera**: D9, «Aitchison (expresión ilegible), Kohgo (su χ impreso es la derivada de ueq) y las tablas, fuera».
- **Depende de**: fuente (Aitchison 1960/1961; Kohgo et al. 1993).
- **Lo que ya hay**: Bishop, Bolzon, Gudehus y Khalili.
- **Casos/fichas que lo piden**: VER-CON-09 (cerrado sin ellos).
- **Dónde está anotado**: `spec.md`, D9.

<a id="p-018-07"></a>
#### 018-07. χ solo en los materiales del método `fem` (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin flujo no hay campo de succión; cerrar como decisión de diseño (D8).
- **Qué falta**: la succión en los demás métodos, que siguen con u ≥ 0.
- **Por qué quedó fuera**: D8, «Solo en los materiales del método `fem`: la succión la da el flujo».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: `model/suction.py`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D8.

<a id="p-018-08"></a>
#### 018-08. El campo inicial por material (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No mientras ningún caso lo pida; el estacionario de la primera fase lo cubre.
- **Revisado (2026-12-29, por encargo de la propietaria)**: EJ-UNS-01 pide empezar un transitorio desde un nivel
  freático. Eso no necesita el núcleo y entra en la spec 041 (D18, T23). El campo **por material** sigue cerrado
  (análisis de la reproducción, §7, D-C).
- **Hecho en parte (v0.0.212, 2027-01-02)**: un transitorio puede partir de un nivel freático del modelo (041, D18). El campo por material sigue cerrado.
- **Qué falta**: un campo inicial por material (seco, presión, Ru, rejilla o interpolada, como la referencia).
- **Por qué quedó fuera**: D5, «ningún caso».
- **Depende de**: núcleo (no lo tiene); caso de validación.
- **Lo que ya hay**: el estacionario de la primera fase, o una altura de presión uniforme.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D5 y D18.

<a id="p-018-09"></a>
#### 018-09. Condiciones que cambian dentro de una fase

- **El núcleo ya lo da (v0.2.41, 2026-12-31; FEM2D lo fija desde la v0.0.194)**: `TimeTable`, `start_time` y `reservoir=True`.
  Falta usarlo aquí: spec 048.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: condiciones de flujo que son funciones del tiempo dentro de una fase.
- **Por qué quedó fuera**: D2, «las condiciones cambian solo por fase».
- **Depende de**: núcleo (solo etapas).
- **Lo que ya hay**: las etapas por fase.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D2, D18 y RF-6.

<a id="p-018-10"></a>
#### 018-10. Un dominio del flujo que cambia con el tiempo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No mientras ningún caso lo pida; mantener la negativa y.
- **Qué falta**: que los elementos activos del flujo cambien de una fase a otra en un transitorio.
- **Por qué quedó fuera**: D2, «a una spec posterior».
- **Depende de**: nada (solo tiempo); núcleo.
- **Lo que ya hay**: la negativa con su motivo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D2 y D18.

<a id="p-018-11"></a>
#### 018-11. Otras cosas fuera de alcance (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin caso.
- **Qué falta**:
  - el peso que depende de la saturación (CON-11, modelo 3);
  - Crank-Nicolson (el esquema no se expone: Euler implícito, sin elección);
  - la histéresis de la retención, el aire como fase propia y los modelos con succión (Barcelona);
  - el hielo y el acoplamiento térmico (fase 7; las specs 033 y 034 tratan el cambio de fase agua-hielo y la advección del calor, pero no comprobé su relación con este punto);
  - la lluvia con datos climáticos (TER-SEB);
  - la condición inicial de velocidad o de temperatura.
- **Por qué quedó fuera**: D18 y «Fuera de alcance».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada en esta spec.
- **Casos/fichas que lo piden**: CON-11; DYN-02, THM-02 y THM-10.
- **Dónde está anotado**: `spec.md`, D18 y «Fuera de alcance».

<a id="p-018-12"></a>
#### 018-12. La historia de un punto no admite las magnitudes del flujo (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: la historia de un punto admite el flujo y el calor, y su eje es el tiempo si todas las fases lo tienen (D35).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que la historia de un punto dé las magnitudes del flujo.
- **Por qué quedó fuera**: «Sin cambio: no lo pide ningún caso».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: el tiempo de la fase en la historia.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.70.md`.

<a id="p-018-13"></a>
#### 018-13. El caso 047 (SLP-67), en `PENDING`

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el estudio de malla (hoy T6 de 4 m sin estudio) y su SSR en la suite (se mide fuera). Los estados transitorios salen un 6–14 % por debajo de la referencia.
- **Por qué quedó fuera**: «la permeabilidad, la retención y el almacenamiento no se documentan: el caso es una comparación»; «T6 de 4 m sin estudio (comparación)».
- **Depende de**: caso de validación (Huang y Jia 2009 no publican ks, θ(ψ) ni Ss).
- **Lo que ya hay**: `comprobaciones/ssr_047.txt`.
- **Casos/fichas que lo piden**: el caso 047 (VER-SLP-67).
- **Dónde está anotado**: `spec.md`, cabecera y D17; `tasks.md`, T14; `CHANGELOG_v0.0.72.md`.

<a id="p-018-14"></a>
#### 018-14. Casos no saturados y transitorios que no se tomaron (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Clement et al. 1996, Lam y Fredlund 1984, Fredlund y Rahardjo 1993 y Gureghian 1981; cerrar GW-05/-09/-11/-19 (comparaciones).
- **Qué falta**:
  - VER-GW-10 (Clement et al. 1996);
  - VER-GW-06, -07, -20, -21 y -22 (Lam y Fredlund 1984; Fredlund y Rahardjo 1993);
  - VER-GW-08 (Gureghian 1981);
  - VER-CON-11;
  - VER-SLP-120 (desembalse rápido);
  - GW-05, -09, -11 y -19 (comparaciones);
  - EJ-SEE-03 y EJ-UNS-01.
- **Por qué quedó fuera**: D17 eligió GW-14, GW-17, GW-18, GW-23, CON-09 y SLP-67.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: los de «Qué falta».
- **Dónde está anotado**: `spec.md`, «Validación numérica» y D17.

<a id="p-018-15"></a>
#### 018-15. Requisitos no funcionales sin cumplir (resuelto en spec 040, v0.0.202)

- **Hecho (v0.0.202, 2027-01-01)**: la unidad de tiempo es la del proyecto (D5); lo dinámico sigue en segundos. EJ-UNS-01 se ha medido en parte (v0.0.205): 479 s de preparación y 14 fases resueltas a los 1247 s. La reducción de resistencia se paró por falta de memoria y queda sin medir ([040-02](#p-040-02)).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: las unidades de tiempo del proyecto (s, h, días) convertidas en un sitio; hoy el tiempo va fijo en segundos. Y que un transitorio largo como EJ-UNS-01 (cinco años) termine en un tiempo razonable; no consta medido.
- **Por qué quedó fuera**: D2, «Stage.time, en segundos… las unidades del modelo son fijas».
- **Depende de**: decisión de la propietaria; nada (solo tiempo).
- **Lo que ya hay**: la cancelación de la 006.
- **Casos/fichas que lo piden**: GW-23 (en pies y horas); EJ-UNS-01.
- **Dónde está anotado**: `spec.md`, «Requisitos no funcionales» y D2.

<a id="p-018-16"></a>
#### 018-16. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Una búsqueda conjunta con 017-19 (van Genuchten 1980, Fredlund y Xing 1994, Brooks y Corey 1964, Lewis y Schrefler…); las deducciones de comprobaciones/ ya bastan para 042–047.
- **Qué falta**:
  - de las funciones y del transitorio: van Genuchten (1980); Fredlund y Xing (1994); Brooks y Corey (1964); Gardner (1958); Mualem; Fredlund y Rahardjo (1993); Celia et al. (1990); Lewis y Schrefler;
  - de la tensión efectiva y la resistencia: Bishop (1959); Khalili et al. (2004); Gudehus (1995); Bolzon et al. (1996); Kohgo et al. (1993); Aitchison; Fredlund, Morgenstern y Widger (1978); Vanapalli et al. (1996);
  - de los casos: Ferris (en Tao y Xi 2006); Lambe y Whitman (1979); Pyrah (1996); Clement et al. (1996); Gureghian (1981); Lam y Fredlund (1984); Huang y Jia (2009);
  - la relación entre mv y Ss, con su fuente.
- **Por qué quedó fuera**: «`Referencias/Bibliografia` sigue sin ninguna fuente del agua».
- **Depende de**: fuente.
- **Lo que ya hay**: las soluciones deducidas aquí, en `comprobaciones/` (Gardner, Terzaghi, dos capas, Ferris, Bishop).
- **Casos/fichas que lo piden**: los casos 042 a 047.
- **Dónde está anotado**: `spec.md`, «Las fuentes» y «Fuentes por conseguir».

### Spec 019 — No drenado y consolidación (v0.0.74–v0.0.77)

<a id="p-019-01"></a>
#### 019-01. CON-03 (Booker), por deducir

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Booker 1974 (la doble transformada); si no, cerrar CON-03 como fuera (la propietaria ya lo dejó fuera del cierre).
- **Qué falta**: Validar la consolidación con `VER-CON-03` (faja flexible sobre una capa finita, asiento frente a Tv). No se ha deducido su solución.
- **Por qué quedó fuera**: «su solución, una doble transformada que no está en la carpeta, queda por deducir». El manual la imprime con erratas. La propietaria la dejó fuera de los casos que cierran la spec.
- **Depende de**: fuente (Booker 1974); caso de validación (deducir la solución); decisión de la propietaria.
- **Lo que ya hay**: El motor acoplado, validado con 048 a 051. Las deducciones de `comprobaciones/terzaghi.py` y `mandel.py` sirven de patrón.
- **Casos/fichas que lo piden**: VER-CON-03.
- **Dónde está anotado**: `spec/completed/019-no-drenado-y-consolidacion/spec.md` (D17, «Consecuencias»); `tasks.md` (cierre de T14 y nota final); `spec/constitution/plan_de_desarrollo.md` (fila 019 y §Fase 4).

<a id="p-019-02"></a>
#### 019-02. Consolidación no saturada (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Lewis y Schrefler 1998 (§5.7) y los datos de Liakopoulos para CON-10; si no.
- **Qué falta**: La consolidación acoplada con el suelo no saturado.
- **Por qué quedó fuera**: «Ningún caso de esta spec las pide, o no tienen fuente». Según el RNF, el sistema deja de ser simétrico.
- **Depende de**: fuente (Lewis y Schrefler 1998, §5.7); caso de validación.
- **Lo que ya hay**: El flujo no saturado y la tensión efectiva de Bishop de la 018. El acoplamiento saturado de la 019.
- **Casos/fichas que lo piden**: VER-CON-10 (Liakopoulos), EJ-UNS-01.
- **Dónde está anotado**: `019-…/spec.md` (D18, «Fuera de alcance», duda 9).

<a id="p-019-03"></a>
#### 019-03. Consolidación desacoplada (resuelto en spec 041, v0.0.210)

- **Hecho (v0.0.210, 2027-01-02)**: con 018-04 (D5): el flujo transitorio con ese mv, caso 099. CON-08 y los modelos 2a y 3a de STR-32 son comparaciones y no se han montado.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Los enfoques desacoplados de la consolidación.
- **Por qué quedó fuera**: La D10 de la 018 la mandaba a la 019, pero «sin un caso con referencia, sigue fuera». Las fichas son solo una comparación interna.
- **Depende de**: caso de validación.
- **Lo que ya hay**: El transitorio de la 018.
- **Casos/fichas que lo piden**: VER-CON-07, VER-CON-08; modelos 2a y 3a de VER-STR-32.
- **Dónde está anotado**: `019-…/spec.md` (D18, duda 9).

<a id="p-019-04"></a>
#### 019-04. α ≠ 1 y Ks (compresibilidad del grano) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar 1/M = (α − n)/Ks + n/Kw (p. ej. Detournay y Cheng 1993, o de Borst 2017 si lo da) y un caso (Mandel con α ≠ 1); si no.
- **Qué falta**: El coeficiente de Biot distinto de 1 y el módulo del grano Ks.
- **Por qué quedó fuera**: «ningún caso lo pide y el término (α − n)/Ks no tiene fuente en la carpeta».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: 1/M = n/Kw, con agua incompresible por defecto. de Borst (2017) da α y M.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D7, D18, nota de RF-3).

<a id="p-019-05"></a>
#### 019-05. SSR no drenado o sobre una fase acoplada (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Basta el SSR sobre la fase estática posterior con el exceso congelado.
- **Qué falta**: Calcular la reducción de resistencia sobre una fase acoplada.
- **Por qué quedó fuera**: «Sin validación del SSR no drenado».
- **Depende de**: caso de validación.
- **Lo que ya hay**: El SSR sobre una fase estática posterior, con el exceso congelado.
- **Casos/fichas que lo piden**: EJ-UNS-01 (la referencia lo ofrece, M24 §20).
- **Dónde está anotado**: `019-…/spec.md` (D14, D18, «Fuera de alcance»).

<a id="p-019-06"></a>
#### 019-06. Transitorio de la 018 y consolidación en el mismo modelo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: El flujo acoplado es la consolidación; mantener la negativa y.
- **Qué falta**: Que el transitorio de la 018 y la consolidación convivan en un modelo. Hoy se niega.
- **Por qué quedó fuera**: «el flujo acoplado es la consolidación».
- **Depende de**: decisión de la propietaria; caso de validación.
- **Lo que ya hay**: `Stage.time` de la 018.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D5, D18).

<a id="p-019-07"></a>
#### 019-07. Cavitación, exceso inicial impuesto y caudal impuesto del exceso (resuelto en spec 041, v0.0.210)

- **Hecho (v0.0.210, 2027-01-02)**: el exceso inicial, uniforme, en una fase de consolidación (D6). La cavitación y el caudal impuesto del exceso se cierran sin hacer: ningún caso los pide y no tienen fuente.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Tres cosas:
  - el corte del exceso por cavitación;
  - un exceso inicial impuesto (RF-8 se hizo solo con exceso nulo);
  - un caudal impuesto del exceso (las condiciones de caudal son impermeables para el exceso).
- **Por qué quedó fuera**: «Ningún caso de esta spec las pide, o no tienen fuente».
- **Depende de**: caso de validación.
- **Lo que ya hay**: Los contornos drenantes de D8.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D18; «Los RF, uno a uno» de RF-6 y RF-8; D8).

<a id="p-019-08"></a>
#### 019-08. Cargas no lineales en el tiempo dentro de una fase (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No mientras ningún caso lo pida; varias fases con rampas ya lo aproximan.
- **Qué falta**: Cargas que no varíen linealmente dentro de una fase de consolidación (el `C-TIEMPO` general).
- **Por qué quedó fuera**: «Sin función del tiempo nueva»: las de CON-01, -04 y -05 son rampas o escalones.
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: Las cargas lineales en la fase. La 028 trajo funciones del tiempo (tabla y armónica) solo para el dinámico, y su D19 niega el dinámico junto con la consolidación.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D5, D18, duda 7).

<a id="p-019-09"></a>
#### 019-09. Drenes de mecha y fluencia secundaria (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Los drenes se cerraron con 017-10 (plan de cierre, §4).
- **Qué falta**: Los drenes (`DREN`) y la fluencia secundaria.
- **Por qué quedó fuera**: Están en «Fuera de alcance», junto con XFEM.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: Los drenes pasaron al borrador 036 («consolidación con drenes», XFM-13), y la 036 los saca a una spec del agua (D9; 036-02). Sigue pendiente.
- **Casos/fichas que lo piden**: VER-XFM-13.
- **Dónde está anotado**: `019-…/spec.md` («Fuera de alcance», D18); `spec/completed/036-…/spec.md` (duda 2).

<a id="p-019-10"></a>
#### 019-10. U (grado de consolidación) como resultado (resuelto en spec 041, v0.0.210)

- **Hecho (v0.0.210, 2027-01-02)**: U por disipación del exceso en cada consolidación (D7), en la consulta, el informe y la API.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Dar el grado de consolidación U como magnitud de resultados.
- **Por qué quedó fuera**: «depende de un asiento de referencia; lo calculan los casos».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: U calculado en el caso 048.
- **Casos/fichas que lo piden**: CON-01 (H2).
- **Dónde está anotado**: `019-…/spec.md` (D11, D18, RF-9).

<a id="p-019-11"></a>
#### 019-11. Permeabilidad intrínseca y almacenamiento derivado de la elasticidad (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide fuera del acoplamiento con la temperatura; el almacenamiento elástico va con 018-04 (spec 041).
- **Qué falta**: Dos cosas:
  - la permeabilidad intrínseca con la viscosidad (hoy solo conductividad en m/s);
  - el almacenamiento derivado de la elasticidad de la 018 (su D10).
- **Por qué quedó fuera**: El primero, «fuera» por D10. El segundo, «no entra» (D18).
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: `Hydraulic.ks` con su tensor anisótropo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D10, D18, «Consecuencias»).

<a id="p-019-12"></a>
#### 019-12. Término S ∂pₛ/∂t omitido (resuelto en spec 041, v0.0.210)

- **Hecho (v0.0.210, 2027-01-02)**: el término entra en la continuidad (D8). Sin él, una columna sellada con Kw finito cambiaba su presión total. Con agua incompresible, los mismos bits.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: El término del agua de la fase que cambia dentro de una fase de consolidación.
- **Por qué quedó fuera**: Se omite porque es exacto con S = 0 (el defecto). Con Kw dado, no es exacto.
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: La descomposición p = pₛ + pₑ.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D2).

<a id="p-019-13"></a>
#### 019-13. Restricciones de la fase acoplada (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La del T3 (LBB, correcta) y las juntas; Q8/Q4 acoplado solo con fuente (Lewis y Schrefler) si se quiere la malla mapeada.
- **Qué falta**: Cuatro limitaciones de la fase acoplada:
  - no hay búsqueda lineal ni camino regularizado;
  - una junta plástica junto a un elemento acoplado se niega, y las juntas entre elementos acoplados son impermeables;
  - el T3 se niega en una fase acoplada;
  - los cuadriláteros también se niegan con la consolidación (021, D12).
- **Por qué quedó fuera**: Decisiones de diseño: el esquema (D12), «su resistencia actuaría sobre la tensión total» (D13) y «T3/C3 falla» (D3).
- **Depende de**: caso de validación; fuente (para un elemento mixto cuadrilátero).
- **Lo que ya hay**: El T6/C3.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `019-…/spec.md` (D3, D12, D13); `021-…/spec.md` (D12).

<a id="p-019-14"></a>
#### 019-14. Casos y fuentes no conseguidos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar Mandel (1953), Terzaghi (1923) y Lewis y Schrefler (1998) para CON-06 y las erratas de T00 §3.3; si no se consiguen, cerrar: no hacen falta para D1–D20.
- **Qué falta**: Las fuentes de la formulación y de los casos, y los casos que se apartaron. Fuentes sin conseguir:
  - Biot (1941);
  - Lewis y Schrefler (1998);
  - Zienkiewicz et al. (1990);
  - Terzaghi (1923);
  - Mandel (1953);
  - Booker (1974);
  - Small (1977);
  - Skempton (1954);
  - Yu (1992);
  - Prandtl (1924);
  - Manoharan y Dasgupta (1995).
- **Por qué quedó fuera**: «Siguen sin conseguirse; no hacen falta para D1–D20». CON-06 es numérica y STR-32 no tiene referencia. Las erratas de T00 §3.3 «solo se resuelven con ellas».
- **Depende de**: fuente.
- **Lo que ya hay**: Zienkiewicz y Taylor (2000); de Borst (2017); de Souza Neto et al. (2008); Yu (2006).
- **Casos/fichas que lo piden**: VER-CON-06, VER-STR-32.
- **Dónde está anotado**: `019-…/spec.md` («Las fuentes», «Fuentes por conseguir», D18).

<a id="p-019-15"></a>
#### 019-15. Dinámico y licuefacción (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: haría falta una ley con fuente (p. ej. Beaty y Byrne 2011, UBCSand) y un caso.
- **Qué falta**: La licuefacción (`LICUEF`) y el no drenado en dinámico.
- **Por qué quedó fuera**: «Fuera de alcance» (fase 7). El dinámico se hizo en la 028 (resuelto en spec 028). La licuefacción sigue fuera: la 028 (D28) la deja para «una spec propia».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: El dinámico de la 028.
- **Casos/fichas que lo piden**: VER-DYN-18.
- **Dónde está anotado**: `019-…/spec.md` («Fuera de alcance»); `028-dinamico/spec.md` (D19, D28).

<a id="p-019-16"></a>
#### 019-16. Hallazgos aceptados (sin acción) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados y anotados en los changelogs v0.0.74 y v0.0.77; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - la horquilla del colapso del 051 depende también de las fases;
  - una placa demasiado rígida deja el residuo en el redondeo (049);
  - con agua incompresible, todo impuesto y nada drenado, la presión queda indeterminada;
  - la errata Y = 2k de de Souza Neto (2008, ec. 7.155).
- **Por qué quedó fuera**: Están aceptados.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 049, 050, 051.
- **Dónde está anotado**: `CHANGELOG_v0.0.74.md` y `CHANGELOG_v0.0.77.md` («Lo encontrado»); `019-…/spec.md` (D19).

### Spec 020 — Complementos del SSR (v0.0.78–v0.0.82)

<a id="p-020-01"></a>
#### 020-01. La curva potencial en Rust

- **Plan (2026-12-17)**: spec 045, las leyes de Python a Rust (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Llevar la ley de la curva potencial (tipo 4) a `rust/`.
- **Por qué quedó fuera**: «AGENTS.md: un cambio en `rust/` lo elige ella». Se haría en una rama `dev/…`. El caso 055 tarda una hora por búsqueda.
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: `engine/reference/power_curve.py`. Rust delega la fase entera, coincide con la referencia a 1e-10 y no bit a bit.
- **Casos/fichas que lo piden**: 055.
- **Dónde está anotado**: `020-complementos-ssr/spec.md` (D10, D21, segunda vuelta de D10); `CHANGELOG_v0.0.78.md`.

<a id="p-020-02"></a>
#### 020-02. Otras formas de grieta (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La discreta ya se dibuja como junta (decirlo en la ayuda) y la franja sustituida es otro modelo.
- **Qué falta**: Dos formas de grieta:
  - la grieta discreta (con juntas);
  - la grieta que quita la franja y la sustituye por su peso como carga.
- **Por qué quedó fuera**: La discreta es de la 015: «quien quiera una grieta discreta la dibuja como junta». La de la franja sustituida es «otro modelo».
- **Depende de**: decisión de la propietaria; caso de validación.
- **Lo que ya hay**: La franja con σt = 0. Las juntas de la 015.
- **Casos/fichas que lo piden**: SLP-29, SLP-33.
- **Dónde está anotado**: `020-…/spec.md` (D2, D21).

<a id="p-020-03"></a>
#### 020-03. Agua de la grieta por nivel freático o piezométrica (resuelto en spec 041, v0.0.209)

- **Hecho (v0.0.209, 2027-01-02)**: los dos modos, con la superficie que la grieta nombra (D3); vienen también de un `.ogr`.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Que el agua de la grieta siga el nivel freático o una piezométrica.
- **Por qué quedó fuera**: «el nivel freático y la piezométrica del núcleo, fuera». Al abrir un `.ogr` de Slip2D, «No viene, y se dice».
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: `TensionCrackProperties.water_level_at` del núcleo, que ya tiene esos modos.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `020-…/spec.md` (D3, D20, D21).

<a id="p-020-04"></a>
#### 020-04. Alcance del sismo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No sin un caso que lo pida.
- **Qué falta**: Tres cosas:
  - el sismo sobre las cargas, los revestimientos, los bulones, las juntas y el agua embalsada;
  - la presión hidrodinámica;
  - el exceso de presión sísmico.
- **Por qué quedó fuera**: Ningún caso los pide.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: γ(kh, kv − 1) sobre el peso del terreno.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `020-…/spec.md` (D6, D20, D21).

<a id="p-020-05"></a>
#### 020-05. El dominio del pseudoestático

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Que cada caso nuevo con sismo mida la extensión de su dominio. La fuerza de masa actúa también en el terreno lejano.
- **Por qué quedó fuera**: Es una nota de la segunda vuelta: «un caso nuevo con sismo mide su dominio (como el 018)».
- **Depende de**: caso de validación; fuente (Kontoe, Pelecanos y Potts 2013, leído solo por su resumen).
- **Lo que ya hay**: El 053 usa el dominio de su fuente.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `020-…/spec.md` (segunda vuelta, D6); `CHANGELOG_v0.0.82.md`.

<a id="p-020-06"></a>
#### 020-06. c y W de la curva potencial (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Comprobar que al abrir el .ogr se avisa de que llega elástico y cerrar. Antes, comprobar en la spec 042 que al abrir el .ogr se avisa de que la curva potencial llega elástica.
- **Comprobado (2027-01-02, spec 042)**: con c o W distintos de cero, el informe de la apertura dice que su resistencia no tiene ley aquí y que el material llega elástico (`strength_not_brought`).
- **Qué falta**: La curva potencial con c ≠ 0 o W ≠ 0.
- **Por qué quedó fuera**: Esos valores «dejan la envolvente sin vértice en el eje y ningún caso los usa». Al abrir un `.ogr` con ellos, el material llega elástico.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: `PowerCurve` del núcleo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `020-…/spec.md` (D11, D20, D21).

<a id="p-020-07"></a>
#### 020-07. Propiedades variables (resuelto en spec 042, v0.0.217)

- **Hecho (v0.0.217, 2027-01-02)**: E y c con la distancia al terreno y por una tabla de cotas, también desde un `.ogr` (D32). φ, la residual y Hoek-Brown variables, y E variable con la consolidación, se cierran sin hacer: ningún caso los pide.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Cuatro cosas:
  - la variación de φ, de la resistencia residual y de Hoek-Brown;
  - la variación con la distancia al talud (RF-6 la pedía);
  - las funciones por puntos (`DiscreteFunction`);
  - la variación de E junto con la consolidación (se niega).
- **Por qué quedó fuera**: Ningún caso la pide o no tiene referencia. La de E con consolidación, porque el acoplamiento lee E por elemento.
- **Depende de**: caso de validación.
- **Lo que ya hay**: E y c por punto, desde una cota o desde la cima del estrato. El núcleo tiene `UndrainedDistanceToSlope` y `DiscreteFunction`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `020-…/spec.md` (D13, D14, D21).

<a id="p-020-08"></a>
#### 020-08. Otros criterios de equilibrio límite (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Cero casos y son de equilibrio límite; cerrar (SHANSEP solo si un caso lo pide).
- **Qué falta**: SHANSEP, la razón de tensión vertical, Barton-Bandis, el hiperbólico y la función por puntos (`CRIT-OTROS`).
- **Por qué quedó fuera**: Ningún caso los pide (cero casos).
- **Depende de**: caso de validación; fuente.
- **Lo que ya hay**: Los modelos del núcleo, solo de equilibrio límite.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `020-…/spec.md` (D21, «Contexto», «Fuera de alcance»).

<a id="p-020-09"></a>
#### 020-09. Fichas de la familia no cerradas

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Duncan y Wright (2005) para SLP-45/119 y Baker (2003) para SLP-32/95; las de datos incompletos, otro programa o sin documentar (Perry), cerrar.
- **Qué falta**: Las fichas de grieta, sismo y curva potencial que no se tomaron.
- **Por qué quedó fuera**: Por grupos:
  - SLP-03 y SLP-72: comparación con ACADS 1(d);
  - SLP-64, SLP-96 y SLP-102: datos incompletos o de otro programa;
  - SLP-30, SLP-91 y SLP-92: la ley está sin documentar (Perry 1993);
  - SLP-45 y SLP-119 (Duncan y Wright, que el borrador proponía para cerrar), SLP-32/95 (Baker, ej. 2), SLP-23 (caso de campo), SLP-78 caso 2 (comparación) y SLP-90, 93, 97, 98, 99 y 103 («cómo se modela, sin documentar»): no figuran entre los casos de D18.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: Los casos 052 a 056.
- **Casos/fichas que lo piden**: las listadas.
- **Dónde está anotado**: `020-…/spec.md` (D21; «Las fichas releídas»; «Validación numérica»).

<a id="p-020-10"></a>
#### 020-10. Clavos (SLP-99) (resuelto en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: el caso 101, comparación con OGR Slip2D y con los ocho programas de la fuente (D19): 1.016 con lados de 1 m, dentro de su abanico. **El factor no converge con la malla**: [042-02](#p-042-02). El dato sin resolver, en [042-05](#p-042-05).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Validar los clavos de suelo en el SSR.
- **Por qué quedó fuera**: La 014 (D10) dice que «VER-SLP-99 (SSR, comparación) es de la 020». La 020 dice que los clavos son «soporte de la fase 3». Ninguna de las dos lo cerró.
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: El bulón con interfaz de la 014 (el clavo).
- **Casos/fichas que lo piden**: VER-SLP-99.
- **Dónde está anotado**: `020-…/spec.md` («Contexto», «Fuera de alcance»); `014-bulones/spec.md` (D10).

<a id="p-020-11"></a>
#### 020-11. Geosintéticos con grieta (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: SLP-90 está «sin documentar cómo se modela» (020-09).
- **Qué falta**: Los casos de grieta que llevan geosintéticos.
- **Por qué quedó fuera**: Es una duda abierta del borrador («¿vienen aquí o a la fase 3?») sin una decisión que la nombre en D1–D22.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: El geosintético de la 016.
- **Casos/fichas que lo piden**: SLP-90 (duda 13 de S06).
- **Dónde está anotado**: `020-…/spec.md` («Dudas abiertas»).

<a id="p-020-12"></a>
#### 020-12. Sismo dinámico, acelerogramas y Newmark (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Es de equilibrio límite (Slip2D); el filtro y la corrección de línea base del registro sí, con fuente (Boore y Bommer 2005).
- **Qué falta**: El análisis de Newmark (bloque deslizante) y los acelerogramas sobre el talud.
- **Por qué quedó fuera**: Son de la fase 7. El dinámico por elementos finitos llegó con la 028 (resuelto en parte en spec 028). La 028 deja fuera el filtro y la línea base del registro.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: La spec 028.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `020-…/spec.md` («Fuera de alcance», D20); `028-dinamico/spec.md` (D28).

<a id="p-020-13"></a>
#### 020-13. Mohr-Coulomb con c = 0 en una superficie libre (resuelto en spec 038, v0.0.184)

- **Hecho (v0.0.184, 2026-12-29)**: el vértice con c = 0 tiene rigidez con cualquier dilatancia, y el caso 054 se corre con la c = 0 de su ficha (v0.0.186, D8).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Rigidez en el vértice del cono. Con c = 0 en una superficie libre, el motor no tiene rigidez allí y aparecen colapsos falsos. Con ψ = 0, el retorno al vértice se niega.
- **Por qué quedó fuera**: Es un fallo conocido del motor (spec 016). Se rodeó dando al terraplén del 054 una c de 0.1 kPa.
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: La práctica de c = 0.1 kPa, dicha con el resultado.
- **Casos/fichas que lo piden**: 054 (SLP-46).
- **Dónde está anotado**: `020-…/spec.md` (segunda vuelta, D18 y D19); `CHANGELOG_v0.0.82.md`.

<a id="p-020-14"></a>
#### 020-14. Fuentes no conseguidas

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Buscar Duncan y Wright (2005), Gibson (1967) y Baker (2003) primero; las demás, si no se consiguen, cerrar con lo deducido en comprobaciones/.
- **Qué falta**: Las fuentes de los casos y de las funciones:
  - Gibson (1967);
  - Craig (1997);
  - Perry (1993);
  - Baker (2003);
  - Miller (1988);
  - Charles y Soares (1984);
  - Loukidis et al. (2003);
  - Giam y Donald (1989);
  - Duncan y Wright (2005);
  - Balmer (1952);
  - una fuente de la grieta de tracción en un continuo por elementos finitos;
  - una fuente del método pseudoestático.
- **Por qué quedó fuera**: «No están». Lo que se podía deducir se dedujo en `comprobaciones/` (`gibson.py`, `curva_potencial.py`).
- **Depende de**: fuente.
- **Lo que ya hay**: Hoek (2023); Jaeger, Cook y Zimmerman (2007); Griffiths y Lane (1999).
- **Casos/fichas que lo piden**: 052 a 056.
- **Dónde está anotado**: `020-…/spec.md` («Las fuentes», «Fuentes por conseguir»).

<a id="p-020-15"></a>
#### 020-15. Hallazgos aceptados y observaciones técnicas (resuelto en spec 039, v0.0.198)

- **Hecho (v0.0.198, 2026-12-31)**: E0 casi nulo está en el tema «Elastic materials, elements and mesh» de la ayuda, con su traducción, y además el programa avisa (spec 039, D14); la memoria de la LU con varios estudios a la vez y el conjunto de procesos desde la entrada estándar, en `docs/motor/reduccion.md`, «Los estudios con guiones».
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Nada que programar. Quedan anotados:
  - el borde del 054 a, aceptado hasta un 5.5 % (resuelto en v0.0.82);
  - el 056, que pasó al equilibrio límite del mismo modelo (resuelto en v0.0.82);
  - con E0 cerca de 0 en la superficie, la malla no converge (D12; dicho en la ayuda);
  - la LU de `faer` con 25 787 T6 se queda sin memoria con varios estudios a la vez;
  - el pool de procesos no funciona en Windows si el estudio se lanza desde la entrada estándar.
- **Por qué quedó fuera**: Están aceptados o dichos.
- **Depende de**: nada (las de memoria y procesos: plataforma).
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 052, 053, 054, 056.
- **Dónde está anotado**: `CHANGELOG_v0.0.81.md`, `CHANGELOG_v0.0.82.md`; `020-…/spec.md` (cabecera, D12, D18).

### Spec 021 — Cuadriláteros y malla mapeada (v0.0.83–v0.0.87)

<a id="p-021-01"></a>
#### 021-01. Plasticidad con cuadriláteros

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Abrir con cuadriláteros:
  - Drucker-Prager, Hoek-Brown y la curva potencial con Q4 y Q8 (hoy solo con T6);
  - Mohr-Coulomb con Q4 en axisimetría.

  Lo abierto es Mohr-Coulomb con Q4 y Q8 en deformación plana y con Q8 en axisimetría. Por herencia, también Cam-Clay, el endurecimiento y Hardening Soil con T6 y Q8.
- **Por qué quedó fuera**: «La regla `plasticity_not_validated` se abre solo donde un caso de esta spec valide».
- **Depende de**: caso de validación.
- **Lo que ya hay**: La tabla `VALIDATED`; los casos 058 a 060.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `021-cuadrilateros-y-malla-mapeada/spec.md` (D6); `CHANGELOG_v0.0.87.md` («Lo demás»).

<a id="p-021-02"></a>
#### 021-02. Lo que se niega con cuadriláteros (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La malla mapeada con T6 lo cubre; cerrar. El flujo pediría Q4/Q8 a OGR-Core.
- **Qué falta**: Con Q4 y Q8 se niegan juntas, interfaces estructurales, pilotes, geosintéticos, elementos infinitos, bulones, revestimientos, el flujo por elementos finitos (`fem`) y la consolidación.
- **Por qué quedó fuera**: «Ningún caso de la spec los usa con cuadriláteros; cada uno, cuando un caso lo pida». La malla de juntas parte nudos de triángulos y el flujo del núcleo es de triángulos. La XFEM de la 031 también niega los cuadriláteros.
- **Depende de**: caso de validación. El flujo, además, depende del núcleo (es de triángulos).
- **Lo que ya hay**: Con malla mapeada de T3 o T6, todo eso funciona.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `021-…/spec.md` (D12, RF-8, «Fuera de alcance»).

<a id="p-021-03"></a>
#### 021-03. Mallado no estructurado de cuadriláteros (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Owen et al. (1999, Q-Morph) o Remacle et al. (2012, Blossom-Quad); si no, cerrar: la mapeada cubre los cuadriláteros.
- **Qué falta**: Q4 y Q8 en las mallas graduada y uniforme.
- **Por qué quedó fuera**: «Sin fuente de mallado no estructurado de cuadriláteros».
- **Depende de**: fuente.
- **Lo que ya hay**: Las mallas mapeada, radial, de cuarto de corona y de rectángulo.
- **Casos/fichas que lo piden**: el diálogo D02 del programa de referencia los ofrece.
- **Dónde está anotado**: `021-…/spec.md` (D9, «Fuera de alcance»).

<a id="p-021-04"></a>
#### 021-04. Mezcla de triángulos y cuadriláteros (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin caso y obliga a cambiar la interfaz de variantes (k fija).
- **Qué falta**: Admitir varios tipos de elemento en un modelo.
- **Por qué quedó fuera**: «Lo que hay; sin un caso que pida la mezcla». La interfaz de las variantes pasa una k fija por llamada.
- **Depende de**: caso de validación.
- **Lo que ya hay**: Un tipo de elemento por modelo.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `021-…/spec.md` (D4, «Fuera de alcance»).

<a id="p-021-05"></a>
#### 021-05. Otros elementos e integraciones (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: la regla de 3 × 3 para el Q8, como opción (D15). El Lagrange de nueve nudos, los de orden superior, B-bar y el refinamiento adaptativo se quedan fuera, como decidió la 021: ninguna ficha los pide.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Cinco cosas:
  - el elemento de nueve nudos (Lagrange);
  - elementos de orden superior o incompatibles;
  - B-bar y otras mejoras del Q4;
  - la regla de 3 × 3;
  - el refinamiento adaptativo.
- **Por qué quedó fuera**: «ninguna ficha lo pide». Hughes (1980) no está. La de 3 × 3, «regla 7: nadie la pide».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: Gauss 2 × 2. La 028 usa 3 × 3 solo para la masa de Q4 y Q8.
- **Casos/fichas que lo piden**: un Q8 solo con 2 × 2 tiene un modo de energía nula, que afecta a STR-13 y STR-29 («o la regla de 3 × 3 si un caso la pide»).
- **Dónde está anotado**: `021-…/spec.md` (D2, D3, D6, «Consecuencias», «Fuera de alcance»).

<a id="p-021-06"></a>
#### 021-06. Malla mapeada: limitaciones (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: la razón de crecimiento, también en un arco y en la malla mapeada (D11). Las ventanas con la malla mapeada y el círculo de cuatro arcos se cierran sin hacer: el círculo se malla con un núcleo cuadrado.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Tres cosas:
  - la razón de crecimiento por segmento («graduar con bloques, de momento»);
  - las ventanas con la malla `mapped` (se niegan);
  - un círculo de cuatro arcos (se rechaza; se malla con un núcleo cuadrado y cuatro bloques).
- **Por qué quedó fuera**: Están en «Fuera de alcance» o los rechaza el jacobiano.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: `mesh/mapped.py`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `021-…/spec.md` («Fuera de alcance», D8, «Casos límite»); `plan.md`; `CHANGELOG_v0.0.84.md`.

<a id="p-021-07"></a>
#### 021-07. Calidad del Q8 y variante de NumPy (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Son decisiones ya tomadas y dichas (D7 y corrección de RF-1); nada que hacer.
- **Qué falta**: Dos cosas:
  - el det J del Q8 es un mínimo muestreado, no exacto;
  - la variante de NumPy (la de la prueba de concepto) no sirve para cuadriláteros y no se mantiene.
- **Por qué quedó fuera**: Son decisiones dichas: D7 y la corrección de RF-1.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `021-…/spec.md` (D7, RF-1); `CHANGELOG_v0.0.83.md`.

<a id="p-021-08"></a>
#### 021-08. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados por la propietaria el 2026-12-12; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - el Q4 con ψ = 30° solo cumple con 64 × 256;
  - el 060 solo cumple con h0 = 0.125, fuera de la familia escrita;
  - las zapatas con Q8 piden las 50 iteraciones por defecto;
  - el Q8 no converge antes que el T6 en las zapatas;
  - no se reproduce el «menos del 1 % con 135 Q8» de de Souza Neto, cuya malla no está impresa.
- **Por qué quedó fuera**: Aceptados por la propietaria el 2026-12-12.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 058, 059, 060.
- **Dónde está anotado**: `CHANGELOG_v0.0.87.md`; `021-…/spec.md` (cabecera).

<a id="p-021-09"></a>
#### 021-09. Fuentes que completarían D6 y D8 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La spec dice «ninguna imprescindible»; reabrir con Hughes (1980) solo si se aborda B-bar (021-05).
- **Qué falta**: Hughes (1980, B-bar); Nagtegaal, Parks y Rice (1974); Gordon y Hall (1973); Hinton y Campbell (1974).
- **Por qué quedó fuera**: «Ninguna imprescindible».
- **Depende de**: fuente.
- **Lo que ya hay**: Zienkiewicz y Taylor (2000).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `021-…/spec.md` («Fuentes por conseguir»).

<a id="p-021-10"></a>
#### 021-10. Casos del índice que nombran cuadriláteros

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Las fichas que piden Q4 o Q8: `EL-Q4` (STR-03, -07, -15, -21, -30; CON-10, -11; DYN-05 a -09; GW-09) y `EL-Q8` (STR-11, -18, -19; CON-07, entre otras).
- **Por qué quedó fuera**: «Ninguno lo necesita por la física». No comprobé cuáles cerraron las specs posteriores.
- **Depende de**: caso de validación.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: las listadas.
- **Dónde está anotado**: `021-…/spec.md` («Contexto», «Las fichas releídas»).

### Spec 022 — Elasticidad anisótropa, banco de ensayos y Duncan-Chang (v0.0.88–v0.0.97)

<a id="p-022-01"></a>
#### 022-01. Las zapatas 063 y 064 fuera de tolerancia

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Que las dos zapatas con Duncan-Chang cumplan su tolerancia. 063 queda un 49 % por encima de la fuente a 1.5 t/ft². 064 se hunde entre 5 y 10 psi. Siguen así:
  - sin malla fijada;
  - pendientes en la suite (`PENDING`) con su motivo.

  No se comprobó la causa: las mallas de 1970, la tensión inicial K0, la geometría del pozo o la zapata. Tampoco se esperaron las corridas de 063 con r = 3 y 4 y cuatro escalones, ni la de 064 con r = 4 y uno (más de 30 minutos cada una).
- **Por qué quedó fuera**: Son hallazgos aceptados por la propietaria. «Lo que lo explique … no se ha comprobado».
- **Depende de**: caso de validación; fuente (las mallas de Duncan y Chang 1970, y la tensión inicial que la fuente no da); decisión de la propietaria.
- **Lo que ya hay**: El escalón de D33; `comprobaciones/estudio_063_064.py` y `.txt`; `tests/_footings_022.py`.
- **Casos/fichas que lo piden**: 063 (VER-STR-15), 064 (VER-STR-14).
- **Dónde está anotado**: `022-elasticidad-anisotropa-y-no-lineal/spec.md` (cabecera, «Los RF, uno a uno», criterios de finalización); `tasks.md` (T18, T19); `CHANGELOG_v0.0.95.md` a `CHANGELOG_v0.0.97.md`.

<a id="p-022-02"></a>
#### 022-02. «Seguimiento» de las fichas (resuelto en spec 039, v0.0.198)

- **Hecho (v0.0.198, 2026-12-31)**: con el OK de la propietaria, el cierre de la 022 está escrito en el «Seguimiento» de VER-STR-14 y -15; el de VER-STR-29 ya estaba.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Escribir el «Seguimiento» de VER-STR-14, -15 y -29. Están fuera del repositorio, «para la propietaria».
- **Por qué quedó fuera**: Las fichas no están en el repositorio.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: VER-STR-14, -15, -29.
- **Dónde está anotado**: `CHANGELOG_v0.0.97.md`; `022-…/tasks.md` (T19).

<a id="p-022-03"></a>
#### 022-03. Duncan-Chang: lo que no se trae (resuelto en spec 042, v0.0.217)

- **Hecho (v0.0.217, 2027-01-02)**: φ = φ0 − Δφ log10(σ3/pa), contra la presa de Oroville de Duncan et al. (1980) (D30). El módulo volumétrico en rotura se cierra sin hacer: la fuente no dice nada de él.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Dos cosas:
  - mantener el módulo volumétrico en rotura (quitaría la dependencia de los escalones cerca del hundimiento);
  - el ángulo de rozamiento variable con σ3 (φ0 y Δφ de Duncan et al. 1980, págs. 30–31).
- **Por qué quedó fuera**: «no tiene fuente para esta ley: no se hace». El ángulo variable, «Lo que no se trae».
- **Depende de**: fuente.
- **Lo que ya hay**: `engine/reference/duncan_chang.py`.
- **Casos/fichas que lo piden**: 063, 064.
- **Dónde está anotado**: `022-…/spec.md` (D33, «Revisión del 2026-12-13»); `CHANGELOG_v0.0.96.md`.

<a id="p-022-04"></a>
#### 022-04. Duncan-Chang con otras funciones (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente ni caso; cerrar como negación dicha.
- **Qué falta**: Duncan-Chang con el SSR, el no drenado de la 019, la consolidación, los elementos infinitos y las variaciones con la profundidad. Hoy se niega.
- **Por qué quedó fuera**: «ni la fuente ni la spec 009 tienen regla para reducir esta ley». La fuente hace el no drenado en totales.
- **Depende de**: fuente.
- **Lo que ya hay**: La regla `duncan_chang`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `022-…/spec.md` (D29).

<a id="p-022-05"></a>
#### 022-05. Otras elasticidades no lineales y viscoelásticas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin caso ni fuente.
- **Qué falta**: Las elasticidades no lineales de T07a §3 (el potencial en p y la degradación del corte) y las viscoelásticas.
- **Por qué quedó fuera**: «Sin caso ni fuente».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: ninguno del índice.
- **Dónde está anotado**: `022-…/spec.md` (D11, «Fuera de alcance»).

<a id="p-022-06"></a>
#### 022-06. Anisotropía: lo que falta (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide y la 025 cubre la resistencia por planos.
- **Qué falta**: Cuatro cosas:
  - la plasticidad anisótropa (la ley es elástica sola);
  - la orientación punto a punto (la superficie anisótropa del núcleo);
  - la anisótropa con elementos infinitos;
  - la anisótropa con E variable, con el no drenado y con la consolidación (se niegan).
- **Por qué quedó fuera**: «Ningún caso pide plasticidad anisótropa». El acoplamiento con una rigidez anisótropa no tiene fuente aquí. Los elementos infinitos piden E y ν isótropos.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: `engine/reference/anisotropic.py`. La resistencia por planos llegó en la 025 (resuelto en parte en spec 025).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `022-…/spec.md` (D5, D8, RF-5, «Fuera de alcance»).

<a id="p-022-07"></a>
#### 022-07. La anisótropa y Duncan-Chang en Rust

- **Plan (2026-12-17)**: spec 045, las leyes de Python a Rust (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Llevar los tipos 5 y 6 a `rust/`.
- **Por qué quedó fuera**: «sería una rama `dev/…` que ella elige». Mientras tanto, el diálogo dice que es «más lento».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: La referencia en Python (`PYTHON_ONLY`).
- **Casos/fichas que lo piden**: 061, 062.
- **Dónde está anotado**: `022-…/spec.md` (D9, D30).

<a id="p-022-08"></a>
#### 022-08. Banco de ensayos: lo que falta (resuelto en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: el corte directo de una junta en el banco, igual al caso 032 a 1e-9 (D18). El no drenado con la presión del agua y guardar ensayos se cierran sin hacer: ningún caso los pide.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Tres cosas:
  - el ensayo no drenado con presión intersticial (el banco es drenado);
  - el corte directo de juntas (RF-7 de la 015);
  - guardar los ensayos en el proyecto.

  La 022 mandó el corte directo a la 025, y **la 025 no lo hizo**: trajo el cortante libre, no el corte directo.
- **Por qué quedó fuera**: El no drenado es de la 019 y el corte directo de la 025. Guardar el ensayo: «sin un caso que pida guardarlo».
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: `engine/laboratory.py` con el cortante libre (025) y el volumen constante (εv = 0) en lugar del no drenado (023 y 024).
- **Casos/fichas que lo piden**: VER-JNT-22, VER-JNT-23 (corte directo; el caso 032 ya lo hace fuera del banco).
- **Dónde está anotado**: `022-…/spec.md` (D12, D16, «Fuera de alcance», «Consecuencias»).

<a id="p-022-09"></a>
#### 022-09. Ensayo con la anisótropa girada (resuelto en spec 025)

- **Qué falta**: Ensayar en el banco una ley anisótropa con α ≠ 0° o 90°, que acopla el cortante.
- **Por qué quedó fuera**: El banco la negaba por no ser un estado homogéneo.
- **Depende de**: nada. Resuelto en spec 025 (D17, cortante libre): «también la anisótropa girada de la 022».
- **Lo que ya hay**: El cortante libre.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `022-…/plan.md` («El banco»); `CHANGELOG_v0.0.90.md`; `CHANGELOG_v0.0.106.md`.

<a id="p-022-10"></a>
#### 022-10. Esquemas descartados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Esquemas medidos y rechazados (D25, D33); reabrir la sustepping solo si 022-01 lo pide.
- **Qué falta**: La sustepping de Potts y Zdravković (ap. IX.1.6), y el Newton completo o modificado con Duncan-Chang.
- **Por qué quedó fuera**: «No se hace» la sustepping. Los Newton se midieron y se rechazaron (ninguno pasa de 5 psi en el 064).
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: El esquema de D25 (en el punto) y el de D33 (en el cálculo).
- **Casos/fichas que lo piden**: 064.
- **Dónde está anotado**: `022-…/spec.md` (D25, D33); `CHANGELOG_v0.0.96.md`.

<a id="p-022-11"></a>
#### 022-11. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar Amadei (1983) y Tomlinson (2001); si no se consiguen, cerrar: el 061 está comprobado como identidad.
- **Qué falta**: Tomlinson (2001), Amadei (1983), Lekhnitskii (1963, 1968) y Christensen (1979).
- **Por qué quedó fuera**: «sin copia». Amadei «completaría D19».
- **Depende de**: fuente.
- **Lo que ya hay**: La solución del 061 comprobada como identidad (`comprobaciones/lekhnitskii.py`).
- **Casos/fichas que lo piden**: VER-STR-08, -14, -15.
- **Dónde está anotado**: `022-…/spec.md` («Fuentes por conseguir»).

<a id="p-022-12"></a>
#### 022-12. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados el 2026-12-13; Duncan-Chang ya resuelto en la parte F.
- **Qué falta**: Nada que programar. Quedan anotados:
  - en la probeta, la deformación se impone en todos los nudos;
  - dos erratas de Jaeger, Cook y Zimmerman (5.182 y 5.191), sin uso;
  - la ficha no dice la notación de ν (con la del programa de referencia, ux sería un 9 % mayor);
  - el 062 pasa de 200 a 400 escalones.

  Duncan-Chang a la espera de su fuente (D1) quedó resuelto en la misma spec, en la parte F.
- **Por qué quedó fuera**: Aceptados el 2026-12-13.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 061, 062.
- **Dónde está anotado**: `CHANGELOG_v0.0.88.md`, `v0.0.90`, `v0.0.92`, `v0.0.95`; `022-…/spec.md` (cabecera).

### Spec 023 — Cam-Clay modificado (v0.0.98–v0.0.101)

<a id="p-023-01"></a>
#### 023-01. Variantes de Cam-Clay no hechas (resuelto en spec 042, v0.0.217)

- **Hecho (v0.0.217, 2027-01-02)**: G = g pc, contra la §9.7.2 de Potts y Zdravković (1999): el caso 103, al 0.7 % (D29). Cam-Clay original y M(θ) se cierran sin hacer: ningún caso los pide y Peric (2006) no está.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Tres cosas:
  - Cam-Clay original (RF-2);
  - G = g p0′ (la tercera opción de la fuente);
  - M dependiente del ángulo de Lode (hoy M es constante, también en deformación plana).
- **Por qué quedó fuera**: «ningún caso lo pide». Peric (2006), con tres invariantes, no está. El plan de desarrollo, en la fase 5, nombraba «Cam-Clay y Cam-Clay modificado».
- **Depende de**: caso de validación; fuente (Peric 2006).
- **Lo que ya hay**: `engine/reference/cam_clay.py`. La comparación de la §9.7.2 (con G = g p0′) se hace contra la referencia de los tests.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-cam-clay/spec.md` (D1, D2, D6, «Fuera de alcance»).

<a id="p-023-02"></a>
#### 023-02. T3 y Q4, y ningún caso de contorno

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Validar la ley con T3 y Q4, y con un problema de contorno. Hoy solo se valida en estados homogéneos.
- **Por qué quedó fuera**: El flujo es isócoro y no hay prueba de bloqueo. «**Para revisión de la propietaria**: no hay un caso de contorno con esta ley en el índice».
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: `VALIDATED` con T6 y Q8; el caso 065.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-…/spec.md` (D16, «Dudas abiertas»); `CHANGELOG_v0.0.98.md`.

<a id="p-023-03"></a>
#### 023-03. Cam-Clay con otras funciones

- **Plan (2026-12-17)**: spec 047, Cam-Clay con la consolidación acoplada (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Cam-Clay con el SSR, el acoplamiento de la 019, los elementos infinitos, las variaciones y los valores por punto. Hoy se niega.
- **Por qué quedó fuera**: «reducir M no tiene fuente aquí». Lo demás, «hasta que un caso lo valide».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: El no drenado en el banco a volumen constante, validado contra (VII.29)–(VII.30).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-…/spec.md` (D13, D14, RF-10).

<a id="p-023-04"></a>
#### 023-04. Regularización del ablandamiento del lado seco (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir una fuente de regularización (Brinkgreve 1994 o Galavi y Schweiger 2010); tratar junto con 024-04; si no, cerrar con el aviso DRY.
- **Qué falta**: Regularizar el ablandamiento y tratar la localización.
- **Por qué quedó fuera**: Está en «Fuera de alcance». Solo se avisa una vez de la dependencia de la malla.
- **Depende de**: fuente.
- **Lo que ya hay**: El bit `DRY` y su aviso.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-…/spec.md` (D12, «Fuera de alcance»).

<a id="p-023-05"></a>
#### 023-05. Cam-Clay en Rust

- **Plan (2026-12-17)**: spec 045, las leyes de Python a Rust (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Llevar el tipo 7 a `rust/`. La identidad Python–Rust de RF-7 no se aplica.
- **Por qué quedó fuera**: «una rama `dev/…` la elige ella».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: La referencia en Python.
- **Casos/fichas que lo piden**: 065.
- **Dónde está anotado**: `023-…/spec.md` (D1, RF-7).

<a id="p-023-06"></a>
#### 023-06. Casquete común con la 024 y la 026 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Reabrir si surge un tercer uso.
- **Qué falta**: Decidir la pieza común de la elástica volumétrica y del endurecimiento. La D22 dice «la pieza común se decide allí». Ni la 024 (sin casquete) ni la 026 (su propio casquete) la decidieron.
- **Por qué quedó fuera**: «Sin un segundo uso no hay forma que compartir».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: Las funciones en el módulo de la ley.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-…/spec.md` (D22).

<a id="p-023-07"></a>
#### 023-07. Sustepping de Sloan (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin tangente consistente y Borja basta.
- **Qué falta**: La sustepping de Sloan (1987).
- **Por qué quedó fuera**: «No se hace … (sin tangente consistente)».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: El retorno de Borja, de primer orden.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-…/spec.md` (D9).

<a id="p-023-08"></a>
#### 023-08. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La spec dice que no hacen falta; las de pago quedan anotadas en «Las fuentes».
- **Qué falta**: Peric (2006), Borja y Lee (1990), Borja (1991), Wood (1990), Roscoe y Burland (1968) y Roscoe y Schofield (1963).
- **Por qué quedó fuera**: «de pago, sin copia local … No hacen falta».
- **Depende de**: fuente.
- **Lo que ya hay**: Potts y Zdravković (1999); de Souza Neto et al. (2008).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `023-…/spec.md` («Las fuentes»).

<a id="p-023-09"></a>
#### 023-09. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados el 2026-12-13; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - la tabla 13.1 del manual lleva λ y κ cambiados (anotado en S06 y en la ficha);
  - la errata de la (IX.83);
  - el margen de 16 subescalones es corto (0.97 %; con 32, 0.48 %);
  - en la §9.7.2, la fuente no dice cómo actualiza v (−0.6 %).
- **Por qué quedó fuera**: Aceptados el 2026-12-13.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 065 (VER-STR-13).
- **Dónde está anotado**: `CHANGELOG_v0.0.98.md`, `v0.0.101`; `023-…/spec.md` (cabecera, D4).

### Spec 024 — Endurecimiento y ablandamiento (v0.0.102–v0.0.105)

<a id="p-024-01"></a>
#### 024-01. El modelo de Pietruszczak y VER-CNS-01

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Pietruszczak (2010) y Schanz y Vermeer (1996); si no, cerrar VER-CNS-01 como no validable (queda la comparación 068 G).
- **Qué falta**: El modelo del catálogo de Pietruszczak (2010): tan φ hiperbólica en la deformación desviadora, potencial logarítmico y casquete. Con él, la ficha `VER-CNS-01`, que sigue PENDIENTE. La duda 11 (el φ de la Hostun densa) también queda sin resolver.
- **Por qué quedó fuera**: «sin el libro no hay fórmula comprobable». Los parámetros de la ficha son de otra formulación y están ajustados a curvas. La duda 11 necesita Schanz y Vermeer (1996). En la 026 se hizo con Hostun una comparación (068 G), no una validación (resuelto en parte en spec 026).
- **Depende de**: fuente (Pietruszczak 2010; Schanz y Vermeer 1996); caso de validación.
- **Lo que ya hay**: La ley de Vermeer y de Borst (1984); la comparación del 068 G.
- **Casos/fichas que lo piden**: VER-CNS-01.
- **Dónde está anotado**: `024-endurecimiento-y-ablandamiento/spec.md` (D1, D21); `CHANGELOG_v0.0.105.md`; `026-…/spec.md` (D18).

<a id="p-024-02"></a>
#### 024-02. Mecanismos y elasticidades no hechos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hardening Soil de la 026 ya trae casquete.
- **Qué falta**: Cuatro cosas:
  - el casquete;
  - el corte a tracción;
  - el Mohr-Coulomb con casquete;
  - las otras elasticidades del catálogo.
- **Por qué quedó fuera**: «ningún caso los pide … cada opción necesita su validación».
- **Depende de**: caso de validación.
- **Lo que ya hay**: Solo el mecanismo de corte.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `024-…/spec.md` (D5, D11, D23).

<a id="p-024-03"></a>
#### 024-03. La ley con otras funciones (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente; T3/Q4 junto con el caso de contorno de 023-02. La parte de T3 y Q4 va con el caso de contorno de Cam-Clay, 023-02 (spec 043).
- **Qué falta**: La ley con el SSR, el acoplamiento de la 019, las variaciones y los valores por punto (hoy se niega). Además, la validación con T3 y Q4.
- **Por qué quedó fuera**: «no hay fuente para decidir qué se reduce». T3 y Q4, «sin un caso de contorno no hay prueba de su bloqueo».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: La regla `strain_hardening`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `024-…/spec.md` (D12, D13, D14).

<a id="p-024-04"></a>
#### 024-04. Regularización del ablandamiento (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Misma raíz que 023-04: fuente de regularización (Brinkgreve 1994 o Galavi y Schweiger 2010); si no, cerrar con el aviso SOFTENING.
- **Qué falta**: Regularizar el ablandamiento y la localización en bandas de corte. Un túnel con εᶜ = 1 % no converge.
- **Por qué quedó fuera**: Está en «Fuera de alcance». Es el aviso de la fuente.
- **Depende de**: fuente.
- **Lo que ya hay**: El bit `SOFTENING` y su aviso.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `024-…/spec.md` (D9, «Fuera de alcance»); `CHANGELOG_v0.0.103.md`.

<a id="p-024-05"></a>
#### 024-05. La ley en Rust y la tabla

- **Plan (2026-12-17)**: spec 045, las leyes de Python a Rust (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Llevar el tipo 8 a `rust/`. Hoy una ley rehecha de su fila del archivo de resultados no integra, porque la tabla viaja con el objeto de la ley.
- **Por qué quedó fuera**: «Ensanchar la tabla obliga a cambiar Rust (comprueba 16 columnas)».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: `Geometry.laws`.
- **Casos/fichas que lo piden**: 066.
- **Dónde está anotado**: `024-…/spec.md` (D1, D24); `CHANGELOG_v0.0.102.md`.

<a id="p-024-06"></a>
#### 024-06. Modelos de T07b §2 y §3 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Identificar las publicaciones originales de T07b §2 y §3 y buscarlas; si no se consiguen.
- **Qué falta**: Los modelos de rozamiento movilizado de T07b §2 y §3.
- **Por qué quedó fuera**: Se mandaron a la 026, y la 026 (D1) también los dejó fuera por falta de publicación original.
- **Depende de**: fuente.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `024-…/spec.md` (D23); `026-…/spec.md` (D1).

<a id="p-024-07"></a>
#### 024-07. Probeta con las dos direcciones en deformación (resuelto en spec 042, v0.0.217)

- **Hecho (v0.0.217, 2027-01-02)**: ya lo había resuelto la v0.0.138; ahora tiene su test (D28).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Calcular en la probeta del banco un ensayo con las dos direcciones en deformación (el de volumen constante). Sin ningún grado de libertad libre, salía «zero-size array». Es anterior a esta spec, «dicho y sin cambiar».
- **Por qué quedó fuera**: Regla 6: se dice y no se cambia aquí.
- **Depende de**: nada. **Posiblemente resuelto en v0.0.138** (spec 030: «La referencia resuelve una fase sin ningún grado de libertad libre»). Ese changelog no nombra la 024 ni el banco, y no lo comprobé. La D15 de la 026 dice que el banco a volumen constante «ya puede hacerse».
- **Lo que ya hay**: El punto lo calcula.
- **Casos/fichas que lo piden**: 066 (D).
- **Dónde está anotado**: `CHANGELOG_v0.0.105.md`; `024-…/spec.md` (cabecera); `comprobaciones/estudio_066_probeta.txt`; `CHANGELOG_v0.0.138.md`.

<a id="p-024-08"></a>
#### 024-08. Fuentes no conseguidas

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Misma raíz que 024-01 (Pietruszczak, Schanz y Vermeer); las demás no son imprescindibles: cerrar si no aparecen.
- **Qué falta**: Pietruszczak (2010), Schanz y Vermeer (1996), Castro (1969), Kolymbas y Wu (1990), Alshibli y Sture (2000), Widulinski et al. (2009), Vermeer (1978, 1984) y Rowe (1962/1971).
- **Por qué quedó fuera**: «de pago o sin copia local».
- **Depende de**: fuente.
- **Lo que ya hay**: Vermeer y de Borst (1984); de Borst (1986).
- **Casos/fichas que lo piden**: VER-CNS-01.
- **Dónde está anotado**: `024-…/spec.md` («Las fuentes»).

<a id="p-024-09"></a>
#### 024-09. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados el 2026-12-14; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - la errata o aproximación del ritmo de κ tras la (7.4);
  - los picos de la fig. 7.3 confirmados;
  - ψ y ν del 066 (A) son nuestros, porque la figura no los da.
- **Por qué quedó fuera**: Aceptados el 2026-12-14.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 066.
- **Dónde está anotado**: `CHANGELOG_v0.0.102.md`; `024-…/spec.md` (D2, D15).

### Spec 025 — Roca diaclasada (v0.0.106–v0.0.109)

<a id="p-025-01"></a>
#### 025-01. Rigidez propia de los planos (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin caso.
- **Qué falta**: Que kn y ks de la propiedad de junta actúen en una familia. Sería la rigidez equivalente de JCZ, cap. 12, con la elasticidad anisótropa de la 022.
- **Por qué quedó fuera**: «otra spec, si un caso la pide».
- **Depende de**: caso de validación.
- **Lo que ya hay**: La anisótropa de la 022.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-roca-diaclasada/spec.md` (D4, «Fuera de alcance»).

<a id="p-025-02"></a>
#### 025-02. Otros criterios (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin caso ni fuente (Mercer 2012, 2013).
- **Qué falta**: Los criterios anisótropos de equilibrio límite de T07c §5 y el criterio hiperbólico de junta.
- **Por qué quedó fuera**: Los de T07c §5, «sin fuente citable de elementos finitos (Mercer no está)». El hiperbólico, «015, D1: sin fuente».
- **Depende de**: fuente (Mercer 2012, 2013).
- **Lo que ya hay**: `AnisotropicLinear` y otros en el núcleo, sin potencial.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-…/spec.md` (D3, D7).

<a id="p-025-03"></a>
#### 025-03. Orientación, axisimetría, agua y más familias (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide.
- **Qué falta**: Cinco cosas:
  - la orientación desde el buzamiento y su dirección;
  - la superficie anisótropa del núcleo;
  - la axisimetría;
  - la presión de agua en los planos;
  - más de 3 familias (el algoritmo las admite; la interfaz y las reglas no).
- **Por qué quedó fuera**: «el modelo no tiene norte»; «en axisimetría serían conos»; ningún caso lo pide.
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-…/spec.md` (D3, D6, D14, «Fuera de alcance»).

<a id="p-025-04"></a>
#### 025-04. La ley con otras funciones (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No sin caso.
- **Qué falta**: Tres cosas:
  - la ley con el acoplamiento de la 019, las variaciones y los valores por punto;
  - el término viscoso de la 011 en la matriz;
  - el camino regularizado (no se elige con `marks_mechanisms`).
- **Por qué quedó fuera**: «Lo que se valida aquí».
- **Depende de**: caso de validación.
- **Lo que ya hay**: La regla `jointed_rock`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-…/spec.md` (D11, D15); `plan.md` («El motor»).

<a id="p-025-05"></a>
#### 025-05. La ley en Rust

- **Plan (2026-12-17)**: spec 045, las leyes de Python a Rust (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Llevar el tipo 9 a `rust/`.
- **Por qué quedó fuera**: «La tabla tiene 16 columnas y Rust comprueba el ancho».
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: La referencia en Python.
- **Casos/fichas que lo piden**: 067.
- **Dónde está anotado**: `025-…/spec.md` (D13).

<a id="p-025-06"></a>
#### 025-06. El algoritmo sin una fuente que lo describa entero (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar Zienkiewicz y Pande (1977) y Azami et al. (2012); si no se consiguen, cerrar como hallazgo aceptado (defensas y mínimos cuadrados).
- **Qué falta**: Una fuente del retorno de una roca con planos difuminados. Con flujo no asociado, el conjunto activo puede no ser único. Se añadieron dos defensas y mínimos cuadrados como último recurso.
- **Por qué quedó fuera**: Zienkiewicz y Pande (1977) y Azami et al. (2012) no están. Queda como hallazgo aceptado.
- **Depende de**: fuente.
- **Lo que ya hay**: Las piezas de de Souza Neto et al. (2008, Box 16.3).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-…/spec.md` (D5, cabecera); `CHANGELOG_v0.0.106.md`, `v0.0.107`.

<a id="p-025-07"></a>
#### 025-07. Q8 con una matriz de Hoek-Brown

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Ensayar la roca diaclasada con matriz de Hoek-Brown en Q8.
- **Por qué quedó fuera**: Hoek-Brown solo está validado con T6, y la roca diaclasada hereda lo de su matriz.
- **Depende de**: caso de validación.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `CHANGELOG_v0.0.109.md`; `025-…/spec.md` (D16).

<a id="p-025-08"></a>
#### 025-08. Comparación entre la junta difuminada y la discreta

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Comparar en una misma columna la junta difuminada con la discreta.
- **Por qué quedó fuera**: «se deja al investigador (H3), sin caso».
- **Depende de**: caso de validación.
- **Lo que ya hay**: El caso 031 de la 015 y el 067.
- **Casos/fichas que lo piden**: VER-STR-06.
- **Dónde está anotado**: `025-…/spec.md` (D2).

<a id="p-025-09"></a>
#### 025-09. Postproceso y núcleo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No armonizar (dos métodos, dicho) y dibujar los planos solo si se pide.
- **Qué falta**: Dos cosas:
  - el postproceso no dibuja los planos;
  - Barton-Bandis del núcleo (tope de 75°, pendiente por diferencias) es distinto del de la 015 (70°) y no se armoniza.
- **Por qué quedó fuera**: No dibuja los planos porque «no hay bloque de tensiones en el programa». Los dos Barton-Bandis, «no es un error: son de dos métodos».
- **Depende de**: decisión de la propietaria (el Barton-Bandis, también el núcleo si se armonizara).
- **Lo que ya hay**: `results/ubiquitous.py`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-…/spec.md` (D21, D23); `CHANGELOG_v0.0.106.md`.

<a id="p-025-10"></a>
#### 025-10. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Zienkiewicz y Pande 1977; Azami et al. 2012; Bandis et al. 1983; Hoek 1983; Pande et al. 1990. Nada lo pide: si no se consiguen, cerrar (JCZ y de Souza Neto bastan).
- **Qué falta**: Zienkiewicz y Pande (1977); Azami, Yacoub y Curran (2012); Bandis, Lumsden y Barton (1983); Hoek (1983); Pande, Beer y Williams (1990).
- **Por qué quedó fuera**: «de pago … sin copia».
- **Depende de**: fuente.
- **Lo que ya hay**: JCZ §3.5 y §4.9; de Souza Neto §6.3 y §16.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `025-…/spec.md` («Las fuentes»).

<a id="p-025-11"></a>
#### 025-11. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados el 2026-12-14 y anotados en los changelogs; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - la errata de rótulos de la Fig. 4.18 de JCZ;
  - un túnel sin sostenimiento con planos débiles colapsa y la fase acaba con la negativa de la ley;
  - con incrementos muy grandes, puede no haber un conjunto válido;
  - un factor infinito no se dibuja.
- **Por qué quedó fuera**: Aceptados el 2026-12-14.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 067.
- **Dónde está anotado**: `CHANGELOG_v0.0.106.md`, `v0.0.107`.

### Spec 026 — Hardening Soil (v0.0.110–v0.0.113)

<a id="p-026-01"></a>
#### 026-01. HS-Small (pequeñas deformaciones)

- **Plan (2026-12-17)**: spec 046, HS-Small (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: El modelo de pequeñas deformaciones: la historia de deformaciones por punto y el endurecimiento de la ec. 7.33.
- **Por qué quedó fuera**: «va en su propia spec cuando la propietaria la abra».
- **Depende de**: decisión de la propietaria. La fuente ya es local.
- **Lo que ya hay**: Benz (2007), cap. 6, §7.3 y el código de su ap. A. Hardening Soil como base.
- **Casos/fichas que lo piden**: Los internos de Benz (068 F): las tablas de Benz son de HS-Small.
- **Dónde está anotado**: `026-hardening-soil-y-suelos-blandos/spec.md` (D1, D3).

<a id="p-026-02"></a>
#### 026-02. Los otros modelos del catálogo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Publicaciones originales de rozamiento movilizado, suelo blando, fluencia y roca expansiva (T07b §2-8). Sin ellas y sin caso.
- **Qué falta**: Rozamiento movilizado (T07b §2 y §3), suelo blando (§6), fluencia (§7) y roca expansiva (§8). Además, las erratas del catálogo de esos modelos (15.10, 18.4, 19.5), sin resolver.
- **Por qué quedó fuera**: «sin publicación original local». «Una spec por modelo cuando tenga fuente y caso».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `026-…/spec.md` (D1, D4, D25, D26).

<a id="p-026-03"></a>
#### 026-03. EJ-EXC-01 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Faltan exponente, p_ref, R_f y K0 de EJ-EXC-01 (publicación de campo original). Si no se consiguen, cerrar la ficha como no reproducible.
- **Qué falta**: El ejemplo de excavación EJ-EXC-01.
- **Por qué quedó fuera**: «referencia de campo con parámetros incompletos». Faltan el exponente, p_ref, R_f y K0.
- **Depende de**: caso de validación; fuente.
- **Lo que ya hay**: Su ficha, con lo que falta.
- **Casos/fichas que lo piden**: EJ-EXC-01.
- **Dónde está anotado**: `026-…/spec.md` (D24).

<a id="p-026-04"></a>
#### 026-04. Hardening Soil con otras funciones (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente que diga qué se reduce en el SSR de Hardening Soil (p. ej. Brinkgreve/Benz). El probabilístico con recalibración, decidir aparte por coste.
- **Qué falta**: El SSR de un material marcado, el acoplamiento de la 019, las variaciones y los valores por punto (hoy se niega). Tampoco se ofrece en el probabilístico con los internos calibrados (027, D3).
- **Por qué quedó fuera**: «sin fuente que diga qué se reduce». En el probabilístico, porque cada muestra recalibraría (de 20 a 80 s ocultos).
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: La regla `hardening_soil`; los internos dados sí van en el probabilístico.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `026-…/spec.md` (D15, RF-10, RF-11); `027-…/spec.md` (D3).

<a id="p-026-05"></a>
#### 026-05. La ley en Rust y el rendimiento

- **Plan (2026-12-17)**: spec 046, HS-Small (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Llevar el tipo 10 a `rust/`. La calibración tarda de 20 a 80 s por material. El cálculo es lento (Newton con paso complejo en cada punto). El túnel de prueba con c = 10 kPa no converge en 4 escalones.
- **Por qué quedó fuera**: D13: solo en la referencia. Lo demás está dicho como límite de robustez y velocidad.
- **Depende de**: Rust; decisión de la propietaria.
- **Lo que ya hay**: La referencia en Python; la calibración en memoria por material.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `026-…/spec.md` (D13, cabecera); `CHANGELOG_v0.0.110.md`, `v0.0.111`.

<a id="p-026-06"></a>
#### 026-06. Comparación con los internos de Benz (068 F)

- **Plan (2026-12-17)**: spec 046, HS-Small (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Explicar las diferencias en los suelos con cohesión:
  - del 7 al 35 % en las arcillas, los Keuper y la caliza;
  - un 75 % en el E_i de los Keuper;
  - en la caliza, la calibración no halla los internos.
- **Por qué quedó fuera**: Las tablas de Benz son de su HS-Small. Las diferencias «no se pueden repartir entre eso y la calibración sin su código».
- **Depende de**: fuente (el código de Benz, o HS-Small); decisión de la propietaria.
- **Lo que ya hay**: `comprobaciones/internos_benz.txt`.
- **Casos/fichas que lo piden**: 068 F.
- **Dónde está anotado**: `CHANGELOG_v0.0.113.md`; `026-…/spec.md` (D18).

<a id="p-026-07"></a>
#### 026-07. Hostun (068 G, VER-CNS-01 D4 y D5)

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Internos de Schanz para Hostun (Schanz, Vermeer y Bonnier 1999; Schanz y Vermeer 1996). Sin ella, cerrar VER-CNS-01 como comparación (ya lo es).
- **Qué falta**: Explicar la contracción de la arena suelta: 0.95 % frente a unos 0.15 % de la figura. VER-CNS-01 queda como comparación, no como validación.
- **Por qué quedó fuera**: La diferencia está en el casquete, y «los internos de Schanz no se publican». Un ajuste no valida (regla 1).
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: `comprobaciones/hostun.txt`.
- **Casos/fichas que lo piden**: VER-CNS-01.
- **Dónde está anotado**: `CHANGELOG_v0.0.113.md`; `026-…/spec.md` (D18).

<a id="p-026-08"></a>
#### 026-08. Definiciones propias sin fuente (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente del estado inicial de HS, s_min y la dilatancia simplificada (Schanz et al. 1999; manuales). Si no aparece, cerrar como definición propia ya dicha con el resultado.
- **Qué falta**: Una fuente para tres definiciones que hoy son nuestras:
  - el estado inicial (γᵖ0 del cono y p_p0 = OCR·…), definición nuestra;
  - s_min = p_ref/100;
  - la dilatancia «simplificada» y el corte por e_max del catálogo, que no se ofrecen.
- **Por qué quedó fuera**: Para el estado inicial, «Ninguna fuente lo da (Benz §8.2.4 remite al programa comercial)». Para s_min, «sin fuente». Para la dilatancia, «no tienen fuente».
- **Depende de**: fuente.
- **Lo que ya hay**: Las definiciones de D8 y D9, dichas con el resultado.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `026-…/spec.md` (D8, D9, D10).

<a id="p-026-09"></a>
#### 026-09. Modelo de usuario cargado desde código externo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: seguridad, mantenimiento y validación imposibles.
- **Qué falta**: Cargar una ley de usuario desde código externo (RF-8 de la 008).
- **Por qué quedó fuera**: Está en «Fuera de alcance».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `026-…/spec.md` («Fuera de alcance»).

<a id="p-026-10"></a>
#### 026-10. Fuentes no conseguidas

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Schanz, Vermeer y Bonnier 1999; Vermeer 1978; Schanz y Vermeer 1996 y 1998; Bonnier 2000. Duplica la raíz de 026-07; si no se consiguen, cerrar.
- **Qué falta**: Schanz, Vermeer y Bonnier (1999), Vermeer (1978), Schanz y Vermeer (1996 y 1998) y Bonnier (2000).
- **Por qué quedó fuera**: «actas, sin copia abierta … de pago».
- **Depende de**: fuente.
- **Lo que ya hay**: Schanz (1998) y Benz (2007), en `Referencias/Bibliografia/10_Suelos_endurecimiento/`.
- **Casos/fichas que lo piden**: VER-CNS-01.
- **Dónde está anotado**: `026-…/spec.md` («Las fuentes»).

<a id="p-026-11"></a>
#### 026-11. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aprobados el 2026-12-14 y anotados en CHANGELOG_v0.0.110; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - la errata del signo de p² en Benz (7.20);
  - E_i^ref puede pasar de E_ur^ref;
  - el casquete solo existe con p > 0;
  - en una esquina de dos familias, se prueban tres planos de cuatro;
  - en el vértice, los multiplicadores no son únicos.
- **Por qué quedó fuera**: Aprobados el 2026-12-14.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 068.
- **Dónde está anotado**: `CHANGELOG_v0.0.110.md`.

### Spec 027 — Probabilístico y sensibilidad (v0.0.114–v0.0.123)

<a id="p-027-01"></a>
#### 027-01. VER-SLP-91 y EJ-SEE-03 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Perry (1993) para VER-SLP-91. EJ-SEE-03 pide campos aleatorios y permeabilidad variable (027-02, 017 duda 12); si no hay fuente, cerrar ambas como comparación.
- **Qué falta**: Dos fichas:
  - la sensibilidad de A y b de la curva potencial;
  - el desembalse con permeabilidad aleatoria (campos aleatorios y permeabilidad variable en el espacio, que no existe).
- **Por qué quedó fuera**: La primera, porque «la sensibilidad no tiene resultados publicados» y Perry (1993) no está. La segunda, porque sus campos se generaron con otro programa.
- **Depende de**: fuente (Perry 1993); caso de validación.
- **Lo que ya hay**: Las fichas, con su «Seguimiento». Para la permeabilidad variable, véase la duda 12 de la 017.
- **Casos/fichas que lo piden**: VER-SLP-91, EJ-SEE-03.
- **Dónde está anotado**: `027-probabilistico/spec.md` (D24, D38, «Las fichas releídas»).

<a id="p-027-02"></a>
#### 027-02. Variables no admitidas

- **Plan (2026-12-17)**: spec 050, cargas y nivel de agua aleatorios (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Variables aleatorias de soportes, cargas, agua y geometría, y los campos aleatorios.
- **Por qué quedó fuera**: «Sin fuente o sin caso».
- **Depende de**: caso de validación; fuente.
- **Lo que ya hay**: Variables de material, de junta y de campo.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `027-…/spec.md` (D3, D24, D38).

<a id="p-027-03"></a>
#### 027-03. Variantes de las estimas puntuales (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Rosenblueth (1974) para más variables correlacionadas y estimas con asimetría. Sin ella, cerrar manteniendo las negativas actuales.
- **Qué falta**: Tres cosas:
  - estimas con asimetría o con tres puntos;
  - correlación general (más de una por variable, o más de tres variables correlacionadas);
  - la sensibilidad con correlación (se sigue negando).
- **Por qué quedó fuera**: «Sin fuente o sin caso». Para más variables, Rosenblueth remite a Rosenblueth (1974), «que no está».
- **Depende de**: fuente (Rosenblueth 1974).
- **Lo que ya hay**: Los pesos de la Fig. 1 en producto por parejas, con una correlación por variable.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `027-…/spec.md` (D27, D38); `CHANGELOG_v0.0.119.md`.

<a id="p-027-04"></a>
#### 027-04. Estadística de las juntas y exportación a Excel (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: Estadística > Estadística de las juntas, y las tablas de los soportes en CSV (D36). Excel se cierra sin hacer: pedía una dependencia nueva.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: La estadística de las juntas y la exportación a Excel.
- **Por qué quedó fuera**: «I05 no las trata». Excel «sería una dependencia nueva».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: La estadística de revestimientos y bulones; la exportación a CSV.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `027-…/spec.md` (D29, D32, D38).

<a id="p-027-05"></a>
#### 027-05. Las estimas puntuales al núcleo

- **Plan (2026-12-17)**: Se pregunta a la sesión de OGR Slip2D en `spec/pedidos/nota-ogr-slip2d-2026-12-17.md`; si la quiere, se pide a OGR-Core; si no, se cierra.
- **Qué falta**: Si OGR Slip2D las quiere, pedir las estimas puntuales a OGR-Core y quitarlas de aquí.
- **Por qué quedó fuera**: «si OGR Slip2D las quiere, se piden a OGR-Core y se quitan de aquí (decisión de la propietaria)».
- **Depende de**: núcleo (OGR-Core); decisión de la propietaria.
- **Lo que ya hay**: `model/statistics.py`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `027-…/spec.md` (D23).

<a id="p-027-06"></a>
#### 027-06. CI en macOS sin máquina (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La propietaria dio por bueno macOS sin máquina; no hay acción en este repositorio.
- **Qué falta**: Correr toda la CI en macOS. Solo pasó Python 3.12; los demás trabajos de macOS se cancelaron sin máquina.
- **Por qué quedó fuera**: «macOS sin máquina dado por bueno» por la propietaria.
- **Depende de**: plataforma/CI.
- **Lo que ya hay**: `platform.yml` (CI por plataforma, de la rama `dev/ci-plataformas`, ya fusionada).
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `027-…/spec.md` (cabecera); `027-…/tasks.md` (cierre de T20).

<a id="p-027-07"></a>
#### 027-07. Coste del ensamblaje elástico (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: la rigidez elástica se ensambla en Rust (D13): en el caso 005 pasa de 15,4 a 1,6 s.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: Que el ensamblaje de la rigidez elástica no se haga en Python. En el caso 005, 33 de cada 47 s del perfil son ese ensamblaje: la variante compilada lo delega en Python. Cada muestra tarda 20 s.
- **Por qué quedó fuera**: «Medido al revisar», no está programado. `elastic_kept` lo evita solo cuando E y ν no cambian.
- **Depende de**: Rust (no anotado como tarea).
- **Lo que ya hay**: `solver.elastic_kept`.
- **Casos/fichas que lo piden**: 069.
- **Dónde está anotado**: `027-…/spec.md` («Medido al revisar»); `CHANGELOG_v0.0.114.md`.

<a id="p-027-08"></a>
#### 027-08. Fuentes no presentes

- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: Valley, Kaiser y Duff (2010); Hoek (1992); Iman, Davenport y Zeigler (1980); Startzman y Wattenbarger (1985); Law y Kelton (1991); Duncan (2000); West (1979); Rosenblueth (1974). Además, `correlate_pair` del núcleo cita a «Iman y Conover … sin referencia completa».
- **Por qué quedó fuera**: «no hacen falta (nada de lo que dan se programa aquí)».
- **Depende de**: fuente. La de `correlate_pair`, del núcleo.
- **Lo que ya hay**: Rosenblueth (1975), en `Referencias/Bibliografia/11_Probabilidad/`.
- **Casos/fichas que lo piden**: —
- **Dónde está anotado**: `027-…/spec.md` («Lo que se buscó y no está»); `plan.md` (Welford con pesos).

<a id="p-027-09"></a>
#### 027-09. Resueltos dentro de la misma spec

- **Qué falta**: Nada. Quedaron resueltos:
  - Rosenblueth (1975), leída (resuelto en v0.0.119);
  - `Calculated.path` en un cálculo `incomplete` (resuelto en v0.0.118);
  - la correlación con estimas puntuales (resuelto por D27);
  - la estadística de los soportes, μ + kσ, la curva de error, la exportación y guardar las muestras, que D24 dejaba fuera (resuelto por D29–D33 en la ampliación).
- **Por qué quedó fuera**: —
- **Depende de**: nada.
- **Lo que ya hay**: v0.0.118 a v0.0.123.
- **Casos/fichas que lo piden**: 069 (D).
- **Dónde está anotado**: `027-…/spec.md` (cabecera, D27–D38); `CHANGELOG_v0.0.118.md` a `v0.0.123`.

<a id="p-027-10"></a>
#### 027-10. Hallazgos aceptados (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Hallazgos aceptados el 2026-12-14, anotados en los changelogs y en la spec; nada que programar.
- **Qué falta**: Nada que programar. Quedan anotados:
  - la normal de P06 da 39.21 %, no 35.21 %;
  - la «Rosenblueth (1972)» de la carpeta B es probablemente una errata;
  - dos erratas del ejemplo de la pág. 3814;
  - la media de una magnitud no lineal no es la del cálculo base;
  - con mecanismos mezclados, las estimas puntuales fallan (lo dice la nota del resultado);
  - un factor de resistencia elástico es infinito y su media no tiene valor (NaN);
  - los límites del caso 069 pasaron de ±3σ a ±2σ antes de medir.
- **Por qué quedó fuera**: Aceptados el 2026-12-14.
- **Depende de**: nada.
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: 069.
- **Dónde está anotado**: `CHANGELOG_v0.0.114.md`, `v0.0.115`, `v0.0.117`, `v0.0.119`; `027-…/spec.md` (cabecera, «Casos límite»).

### Spec 028 — Dinámico (`spec/completed/028-dinamico/`)

<a id="p-028-01"></a>
#### 028-01. RF-5 hecho solo en parte: ningún test dinámico lleva bulones ni juntas (las juntas, resuelto en spec 036, v0.0.172: caso 093; los bulones, en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: una carga lenta con bulones de tres clases es la estática (D20).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: un test de una fase dinámica con bulones y con juntas. Con leyes plásticas y vigas sí está probado.
- **Por qué quedó fuera**: «Los bulones y las juntas pasan por el mismo camino (sus fuerzas internas entran como las de cualquier grupo), **pero ningún test dinámico los lleva**: queda para la propietaria si se añade».
- **Depende de**: decisión de la propietaria; después, nada (solo tiempo).
- **Lo que ya hay**: `engine/reference/dynamics.py` como grupo del `solve_stage`; `test_both_variants_with_a_law`, `test_a_slow_load_is_the_static_one` y `test_the_beam_with_a_sudden_load`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera del cierre y «Los RF, uno a uno», RF-5; tasks.md, nota de T15–T16; CHANGELOG_v0.0.128, «Lo encontrado».

<a id="p-028-02"></a>
#### 028-02. Licuefacción (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: haría falta una ley con fuente (p. ej. PM4Sand o UBCSAND) y VER-DYN-18 reproducible.
- **Qué falta**: una ley de licuefacción y el comportamiento no drenado en dinámico.
- **Por qué quedó fuera**: D28. En «Fuera de alcance»: «La licuefacción pide su ley y el no drenado en dinámico: una spec propia».
- **Depende de**: fuente; caso de validación; decisión de la propietaria (abrir una spec propia).
- **Lo que ya hay**: la fase dinámica y el no drenado de la 019 por separado. La combinación se niega (D19).
- **Casos/fichas que lo piden**: VER-DYN-18.
- **Dónde está anotado**: spec.md, D28 y «Fuera de alcance».

<a id="p-028-03"></a>
#### 028-03. Amortiguamiento histerético (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente del amortiguamiento histerético (ley de Masing o similar) con la solución de VER-DYN-12. Sin ella, cerrar con Rayleigh.
- **Qué falta**: amortiguamiento histerético; hoy solo hay Rayleigh.
- **Por qué quedó fuera**: D28, «Sin fuente, sin caso, o specs propias».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: Rayleigh (D8).
- **Casos/fichas que lo piden**: VER-DYN-12.
- **Dónde está anotado**: spec.md, D28.

<a id="p-028-04"></a>
#### 028-04. Masa hidrodinámica (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Westergaard (1933) o Zienkiewicz y Bettess para la masa añadida. Ningún caso la pide: si no se consigue.
- **Qué falta**: la masa añadida del agua.
- **Por qué quedó fuera**: D28, el mismo motivo.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: no se nombra ninguno.
- **Dónde está anotado**: spec.md, D28.

<a id="p-028-05"></a>
#### 028-05. Filtro y corrección de línea base del registro (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente de filtrado y corrección de línea base (p. ej. Boore y Bommer 2005). Ningún caso lo pide: sin ella, cerrar con los avisos de D17.
- **Qué falta**: filtrar el acelerograma y corregirle la línea base.
- **Por qué quedó fuera**: D28. Hoy D17 solo avisa si el registro «no empieza en cero, si un tiempo retrocede o si termina con velocidad residual».
- **Depende de**: fuente.
- **Lo que ya hay**: la lectura del registro y sus avisos (`time_function_import`, `RECORD_UNITS`).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D17 y D28.

<a id="p-028-06"></a>
#### 028-06. Control automático del paso de tiempo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Zienkiewicz y Xie (1991), ya listada en 028-19, para el control del paso con el estimador que ya se calcula.
- **Qué falta**: ajustar el paso de forma automática; hoy es fijo y se parte en dos si no converge.
- **Por qué quedó fuera**: D7, «Su fuente no está; el estimador sí se deduce»; D28.
- **Depende de**: fuente.
- **Lo que ya hay**: el error local (β − 1/6)Δt²(a₊ − a), que se calcula y se muestra (D7 y plan).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D7 y D28.

<a id="p-028-07"></a>
#### 028-07. Método explícito (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente y caso para un integrador explícito (diferencias centrales, Bathe 1982). Ningún caso lo pide: si no se consigue.
- **Qué falta**: un integrador explícito.
- **Por qué quedó fuera**: D28.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: Newmark implícito (D3).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D28.

<a id="p-028-08"></a>
#### 028-08. Grandes deformaciones (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: sin fuente ni caso, y con un coste muy alto.
- **Qué falta**: dinámico con grandes deformaciones.
- **Por qué quedó fuera**: D28.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D28.

<a id="p-028-09"></a>
#### 028-09. Historias en los revestimientos (resuelto en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: N, V y M en un punto de historia que está sobre un revestimiento, en cada paso (D21).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: historias en el tiempo de los esfuerzos de las vigas; hoy solo hay historias en puntos (x, y).
- **Por qué quedó fuera**: D28. D20 y D22 recogen solo puntos y líneas.
- **Depende de**: nada (solo tiempo) y decisión de la propietaria.
- **Lo que ya hay**: las historias de u, v, a, σ y ε en los puntos.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D20, D22 y D28.

<a id="p-028-10"></a>
#### 028-10. Fichas sin la solución de su fuente: DYN-11 y DYN-15 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Soluciones de las fuentes de DYN-11 (Lamb) y DYN-15 (cimentación de máquina). Sin ellas, cerrar las fichas como no reproducibles.
- **Qué falta**: validar estas dos fichas.
- **Por qué quedó fuera**: D28, «sin la solución de su fuente».
- **Depende de**: fuente.
- **Lo que ya hay**: el hallazgo de que DYN-10 y DYN-11 dan E en kPa y no en MPa.
- **Casos/fichas que lo piden**: VER-DYN-11 y VER-DYN-15.
- **Dónde está anotado**: spec.md, D28 y «Hallazgos en la documentación».

<a id="p-028-11"></a>
#### 028-11. DYN-13 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Miller (1978) para DYN-13. Sin ella, cerrar la ficha.
- **Qué falta**: el caso de DYN-13.
- **Por qué quedó fuera**: D28, «Miller 1978 no está».
- **Depende de**: fuente (Miller, 1978).
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-DYN-13.
- **Dónde está anotado**: spec.md, D28; `00_LEEME.md`, §Dinámico.

<a id="p-028-12"></a>
#### 028-12. DYN-05, DYN-06 y DYN-07

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: un caso propio para cada una.
- **Por qué quedó fuera**: D28, «sin caso propio». Además, el periodo de DYN-07 «no sale de sus datos».
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-DYN-05, -06 y -07.
- **Dónde está anotado**: spec.md, D28 y hallazgos.

<a id="p-028-13"></a>
#### 028-13. DYN-16 y DYN-17 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fichas no validables.
- **Qué falta**: estas fichas solo se pueden comparar con otros programas.
- **Por qué quedó fuera**: D28, «solo otros programas».
- **Depende de**: caso de validación.
- **Lo que ya hay**: el espectro de respuesta (D21), que es lo que compara DYN-16.
- **Casos/fichas que lo piden**: VER-DYN-16 y VER-DYN-17.
- **Dónde está anotado**: spec.md, D21 y D28.

<a id="p-028-14"></a>
#### 028-14. Combinaciones que se niegan (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La licuefacción se cerró con 028-02; el no drenado dinámico iba ligado a ella (plan de cierre, §4).
- **Qué falta**: dinámico junto con consolidación o material no drenado, con contorno infinito, con una fase de SSR dinámica o posterior, y con flujo transitorio. Tampoco se usa el camino regularizado de la 011 en una fase dinámica. Una fase estática no puede ir después de una dinámica (D18).
- **Por qué quedó fuera**: D19, «Cada par pediría su fuente y su caso».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: las negativas con su porqué (RF-16; `TestItsRules::test_what_does_not_go_with_it`).
- **Casos/fichas que lo piden**: VER-DYN-18 (licuefacción) para el no drenado.
- **Dónde está anotado**: spec.md, D18 y D19.

<a id="p-028-15"></a>
#### 028-15. Bulones y juntas sin masa (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente o caso que exija masa en bulones y juntas. Ninguno la pide: si no aparece, cerrar como limitación dicha (D6).
- **Qué falta**: masa en los bulones y en las juntas.
- **Por qué quedó fuera**: D6, «los bulones y las juntas, sin masa, dicho».
- **Depende de**: fuente o caso de validación.
- **Lo que ya hay**: la masa del terreno y la de los revestimientos, con su inercia de giro.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D6.

<a id="p-028-16"></a>
#### 028-16. El campo libre es siempre elástico y en un sentido (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente de campo libre no lineal y acoplado (p. ej. manual de FLAC, Itasca). Sin ella, cerrar como limitación dicha (D15).
- **Qué falta**: un campo libre no lineal y acoplado en las dos direcciones. Hoy una junta que llega a un contorno de campo libre se niega.
- **Por qué quedó fuera**: D15, «Con materiales plásticos, la columna sigue elástica y se dice»; «Acoplamiento en un sentido».
- **Depende de**: fuente.
- **Lo que ya hay**: `FreeField`, igual a los laterales atados a 10⁻¹³ con Q4 y a 8·10⁻⁴ con T6.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D15 y «Casos límite»; CHANGELOG_v0.0.125.

<a id="p-028-17"></a>
#### 028-17. El contorno absorbente solo es exacto con incidencia normal (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Lysmer y Kuhlemeyer (1969) para contornos oblicuos. Si no se consigue, cerrar: el error del 3.5 % ya está dicho (D12, caso 074).
- **Qué falta**: un contorno no reflejante para ondas oblicuas. El viscoso es exacto solo con incidencia normal; el plan estima un 3.5 % de error con ondas esféricas (caso 074).
- **Por qué quedó fuera**: D12, «Exacto solo con incidencia normal; se dice».
- **Depende de**: fuente (Lysmer y Kuhlemeyer, 1969, sin conseguir).
- **Lo que ya hay**: D12, deducido de Jaeger, Cook y Zimmerman (JCZ) 11.22 y 11.25.
- **Casos/fichas que lo piden**: caso 074 (VER-DYN-14).
- **Dónde está anotado**: spec.md, D12; plan.md, «Riesgos».

<a id="p-028-18"></a>
#### 028-18. Tamaño del elemento: aviso sin umbral (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Kuhlemeyer y Lysmer (1973) para el umbral de elementos por onda. Con ella, añadir el umbral al aviso (S); sin ella.
- **Qué falta**: un límite de elementos por longitud de onda; hoy solo se da el número.
- **Por qué quedó fuera**: D24, «La regla de la fuente no está: se da el número y no un umbral».
- **Depende de**: fuente (Kuhlemeyer y Lysmer, 1973, «sin leer»).
- **Lo que ya hay**: el aviso de cuántos elementos caben en la onda de corte más corta.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D24.

<a id="p-028-19"></a>
#### 028-19. Fuentes originales sin leer (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Newmark 1959, Bathe 1982, Lysmer-Kuhlemeyer 1969, Chopra 1995, etc. y contrastar. Si no, cerrar: lo usado está leído en ZT y JCZ.
- **Qué falta**: contrastar con las fuentes originales lo que se tomó de Zienkiewicz y Taylor (ZT) y de JCZ.
- **Por qué quedó fuera**: «siguen sin estar … **No se han buscado en la red.** Si la propietaria las consigue, se contrastan».
- **Depende de**: fuente. Newmark (1959), Bathe (1982), Lysmer y Kuhlemeyer (1969), Blake (1952) y Smith y Griffiths (2004). `00_LEEME.md` añade Kuhlemeyer y Lysmer (1973), Chopra (1995), Miller (1978), Gazetas y Roesset (1979), Zienkiewicz, Bicanic y Shen (1989), Wolf (1988) y Zienkiewicz y Xie (1991).
- **Lo que ya hay**: ZT (2000), caps. 17 a 19, y JCZ (2007), cap. 11.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Las fuentes» y D2; `Referencias/Bibliografia/00_LEEME.md`, §Dinámico.

<a id="p-028-20"></a>
#### 028-20. Leyenda sin la procedencia de los estados de las specs 023 a 026 (resuelto en v0.0.129)

- **Qué falta**: nada.
- **Por qué quedó fuera**: era una anomalía de antes, regla 6; dibujar esos estados daba `KeyError`.
- **Depende de**: nada.
- **Lo que ya hay**: arreglado a petición de la propietaria (`test_gui_state_legend_v0129`).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: CHANGELOG_v0.0.127, «Lo encontrado»; CHANGELOG_v0.0.129; spec.md, cabecera.

### Spec 029 — Conducción de calor (`spec/completed/029-termico-conduccion/`)

<a id="p-029-01"></a>
#### 029-01. Avisos del motor térmico en inglés (resuelto en spec 040, v0.0.203)

- **Hecho (v0.0.203, 2027-01-01)**: los avisos del motor térmico se traducen (D11).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: traducir los avisos del motor térmico que salen en las notas.
- **Por qué quedó fuera**: «Quedan anotados, sin hacer: los avisos del motor térmico salen en inglés en las notas (sin traducir)».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: la regla 2 con `tr()` en la ventana; las notas del resultado (`translate.thermal_values`).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera del cierre.

<a id="p-029-02"></a>
#### 029-02. La ventana térmica no se ha revisado a mano (resuelto en spec 040, v0.0.208)

- **Hecho (v0.0.208, 2027-01-01)**: vale la revisión en pantalla de la reproducción (D40). Sus defectos, corregidos en las partes C, D y G.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: revisar en pantalla el menú Térmico, sus diálogos y la interpretación.
- **Por qué quedó fuera**: «la ventana térmica no se ha revisado a mano, solo con los tests sin pantalla».
- **Depende de**: decisión de la propietaria o revisión manual.
- **Lo que ya hay**: `test_gui_thermal_v0132`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera del cierre.

<a id="p-029-03"></a>
#### 029-03. Temperatura que varía a lo largo de un contorno (resuelto en spec 041, v0.0.211)

- **Hecho (v0.0.211, 2027-01-02)**: un valor al principio del tramo y otro al final, lineal con la longitud (D9), con el campo lineal exacto.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: imponer una temperatura que varíe a lo largo de un tramo.
- **Por qué quedó fuera**: RF-5 y D7, «Fuera»; «Solo la pide THM-02, que es una comparación».
- **Depende de**: caso de validación.
- **Lo que ya hay**: la temperatura por tramo y por fase, con su función del tiempo.
- **Casos/fichas que lo piden**: VER-THM-02.
- **Dónde está anotado**: spec.md, D7, RF-5 y D26.

<a id="p-029-04"></a>
#### 029-04. Convección en un nudo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). EJ-THM-01 se apoya en Yan et al. (2019); sin sus datos el ejemplo no se valida. Sin la fuente, cerrar la convección en un nudo.
- **Revisado (2026-12-29, por encargo de la propietaria)**: sigue cerrado. Un tubo en un nudo es un sumidero lineal,
  y la temperatura del nudo depende de la malla y no es la de la pared. EJ-THM-01 se mide en la spec 041 con los
  tubos dibujados como huecos (D19, T24), y así se ve si la diferencia del lateral (N6) viene de la cortina continua
  (análisis de la reproducción, §7, D-C).
- **Medido (2027-01-02, spec 041, D19)**: con los 47 tubos como huecos, el lateral da 1.5–1.6 y 2.6 m a los 80 y 130 días, y el
  programa de referencia 1.52 y 2.59. El exceso del lateral venía de la cortina continua. En la clave da 2.2–2.3 y
  3.2–3.3 m (2.03 y 3.06). A los 30 días la cortina aún no ha cerrado a media distancia entre dos tubos (y = 1 m): 0 m,
  frente a 0.59; en el propio tubo, 0.60. Es una comparación. Sigue cerrado.
- **Qué falta**: convección en un vértice; hoy solo hay convección en tramos.
- **Por qué quedó fuera**: D14, «Fuera … Su caso (EJ-THM-01) es de la 030». Ni la 030 ni la 033 lo hicieron: la 033 deja EJ-THM-01 fuera en su D23.
- **Depende de**: caso de validación.
- **Lo que ya hay**: la convección en tramos.
- **Casos/fichas que lo piden**: EJ-THM-01.
- **Dónde está anotado**: spec.md, D14 y D26; 033, D23.

<a id="p-029-05"></a>
#### 029-05. Condición inicial por rejilla y gradiente con la cota (resuelto en spec 035, v0.0.167: la rejilla y «linear_by_elevation»)

- **Qué falta**: una temperatura inicial dada por rejilla o con gradiente en la cota.
- **Por qué quedó fuera**: D6, «ningún caso de esta spec».
- **Depende de**: caso de validación.
- **Lo que ya hay**: la inicial uniforme, por material o estacionaria.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D6 y D26.

<a id="p-029-06"></a>
#### 029-06. Temperatura estática sin transferencia (resuelto en spec 035, v0.0.167)

- **Qué falta**: dar la temperatura sin resolver el calor.
- **Por qué quedó fuera**: D6 y D26 («la estática es de la 030»). La 030 la manda al borrador 035, donde es la duda 4.
- **Depende de**: caso de validación y decisión de la propietaria.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno cerrado (M25, «Static Temperature»).
- **Dónde está anotado**: spec.md, D6 y D26; 030, D1; 035, duda 4.

<a id="p-029-07"></a>
#### 029-07. Radiación (resuelto en spec 035, v0.0.166: dentro del balance superficial)

- **Qué falta**: un contorno de radiación, con la temperatura en kelvin en un único sitio.
- **Por qué quedó fuera**: D26, «Sin fuente, sin caso».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: el RNF de la 029 ya anota «la 030 necesitará kelvin en un sitio».
- **Casos/fichas que lo piden**: los del balance superficial (035).
- **Dónde está anotado**: spec.md, D26 y RNF; 035, RNF.

<a id="p-029-08"></a>
#### 029-08. Dispersividad

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Fuente y caso de dispersividad térmica (p. ej. Bear 1972, de Marsily 1986). Misma raíz que 034-03: tratar juntas.
- **Qué falta**: la dispersión térmica. Se mandó a la 034 y la 034 la volvió a dejar fuera (ver 034-03).
- **Por qué quedó fuera**: D26.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D26; 034, D19.

<a id="p-029-09"></a>
#### 029-09. Capacidad en tabla (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso la pide; si un día se quiere, es una interpolación sencilla con test propio.
- **Qué falta**: una capacidad ρc(T) dada en tabla. La 033 añadió la capacidad por componentes, no la tabla.
- **Por qué quedó fuera**: D26.
- **Depende de**: fuente o caso de validación.
- **Lo que ya hay**: ρc constante y la capacidad por componentes (033, D7).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D26.

<a id="p-029-10"></a>
#### 029-10. Dominio que cambia en un transitorio (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente y caso de un transitorio térmico con dominio que cambia de fase a fase. Sin ellos, cerrar con la negativa que ya dice cuáles.
- **Qué falta**: que los elementos activos cambien de una fase a otra en un transitorio; hoy se niega.
- **Por qué quedó fuera**: D16, «si cambian, se niega diciendo cuáles»; D26.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: la negativa.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D16 y D26.

<a id="p-029-11"></a>
#### 029-11. Lo que la 029 mandaba a la 030 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Registro de un reparto: (a), (b) y (c) los resolvieron la 033, la 034 y la 030; (f) la 035; (d) de Vries sigue en 033-04 (fuente de la lista A) y (e) se cerró con 034-01 y 034-02.
- **Qué falta**:
  - (a) Calor latente, agua no congelada y conductividades de Johansen, Côté y Konrad y lo helado: **(resuelto en spec 033)**.
  - (b) Advección: **(resuelto en spec 034)**.
  - (c) Deformación térmica: **(resuelto en spec 030)**.
  - (d) Conductividad de de Vries: sigue fuera (033, D23).
  - (e) Convección natural y hielo en los poros: siguen fuera (034, D19).
  - (f) Balance superficial, termosifones y aislamiento de juntas: pendientes en el borrador 035.
- **Por qué quedó fuera**: D26, «de la 030»; la 030 los repartió en su D1.
- **Depende de**: lo dicho en cada spec destino.
- **Lo que ya hay**: lo de las specs 030, 033 y 034.
- **Casos/fichas que lo piden**: los de 033, 034 y 035.
- **Dónde está anotado**: spec.md, D10 y D26.

<a id="p-029-12"></a>
#### 029-12. La junta no aísla (resuelto en spec 035, v0.0.166–0.0.167)

- **Qué falta**: el aislamiento térmico de las juntas.
- **Por qué quedó fuera**: D4, «la junta no aísla: el aislamiento es de la 030». Hoy es la duda 3 del borrador 035.
- **Depende de**: caso de validación (ninguno lo pide) y decisión de la propietaria.
- **Lo que ya hay**: las copias de un nudo de una junta son un solo nudo del calor.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D4; 035, duda 3.

<a id="p-029-13"></a>
#### 029-13. Nudos sin temperatura (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La 030 ya toma la del nudo de la malla en su sitio y ningún caso lo pide.
- **Qué falta**: temperatura en los nudos propios de un revestimiento y en los elementos infinitos.
- **Por qué quedó fuera**: D4, «no tienen temperatura».
- **Depende de**: fuente o caso de validación.
- **Lo que ya hay**: la 030 toma, para un nudo propio, la temperatura del nudo de la malla que está en su sitio.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D4.

<a id="p-029-14"></a>
#### 029-14. Fuentes sin leer (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Lewis et al. 2004; Nithiarasu y Lewis 2012; Carslaw y Jaeger 1959; Bergheau y Fortunier 2008 (cota del paso). Si no se consiguen, cerrar con las deducciones.
- **Qué falta**: contrastar con las fuentes. La cota del paso es la ec. 1.17 de T12 (Bergheau y Fortunier 2008, «sin leer»), deducida aquí.
- **Por qué quedó fuera**: «siguen sin estar … **No se han buscado en la red.** Si la propietaria las consigue, se contrastan».
- **Depende de**: fuente: Lewis, Nithiarasu y Seetharamu (2004); Nithiarasu y Lewis (2012); Carslaw y Jaeger (1959); Bergheau y Fortunier (2008).
- **Lo que ya hay**: ZT (2000) y JCZ (2007), con las deducciones del plan.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Las fuentes».

### Spec 030 — Deformación térmica (`spec/completed/030-termico-acoplado/`)

<a id="p-030-01"></a>
#### 030-01. Diálogos de la dilatación no revisados a mano (resuelto en spec 040, v0.0.208)

- **Hecho (v0.0.208, 2027-01-01)**: vale la revisión en pantalla de la reproducción (D40). Sus defectos, corregidos en la parte C.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: revisar en pantalla los campos α.
- **Por qué quedó fuera**: «Queda anotado, sin hacer: los diálogos de la dilatación, no revisados a mano, solo con los tests sin pantalla».
- **Depende de**: decisión de la propietaria o revisión manual.
- **Lo que ya hay**: `test_gui_thermal_strain_v0136`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera del cierre.

<a id="p-030-02"></a>
#### 030-02. α anisótropo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso la pide. Si se quiere, su test analítico (expansión libre) es trivial.
- **Qué falta**: la dilatación anisótropa de ZT (4.29)–(4.31).
- **Por qué quedó fuera**: D5, «fuera (ningún caso)»; D22.
- **Depende de**: caso de validación.
- **Lo que ya hay**: α isótropo por material.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D5 y D22.

<a id="p-030-03"></a>
#### 030-03. Gradiente de temperatura a través del canto de una viga (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente para la temperatura de las caras de una viga en el modelo. Sin ella, cerrar con la dilatación axial uniforme ya dicha.
- **Qué falta**: un gradiente térmico en el canto de las vigas.
- **Por qué quedó fuera**: D9, «ninguna fuente da la temperatura de sus caras aquí»; D22.
- **Depende de**: fuente.
- **Lo que ya hay**: la dilatación axial uniforme (1 + ν)αΔT.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D9 y D22.

<a id="p-030-04"></a>
#### 030-04. Lo que no se dilata (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente y caso de dilatación de geosintéticos, bulones, juntas, infinitos y enlaces. Solo EJ-THM-08 lo pide y no tiene referencia (030-08).
- **Qué falta**: dilatación de geosintéticos, bulones, juntas, elementos infinitos y enlaces.
- **Por qué quedó fuera**: D9, «sin caso ni fuente»; D22.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: se dice con el resultado (D14).
- **Casos/fichas que lo piden**: EJ-THM-08 pide un geosintético (ver 030-08).
- **Dónde está anotado**: spec.md, D9 y D22.

<a id="p-030-05"></a>
#### 030-05. Leyes de rigidez dependiente de la tensión con deformación térmica (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente de deformación térmica con leyes de rigidez dependiente de la tensión (p. ej. Hueckel y Borsetto 1990 para Cam-Clay). Sin ella, cerrar con las negativas.
- **Qué falta**: deformación térmica con Duncan-Chang, Cam-Clay y Hardening Soil, y con el endurecimiento y ablandamiento sin su estado iniciado.
- **Por qué quedó fuera**: D4, «su rigidez depende de la tensión: la deformación térmica no es un desplazamiento de su predictor, y no hay fuente para ellas aquí»; D22.
- **Depende de**: fuente.
- **Lo que ya hay**: las negativas; el test del mismo predictor en las ocho leyes admitidas.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D4 y D22; CHANGELOG_v0.0.134.

<a id="p-030-06"></a>
#### 030-06. Deformación térmica en una fase dinámica o acoplada, y presurización térmica del agua (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Lewis y Schrefler (1998) o similar para THM y presurización térmica. Sin ella, cerrar con las negativas.
- **Qué falta**: deformación térmica en fases dinámicas (028) o acopladas con el agua (019), y la presurización térmica del agua.
- **Por qué quedó fuera**: D11, «Sin fuente para el acoplamiento termo-hidro-mecánico (la presurización térmica) ni para el térmico en el dinámico»; D22.
- **Depende de**: fuente.
- **Lo que ya hay**: las negativas nombrando la fase.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D11 y D22.

<a id="p-030-07"></a>
#### 030-07. Levantamiento por helada (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: El levantamiento por helada se cerró con 033-08 (plan de cierre, §4).
- **Qué falta**: el levantamiento por helada (también en 033-08).
- **Por qué quedó fuera**: D22.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D22; 033, D23.

<a id="p-030-08"></a>
#### 030-08. Ejemplos EJ-THM-06 y EJ-THM-08 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). EJ-THM-06: Carvalho y Zivković (2018, ARMA 18-1373). EJ-THM-08 no tiene referencia: cerrarlo como ejemplo no validable.
- **Qué falta**: estos dos ejemplos. EJ-THM-06 es un ejemplo de Hoek-Brown sin cierre, con 1000 años de transitorio. EJ-THM-08 no tiene referencia y pide un geosintético y clima.
- **Por qué quedó fuera**: D22; D13, «EJ-THM-08 no tiene referencia».
- **Depende de**: caso de validación; 035 (clima).
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: EJ-THM-06 y EJ-THM-08.
- **Dónde está anotado**: spec.md, D13 y D22.

<a id="p-030-09"></a>
#### 030-09. Reparto del borrador en 033, 034 y 035 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Registro de un reparto: la 035 se cerró (v0.0.166 a v0.0.169); lo que dejó fuera está en sus entradas.
- **Qué falta**: el bloque de contornos especiales.
- **Por qué quedó fuera**: D1, porque esos bloques no tenían sus fuentes en la carpeta.
- **Depende de**: ver 035.
- **Lo que ya hay**: la 033 y la 034 **(resueltas en specs 033 y 034)**; la 035 sigue en borrador.
- **Casos/fichas que lo piden**: los de la 035.
- **Dónde está anotado**: spec.md, D1.

<a id="p-030-10"></a>
#### 030-10. La referencia no resolvía una fase sin grados de libertad libres (resuelto en v0.0.138)

- **Qué falta**: nada.
- **Por qué quedó fuera**: anomalía de antes, regla 6.
- **Depende de**: nada.
- **Lo que ya hay**: `factorise_tangent` corregido con el OK de la propietaria.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera; CHANGELOG_v0.0.134 y CHANGELOG_v0.0.138.

### Spec 031 — XFEM (`spec/completed/031-xfem/`)

<a id="p-031-01"></a>
#### 031-01. Falta el OK de la propietaria a D1–D25 y a los hallazgos (resuelto: OK de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: OK de la propietaria a las decisiones, 2026-12-17; anotado en el spec.md de la spec.
- **Qué falta**: aprobar la spec. Los seis «Criterios de finalización» están sin marcar.
- **Por qué quedó fuera**: «Hecha el 2026-12-15 … **a falta del OK de la propietaria a D1–D25 y a los hallazgos**».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: todos los RF hechos; los casos 081 a 083 cumplen.
- **Casos/fichas que lo piden**: casos 081 a 083.
- **Dónde está anotado**: spec.md, cabecera y criterios; tasks.md, T5–T10; CHANGELOG_v0.0.142; `plan_de_desarrollo.md`, fila 031.

<a id="p-031-02"></a>
#### 031-02. D25: condiciones de contorno sobre las copias, para su OK (resuelto: OK de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: OK de la propietaria a las decisiones, 2026-12-17; anotado en el spec.md de la spec.
- **Qué falta**: aprobar D25. La condición de un lado se aplica a las copias cuyo trozo toca ese lado, en lugar de anular el enriquecimiento como hace Wells (2001, §5.3.1).
- **Por qué quedó fuera**: «(De la T4, para su OK.)».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: implementado (`conditions.segment_nodes`).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D25; CHANGELOG_v0.0.139 y CHANGELOG_v0.0.140.

<a id="p-031-03"></a>
#### 031-03. XFEM con agua, consolidación con drenes y dinámico (resuelto en spec 036, v0.0.170–v0.0.172)

- **Qué falta**: todo esto pasa al borrador 036 (ver la sección de la 036).
- **Por qué quedó fuera**: D1, «la presión enriquecida pide Khoei et al. (2014), sin conseguir»; la carpeta B dice que la referencia desactiva el dinámico con XFEM.
- **Depende de**: fuente (Khoei et al., 2014); decisión de la propietaria.
- **Lo que ya hay**: la negativa (RF-12).
- **Casos/fichas que lo piden**: VER-XFM-11 a -15.
- **Dónde está anotado**: spec.md, D1 y «Fuera de alcance».

<a id="p-031-04"></a>
#### 031-04. XFEM en axisimetría (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Con la negativa, como las juntas de la 015 (D14), sin caso que lo pida.
- **Qué falta**: juntas XFEM en axisimetría.
- **Por qué quedó fuera**: D1, «como la 015, D14»; D5, «en axisimetría, nada».
- **Depende de**: caso de validación.
- **Lo que ya hay**: la negativa.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D1 y D5.

<a id="p-031-05"></a>
#### 031-05. XFEM con cuadriláteros (cerrado sin hacer en spec 042)

- **Cierre (2027-01-02)**: los cuadriláteros no admiten ninguna junta (021, D12) y ningún caso lo pide (042, D27). Lo ha decidido la sesión: queda para la revisión de la propietaria.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: juntas XFEM con Q4 y Q8.
- **Por qué quedó fuera**: D1, «la 015 tampoco los junta, D12 de la 021».
- **Depende de**: caso de validación.
- **Lo que ya hay**: la negativa (`test_xfem_with_quadrilaterals_is_refused`).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D1.

<a id="p-031-06"></a>
#### 031-06. Propagación de grietas, punta singular y función de rama (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Belytschko y Black (1999); Moës y Belytschko (2002). Sin ellas, cerrar con la discontinuidad hasta el último lado ya dicha.
- **Qué falta**: la propagación, la punta singular y la función de rama (B01, ec. 10).
- **Por qué quedó fuera**: D1, D3 y «Fuera de alcance».
- **Depende de**: fuente (Belytschko y Black, 1999; Moës y Belytschko, 2002, sin conseguir).
- **Lo que ya hay**: hoy la discontinuidad acaba en el último lado que cruza y se da su longitud representada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D1, D3 y «Fuera de alcance»; `00_LEEME.md`, §12.

<a id="p-031-07"></a>
#### 031-07. Bulón que cruza una junta XFEM (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Dependía de Dight (1982), que quedó fuera de las fuentes que se buscan (plan de cierre, §4).
- **Qué falta**: un bulón que cruce una junta XFEM.
- **Por qué quedó fuera**: D1, «el bulón-junta sigue aplazado desde la 015».
- **Depende de**: decisión de la propietaria; fuente.
- **Lo que ya hay**: la negativa (RF-12).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D1.

<a id="p-031-08"></a>
#### 031-08. Revestimiento cortado por una junta XFEM (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente y caso de revestimiento cortado por XFEM para VER-XFM-16. Sin ellos, cerrar con la negativa.
- **Qué falta**: revestimientos cortados por juntas XFEM.
- **Por qué quedó fuera**: D1 y D22.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: la negativa.
- **Casos/fichas que lo piden**: VER-XFM-16.
- **Dónde está anotado**: spec.md, D1 y D22.

<a id="p-031-09"></a>
#### 031-09. Junta XFEM que cruza o toca una conforme, una interfaz o un pilote (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Fuente del cruce de una junta XFEM con conforme, interfaz o pilote. Sin ella, cerrar con el error que ya da.
- **Qué falta**: estos cruces; hoy son un error.
- **Por qué quedó fuera**: D16, «el cruce de dos clases no tiene fuente».
- **Depende de**: fuente.
- **Lo que ya hay**: la negativa.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D16; CHANGELOG_v0.0.140.

<a id="p-031-10"></a>
#### 031-10. XFEM con el probabilístico y con los elementos infinitos (resuelto en spec 042, v0.0.216)

- **Hecho (v0.0.216, 2027-01-02)**: con elementos infinitos, si la junta no llega al contorno infinito (D23; lo demás, [042-04](#p-042-04)). El probabilístico con XFEM se cierra sin hacer: sus puntos varían de un elemento a otro.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el probabilístico con XFEM («sus puntos varían de elemento a elemento») y los elementos infinitos.
- **Por qué quedó fuera**: RF-12 y la regla `xfem` del motor.
- **Depende de**: nada (solo tiempo) o decisión de la propietaria.
- **Lo que ya hay**: la negativa.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, RF-12 («Los RF, uno a uno»); CHANGELOG_v0.0.139 y CHANGELOG_v0.0.140.

<a id="p-031-11"></a>
#### 031-11. RF-10: el SSR con XFEM no tiene test propio (resuelto en v0.0.191)

- **Hecho (v0.0.191, 2026-12-30)**: `test_xfem_slivers_v0191::test_its_critical_factor_is_the_one_of_the_solution`, contra el F de la solución de Jaeger con c/F y tan φ/F.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: un test del SSR con juntas XFEM.
- **Por qué quedó fuera**: «el factor de un SSR con juntas XFEM no tiene caso con solución».
- **Depende de**: caso de validación.
- **Lo que ya hay**: `strength_reduction.trial_model`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Los RF, uno a uno», RF-10.

<a id="p-031-12"></a>
#### 031-12. VER-XFM-01 a -10 no se pueden reproducir (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Geometría completa de VER-XFM-01 a -10 (manual o artículos). Si no aparece, cerrar como fichas de comportamiento ya dichas.
- **Qué falta**: estas fichas no dan la geometría completa y quedan como fichas de comportamiento. Además, XFM-06 da factores distintos con juntas convencionales y con XFEM sin comentarlo.
- **Por qué quedó fuera**: D20 y D22, «una comparación sin geometría no prueba nada».
- **Depende de**: fuente (la geometría completa); caso de validación.
- **Lo que ya hay**: el «Seguimiento» de cada ficha.
- **Casos/fichas que lo piden**: VER-XFM-01 a -10.
- **Dónde está anotado**: spec.md, «Las fichas releídas», D20 y D22.

<a id="p-031-13"></a>
#### 031-13. Hallazgo de la red: el extremo cerrado de la conforme frente al abierto de la XFEM (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Documentarla en la ayuda y.
- **Qué falta**: decidir sobre el hallazgo. El asiento difiere un 24 % porque la red conforme deja sus extremos cerrados por defecto, mientras la XFEM los abre por geometría en un contorno libre.
- **Por qué quedó fuera**: anotado como hallazgo, sin decisión.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la medida de D19.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera; CHANGELOG_v0.0.142.

<a id="p-031-14"></a>
#### 031-14. La ventana XFEM no se ha revisado en pantalla (resuelto en spec 040, v0.0.208)

- **Hecho (v0.0.208, 2027-01-01)**: vale la revisión en pantalla de la reproducción (D40).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: revisar a mano la ventana XFEM.
- **Por qué quedó fuera**: «sin revisión a mano en pantalla: solo los tests sin pantalla».
- **Depende de**: revisión manual.
- **Lo que ya hay**: `test_gui_xfem_v0141`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: CHANGELOG_v0.0.141.

<a id="p-031-15"></a>
#### 031-15. Fuentes no conseguidas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: La spec dice que ninguna bloquea; Belytschko-Black y Moës-Belytschko ya están en 031-06. Cerrar esta entrada.
- **Qué falta**: Belytschko y Black (1999); Moës y Belytschko (2002); Moallemi, Curran y Yacoub (2018); Khoei et al. (2014); An, Fu y Ma (2011); Hansbo y Hansbo (2004); y el artículo de Wells y Sluys (2001).
- **Por qué quedó fuera**: «ninguna bloquea».
- **Depende de**: fuente.
- **Lo que ya hay**: las cuatro fuentes de la carpeta 12.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Las fuentes»; `00_LEEME.md`, §12.

<a id="p-031-16"></a>
#### 031-16. τ del 081 al 1.09 % con la junta casi rígida (resuelto en v0.0.143)

- **Qué falta**: nada.
- **Por qué quedó fuera**: el error estaba en el punto medio de los tramos.
- **Depende de**: nada.
- **Lo que ya hay**: la malla 100 × 352 cumple sin tocar las tolerancias.
- **Casos/fichas que lo piden**: caso 081 (VER-STR-28).
- **Dónde está anotado**: CHANGELOG_v0.0.142 y CHANGELOG_v0.0.143.

<a id="p-031-17"></a>
#### 031-17. La astilla unida hace de puntal y la junta resiste de más (resuelto en v0.0.191)

- **Hecho (v0.0.191, 2026-12-30)**: la junta que pasa a menos de 3·10⁻⁴ de una esquina de la malla pasa por ella; τ baja a 10⁻¹⁰, solo contra la singularidad (D4 de la 031, corregida). Con ella, dos defectos del corte: una junta por los lados de la malla que otra cruza a mitad de un lado, y una que cruza un lado casi en paralelo.
- **Qué faltaba**: que una junta XFEM a punto de deslizar no aguantara por encima de su resistencia. Lo vio la CI de macOS en el caso 082 (`str06_40`), donde el mallador dejaba cuatro astillas.
- **Depende de**: nada.
- **Casos/fichas que lo piden**: caso 082 (VER-STR-06 y VER-STR-27).
- **Dónde está anotado**: `CHANGELOG_v0.0.191.md`; `docs/motor/xfem.md`, «Las astillas».

<a id="p-031-18"></a>
#### 031-18. El SSR que solo reduce una junta XFEM se niega (resuelto en v0.0.192)

- **Hecho (v0.0.192, 2026-12-30)**: `strength_reduction.reducible` cuenta los tramos XFEM cuya ley se reduce. Al corregirlo se vio que el programa lo negaba también antes de llegar al motor, y con cualquier junta: `model.ssr_material_problems` (spec 009) pedía un material plástico marcado sin mirar las juntas; ahora basta con la propiedad de una junta, de una interfaz o de un pilote con resistencia y marcada (015, D11). Test: `test_ssr_joint_only_v0192`, contra el F del plano de debilidad (Jaeger), por el motor y por el programa.
- **Qué faltaba**: que `strength_reduction.reducible` contara los tramos XFEM. Contaba los elementos y las juntas conformes; con la roca sin marcar y una junta XFEM marcada decía «no element has a strength to reduce», y `trial_model` sí reduce su ley (visto con la columna de `test_xfem_slivers_v0191.py`).
- **Por qué quedó fuera**: encontrado al escribir el test de la 031-11; se reportó antes de corregirlo (regla 6).
- **Depende de**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.191.md` y `CHANGELOG_v0.0.192.md`.

### Spec 032 — Distribución y ayuda (`spec/completed/032-distribucion-y-ayuda/`)

<a id="p-032-01"></a>
#### 032-01. Falta el OK a D1–D22, a las herramientas de D2 y al archivo de D13 (resuelto: OK de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: OK de la propietaria a las decisiones, 2026-12-17; anotado en el spec.md de la spec.
- **Qué falta**: el OK de la propietaria a D1–D22, a Inno Setup 6 y WiX 7.0.1 (D2) y a `.claude/commands/release.md` (D13). El primer criterio está sin marcar.
- **Por qué quedó fuera**: «a falta del OK de la propietaria a D1–D22, a las herramientas de D2 … y al archivo del agente de D13».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: todo implementado.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera y criterios; CHANGELOG_v0.0.149.

<a id="p-032-02"></a>
#### 032-02. Instaladores en pausa

- **Plan (2026-12-17)**: spec 051, instaladores (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: usar los instaladores. `packaging/` y `release.yml` están escritos y sin usar.
- **Por qué quedó fuera**: decisión de la propietaria (2026-12-15): «de momento no vamos a hacer instaladores, vamos a terminar todas las spec primero».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: `packaging/`, `release.yml` y el `.exe` comprobado entero en este PC.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, primer párrafo; spec 037, «Fuera de alcance».

<a id="p-032-03"></a>
#### 032-03. El `.msi` tiene dos comprobaciones pendientes

- **Plan (2026-12-17)**: spec 051, instaladores (`spec/plan-de-cierre.md`, §1).
- **Qué falta**:
  - (a) Comprobar el tipo `.ogrfem2d`: la aplicación ve una copia privada del registro.
  - (b) Decidir el idioma: la interfaz de este PC está en español y el formato regional en inglés; WiX aplicó el inglés.
  - Para hacerlo: correr `python packaging/check_installers.py --scope user --only msi` en un terminal normal o en la CI.
- **Por qué quedó fuera**: no se pueden hacer desde la app de escritorio; «La comprobación no se cambió para que pase (regla 6)».
- **Depende de**: plataforma/CI; decisión de la propietaria (el idioma).
- **Lo que ya hay**: el `.msi` de 105 MB, construido e instalado.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, criterios; tasks.md, T21; CHANGELOG_v0.0.148 y CHANGELOG_v0.0.149.

<a id="p-032-04"></a>
#### 032-04. macOS y Linux sin correr en la CI

- **Plan (2026-12-17)**: spec 051, instaladores (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: los instaladores `.pkg`, `.deb` y `.rpm` y su autoprueba. RF-1 solo está «Escrito».
- **Por qué quedó fuera**: el flujo corre con una etiqueta o a mano, y no se ha lanzado.
- **Depende de**: plataforma/CI; decisión de la propietaria (subir una etiqueta o lanzarlo a mano).
- **Lo que ya hay**: `release.yml` y `check_installers.py`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, RF-1, RF-2 y criterios; CHANGELOG_v0.0.148 y CHANGELOG_v0.0.149.

<a id="p-032-05"></a>
#### 032-05. La CI de Linux y macOS, en rojo por el tutorial 01 (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: la CI está en verde en los tres sistemas, con los tutoriales: corrida `wheels` 52934388739 (`fe75c3b`, v0.0.195). La causa eran las notas de la malla, como se suponía (v0.0.161).
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: comprobar en Linux la causa probable: las notas de la malla (`math.acos`) difieren en la última cifra. Ahora se comparan a 10⁻¹².
- **Por qué quedó fuera**: «Causa probable, sin comprobar aquí (no hay Linux en este equipo)»; «si la CI sigue en rojo, el registro dirá qué cambia en Linux».
- **Depende de**: plataforma/CI.
- **Lo que ya hay**: `tutorials.differences`.
- **Casos/fichas que lo piden**: tutorial 01.
- **Dónde está anotado**: CHANGELOG_v0.0.161.

<a id="p-032-06"></a>
#### 032-06. Página del caso 037 retenida

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el caso 037 nombra el programa comercial en su `caso.md` y en una clave de su `esperado.json`.
- **Por qué quedó fuera**: «un caso no se toca para hacer pasar un cambio». Para la propietaria: cambiar el nombre por «el programa de referencia».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el índice dice que la página está retenida.
- **Casos/fichas que lo piden**: caso 037 (SLP-24).
- **Dónde está anotado**: CHANGELOG_v0.0.144, CHANGELOG_v0.0.147 y CHANGELOG_v0.0.149; spec.md, cabecera.

<a id="p-032-07"></a>
#### 032-07. El banco sin correr: 19 casos «no medidos en esta versión»

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: correr `validacion/banco.py --jobs 8` con el registro antes de una versión publicada.
- **Por qué quedó fuera**: «el banco (horas…) no se corrió en esta versión». Lo mismo en la 033 (ver 033-02).
- **Depende de**: nada (solo tiempo de máquina).
- **Lo que ya hay**: el registro y las páginas.
- **Casos/fichas que lo piden**: los 19 casos del banco (009, 010, 013–023, 053–056, 059 y 060).
- **Dónde está anotado**: spec.md, criterios; tasks.md, T22–T23; CHANGELOG_v0.0.149.

<a id="p-032-08"></a>
#### 032-08. Casos 037, 063 y 064 pendientes

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que algún test los mida.
- **Por qué quedó fuera**: «037 (su SSR es un hallazgo…), 063 y 064 (hallazgos aceptados de la 022: ninguna malla de su familia cumple su criterio)»; están en `PENDING`.
- **Depende de**: caso de validación (fijar una malla); decisión de la propietaria.
- **Lo que ya hay**: `PENDING` en `test_validation_cases_v001.py`.
- **Casos/fichas que lo piden**: casos 037, 063 y 064.
- **Dónde está anotado**: CHANGELOG_v0.0.147 y CHANGELOG_v0.0.149.

<a id="p-032-09"></a>
#### 032-09. Dos modelos de ayuda en la suite (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Mantener la ayuda local sin red en FEM2D (funciona sin conexión) y cerrar; unificar con la web es trabajo de la web.
- **Qué falta**: decidir el modelo de ayuda. FEM2D tiene la ayuda dentro del programa y sin red; en Slip2D, F1 abre el sitio web. Llevar la ayuda al sitio es «trabajo de la web, fuera».
- **Por qué quedó fuera**: D7, hallazgo para la propietaria.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la ayuda en el programa.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D7 y «Consecuencias»; CHANGELOG_v0.0.149.

<a id="p-032-10"></a>
#### 032-10. Las ruedas no se publican en el índice de Python (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance hasta que se publiquen `ogr-core` y `ogr-gui` (es cosa de sus sesiones).
- **Qué falta**: publicar las ruedas. Antes habría que publicar `ogr-core` y `ogr-gui`.
- **Por qué quedó fuera**: D6, «petición a sus sesiones, **no ahora**».
- **Depende de**: núcleo (OGR-Core); OGR-GUI; decisión de la propietaria.
- **Lo que ya hay**: las ruedas se construyen y se prueban en la CI.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D6.

<a id="p-032-11"></a>
#### 032-11. El empaquetado se repite en cada programa (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No desde FEM2D; si los programas Block traen instalador (tercer programa, criterio de D2), proponerlo a OGR-Core; si no.
- **Qué falta**: una pieza común de empaquetado para la suite.
- **Por qué quedó fuera**: D2 y «Consecuencias»: «candidato a una pieza común si llega un tercer programa con instalador».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: `packaging/`, adaptado del de Slip2D.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Consecuencias».

<a id="p-032-12"></a>
#### 032-12. El hijo de un trabajo en el programa congelado

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `ogr_core.api.jobs.freeze_support()`. Falta usarlo aquí, probarlo con el instalador y retirar el apaño de `packaging/launcher.py`: spec 051, D7.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: resolverlo en el núcleo; hoy cada programa lo resuelve por su cuenta.
- **Por qué quedó fuera**: «sigue resuelto en cada programa (pendiente en OGR-Core)», en `docs/consumidores.md` del núcleo.
- **Depende de**: núcleo (OGR-Core).
- **Lo que ya hay**: `packaging/launcher.py`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Lo que hay hoy» y «Consecuencias».

<a id="p-032-13"></a>
#### 032-13. Firmar y notarizar (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance; el README ya explica cómo abrirlos.
- **Qué falta**: firmar los instaladores; hoy van sin firmar.
- **Por qué quedó fuera**: D3, «Firmar pide cuentas de pago de Microsoft y Apple: decisión y coste suyos».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el README explica cómo abrirlos la primera vez.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D3 y «Fuera de alcance».

<a id="p-032-14"></a>
#### 032-14. Otras plataformas y tiendas (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance hasta que haya usuarios que lo pidan.
- **Qué falta**: macOS en Intel; ARM en Linux y Windows; winget, Homebrew y Flathub.
- **Por qué quedó fuera**: D4 y «Fuera de alcance».
- **Depende de**: plataforma/CI; decisión de la propietaria.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D4 y «Fuera de alcance».

<a id="p-032-15"></a>
#### 032-15. Lo demás fuera de la distribución (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Todo como fuera de alcance de FEM2D; el instalador de la suite es de la suite.
- **Qué falta**: la línea de órdenes y el servidor MCP en el instalador (siguen por pip); los informes en PDF; un servicio alojado; el sitio web; el instalador de la suite (D12); traducciones a otros idiomas que el español y el inglés.
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Fuera de alcance» y D12.

<a id="p-032-16"></a>
#### 032-16. Los pendientes de interfaz de S06 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Lo resolvió en parte la 037; lo demás sigue en 037-05 a 037-08.
- **Qué falta**: estaban fuera de la 032. **(resuelto en parte en la spec 037)**; lo que no recogió la 037 está en 037-05 a 037-08.
- **Por qué quedó fuera**: «Fuera de alcance».
- **Depende de**: ver la 037.
- **Lo que ya hay**: la spec 037.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Fuera de alcance».

### Spec 033 — Cambio de fase (`spec/completed/033-termico-cambio-de-fase/`)

<a id="p-033-01"></a>
#### 033-01. El test de cancelación compara con el reloj fuera del tramo en serie (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: `test_api_analysis_v0013.py` va en el tramo en serie (`35147a1`, 2026-12-30).
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: decidir si `test_api_analysis_v0013::test_the_default_grace_stops_between_stages` pasa al tramo en serie (`SERIAL_LANE`). Falla en paralelo con el equipo cargado y pasa solo.
- **Por qué quedó fuera**: «Quedan dichos, sin hacer»; «Queda para que la propietaria decida si pasa al tramo en serie».
- **Depende de**: decisión de la propietaria; plataforma/CI (la carga de la máquina).
- **Lo que ya hay**: el diagnóstico.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera; CHANGELOG_v0.0.159, «Anomalía de antes, sin corregir».

<a id="p-033-02"></a>
#### 033-02. El banco sin correr (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Duplicado de 032-07: se resuelve al correr el banco allí.
- **Qué falta**: correr el banco.
- **Por qué quedó fuera**: «sus casos son mecánicos … y ninguno usa el análisis térmico».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: ver 032-07.
- **Casos/fichas que lo piden**: los del banco.
- **Dónde está anotado**: spec.md, cabecera; CHANGELOG_v0.0.159.

<a id="p-033-03"></a>
#### 033-03. La ley de Lu et al. (2007)

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Lu, Ren, Gong y Horton (2007) (de pago) para k_dry, α y β; si no se consigue, cerrar la parte de Lu de VER-THM-12 como sin fuente.
- **Qué falta**: la conductividad de Lu et al. (2007).
- **Por qué quedó fuera**: D23, «Dai y T12 discrepan en el signo de su k_dry y nadie da sus α y β»; D28, «fuera (sin fuente)». Schjønning (2021), conseguido con el nombre de Johansen, «no resuelve Lu».
- **Depende de**: fuente (Lu, Ren, Gong y Horton, 2007, de pago).
- **Lo que ya hay**: Dai et al. (2019), ecs. 15 y 16.
- **Casos/fichas que lo piden**: VER-THM-12 (la parte de Lu).
- **Dónde está anotado**: spec.md, D23 y D28; CHANGELOG_v0.0.160; `00_LEEME.md`, §13.

<a id="p-033-04"></a>
#### 033-04. de Vries y Johansen para turbas

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Bajar Farouki (1981), DTIC ADA111734 (abierto, desde un navegador); con él decidir de Vries y Johansen para turbas. Sin caso; si no aparece, cerrar.
- **Qué falta**: estas dos leyes. Côté y Konrad (2005) corrigen una errata de la ley de la turba, pero «la turba sigue fuera».
- **Por qué quedó fuera**: D23, «dos manuales comerciales en desacuerdo; ningún caso».
- **Depende de**: fuente (Farouki, 1981, por conseguir); caso de validación.
- **Lo que ya hay**: Côté y Konrad (2005), ecs. 7–10.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D23 y hallazgos; CHANGELOG_v0.0.160.

<a id="p-033-05"></a>
#### 033-05. La k de las partículas desde el cuarzo (resuelto en la ampliación de la spec 033, D26, v0.0.160)

- **Qué falta**: nada; se usa 7.7 W/(m·°C).
- **Por qué quedó fuera**: D23, por las fuentes en desacuerdo (8.8 frente a 7.7).
- **Depende de**: el original de Johansen (1977) sigue sin conseguirse.
- **Lo que ya hay**: Côté y Konrad (2005), ec. 27.
- **Casos/fichas que lo piden**: VER-THM-12 (caso 087).
- **Dónde está anotado**: spec.md, D23 y D26.

<a id="p-033-06"></a>
#### 033-06. Anderson y Tice (resuelto en la ampliación de la spec 033, D27)

- **Qué falta**: nada; está la ecuación de Côté y Konrad (23). Solo hay líquidus a 0 °C y sin fracción residual.
- **Por qué quedó fuera**: D23, faltaba la fuente.
- **Depende de**: el original (Anderson y Tice, 1972) sigue por conseguir.
- **Lo que ya hay**: la curva de la ampliación.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D23 y D27; `00_LEEME.md`, §13.

<a id="p-033-07"></a>
#### 033-07. La curva desde la retención y la saturación desde el flujo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Duplicado: la curva desde la retención es 034-04 y la saturación desde el flujo es 034-05; se siguen allí.
- **Qué falta**: estas dos cosas. Se mandaron a la 034 y la 034 las volvió a dejar fuera (ver 034-04 y 034-05).
- **Por qué quedó fuera**: D10 y D23.
- **Depende de**: caso de validación.
- **Lo que ya hay**: Dall'Amico et al. (2011), en la carpeta.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D10 y D23.

<a id="p-033-08"></a>
#### 033-08. Levantamiento por helada y α del hielo (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: es un modelo de segregación entero (coste L).
- **Qué falta**: el levantamiento por helada y que α cambie con el hielo.
- **Por qué quedó fuera**: D23, duda 6: «sin fuente ni caso; la 030 sigue igual»; «la α de cada material no cambia con el hielo».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D23 y nota de la duda 6.

<a id="p-033-09"></a>
#### 033-09. El aumento de volumen del 9 % al helarse (resuelto en parte, D25)

- **Qué falta**: llevar el 9 % fuera de la ley de Côté y Konrad. Johansen sigue sin él, y el hielo θ_i se mide en volumen de agua («el volumen del hielo no se usa»).
- **Por qué quedó fuera**: D23; D25, «Solo en la ley de Côté y Konrad».
- **Depende de**: fuente o caso de validación.
- **Lo que ya hay**: D25.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D23 y D25; plan.md.

<a id="p-033-10"></a>
#### 033-10. Capacidad constante helada y sin helar con un salto

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Buscar la capacidad con salto en Lunardini (1981) o Andersland y Ladanyi (2004); si no se encuentra, cerrar: la capacidad continua por componentes ya cubre el uso.
- **Qué falta**: este modo de capacidad.
- **Por qué quedó fuera**: D7, «sin fuente de cómo se pasa de una a otra»; D23.
- **Depende de**: fuente.
- **Lo que ya hay**: la capacidad por componentes, continua con f(T).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D7 y D23.

<a id="p-033-11"></a>
#### 033-11. Calor latente de vaporización, sales e histéresis (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance.
- **Qué falta**: estas tres cosas.
- **Por qué quedó fuera**: D23, «Sin fuente o sin caso».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D23.

<a id="p-033-12"></a>
#### 033-12. VER-THM-06

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Coutts y Konrad (1994) (de pago); si no, cerrar VER-THM-06 como no validable (comparación con numérica leída en figuras y curva normalizada).
- **Qué falta**: el caso de esta ficha.
- **Por qué quedó fuera**: D23, «comparación con una numérica de pago leída en figuras». Además, la curva de su figura 6.3 es la normalizada.
- **Depende de**: fuente (Coutts y Konrad, 1994, de pago); caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-THM-06.
- **Dónde está anotado**: spec.md, D23 y hallazgos.

<a id="p-033-13"></a>
#### 033-13. VER-THM-12 (resuelto en la ampliación de la spec 033: caso 087, Johansen)

- **Qué falta**: queda fuera la parte de Lu (ver 033-03). Los ensayos de Tarnawski et al. (2009) están sin conseguir.
- **Por qué quedó fuera**: D23 y D28.
- **Depende de**: fuente.
- **Lo que ya hay**: el caso 087.
- **Casos/fichas que lo piden**: VER-THM-12.
- **Dónde está anotado**: spec.md, D23 y D28; `00_LEEME.md`, §13.

<a id="p-033-14"></a>
#### 033-14. Ejemplos EJ-THM-01 y EJ-THM-02 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No como validación; montarlos solo como tutoriales si sirven al usuario, si no.
- **Qué falta**: estos dos ejemplos.
- **Por qué quedó fuera**: D23, son ejemplos.
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: EJ-THM-01 y EJ-THM-02.
- **Dónde está anotado**: spec.md, D23.

<a id="p-033-15"></a>
#### 033-15. Constantes del agua y del hielo que no dependen de la temperatura

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Tomar las propiedades del agua de IAPWS y las del hielo de Feistel y Wagner (2006), ambas abiertas; sin caso que lo pida, también se puede cerrar.
- **Qué falta**: constantes que varíen con la temperatura.
- **Por qué quedó fuera**: D13, «la tabla de la referencia, de −100 a 100 °C, no tiene fuente aquí».
- **Depende de**: fuente.
- **Lo que ya hay**: las constantes de D13, con su fuente.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D13.

<a id="p-033-16"></a>
#### 033-16. Agua y hielo solo en los materiales del terreno (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: el agua y el hielo, solo en los materiales del terreno. La parte «la junta no aísla» ya la resolvió la 035 (v0.0.166–0.0.167).
- **Qué falta**: agua y hielo en los revestimientos; los revestimientos siguen con propiedades constantes y la junta no aísla.
- **Por qué quedó fuera**: D11, «Sin caso ni fuente».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D11.

<a id="p-033-17"></a>
#### 033-17. Límites del NCZ y de Picard (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Límites teóricos ya dichos con aviso (no convergencia se notifica); ningún caso falla. Basta dejarlos en la documentación.
- **Qué falta**:
  - (a) La convergencia del NCZ no está garantizada con elementos cuadráticos ni en un nudo entre dos materiales con dos máximos de C_a.
  - (b) Picard sobre k puede ciclar con Johansen no saturado: el paso se queda con la k de su última pasada.
  - (c) Johansen da K_e = 0 bajo sus umbrales de S_r («la fuente no la da ahí»).
- **Por qué quedó fuera**: D4 y D9; «Casos límite»; «se dice si no converge».
- **Depende de**: fuente (la prueba del NCZ es para volúmenes finitos).
- **Lo que ya hay**: los avisos.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D4, D9 y «Casos límite»; CHANGELOG_v0.0.156.

<a id="p-033-18"></a>
#### 033-18. Kersten (1949) sin leer a fondo

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: comparar el caso 086 con los ensayos de Kersten. Su ficha dice: «Los ensayos con los que comparar el caso 086».
- **Por qué quedó fuera**: «Sin leer a fondo».
- **Depende de**: nada (la fuente ya está; solo tiempo).
- **Lo que ya hay**: el PDF y las páginas de los suelos localizadas.
- **Casos/fichas que lo piden**: caso 086 (VER-THM-11).
- **Dónde está anotado**: `00_LEEME.md`, §13 (fila de Kersten, 1949).

<a id="p-033-19"></a>
#### 033-19. Diálogos térmicos sin validación en línea (resuelto en spec 040, v0.0.204)

- **Hecho (v0.0.204, 2027-01-01)**: las casillas térmicas se validan mientras se escribe (D15).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: validar los campos mientras se escriben; hoy solo se valida al aceptar.
- **Por qué quedó fuera**: «sin validación en línea: queda como estaba».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: la validación al aceptar.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: CHANGELOG_v0.0.158.

<a id="p-033-20"></a>
#### 033-20. Fuentes por conseguir

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Bajar desde un navegador Johansen (1977), Farouki (1981), Lunardini (1980) (abiertas); pedir las de pago (Lu 2007, Tarnawski 2009, Anderson y Tice 1972, Coutts y Konrad 1994).
- **Qué falta**: Johansen (1977), DTIC ADA044002; Farouki (1981), DTIC ADA111734; Lunardini (1980), CRREL 80-22; Lu et al. (2007); Tarnawski et al. (2009); Anderson y Tice (1972); Coutts y Konrad (1994). Jame (1977), Newman (1995) y Carslaw y Jaeger (1959) «no hacen falta».
- **Por qué quedó fuera**: DTIC estaba en mantenimiento; varias son de pago o bloquean la descarga automática.
- **Depende de**: fuente.
- **Lo que ya hay**: las siete fuentes de la carpeta 13, más Côté y Konrad (2005) y Kersten (1949).
- **Casos/fichas que lo piden**: VER-THM-06 y VER-THM-12.
- **Dónde está anotado**: `00_LEEME.md`, §13, «Por conseguir (spec 033)».



Lo que D19 deja fuera, con todo su detalle:

### Spec 034 — El agua y el calor (`spec/completed/034-termico-agua-y-calor/`)

<a id="p-034-01"></a>
#### 034-01. Convección natural (duda 2) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Un solo caso cualitativo con parámetros ajustados no lo justifica.
- **Qué falta**: la convección libre, es decir, el flujo movido por la diferencia de densidad con la temperatura, con su término de flotabilidad.
- **Por qué quedó fuera**: D19. «un solo caso (THM-09), comparación cualitativa con parámetros ajustados para parecerse, la relación densidad-temperatura sin fuente (Frind 1982 es para solutos) y el flujo del núcleo sin flotabilidad». D6 añade que el acoplamiento en un sentido «es exacto» solo «mientras el flujo no dependa de la temperatura (sin flotabilidad ni bloqueo)».
- **Depende de**:
  - núcleo (OGR-Core): el flujo no tiene término de flotabilidad;
  - fuente: la relación densidad-temperatura (Frind, 1982, por conseguir y escrita para solutos);
  - caso de validación: THM-09 es solo cualitativo.
- **Lo que ya hay**: la advección en un sentido (D6) y la velocidad del flujo del núcleo.
- **Casos/fichas que lo piden**: VER-THM-09.
- **Dónde está anotado**: spec.md, D6, D19 y «Lo que hay hoy»; `00_LEEME.md`, §13, «Por conseguir (spec 034)».

<a id="p-034-02"></a>
#### 034-02. Bloqueo de los poros por el hielo (duda 3) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Aplazar hasta tener un caso que cierre; fuentes ya hay.
- **Qué falta**: que el hielo reduzca la permeabilidad del flujo. Pide dos cosas que el núcleo no tiene:
  - una permeabilidad relativa por elemento, dada desde fuera, en el flujo del núcleo;
  - un acoplamiento en las dos direcciones (el calor cambia el flujo); hoy el esquema va en una sola dirección (D6).
- **Por qué quedó fuera**: D19. «las fuentes ya están (McKenzie ecs. 11–12, permeabilidad relativa lineal o por impedancia; la succión de Clapeyron de T12 pide Kurylyk y Watanabe 2013), pero sus casos no cierran (EJ-THM-03 sin referencia; EJ-THM-04, el "muro helado" de McKenzie, numérico) y **necesita del núcleo una permeabilidad relativa por elemento dada desde fuera** y un acoplamiento en las dos direcciones: una spec propia con su petición a OGR-Core».
- **Depende de**:
  - núcleo (OGR-Core);
  - fuente: Kurylyk y Watanabe (2013), para la succión de Clapeyron (T12, ec. 1.37);
  - caso de validación: ninguno cierra;
  - decisión de la propietaria: abrir una spec propia y hacer la petición a OGR-Core.
- **Lo que ya hay**:
  - McKenzie et al. (2007), ecs. 11–12, en la carpeta: kr lineal, o por impedancia kr = 10^(−ΩεS_i) ≥ 10⁻⁶;
  - la fracción helada f, θ_u y θ_i por elemento (033, D15).
- **Casos/fichas que lo piden**: EJ-THM-03 y EJ-THM-04.
- **Dónde está anotado**: spec.md, «Lo que hay hoy» (el núcleo no tiene «una permeabilidad relativa por elemento que se pueda dar desde fuera»), «Las fuentes», D6, D18 y D19; `plan_de_desarrollo.md`, fila 034 («lo del flujo, petición a OGR-Core»).

<a id="p-034-03"></a>
#### 034-03. Dispersividad térmica (duda 4)

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Bajar Voss y Provost (2002), USGS WRI 02-4231 (libre); sin caso que la pida, recomiendo cerrar si no aparece uno.
- **Qué falta**: el tensor de dispersión térmica, dentro de la conducción con ρ_w c_w (McKenzie, ec. 14).
- **Por qué quedó fuera**: D19, «ningún caso la pide». Hallazgo: la dispersividad de T12 (ecs. 1.38–1.39) lleva ρ_w c_w en la fuente original del programa de flujo; «Queda fuera igual (D19), sin caso».
- **Depende de**: caso de validación; fuente: el manual de SUTRA (Voss y Provost, 2002, USGS WRI 02-4231), por conseguir.
- **Lo que ya hay**: McKenzie et al. (2007), ec. 14, en la carpeta.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, hallazgos y D19; `00_LEEME.md`, §13; antes, 029 D26.

<a id="p-034-04"></a>
#### 034-04. Curva de agua no congelada desde la curva de retención (resuelto en spec 041, v0.0.211)

- **Hecho (v0.0.211, 2027-01-02)**: la curva `retention` (D10), comprobada punto a punto con las ecs. 17 y 19, que están en el §4 de la fuente y no en el §2.
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: el método que T12 (ec. 3.30) llama «a partir del contenido de agua»: la temperatura de fusión con succión, T* = T_m + g T_m ψ_w0/L_f (ec. 17), y ψ(T) = ψ_w0 + L_f (T − T*)/(g T*) (ec. 19), con van Genuchten.
- **Por qué quedó fuera**: D19, «ningún caso las mueve».
- **Depende de**: caso de validación.
- **Lo que ya hay**: Dall'Amico, Endrizzi, Gruber y Rigon (2011), en la carpeta 13, leído en su §2; la retención de van Genuchten de la 018; las curvas lineal, exponencial, tabla y Anderson-Tice de la 033.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D19; 033, D10 y D23; `00_LEEME.md`, §13 (fila de Dall'Amico et al., 2011).

<a id="p-034-05"></a>
#### 034-05. El contenido de agua desde el flujo (resuelto en spec 041, v0.0.211)

- **Hecho (v0.0.211, 2027-01-02)**: θ de cada elemento, del flujo de la fase (D10). Es el mismo durante toda la fase ([041-03](#p-041-03)).
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: tomar θ y S_r del flujo (017 y 018) en lugar de darlos constantes por material (033, D10: porosidad, θ ≤ n y ρ_d).
- **Por qué quedó fuera**: D19, «ningún caso las mueve (en THM-07 el agua "del flujo" no cambia nada: capacidad y k constantes)».
- **Depende de**: caso de validación. Haría falta el θ de cada fase del flujo del núcleo, que ya existe en el transitorio no saturado de la 018. Que haga falta pedir algo al núcleo no está dicho.
- **Lo que ya hay**: el flujo del núcleo de cada fase, ya pasado al calor (`results/calculate.py`, D6).
- **Casos/fichas que lo piden**: ninguno (VER-THM-07 no lo mueve).
- **Dónde está anotado**: spec.md, D19; 033, D10.

<a id="p-034-06"></a>
#### 034-06. Ejemplos EJ-THM-03, -04 y -05 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ejemplos sin referencia con la que validarlos (EJ-THM-04 depende además de 034-02, también cerrada).
- **Qué falta**: estos tres ejemplos.
- **Por qué quedó fuera**: D19, son ejemplos sin referencia o numéricos.
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: EJ-THM-03, -04 y -05.
- **Dónde está anotado**: spec.md, D19 y «Fuera de alcance».

Además de D19:

<a id="p-034-07"></a>
#### 034-07. Sin estabilización de la advección dominante

- **Plan (2026-12-17)**: espera su fuente, por la biblioteca (lista B del plan de cierre, §4): Conseguir Brooks y Hughes (1982) o Zienkiewicz, Taylor y Nithiarasu (2005) vol. 3 para SUPG; si no, cerrar con el aviso de Péclet como está.
- **Qué falta**: una estabilización (SUPG u otra) para la advección dominante; hoy solo se avisa del Péclet de celda P > 1.
- **Por qué quedó fuera**: D9, «ninguna fuente en la carpeta: Z&T remiten a su vol. 3».
- **Depende de**: fuente (Zienkiewicz, Taylor y Nithiarasu, 2005, vol. 3, cap. 2; o Brooks y Hughes, 1982).
- **Lo que ya hay**: `thermal.peclet` y el aviso por elemento.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D9; `00_LEEME.md`, §13.

<a id="p-034-08"></a>
#### 034-08. Con flujo transitorio, la velocidad es la del final de la fase

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: `solve_transient(..., on_step=f)` da el resultado de cada paso, con su velocidad. Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: seguir la velocidad dentro de la fase; hoy se toma constante en toda la fase.
- **Por qué quedó fuera**: D5, «El núcleo da la velocidad al final de cada fase; partir la fase acerca el calor al flujo».
- **Depende de**: núcleo (OGR-Core), que solo da la velocidad al final de cada fase.
- **Lo que ya hay**: se dice con el resultado.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D5.

<a id="p-034-09"></a>
#### 034-09. Advección con cuadriláteros

- **El núcleo ya lo da (v0.2.42; FEM2D lo fija desde la v0.0.199)**: los cuadriláteros se parten con `ogr_core.fem.quads.flow_triangles` (017-11). Falta usarlo aquí.
- **Plan (2026-12-17)**: Pedido a OGR-Core en `spec/pedidos/pedido-ogr-core-2026-12-17.md`.
- **Qué falta**: advección con Q4 y Q8.
- **Por qué quedó fuera**: D22, «el flujo ya se niega con ellos (021, D12)».
- **Depende de**: núcleo (OGR-Core: el flujo solo admite triángulos lineales).
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D22.

<a id="p-034-10"></a>
#### 034-10. Axisimetría con advección, sin caso (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: D21 aprobada lo acepta: sin caso, la identidad de q = 0 y el balance cubren la axisimetría con advección.
- **Qué falta**: un caso de validación en axisimetría.
- **Por qué quedó fuera**: D21, «Sin coste; sin caso, la identidad de q = 0 y el balance la cubren».
- **Depende de**: caso de validación.
- **Lo que ya hay**: K_adv con 2πr.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D21.

<a id="p-034-11"></a>
#### 034-11. NCZ con una matriz no simétrica (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Limitación teórica dicha (D8): converge en 4–6 pasadas y la fase se para y avisa si no; el caso 089 cumple.
- **Qué falta**: una garantía teórica de convergencia; la prueba del NCZ (matrices de Stieltjes) no cubre una matriz no simétrica. En la práctica converge en 4 a 6 pasadas por paso (CHANGELOG_v0.0.165).
- **Por qué quedó fuera**: D8.
- **Depende de**: fuente.
- **Lo que ya hay**: la fase se para y lo dice si no converge.
- **Casos/fichas que lo piden**: caso 089 (VER-THM-08).
- **Dónde está anotado**: spec.md, D8; CHANGELOG_v0.0.165.

<a id="p-034-12"></a>
#### 034-12. Originales sin conseguir (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: No bloquea: Kurylyk et al. (2014) deducen las dos soluciones y los casos 088 y 089 cumplen; dejar los originales como referencia opcional.
- **Qué falta**: Bredehoeft y Papadopulos (1965), cuyo escaneo de la NRC da «Access Denied», y Lunardini (1998), el original de la ec. 33.
- **Por qué quedó fuera**: «No bloquea»; Kurylyk et al. (2014) deducen las dos soluciones de nuevo.
- **Depende de**: fuente.
- **Lo que ya hay**: Kurylyk et al. (2014).
- **Casos/fichas que lo piden**: casos 088 y 089.
- **Dónde está anotado**: `00_LEEME.md`, §13, «Por conseguir (spec 034)».

### Spec 035 — Contornos térmicos especiales (BORRADOR) (`spec/completed/035-termico-contornos-especiales/spec.md`)

<a id="p-035-00"></a>
#### 035-00. Resumen del bloque pendiente (resuelto en spec 035, v0.0.166–0.0.169; lo que queda, 035-08 a 035-13)

- **Qué falta**: toda la spec. Su alcance:
  - el balance energético superficial con series climáticas por etapa (`TER-SEB`, 4 casos);
  - los termosifones (`TER-SIFON`, 2 casos);
  - el aislamiento de juntas (029, D4);
  - la temperatura estática sin transferencia (029, D6).
  - «Antes de abrirla hay que reevaluarla como la 030; después, plan y tareas con el OK de la propietaria».
- **Por qué quedó fuera**: es un borrador de alcance sin aprobar que sale de la partición de la 030 (D1); ninguna de sus fuentes está en la carpeta.
- **Depende de**: decisión de la propietaria; fuente; caso de validación. «El balance superficial y los termosifones no tienen caso validable: solo identidades y comparaciones».
- **Lo que ya hay**: las specs 029 (contornos, tiempo, convección) y 033 (el cambio de fase que piden THM-10 y THM-14); la 015 para las juntas.
- **Casos/fichas que lo piden**: VER-THM-10, -13 y -14; EJ-THM-07 y -08.
- **Dónde está anotado**: spec.md de la 035; 030, D1; `plan_de_desarrollo.md`, fila 035.

<a id="p-035-01"></a>
#### 035-01. Balance energético superficial (duda 1) (resuelto en spec 035, v0.0.166–0.0.168; la nieve, en 035-08)

- **Qué falta**: decidir si entra y con qué términos, cada uno con su fuente y sus constantes a la vista (regla 12).
- **Por qué quedó fuera**: T12 anota erratas (el exponente de la constante de Stefan-Boltzmann, un factor que con el valor de la referencia anula la onda larga, unidades inglesas, un calor latente incoherente y referencias cruzadas erróneas) y su fuente principal está incompleta. Cuatro casos, ninguno validable.
- **Depende de**: fuente: Hwang (1976, incompleta), Allen et al. (1998), Dingman (2008), Saito y Šimůnek (2009). También caso de validación y decisión de la propietaria.
- **Lo que ya hay**: la convección de la 029. Identidad prevista: con solo el término convectivo, el balance debe dar lo mismo que la convección de la 029.
- **Casos/fichas que lo piden**: VER-THM-10 (contra Hwang, 1976, numérica, y medidas de campo, en un punto que la ficha no documenta).
- **Dónde está anotado**: spec.md de la 035, duda 1, «Validación» y «Fuentes por conseguir».

<a id="p-035-02"></a>
#### 035-02. Termosifones (duda 2) (resuelto en spec 035, v0.0.166–0.0.168, el método manual; Haynes y Zarling, en 035-09)

- **Qué falta**: decidir si entran, con su regla de activación y su método de conductancia.
- **Por qué quedó fuera**: «dos casos, los dos comparaciones; los títulos de las dos tablas de T12 están cruzados y las unidades del viento no se dan».
- **Depende de**: fuente: Haynes y Zarling (1988). La fórmula atribuida a Yarmak (1983) «es una comunicación personal y no se cita». También caso de validación (solo hay comparaciones) y decisión de la propietaria.
- **Lo que ya hay**: identidad prevista: un termosifón con coeficiente manual debe dar lo mismo que la convección de la 029.
- **Casos/fichas que lo piden**: VER-THM-13 y VER-THM-14 (comparaciones; THM-14 es un transitorio de 4 años).
- **Dónde está anotado**: spec.md de la 035, duda 2.

<a id="p-035-03"></a>
#### 035-03. Aislamiento en juntas (duda 3) (resuelto en spec 035, v0.0.166–0.0.168)

- **Qué falta**: decidir si va aquí o en la 015.
- **Por qué quedó fuera**: «Ningún caso lo pide».
- **Depende de**: decisión de la propietaria; caso de validación.
- **Lo que ya hay**: las juntas de la 015; en el calor, la junta no aísla (029, D4).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md de la 035, duda 3; 029, D4.

<a id="p-035-04"></a>
#### 035-04. Temperatura estática sin transferencia (duda 4) (resuelto en spec 035, v0.0.167–0.0.168)

- **Qué falta**: «Static Temperature» de M25, constante o por rejilla.
- **Por qué quedó fuera**: «ningún caso cerrado la pide».
- **Depende de**: caso de validación; decisión de la propietaria.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md de la 035, duda 4; 029, D6.

<a id="p-035-05"></a>
#### 035-05. El factor N del contorno de temperatura (duda 5) (resuelto en spec 035, v0.0.166–0.0.168, con la fuente TM 5-852-6; la T_f, en 035-12)

- **Qué falta**: el factor N de T12 §1.2.F.
- **Por qué quedó fuera**: «sin fuente», y «ningún caso leído lo pide».
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md de la 035, duda 5.

<a id="p-035-06"></a>
#### 035-06. Ejemplos EJ-THM-07 y -08 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ejemplos sin referencia con la que validarlos.
- **Qué falta**: estos dos ejemplos; «Ninguna validación posible».
- **Por qué quedó fuera**: no tienen referencia.
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: EJ-THM-07 y EJ-THM-08.
- **Dónde está anotado**: spec.md de la 035, «Validación».

<a id="p-035-07"></a>
#### 035-07. Requisitos no funcionales del borrador

- **Plan (2026-12-17)**: spec 043, validación y banco (`spec/plan-de-cierre.md`, §1).
- **Qué falta**:
  - transitorios muy largos (THM-14: 4 años) que se puedan cancelar, con el tamaño de `modelo.h5` medido;
  - la temperatura en kelvin donde la fuente lo pida (radiación), convertida en un único sitio;
  - casos límite: clima con nieve y sin ella; un termosifón que se apaga por su regla de activación.
- **Por qué quedó fuera**: es un borrador.
- **Depende de**: nada (solo tiempo, cuando se abra).
- **Lo que ya hay**: la cancelación de la 006.
- **Casos/fichas que lo piden**: VER-THM-14.
- **Dónde está anotado**: spec.md de la 035, RNF y «Casos límite».

<a id="p-035-08"></a>
#### 035-08. La nieve sobre el balance superficial (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Conseguir Koivusalo, Heikinheimo y Karvonen (2001) y Hwang (1976) para la nieve; si no, cerrar y dejar VER-THM-10/14 sin nieve.
- **Qué falta**: el manto de nieve en el balance superficial (T12, ecs. 2.21–2.22: Q_snow = −k_snow(T_g − T_snow)/h_snow).
- **Por qué quedó fuera**: D29: «sin fuente»: el término de la referencia no está en Saito y Šimůnek (2009), y la nieve como capa con su propio balance encima (Koivusalo et al. 2001, por conseguir) no se programó.
- **Depende de**: fuente (Koivusalo, Heikinheimo y Karvonen 2001; Hwang 1976); caso de validación.
- **Lo que ya hay**: el balance superficial sin nieve (spec 035).
- **Casos/fichas que lo piden**: VER-THM-10, VER-THM-14, EJ-THM-07, EJ-THM-08.
- **Dónde está anotado**: spec.md de la 035, D29.

<a id="p-035-09"></a>
#### 035-09. El termosifón de Haynes y Zarling

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): Bajar Zarling y Haynes (1985) y Wagner (2014) desde un navegador (abiertos); Haynes y Zarling (1988) de pago. Con ellos, la conductancia y k_eq del termosifón.
- **Qué falta**: la conductancia del termosifón por las tablas de Haynes y Zarling (T12, tablas 2.1–2.2, con los títulos cruzados) y la k_eq = C/longitud (T12, ec. 2.4).
- **Por qué quedó fuera**: D14: sus tablas solo están en el artículo de 1988 (de pago); Zarling et al. (1990) las dan en una gráfica; la referencia no dice cómo entra k_eq.
- **Depende de**: fuente (Haynes y Zarling 1988; Zarling y Haynes 1985, UAF INE, y Wagner 2014, ERDC/CRREL TR-14-1, abiertos pero con 403 a la descarga automática: desde un navegador).
- **Lo que ya hay**: el termosifón con h × su función del tiempo y su regla (spec 035).
- **Casos/fichas que lo piden**: VER-THM-13 (modelo 2).
- **Dónde está anotado**: spec.md de la 035, D14.

<a id="p-035-10"></a>
#### 035-10. La vegetación por su altura

- **Plan (2026-12-17)**: espera su fuente, de acceso abierto (lista A del plan de cierre, §4): FAO-56 (Allen et al., 1998, abierto) da d = 2/3 h y z_om = 0.123 h; ojo: allí z_oh = 0.1 z_om, no 0.1 h como T12. Verificar antes de programarlo.
- **Qué falta**: d = 2/3 h_veg y z_H, z_m = 0.1 y 0.123 h_veg (T12, §1.2.G).
- **Por qué quedó fuera**: D29: sin fuente; se dan d, z_H y z_m (suelo desnudo por defecto).
- **Depende de**: fuente.
- **Lo que ya hay**: d, z_H y z_m dados en el clima (spec 035).
- **Casos/fichas que lo piden**: VER-THM-10, EJ-THM-07.
- **Dónde está anotado**: spec.md de la 035, D29.

<a id="p-035-11"></a>
#### 035-11. La evaporación calculada, las emisividades por fórmula y Monin-Obukhov (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Ningún caso lo pide.
- **Qué falta**: la evaporación de la ec. (27) de Saito y Šimůnek (2009) con la resistencia del suelo (ecs. 42–48), las emisividades por fórmula (ecs. 16–26) y la estabilidad de Monin-Obukhov (ecs. 32–38).
- **Por qué quedó fuera**: D29: la evaporación pide el agua y el vapor en el suelo (acoplado con el flujo); las demás tienen fuente pero ningún caso las pide.
- **Depende de**: caso de validación; la evaporación, el flujo no saturado acoplado con el calor.
- **Lo que ya hay**: la fuente, bajada (Saito y Šimůnek 2009; Saito et al. 2006); E, ε_s y ε_a dados (spec 035).
- **Casos/fichas que lo piden**: ninguna.
- **Dónde está anotado**: spec.md de la 035, D19 y D29.

<a id="p-035-12"></a>
#### 035-12. La temperatura de congelación del factor n (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Sin fuente: ninguna de las que pide está entre las que se buscan (plan de cierre, §4). Buscar la T_f del factor n en el original de T12; si no aparece, cerrar: TM 5-852-6 fija 0 °C y así está.
- **Qué falta**: la T_f de T12, ec. 2.1 (T = N(T_a − T_f) + T_f).
- **Por qué quedó fuera**: D9: TM 5-852-6 define los índices respecto a 32 °F (0 °C); la T_f de la referencia no tiene fuente.
- **Depende de**: fuente.
- **Lo que ya hay**: el factor n con la referencia en 0 °C (spec 035).
- **Casos/fichas que lo piden**: ninguna.
- **Dónde está anotado**: spec.md de la 035, D9.

<a id="p-035-13"></a>
#### 035-13. Los casos de los contornos especiales que no se montan (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Esas fichas y EJ-THM-07/-08 como no validables.
- **Qué falta**: VER-THM-10, -13, -14 (comparaciones con un numérico o con otro programa, con los datos solo en gráficas) y EJ-THM-07, -08 (sin referencia).
- **Por qué quedó fuera**: D26 y D29: ninguno es validable con lo que da la ficha.
- **Depende de**: caso de validación (los datos digitalizados de las gráficas, o Hwang 1976).
- **Lo que ya hay**: las funciones que piden, salvo la nieve (spec 035).
- **Casos/fichas que lo piden**: VER-THM-10, -13, -14; EJ-THM-07, -08.
- **Dónde está anotado**: spec.md de la 035, D26; las fichas, «Seguimiento».

### Spec 036 — Juntas con agua; XFEM con agua, consolidación y dinámico (`spec/completed/036-xfem-agua-y-dinamico/`)

<a id="p-036-00"></a>
#### 036-00. Resumen del bloque pendiente (resuelto en spec 036, v0.0.170–v0.0.172)

- **Qué falta**: toda la spec: la junta XFEM con flujo (XFM-11), con agua y SSR (XFM-12), con consolidación y drenes (XFM-13) y con dinámico (XFM-14 y -15). «Antes de abrirla hay que reevaluarla como la 031 (contrastar con el código, mirar el núcleo, leer las fuentes, convertir las dudas en decisiones)».
- **Por qué quedó fuera**: es un borrador sin aprobar que sale de la partición de la 031 (D1). La carpeta B se contradice: T13 dice que el XFEM funciona con flujo y dinámico, y M04a §3.4 y M26 §2 que activarlo desactiva el dinámico. La presión enriquecida y el flujo dentro de la junta piden fuentes que no están en la carpeta.
- **Depende de**: fuente; caso de validación; decisión de la propietaria. Si toca el flujo del núcleo, también núcleo (OGR-Core): el borrador pide «mirar el núcleo», sin concretar.
- **Lo que ya hay**: la spec 031; las 017 a 019 (flujo y consolidación) y la 028 (dinámico). Hoy todo esto se niega (031, RF-12).
- **Casos/fichas que lo piden**: VER-XFM-11 a -15.
- **Dónde está anotado**: spec.md de la 036; 031, D1; `plan_de_desarrollo.md`, fila 036.

<a id="p-036-01"></a>
#### 036-01. La presión del agua en la junta (duda 1) (resuelto en spec 036, v0.0.170–v0.0.172)

- **Qué falta**: decidir si la presión es continua, discontinua o con flujo propio. Es la presión dentro de una junta que «la 015 dejó para la fase 4 y que tampoco tiene la junta convencional».
- **Por qué quedó fuera**: faltan las fuentes.
- **Depende de**: fuente: Khoei, Vahab, Haghighat y Moallemi (2014), por conseguir. de Borst (2017) está en la carpeta, pero «Sin leer». También decisión de la propietaria.
- **Lo que ya hay**: de Borst (2017), en la carpeta 08.
- **Casos/fichas que lo piden**: VER-XFM-11 y VER-XFM-12.
- **Dónde está anotado**: spec.md de la 036, duda 1 y «Depende de»; `00_LEEME.md` (fila de de Borst, 2017).

<a id="p-036-02"></a>
#### 036-02. Los drenes (duda 2) (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Los drenes se cerraron con 017-10 (plan de cierre, §4).
- **Qué falta**: los drenes (`DREN`), que ninguna spec tiene. **La 036 decidió (D9, aprobada por la propietaria el 2026-12-16) llevarlos a una spec del agua**: no son XFEM; piden un contorno interior que la malla siga, condiciones en el flujo transitorio del núcleo y en el acoplado, y su fuente (Barron 1948; Hansbo 1981, no están).
- **Por qué quedó fuera**: spec 036, D9.
- **Depende de**: decisión de la propietaria; fuente.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-XFM-13.
- **Dónde está anotado**: spec.md de la 036, duda 2.

<a id="p-036-03"></a>
#### 036-03. La masa del elemento cortado en el dinámico (duda 3) (resuelto en spec 036, v0.0.170–v0.0.172)

- **Qué falta**: la masa de un elemento cortado. W01, ec. (5.23), la da; falta comprobar el paso crítico y la regla de integración.
- **Por qué quedó fuera**: no está comprobado.
- **Depende de**: nada (la fuente está), más un caso de validación.
- **Lo que ya hay**: Wells (2001), cap. 5; la masa de la 028.
- **Casos/fichas que lo piden**: VER-XFM-14 y VER-XFM-15.
- **Dónde está anotado**: spec.md de la 036, duda 3.

<a id="p-036-04"></a>
#### 036-04. Qué se valida (duda 4) (resuelto en spec 036, v0.0.170–v0.0.172)

- **Qué falta**: un caso de validación. Las cinco fichas comparan con la referencia con juntas convencionales y sin la geometría completa.
- **Por qué quedó fuera**: no hay caso con solución.
- **Depende de**: caso de validación.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-XFM-11 a -15.
- **Dónde está anotado**: spec.md de la 036, duda 4.

<a id="p-036-05"></a>
#### 036-05. Lo que también queda fuera de la 036 (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Remite a 031-04 a 031-08, que tienen cada una su destino en este plan.
- **Qué falta**: lo que la 031 dejó fuera por otras razones: la axisimetría, los cuadriláteros, la propagación, el bulón que cruza una junta XFEM y el revestimiento cortado (XFM-16).
- **Por qué quedó fuera**: ver 031-04 a 031-08.
- **Depende de**: ver la 031.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: VER-XFM-16.
- **Dónde está anotado**: spec.md de la 036, «Fuera de alcance».

<a id="p-036-06"></a>
#### 036-06. La junta «seca» (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: ningún caso ni fuente la pide.
- **Qué falta**: una junta sin la presión del agua (su ley en totales), como la «Pressure from Groundwater Analysis: No» de la referencia (VER-XFM-12).
- **Por qué quedó fuera**: D3, «no tiene fuente en la carpeta, y su estado inicial pediría convertir las tensiones efectivas en totales solo para ella».
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: la junta con la presión del terreno (D2).
- **Casos/fichas que lo piden**: VER-XFM-12 (una comparación).
- **Dónde está anotado**: spec.md de la 036, D3 y «Fuera de alcance».

<a id="p-036-07"></a>
#### 036-07. El flujo a lo largo de la junta y una presión propia dentro de ella (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Dependía de abrir XFM-13, y ninguna spec lo abre (plan de cierre, §1).
- **Qué falta**: el flujo por la junta (ley cúbica, la de Reynolds) y una presión independiente dentro de ella (la fractura hidráulica): de Borst 2017, ecs. (58) y §3.3.
- **Por qué quedó fuera**: D1, «pide fuentes o el núcleo»: el flujo es del núcleo, que no tiene elementos de flujo de una dimensión.
- **Depende de**: núcleo (OGR-Core); fuente (las ecuaciones de la junta están en de Borst 2017; faltan casos).
- **Lo que ya hay**: la presión continua (D2) y la impermeable de la consolidación (D4).
- **Casos/fichas que lo piden**: VER-XFM-11 (comparación, sin datos de la junta).
- **Dónde está anotado**: spec.md de la 036, D1 y «Fuera de alcance».

<a id="p-036-08"></a>
#### 036-08. La junta plástica junto a un elemento acoplado (resuelto en spec 042, v0.0.216)

- **Hecho (v0.0.216, 2027-01-02)**: una junta con resistencia lleva la media del exceso de sus dos caras (de Borst 2017, pág. 13) y trabaja en efectivas (D26, caso 102). Una elástica sigue en totales: [042-01](#p-042-01).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: una junta (conforme o XFEM) con ley plástica junto a un elemento acoplado; hoy se niega (`joint_coupled`). La hipótesis más simple, la presión de dentro como la media de las de sus caras (de Borst 2017, pág. 13), queda por decidir y validar.
- **Por qué quedó fuera**: 019, D13 y 036, D4: su resistencia actuaría sobre la total.
- **Depende de**: decisión de la propietaria; caso de validación.
- **Lo que ya hay**: la negativa, también para los tramos XFEM (v0.0.170).
- **Casos/fichas que lo piden**: VER-XFM-13 (comparación).
- **Dónde está anotado**: spec.md de la 036, D4 y «Fuera de alcance».

<a id="p-036-09"></a>
#### 036-09. Contornos dinámicos sobre el lado de un elemento cortado (resuelto en spec 042, v0.0.216)

- **Hecho (v0.0.216, 2027-01-02)**: un contorno que absorbe, una entrada y una fuerza dinámica, repartidos por partes (D25). El campo libre sigue negado: [042-04](#p-042-04).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: un contorno que absorbe, de campo libre, una entrada o una fuerza dinámica sobre el lado de un elemento que corta una junta XFEM (su reparto por partes, como `_cut_edge_forces`).
- **Por qué quedó fuera**: D6, «su reparto por partes no tiene caso».
- **Depende de**: caso de validación.
- **Lo que ya hay**: la negativa.
- **Casos/fichas que lo piden**: VER-XFM-14 (las juntas llegan a los contornos que absorben; comparación).
- **Dónde está anotado**: spec.md de la 036, D6.

<a id="p-036-10"></a>
#### 036-10. XFEM con deformación térmica (resuelto en spec 042, v0.0.216)

- **Hecho (v0.0.216, 2027-01-02)**: se levanta la negativa (D24). La expansión con la junta sin instalar es la de la malla sin ella.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: las juntas XFEM en una fase con deformación térmica (030).
- **Por qué quedó fuera**: D7, «sin fuente ni caso en esta spec».
- **Depende de**: caso de validación; y antes, 036-12.
- **Lo que ya hay**: la negativa («out of spec 036»).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md de la 036, D7.

<a id="p-036-11"></a>
#### 036-11. La presión de cada punto de junta en el `.h5` (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: `joints/pressure` en el `.h5`, en Valores de las juntas, en su tabla y en su gráfica (D37).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: guardar y dibujar la presión del agua de cada punto de junta (hoy solo su σn efectiva).
- **Por qué quedó fuera**: D13, «lo mínimo; la presión del terreno ya se ve».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: `analysis.joint_pressures` la calcula en cada fase.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md de la 036, D13.

<a id="p-036-12"></a>
#### 036-12. Anomalía: el térmico separa las copias de una junta XFEM (resuelto en spec 036, v0.0.173)

- **Qué falta**: decidir y corregir. `thermal.heat_nodes` parte de `flow.canonical_nodes(ctx.mesh)`, que solo une las copias de las juntas conformes: con una junta XFEM sus copias quedan como nudos del calor aparte (21 de 21 en el rectángulo de `test_xfem_water_model_v0171`), así que **la junta XFEM aísla del todo** en el análisis térmico, cuando la 035 da por hecho que «una junta XFEM no parte los nudos del calor» (por eso niega la XFEM que aísla).
- **Por qué quedó fuera**: regla 6: se reporta antes de corregir. Encontrada en la T7 de la 036 (2026-12-16).
- **Depende de**: decisión de la propietaria. El arreglo: pasar el origen de las copias XFEM a `canonical_nodes` en `heat_nodes`, como ya hace el flujo (`flow.xfem_origin`), con su test.
- **Lo que ya hay**: el flujo sí las une desde la 036 (D5).
- **Resuelto**: con el OK de la propietaria del 2026-12-16 («Corrígela»), v0.0.173: `heat_nodes` pasa el origen de las copias XFEM a `canonical_nodes`; `tests/test_xfem_heat_v0173.py`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: CHANGELOG_v0.0.171, «Qué se encontró»; spec.md de la 036.

### Spec 037 — Interfaz al nivel de Slip2D (`spec/completed/037-interfaz-al-nivel-de-slip2d/`)

<a id="p-037-01"></a>
#### 037-01. El repaso de la guía de interfaz, componente a componente (resuelto en spec 040, v0.0.208)

- **Hecho (v0.0.208, 2027-01-01)**: la lista de la guía, pasada por cada diálogo de la ventana y de Interpretar, con capturas. Lo que salió, corregido; el resultado, en `spec/completed/040-interfaz-y-resultados/lista-de-la-guia.md` (D40).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: pasar la lista de `guia-de-interfaz.md` por cada componente nuevo. Es el único criterio sin marcar.
- **Por qué quedó fuera**: «sin repasar componente a componente (queda dicho al cerrarla)».
- **Depende de**: nada (solo tiempo) y revisión manual.
- **Lo que ya hay**: los tests de la regla 7.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, cabecera y criterios; tasks.md, T18–T19; CHANGELOG_v0.0.155.

<a id="p-037-02"></a>
#### 037-02. La propuesta a OGR-GUI, por llevar

- **Plan (2026-12-17)**: Pedido a OGR-GUI en `spec/pedidos/pedido-ogr-gui-2026-12-17.md`.
- **Qué falta**: llevar `propuesta-ogr-gui.md` a la sesión de OGR-GUI. Recoge la ventana de gráficos, exportar y copiar la imagen, la regla, el filtro y los diálogos de editar contornos, las opciones de visualización, la navegación y la medida, y las anotaciones dibujadas.
- **Por qué quedó fuera**: «**no se ha pedido aún** a esa sesión (lo hace la propietaria o se le pide con su OK)».
- **Depende de**: OGR-GUI (biblioteca compartida, que no es OGR-Core); decisión de la propietaria.
- **Lo que ya hay**: `gui/charts.py`, `figures.py`, `display.py`, `navigation.py`, `canvas/annotations.py` y `dialogs/boundary_edit.py`, con sus tests.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D18 y criterios; `propuesta-ogr-gui.md`; CHANGELOG_v0.0.155.

<a id="p-037-03"></a>
#### 037-03. La deformada no abre las juntas XFEM (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: la deformada abre las juntas XFEM: cada parte de un elemento cortado, con sus nudos (D38).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: que la deformada abra las juntas XFEM. La malla guardada usa solo los nudos originales; abrirlas «exige subdividir los elementos cortados por sus caras».
- **Por qué quedó fuera**: «La leyenda lo dice; queda para la propietaria».
- **Depende de**: decisión de la propietaria; nada (solo tiempo).
- **Lo que ya hay**: la deformada por elemento; los resultados guardan las copias como nudos (615 frente a 560).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D12 y cabecera; CHANGELOG_v0.0.154; tasks.md, T15–T17.

<a id="p-037-04"></a>
#### 037-04. Transformaciones de contornos por clics (resuelto en spec 040, v0.0.206)

- **Hecho (v0.0.206, 2027-01-01)**: mover, copiar, girar y escalar con clics o escribiendo los valores (D26).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: mover, copiar, girar y escalar con el ratón. D10 dice «por clics o por valores» y solo se hizo por valores.
- **Por qué quedó fuera**: «las transformaciones por valores; por clics, no».
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: los diálogos por valores y el arrastre de vértices (D11).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: tasks.md, nota de T9–T11; spec.md, D10.

<a id="p-037-05"></a>
#### 037-05. Importar y exportar coordenadas en la tabla de un contorno (resuelto en spec 040, v0.0.206)

- **Hecho (v0.0.206, 2027-01-01)**: las coordenadas se importan y exportan en CSV (D27).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: importar y exportar coordenadas. D10 pide la tabla «con importar, pegar y exportar»; `gui/dialogs/boundary_edit.py` solo tiene «Pegar».
- **Por qué quedó fuera**: no está dicho. Es una diferencia que he visto comparando D10 con el código y con CHANGELOG_v0.0.152.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: «Pegar» desde una hoja de cálculo.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D10 (sin anotación de pendiente).

<a id="p-037-06"></a>
#### 037-06. Imprimir y *Page Setup* (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Exportar a PNG y copiar bastan.
- **Qué falta**: imprimir y configurar la página.
- **Por qué quedó fuera**: D2 y «Fuera de alcance» (006, D7).
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: exportar a PNG y copiar al portapapeles.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, D2 y «Fuera de alcance».

<a id="p-037-07"></a>
#### 037-07. Animación y vídeo; perfil de suelo y sondeos; árbol del proyecto (cerrado sin hacer: decisión de la propietaria, 2026-12-17)

- **Cierre (2026-12-17)**: Fuera de alcance: ningún caso lo pide. El DXF real ya está en `model/import_dxf.py`.
- **Qué falta**: estas tres cosas. Del «DXF real» que nombraba S06, el «Por qué» lo menciona pero ninguna decisión lo recoge; ya existe `model/import_dxf.py`, y la spec no dice qué falta.
- **Por qué quedó fuera**: «Fuera de alcance»: animación y vídeo, «otra spec si se pide».
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: nada.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: spec.md, «Por qué» y «Fuera de alcance».

<a id="p-037-08"></a>
#### 037-08. Lo físico que falta en los diálogos (resuelto en spec 042, v0.0.215)

- **Hecho (v0.0.215, 2027-01-02)**: muelles a tierra, con kx y ky y por fases (D14). Las juntas con agua, desde la 036 y, con resistencia junto a terreno acoplado, en la v0.0.216. Apagar la presión del agua dentro de una junta no es un hueco: el programa la pone siempre.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: muelles estáticos (la 016 dejó «los muelles, fuera»; la 028 solo los hizo en dinámico, D13), tipos de carga y de restricción nuevos, y juntas con agua.
- **Por qué quedó fuera**: D19, «**no es de esta spec**: va a las de cálculo».
- **Depende de**: decisión de la propietaria (en qué spec); fuente o caso de validación según el caso. Las juntas con agua dependen de la 036.
- **Lo que ya hay**: los muelles dinámicos de la 028 (`NodeElement`).
- **Casos/fichas que lo piden**: ninguno nombrado.
- **Dónde está anotado**: spec.md, D19 y «Fuera de alcance»; 028, «Revisión».

<a id="p-037-09"></a>
#### 037-09. El test intermitente del SSR: `test_gui_ssr_progress_v0028::TestTheStop::test_during_the_ssr` (resuelto en spec 039, v0.0.197)

- **Hecho (v0.0.197, 2026-12-31)**: `test_gui_ssr_progress_v0028.py` va en el tramo en serie, como aprobó la propietaria. La causa no se investigó más: si vuelve a fallar en serie, es otra entrada.
- **Plan (2026-12-17)**: spec 039, operativo y documentación (`spec/plan-de-cierre.md`, §1).
- **Qué falta**: encontrar la causa. Falla de forma intermitente en la suite en paralelo; el último mensaje fue `('done', None)`: el trabajo terminó sin que la ventana oyera ningún progreso. La hipótesis de la cola (`queued`) quedó descartada.
- **Por qué quedó fuera**: «Sin corregir: falta saber cuál de las dos, y es de la propietaria decidir si se sigue». No se reproduce fuera de la suite (25 de 25). Sigue apareciendo en v0.0.159, v0.0.160 y v0.0.161.
- **Depende de**: decisión de la propietaria; plataforma/CI (la carga del equipo).
- **Lo que ya hay**: el test instrumentado (estado, duración, vueltas). En el equipo había 16 procesos huérfanos de `multiprocessing` de un Python 3.12 (24,8 GB comprometidos) y la suite de OGR-SupraBlock en marcha; «no se han cerrado». En las mismas suites fallaron otras cosas atribuidas a la carga: `test_gui_interpret_v0015::TestD15::test_case_005` midió 1,18 s frente a 1,0 s; el caso 069 dio WinError 1450; hubo un `MemoryError`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: CHANGELOG_v0.0.151 a v0.0.154 (cada uno con su parte del diagnóstico); también CHANGELOG_v0.0.159 a v0.0.161.

### Spec 038 — Robustez del motor (`spec/completed/038-robustez-del-motor/`)

<a id="p-038-01"></a>
#### 038-01. El vértice de Drucker-Prager, de Hoek-Brown y de la curva potencial

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que esas tres leyes tengan en el vértice la rigidez de la D3 y, las dos primeras, el retorno con dilatancia nula de la D2. Hoy lo rechazan, o dan una tangente nula.
- **Por qué quedó fuera**: D4: la spec se limitó a Mohr-Coulomb.
- **Depende de**: Rust (Drucker-Prager y Hoek-Brown); nada (solo tiempo).
- **Lo que ya hay**: el retorno y la rigidez de Mohr-Coulomb, con su identidad y sus tests.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D4; `CHANGELOG_v0.0.184.md`.

<a id="p-038-02"></a>
#### 038-02. La membrana entre dos juntas que deslizan se queda sin rigidez

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que el caso 037 (VER-SLP-24) con geosintético llegue al final. Se para con una tangente singular: un geosintético sin rigidez a flexión, entre dos juntas de c = 0 que deslizan o se abren, no tiene nada que lo sujete en una dirección.
- **Por qué quedó fuera**: se creía que era la esquina de la junta (D5). Medido, no lo es, y la D5 se retiró por su alternativa.
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: los modelos y las medidas de `comprobaciones/medidas_t1.txt`; en la reproducción, F = 0,945 [0,9453, 0,9531] con todos los ensayos parados por la tangente.
- **Casos/fichas que lo piden**: el caso 037 (VER-SLP-24).
- **Dónde está anotado**: `spec.md`, D5; `CHANGELOG_v0.0.184.md` y `CHANGELOG_v0.0.186.md`.

<a id="p-038-03"></a>
#### 038-03. Un terreno con c = 0 y ψ = 0 no llega al final de su peso

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que la reproducción de VER-SLP-46 con c = 0 y ψ = 0 termine. Desde la v0.0.184 llega a 0,26 de la carga (antes, a 0). Puede pedir el vértice con viscosidad, que es [011-01](#p-011-01).
- **Por qué quedó fuera**: la spec daba rigidez al vértice, no un camino regularizado hasta él.
- **Depende de**: fuente (la de 011-01); Rust.
- **Lo que ya hay**: el retorno al vértice con ψ = 0 en las tres variantes.
- **Casos/fichas que lo piden**: VER-SLP-46.
- **Dónde está anotado**: `CHANGELOG_v0.0.184.md`.

<a id="p-038-04"></a>
#### 038-04. STR-06 con desplazamiento impuesto y buzamientos de 30° y 0°

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que el ensayo llegue a la meseta cuando manda la roca y no la junta. Con 30° y ψ = 0 en la roca la carga baja a 0,84–0,90 de la esperada, o se agota la búsqueda lineal.
- **Por qué quedó fuera**: la D7 pedía los buzamientos en que manda la junta. Lo otro es del flujo no asociado, no del vértice.
- **Depende de**: fuente.
- **Lo que ya hay**: los buzamientos de 60, 50, 45 y 40° contra Jaeger, en `tests/test_apex_v0184.py`.
- **Casos/fichas que lo piden**: el caso 031 (VER-STR-06).
- **Dónde está anotado**: `CHANGELOG_v0.0.184.md`.

<a id="p-038-05"></a>
#### 038-05. Una resistencia residual a tracción nula con cohesión residual nula se rechaza

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: decidir si σ_t,r = 0 con c_r = 0 se admite: es un material sin cohesión que no resiste tracción. Hoy la ley pide un corte por encima de cero. Desde la v0.0.186 lo dice también la validación, y no solo el cálculo.
- **Por qué quedó fuera**: la D24 pide que las dos digan lo mismo, no cambiar la regla.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el vértice con c = 0, que ya tiene rigidez.
- **Casos/fichas que lo piden**: EJ-UNS-01 (la reproducción, I-91).
- **Dónde está anotado**: `spec.md`, D24.

<a id="p-038-06"></a>
#### 038-06. Borrar un material solo mira el de la primera fase

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que `delete_material` se niegue también cuando el material solo se usa en una fase posterior. Hoy lo borra y deja el modelo con un problema, que la validación dice.
- **Por qué quedó fuera**: se vio al hacer la D29 y no es de esta spec (regla 6).
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: la validación, que lo señala.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.185.md`.

<a id="p-038-07"></a>
#### 038-07. Hoek-Brown frágil con m_g = 0 no termina en VER-STR-03

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: diagnosticar por qué la caída frágil se para. Llega hasta un 82,5 % de la fase y se detiene mientras los puntos caen a su resistencia residual; no es el vértice.
- **Por qué quedó fuera**: la D30 lo dejaba fuera si no era el vértice.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: —
- **Casos/fichas que lo piden**: VER-STR-03 (la reproducción).
- **Dónde está anotado**: `spec.md`, D30; `CHANGELOG_v0.0.186.md`.

<a id="p-038-08"></a>
#### 038-08. Dibujar una red de miles de juntas crece con el cuadrado

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que añadir una red grande no tarde más que mallarla: 1040 juntas tardan 11,6 s, 2070 tardan 40,7 s y 4970, 269 s (mallar esas, 94,5 s, que también crece más que la red).
- **Por qué quedó fuera**: se midió con la D14, que solo pedía el mallado y el cálculo.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: `spec/completed/038-robustez-del-motor/comprobaciones/medidas_coste.py`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.186.md`.

<a id="p-038-09"></a>
#### 038-09. Quedarse sin memoria en Rust cierra el proceso

- **Plan**: sin spec asignada (anotada el 2026-12-29).
- **Qué falta**: que una petición de memoria que el sistema niega salga como un error. Rust no la da como un pánico, y la D9 no la recoge: el proceso termina con «memory allocation of … bytes failed».
- **Por qué quedó fuera**: visto al medir la D14, con la zapata circular en una malla más fina que la del caso 010 y otros cálculos en el equipo.
- **Depende de**: Rust (`faer`).
- **Lo que ya hay**: el SSR recorta sus procesos por la memoria libre, y si uno se cae repite con la mitad. Desde la v0.0.188, las listas grandes de `rust/src/sparse.rs` ya salen como `MemoryError`; quedan las de la integración de los puntos y las que `faer` pide por dentro sin dar opción.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.186.md`.

<a id="p-038-10"></a>
#### 038-10. El banco no imprime el resultado del caso 056 (resuelto en v0.0.187)

- **Hecho (v0.0.187, 2026-12-29)**: la ficha dice con cuál de sus modelos se compara (`modelo_del_caso`) y el banco lo
  lee. Con un test que pasa por esa función todas las fichas de reducción de resistencia del banco.
- **Qué falta**: que `validacion/banco.py` diga si el 056 cumple. Calcula el factor y se cae con un `TypeError` al
  escribir la comparación con el equilibrio límite: desde la v0.0.82 la ficha la guarda por modelo (con agua, seca y
  sin grieta) y el banco espera un solo juego de valores. El factor sale bien, [1,5625, 1,5645] frente a 1,584.
- **Por qué quedó fuera**: es de antes de esta spec, y se reporta antes de corregirlo (regla 6).
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: `noted` ya elige los valores por variante en el caso 054.
- **Casos/fichas que lo piden**: el caso 056.
- **Dónde está anotado**: `CHANGELOG_v0.0.186.md`.

<a id="p-038-11"></a>
#### 038-11. Sin memoria al factorizar, el ensayo puede contar como que no converge (resuelto en v0.0.188)

- **Hecho (v0.0.188, 2026-12-29)**: reproducido (con F = 1, un ensayo que converge salía «no converge» al 17 % de la carga) y corregido. La falta de memoria es un `MemoryError` y nunca un ensayo: el SSR y el análisis probabilístico repiten la tanda con la mitad de los procesos, y con uno solo el cálculo se para y lo dice.
- **Qué falta**: que una factorización a la que le falta memoria pare el cálculo diciéndolo. `faer` la devuelve como un error y `sparse.rs` la llama «the LU is singular: Generic(OutOfMemory)». En la rigidez elástica sale tal cual y para el cálculo (visto). Dentro de una iteración, `_factorised_own` (`engine/reference/solver.py`) la convierte en una tangente singular, que recorta el incremento y al final cuenta como que el ensayo no converge: **el SSR podría dar un factor más bajo de lo debido** (leído en el código, no reproducido). Tampoco repite con la mitad de los procesos, que solo lo hace si uno se cae.
- **Por qué quedó fuera**: visto al repetir el 056 para la 038-10, con el equipo casi sin memoria; se reporta antes de corregirlo (regla 6).
- **Depende de**: Rust (`faer`).
- **Lo que ya hay**: la causa se guarda en `failure` de cada ensayo desde la v0.0.186, con el texto «OutOfMemory».
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.187.md`.

### Spec 039 — Operativo y documentación (`spec/completed/039-operativo-y-documentacion/`)

<a id="p-039-01"></a>
#### 039-01. Leer en la CI lo que pesan los congelados sin lo que sobraba (resuelto en la v0.0.200)

- **Plan**: sin spec asignada (anotada el 2026-12-31).
- **Leído (2027-01-01, corrida 53135477939 de `wheels`, commit `3ee3177`)**: `ogr-fem2d-casos` pesa 232 MB en Linux (antes, 527), 125 en Windows (257) y 85 en macOS (118), con la autoprueba en verde en las tres; ya no lleva PySide6 ni PIL. El programa, igual que antes: 642, 329 y 373 MB; lo que más pesa es PySide6 (132, 104 y 92 MB).
- **Encontrado al leerlo**: el total de `poc/freeze/build.py` sigue los enlaces simbólicos y cuenta dos veces las bibliotecas que PyInstaller enlaza en Linux y macOS; la lista de carpetas no los cuenta. En Linux las carpetas de los casos suman 169 MB, no 232 (la diferencia incluye también el propio ejecutable). En Windows no hay enlaces. Las cifras de antes y de ahora están medidas igual, así que la bajada es real.
- **Hecho (v0.0.200, 2027-01-01)**: con el OK de la propietaria, el total de `build.py` cuenta cada archivo una vez, como la lista de carpetas. Las cifras de Linux y macOS de la próxima corrida saldrán más bajas solo por eso. Qué se le quita al programa se decide en la 051, que ya tiene estas cifras.
- **Qué faltaba**: leer en la primera corrida de `wheels` con la v0.0.197 el tamaño de `ogr-fem2d-casos` en Linux (antes, 527 MB; en Windows, 257; en macOS, 118) y sus carpetas más grandes, que ahora se imprimen. Y con las del programa (642, 329 y 373 MB), decidir en la 051 qué se le quita.
- **Por qué quedó fuera**: la cifra solo existe después de subir, y el push es de la propietaria.
- **Depende de**: plataforma/CI; decisión de la propietaria (el push, y mirar la CI).
- **Lo que ya hay**: en local, 127 MB, con la autoprueba en verde.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `spec.md`, D10; `CHANGELOG_v0.0.197.md`.

### Spec 040 — Interfaz y resultados (`spec/completed/040-interfaz-y-resultados/`)

<a id="p-040-01"></a>
#### 040-01. El campo gravitatorio con la superficie real es lento

- **Plan**: sin spec asignada (anotada el 2027-01-01).
- **Qué falta**: que `surface_field` (`model/water.py`) no corte con Shapely una vertical por cada punto de integración y tramo. En STR-31 son 113 de los 114 s de la preparación (I-45), y se hace dos veces: en la ventana y en el proceso del cálculo.
- **Por qué quedó fuera**: cambia cómo se calcula el campo inicial, no la interfaz. La 040 solo quitó la congelación (D20).
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: la ventana prepara en otro hilo y se puede cancelar.
- **Casos/fichas que lo piden**: STR-31, EJ-UNS-01 (479 s de preparación).
- **Dónde está anotado**: 040 `spec.md`, «Revisión del 2027-01-01», y D20.

<a id="p-040-02"></a>
#### 040-02. La reducción de resistencia de EJ-UNS-01, sin medir

- **Plan**: sin spec asignada (anotada el 2027-01-01).
- **Qué falta**: cuánto tarda la reducción de resistencia de EJ-UNS-01. El proceso se quedó sin memoria con un solo trabajador, y lo dijo, que es lo previsto. Había otros programas abiertos.
- **Por qué quedó fuera**: el equipo no tenía memoria libre al medirlo.
- **Depende de**: nada (repetirlo con el equipo libre).
- **Lo que ya hay**: las 14 fases, medidas: 479 s de preparación y 1247 s hasta la última.
- **Casos/fichas que lo piden**: EJ-UNS-01.
- **Dónde está anotado**: 018-15; `CHANGELOG_v0.0.205.md`.

<a id="p-040-03"></a>
#### 040-03. Lo que se pide a OGR-GUI: Enter con la línea vacía, el error de una casilla y las cifras significativas

- **Plan**: el pedido a OGR-GUI (`spec/pedidos/pedido-ogr-gui-2026-12-17.md`, puntos 3 a 5), sin enviar.
- **Qué falta**: que las tres cosas estén en OGR-GUI y FEM2D quite su solución local.
- **Por qué quedó fuera**: lo genérico con Qt se cambia solo en OGR-GUI, y el pedido lo envía la propietaria.
- **Depende de**: decisión de la propietaria (enviarlo).
- **Lo que ya hay**: las tres funcionan aquí con su alternativa (D4, D15, D23 y D28).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: 040, D41.

<a id="p-040-04"></a>
#### 040-04. Valores típicos de la pérdida de volumen

- **Plan**: espera sus fuentes, por la biblioteca.
- **Qué falta**: decir junto a la pérdida de volumen con qué se compara. Peck (1969) y Mair et al. (1993) están por conseguir.
- **Por qué quedó fuera**: no se cita lo que no se ha leído (`AGENTS.md`).
- **Depende de**: fuente.
- **Lo que ya hay**: la pérdida, con su definición escrita en la ventana.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: 040, D33 y duda 6.

### Spec 041 — Agua, consolidación y térmico (`spec/completed/041-agua-consolidacion-y-termico/`)

<a id="p-041-01"></a>
#### 041-01. La retención que se exigía en un transitorio saturado (I-60) (resuelto en spec 041, v0.0.212)

- **Hecho (v0.0.212, 2027-01-02)**: un material que no se desatura no la necesita (D17). Si al empezar o al final de una fase tiene succión, el cálculo se niega y la pide.
- **Qué faltaba**: montar GW-17 sin inventar una retención que no cambia el resultado. La reproducción la puso bajo 034-04 y 034-05, que son otra cosa.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: GW-17 (caso 043).
- **Dónde está anotado**: 041 `spec.md`, D17.

<a id="p-041-02"></a>
#### 041-02. El mv de la elasticidad con E variable con la profundidad

- **Plan**: sin spec asignada (anotada el 2027-01-02).
- **Qué falta**: un almacenamiento por elemento en el flujo transitorio cuando E varía con la profundidad. Hoy se niega, y el mv se da a mano.
- **Por qué quedó fuera**: el núcleo admite un almacenamiento por elemento, pero las propiedades del flujo van aquí por material, y todo lo que lee el resultado las busca así.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: el mv de la elasticidad con E constante (D5, caso 099).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: 041 `spec.md`, D5.

<a id="p-041-03"></a>
#### 041-03. El θ del flujo cambia de golpe entre fases del calor

- **Plan**: sin spec asignada (anotada el 2027-01-02).
- **Qué falta**: que el contenido de agua que toma el calor cambie dentro de la fase, con el agua que entra y su calor. Hoy es el del final del flujo de la fase, igual en toda ella, y el cambio de una fase a otra no es un flujo de calor. Se dice con el resultado.
- **Por qué quedó fuera**: pide el flujo en cada paso del calor; ningún caso lo mueve.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: θ por elemento en el motor térmico (D10) y la advección de la 034.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: 041 `spec.md`, D10; `docs/motor/termico.md`.

### Spec 042 — Juntas, XFEM, leyes y modelo (`spec/completed/042-juntas-xfem-leyes-y-modelo/`)

<a id="p-042-01"></a>
#### 042-01. Una junta elástica entre elementos acoplados trabaja en tensiones totales (resuelto en la v0.0.218)

- **Resuelto (v0.0.218, 2027-01-02)**: la lleva. La propietaria encargó decidirlo («revisa tu a partir de la bibliografía y razonando con criterios geotécnicos las D1-D35 y la decisión 42-01»). El caso 094 se ha vuelto a deducir antes de medir, y cumple.
- **Qué falta**: decidir si una junta elástica lleva también el exceso de agua, como ya hace una con resistencia. Hoy no lo lleva, y se dice con el resultado.
- **Por qué quedó fuera**: se hizo así primero, y cambia el cierre instantáneo del caso 094, ya validado (q/kn). Un caso de validación no se toca para hacer pasar un cambio.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la junta con resistencia (D26, caso 102); el código es el mismo.
- **Casos/fichas que lo piden**: el caso 094 tendría que volver a deducirse.
- **Dónde está anotado**: 042 `spec.md`, D26; `CHANGELOG_v0.0.216.md`.

<a id="p-042-02"></a>
#### 042-02. La placa de un clavo es una fuerza en un solo nudo

- **Plan**: sin spec asignada (anotada el 2027-01-02).
- **Qué falta**: el ancho de la placa, para que reparta su fuerza sobre la cara. En una arcilla sin rozamiento el terreno cede alrededor del nudo, tanto más cuanto más fina es la malla, y el factor del muro claveteado baja sin parar: 1.016, 1.000, 0.977 y 0.953 con lados de 1, 0.7, 0.5 y 0.35 m.
- **Por qué quedó fuera**: es un dato nuevo del bulón, y la fuente del caso no da el tamaño de la placa.
- **Depende de**: decisión de la propietaria; fuente (el ancho de la placa de Pockoski y Duncan 2000).
- **Lo que ya hay**: el caso 101, con la medida con y sin placa.
- **Casos/fichas que lo piden**: VER-SLP-99 (caso 101).
- **Dónde está anotado**: `validacion/casos/101-muro-claveteado-ssr/caso.md`; `CHANGELOG_v0.0.215.md`.

<a id="p-042-03"></a>
#### 042-03. El extremo de una junta que llega a la pared de una excavación queda cerrado

- **Plan**: sin spec asignada (anotada el 2027-01-02).
- **Qué falta**: abrir el extremo de una junta cuando se excava lo que tiene delante. La malla tiene elementos a los dos lados y los nudos de ese extremo son uno solo.
- **Por qué quedó fuera**: D5 abre solo los extremos sobre el contorno externo; aquí haría falta que el extremo cambiara con las fases.
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: los extremos abiertos del contorno externo (D5).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: 042 `spec.md`, D5; `CHANGELOG_v0.0.213.md`.

<a id="p-042-04"></a>
#### 042-04. Una junta XFEM que llega a un contorno infinito o a un lateral de campo libre

- **Plan**: sin spec asignada (anotada el 2027-01-02).
- **Qué falta**: el elemento infinito y la columna de campo libre, cortados por la junta. Los dos casos se niegan y se dicen.
- **Por qué quedó fuera**: el elemento infinito se apoya en los nudos del lado, que la junta duplica; la columna del campo libre es terreno sin juntas.
- **Depende de**: fuente; caso de validación.
- **Lo que ya hay**: XFEM con elementos infinitos lejos de la junta (D23) y con los demás contornos dinámicos (D25).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: 042 `spec.md`, D23 y D25; `docs/motor/xfem.md`.

<a id="p-042-05"></a>
#### 042-05. La adherencia de los clavos del caso 101: 11.00 o 22.01 kN/m

- **Plan**: sin spec asignada (anotada el 2027-01-02).
- **Qué falta**: saber cuál de los dos valores es el de la fuente: el archivo del modelo da 11.00 kN/m y el texto publicado, el doble. Con el segundo el factor es 1.094 en vez de 1.016.
- **Por qué quedó fuera**: el informe original no está.
- **Depende de**: fuente (Pockoski y Duncan 2000).
- **Lo que ya hay**: las dos medidas, en el caso.
- **Casos/fichas que lo piden**: VER-SLP-99 (caso 101).
- **Dónde está anotado**: `validacion/casos/101-muro-claveteado-ssr/caso.md`.

<a id="p-042-06"></a>
#### 042-06. Un `.ogr` de OGR Slip2D se abre con los laterales fijos también en y

- **Plan**: sin spec asignada (anotada el 2027-01-02, en la revisión de D2).
- **Qué falta**: decidir si la apertura pasa a `sides_base`, como un modelo nuevo: laterales solo en x. Hoy la misma geometría tiene otro contorno según de dónde venga. Griffiths y Lane (1999, págs. 391 y 400) ponen rodillos en los laterales, y el rozamiento de un lateral fijo en y ayuda a sujetar el terreno: está del lado inseguro si el mecanismo llega hasta él.
- **Por qué quedó fuera**: lo decidió la spec 004 (D16) y D2 lo dejó así a propósito; cambiarlo mueve modelos ya abiertos.
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: el defecto `sides_base`. En el muro del caso 101, con lados de 1 m, el factor es el mismo con los dos contornos (entre 1.021 y 1.025).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.218.md`; 042 `spec.md`, D2.

### Spec 053 — La junta que se abre y se cierra (`spec/completed/053-junta-que-se-abre/`)

<a id="p-053-01"></a>
#### 053-01. La roca diaclasada: un plano abierto conserva la cohesión y no recuerda su hueco

- **Qué falta**: decidir si los planos difuminados de la 025 hacen lo mismo que la junta discreta. Su corte a tracción es plasticidad: abierto, el plano sigue resistiendo hasta c − σt tan φ, y toma compresión en cuanto empieza a volver.
- **Por qué quedó fuera**: es otra ley, repartida en el volumen (`jointed_rock.py`): el hueco sería una deformación y no una distancia. La 053 cambia solo la de las juntas (su «Fuera de alcance»).
- **Depende de**: decisión de la propietaria.
- **Lo que ya hay**: la ley de la junta discreta con su hueco (`joint.py`, `docs/motor/juntas.md`).
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `053-junta-que-se-abre/spec.md`, «Fuera de alcance»; `CHANGELOG_v0.0.196.md`.

<a id="p-053-02"></a>
#### 053-02. Con ks = 0, una junta comprimida que entra con más corte del que resiste pierde la compresión

- **Qué falta**: el retorno de Coulomb con ks = 0 y ψ = 0, y el de Barton-Bandis con ks = 0 y cualquier ψ. Sin rigidez tangencial no hay con qué devolver el corte, y el retorno acaba en la esquina aunque el par esté comprimido. Medido en un punto: con σn = −100 kPa, τ = 60, c = 5, φ = 20° y σt = 2, la v0.0.192 da σn = +2 y τ = 4.3, y la v0.0.196, 0 y 0. Lo correcto sería σn = −100 y τ = 41.4, como con cualquier ks > 0.
- **Por qué quedó fuera**: ya pasaba antes de la 053, que no toca los puntos comprimidos; se reporta antes de corregirlo (regla 6).
- **Depende de**: nada (solo tiempo).
- **Lo que ya hay**: hace falta una junta plástica con ks = 0 exacto que entre en la fase, o empiece a deslizar, con un corte mayor que el que resiste. Con ks = 0.001 ya sale bien.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `CHANGELOG_v0.0.196.md`.

<a id="p-053-03"></a>
#### 053-03. Lo demás que la junta abierta dejó fuera

- **Qué falta**: la cohesión que se degrada poco a poco (el ablandamiento de Lourenço 1996); el agua que corre por la junta abierta y su conductividad según la abertura (con la 036-07, cerrada); el choque con amortiguamiento al cerrarse en dinámica. Hoy la cohesión vuelve entera al cerrarse y el choque no pierde energía.
- **Por qué quedó fuera**: «Fuera de alcance» de la spec 053.
- **Depende de**: fuente; decisión de la propietaria.
- **Lo que ya hay**: el hueco de cada par, en el estado y en el `.h5`.
- **Casos/fichas que lo piden**: ninguno.
- **Dónde está anotado**: `053-junta-que-se-abre/spec.md`, «Fuera de alcance».

### La reproducción de los ejemplos del programa de referencia (2026-12-17 y 2026-12-29)

> Lo que la reproducción a mano de los ejemplos y casos de verificación del programa de referencia
> (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/`, fuera del repositorio) encontró que falla o falta y no tenía
> entrada. Identificadores `REP-xx`; cada uno con su spec en «La reproducción» de
> [`plan-de-cierre.md`](plan-de-cierre.md). El detalle de cada caso, en su `comparacion.md`; los hallazgos de
> interfaz (I-xx), en `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-01"></a>

#### REP-01. El SSR se cae con `TypeError` cuando un ensayo falla en el primer incremento (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: el ensayo cuenta como «0 de la carga» (D21).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: `strength_reduction.py:460` hace `float(err.reached)` con `None` y el SSR se cae con `TypeError` en vez de dar el motivo.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: tratar `reached = None` (fase sin ningún incremento) como «0 de la carga».
- **Cómo verificarlo**: test con un ensayo que falla en el primer incremento.
- **Depende de**: nada (solo tiempo).
- **Dónde, en el código**: `ogr_fem2d/engine/strength_reduction.py:460`.
- **Casos/fichas que lo piden**: SLP-08 y SLP-40 traducidos (`_registros`).
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y el `comparacion.md` de su caso.

<a id="p-rep-02"></a>

#### REP-02. El proceso de cálculo se cae al escribir en JSON los `Problem` de un rechazo (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: el proceso del cálculo pasa los problemas como texto y datos simples (D22). El pedido al núcleo está en `spec/pedidos/` (punto 11 bis), enviado el 2026-12-30 y resuelto en el núcleo v0.2.40 (FEM2D v0.0.190).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: El proceso de cálculo cae al escribir en JSON los `Problem` de un rechazo («Object of type Problem is not JSON serializable», I-75).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: en FEM2D, pasar en `details` dicts, no `Problem`; pedir a OGR-Core que `_write_json` no caiga (§3 del plan, pedido a OGR-Core).
- **Cómo verificarlo**: test de un trabajo rechazado por un `InvalidArgument` con `Problem` en los detalles.
- **Depende de**: núcleo (OGR-Core: `_write_json`, pedido).
- **Dónde, en el código**: `ogr_core/api/jobs/worker.py` (`_write_json`) y los `details` que pasa FEM2D.
- **Casos/fichas que lo piden**: THM-01: dos condiciones de temperatura que se tocan en una esquina.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-03"></a>

#### REP-03. Un vértice de corte guardado con ruido de redondeo hace fallar el mallador (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: el corte toma el vértice o la cota exactos, y la semilla se busca lejos de los lados (D23). El modelo guardado con el ruido también se malla.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: El vértice de corte de dos contornos se guarda con ruido de redondeo (y = −5,6000000000000005) y el mallador falla: «QualityMeshError: the seed of region … lies on a segment» (I-83).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: redondear los cortes al casar con vértices existentes (tolerancia relativa) y buscar la semilla de la región lejos de los segmentos.
- **Cómo verificarlo**: test con la geometría de EJ-EXC-01 (contacto y = −5,6 con la línea de fase x = 21,5).
- **Depende de**: nada (solo tiempo).
- **Dónde, en el código**: `model/cuts.py` (corte) y `mesh/pslg.py` (semilla).
- **Casos/fichas que lo piden**: EJ-EXC-01 (`fem2d/…_antes_de_corregir_vertice`).
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-04"></a>

#### REP-04. La validación dice «listo» y el cálculo rechaza el modelo (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: validar pasa por las mismas comprobaciones que el arranque del cálculo (D24).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: La validación no ve lo que el cálculo rechaza. `project_validate` dice «ready» y el cálculo rechaza: el peso saturado con flujo por EF (I-90), σt,r = 0 con c_r = 0 (I-91), dos temperaturas en un nudo (I-75), K/Kz que faltan con la superficie real (I-63).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: que `project_validate` pase por las mismas reglas que el arranque del cálculo (una sola función de reglas).
- **Cómo verificarlo**: test que recorra los rechazos del arranque y compruebe que `project_validate` los da.
- **Depende de**: nada (solo tiempo).
- **Dónde, en el código**: validación del modelo y de la API.
- **Casos/fichas que lo piden**: THM-01, EJ-UNS-01, SLP-36.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-05"></a>

#### REP-05. El SSR toma por rotura un fallo local (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: el resultado dice dónde y por qué se para cada ensayo, y avisa cuando todos se paran en el mismo elemento (D25). No cambia el factor: ninguna fuente leída da un criterio para separar un fallo local de un mecanismo.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: El SSR cuenta como rotura un fallo local. Sus ensayos se paran en un elemento (la esquina coronación-lateral en SLP-68; la capa de 0,5 m de la coronación en EJ-UNS-01) y el factor es aquel en que el cálculo se rompe allí, no el de un mecanismo. En SLP-68, F cae al refinar (1,27 → 0,39 con kh = 0,3); en EJ-UNS-01 F ≈ 2,4–2,6 sin deslizamiento frente a ≈ 1,0–1,15 publicados.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: 038. Que el SSR diga si los ensayos fallan siempre en el mismo elemento o región (I-71) y lo marque como «rotura local, no mecanismo», con el sitio; criterio de rotura por mecanismo (desplazamiento que crece sin límite en una región conexa que corta el talud), con fuente (Griffiths y Lane 1999 ya usado en la 009).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: SLP-68, EJ-UNS-01.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y el `comparacion.md` de su caso.

<a id="p-rep-06"></a>

#### REP-06. Una junta XFEM que desliza en una onda armónica no termina

- **Visto en la spec 038 (2026-12-29)**: **no resuelto; el diagnóstico cambia**. Con los datos del modelo distribuido (E = 2,5·10⁷, ν = 0,25) la onda termina con c = 100 y con c = 5. Con los del manual (E = 10⁵, ν = 0,4) se para: en 0,347 de la fase con c = 5, en 0,399 con resistencia a tracción, en 0,554 con c = 10 y k_s = 10⁷, y en 0,193 sin búsqueda lineal. No es la esquina de la ley de la junta: es el deslizamiento de una junta mucho más rígida que el terreno.
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Junta XFEM que desliza en una onda armónica: no termina (c = 5 kPa; o ks = 10⁷ con c = 10 kPa).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: 038 (el dinámico con juntas, [028-01], ya cubierto por el caso 093 sin deslizar).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: XFM-15.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y el `comparacion.md` de su caso.

<a id="p-rep-07"></a>

#### REP-07. Un modelo elástico con un material muy blando no converge (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: era redondeo: una iteración sin puntos plásticos converge también cuando el residuo es el de sumar sus fuerzas en doble precisión (D27).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Un modelo elástico con un material muy blando (E = 1e-5 frente a 2e5) no converge con la tolerancia 1e-7: 50 iteraciones, residuo 1,2e-7 (I-36).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: 038: tolerancia relativa a la mayor rigidez, o un solo paso directo en elástico lineal.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: STR-16.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-08"></a>

#### REP-08. El SSR de una fase que cambia materiales mide ese cambio (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: se avisa junto al factor (D28).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: El SSR de una fase en la que cambia el material (de c = 3000 a 3 kPa) mide ese cambio, no la estabilidad: 1,125 en v4 frente a 2,49 en v3 con el mismo campo de agua; el movimiento del último ensayo está dentro del cuerpo.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: 038: avisar si el SSR va en una fase que cambia materiales o resistencias, o hacerlo sobre el estado equilibrado de esa fase.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: EJ-UNS-01.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y el `comparacion.md` de su caso.

<a id="p-rep-09"></a>

#### REP-09. «Solo esta fase» con una única fase se guarda como asignación global (resuelto en spec 038, v0.0.185)

- **Hecho (v0.0.185, 2026-12-29)**: lo dado a una sola fase se guarda como tal (D29).
- **Plan (2026-12-17)**: spec 038, robustez del motor (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: «Solo esta fase» con una única fase se guarda como asignación global y las fases nuevas la copian: la capa de c = 3000 quedó en las 14 fases y el SSR dio F = 7,67 sin aviso (I-92).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: EJ-UNS-01.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-10"></a>

#### REP-10. La variación con la profundidad no convierte las unidades imperiales (resuelto en spec 040, v0.0.202)

- **Hecho (v0.0.202, 2027-01-01)**: se convierten (D3). Un modelo imperial con datum guardado antes de la v0.0.202 lleva el número mal leído: hay que volver a escribirlo.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Variation with Depth guarda el datum y la tasa sin convertir en un modelo imperial (I-73).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: SLP-46.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-11"></a>

#### REP-11. Las restricciones por defecto fijan también la superficie del terreno (resuelto en spec 042, v0.0.213)

- **Hecho (v0.0.213, 2027-01-02)**: un modelo nuevo nace con los laterales fijos en x, la base en x e y y la superficie libre (D2); con un campo constante, todo el contorno fijo, porque no tiene superficie. Si una restricción sujeta la superficie, el factor del SSR lo dice (D3). Un modelo ya guardado no cambia.
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Las restricciones por defecto fijan en XY todo el contorno exterior, también la superficie del terreno; el SSR da un factor sin avisar (I-69).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: SLP-36.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-12"></a>

#### REP-12. Los extremos de una junta que llega al contorno quedan cerrados por defecto (resuelto en spec 042, v0.0.213)

- **Hecho (v0.0.213, 2027-01-02)**: los extremos sobre el contorno externo nacen abiertos (D5), y el informe dice cuáles quedan cerrados. Sobre la línea de una excavación siguen cerrados: [042-03](#p-042-03).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Los extremos de una junta que llega al contorno quedan cerrados por defecto; la carga pasa por las esquinas (σn 0,6 kPa en vez de la esperada) (I-61).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: JNT-23.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-13"></a>

#### REP-13. Un desplazamiento impuesto solo en ux deja uy fijo (resuelto en spec 042, v0.0.213)

- **Hecho (v0.0.213, 2027-01-02)**: la semántica no cambia; el diálogo y el informe dicen que en la otra componente sigue la restricción del tramo (D4).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Un desplazamiento impuesto solo en ux sobre un tramo con la restricción por defecto deja uy fijo aunque el diálogo diga «uy: not imposed» (I-62).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: JNT-23.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-14"></a>

#### REP-14. La comprobación de movimientos libres trata como corte una junta con rigidez (resuelto en spec 042, v0.0.213)

- **Hecho (v0.0.213, 2027-01-02)**: no era un fallo: el modelo entero estaba libre en x. El mensaje confundía, porque nombraba como pieza suelta lo que era el modelo entero; ya no (D6).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: La comprobación de movimientos libres trata como corte una junta con rigidez y rechaza el modelo (I-79).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: XFM-15.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-15"></a>

#### REP-15. «Factors by Stage» enseña en blanco restricciones que actúan (resuelto en spec 040, v0.0.202)

- **Hecho (v0.0.202, 2027-01-01)**: la tabla enseña lo que actúa, con «sí» o «no» en la celda (D6).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Factors by Stage enseña en blanco restricciones que actúan (I-23).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: STR-03.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-16"></a>

#### REP-16. Los mensajes de la interfaz no dicen qué falta (resuelto en spec 040, v0.0.203)

- **Hecho (v0.0.203, 2027-01-01)**: los mensajes dicen todos los problemas, dónde y cómo se arreglan (D7–D10).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Los mensajes no dicen qué falta (la API sí lo dice): hallazgos I-14, I-32, I-41, I-42, I-63, I-64, I-66, I-68, I-70, I-71, I-75, I-84.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: La interfaz enseña el `Problem` completo de la API (regla, sitio, cómo arreglarlo) en un diálogo, no solo en la barra; la casilla culpable resaltada (I-84).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-17"></a>

#### REP-17. Diálogos más altos que la pantalla y formularios que se desplazan (resuelto en spec 040, v0.0.204)

- **Hecho (v0.0.204, 2027-01-01)**: todos los diálogos caben en 640 px, y un test los mide (D12).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Diálogos más altos que la pantalla y formularios que se desplazan: hallazgos I-05, I-52, I-74, I-80, I-88, I-34.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Define Materials, Thermal Properties y Hydraulic Property (Flow) con desplazamiento interno y botones fijos; formularios de disposición fija (mostrar/ocultar sin insertar filas); no aplicar al cambiar de material dentro del diálogo (I-88); avisar de cambios sin Apply (I-52).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-18"></a>

#### REP-18. Dibujar y elegir (resuelto en spec 040, v0.0.206)

- **Hecho (v0.0.206, 2027-01-01)**: el teclado al dibujar, lo que se va a tomar resaltado y la vuelta entera (D23–D25). I-13 e I-26 no se reproducen; la I-26 tiene ahora un test.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Dibujar y elegir: hallazgos I-04, I-02, I-03, I-18, I-12, I-27, I-76, I-85, I-28, I-13.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Enter vacío termina el contorno; lo tecleado va a la línea de coordenadas; «a» para arco; un contorno de material a medias no invalida el modelo; elegir tramos cortos (clic que prefiere el tramo, o teclear el punto medio); un tramo puede ser un anillo entero; zoom de rueda más rápido.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-19"></a>

#### REP-19. Revestimientos e interfaces en la interfaz (resuelto en spec 040, v0.0.206)

- **Hecho (v0.0.206, 2027-01-01)**: la vuelta entera de un contorno cerrado, los componentes desde su primera columna y los pilotes en las unidades del proyecto (D16, D25).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Revestimientos e interfaces: hallazgos I-25, I-26, I-37, I-66, I-67, I-80, I-81, I-82.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Revestir un hueco circular entero (cuatro arcos); retirar una interfaz en una fase (I-81); interfaz sobre un contorno de región (I-82).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-20"></a>

#### REP-20. El agua y el tiempo, en un solo sitio (resuelto en spec 040, v0.0.205)

- **Hecho (v0.0.205, 2027-01-01)**: una sola tabla de fases y el agua en Definir materiales (D18, D19).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: El agua y el tiempo en un solo sitio: hallazgos I-49, I-50, I-54, I-56, I-58, I-77, I-78.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Una pestaña «Agua» en Define Materials (método, propiedad hidráulica, χ); Stages guarda lo escrito en filas nuevas (I-78) y sus casillas no desaparecen (I-49); el tiempo de las fases en un solo diálogo.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-21"></a>

#### REP-21. Las unidades del proyecto en todas las magnitudes (resuelto en spec 040, v0.0.202)

- **Hecho (v0.0.202, 2027-01-01)**: todas las magnitudes, en las unidades del proyecto (D4).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Unidades: hallazgos I-72, I-73, I-35, I-59.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Todas las magnitudes en las unidades del proyecto (permeabilidad, α, mv, alturas, variación con la profundidad); sin decimales fijos que dejen «0.000» (I-35); caudal axisimétrico rotulado (I-59).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-22"></a>

#### REP-22. La ventana de resultados (resuelto en spec 040, v0.0.207)

- **Hecho (v0.0.207, 2027-01-01)**: la leyenda, el encuadre, los puntos escritos, los grupos de magnitudes y los ejes con unidad (D28, D29). I-11 ya estaba resuelto. I-39 no se reproduce: Interpretar no dibuja las marcas del campo.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Interpret: hallazgos I-07, I-08, I-09, I-11, I-38, I-39, I-53, I-57.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Leyenda con formato según el rango (no «0.00»); encuadrar al maximizar; teclear los puntos de una línea de consulta; decir si γ es ingenieril; ejes con unidades; orden estable de Quantity.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-23"></a>

#### REP-23. Fases y pilotes en la interfaz (resuelto en spec 040, v0.0.205)

- **Hecho (v0.0.205, 2027-01-01)**: las fases se insertan y se borran con pilotes e interfaces, y preparar el cálculo no congela la ventana (D17, D20). La lentitud que había debajo, en [040-01](#p-040-01).
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Fases y pilotes: hallazgos I-44, I-24, I-45, I-48.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Añadir fases con un pilote; nombre por defecto de las fases nuevas; no bloquear la ventana al preparar el cálculo.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-24"></a>

#### REP-24. El cálculo y la cola (resuelto en spec 040, v0.0.205)

- **Hecho (v0.0.205, 2027-01-01)**: el progreso, la cola con su nombre y la ventana que vuelve al frente (D21). I-43 e I-65 no se reproducen.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Cálculo y cola: hallazgos I-17, I-20, I-43, I-51, I-65.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Progreso correcto con escalones automáticos y en consolidación; F9 abre el diálogo; el diálogo de cálculo se abre siempre; la cola conserva el nombre del modelo.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-25"></a>

#### REP-25. Varios de la interfaz (resuelto en spec 040, v0.0.208)

- **Hecho (v0.0.208, 2027-01-01)**: uno a uno (D39). I-01 (Archivo > Nuevo no pregunta) se queda como está: el modelo nace con los valores de Slip2D, a la vista en Ajustes del proyecto.
- **Plan (2026-12-17)**: spec 040, interfaz y resultados (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Varios: hallazgos I-06, I-10, I-16, I-21, I-22, I-29, I-30, I-33, I-46, I-47, I-86, I-87.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Qué hacer (propuesta de la reproducción)**: Botón Mesh del diálogo; guardar en la carpeta del modelo (I-10); conservar los ajustes de malla; símbolo del contorno infinito; Factors by Stage con columnas legibles; Laboratory Test > Export (I-29); colores distintos por material (I-33); borrar varias condiciones; «Points (t, value)» sin texto real.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: los de sus hallazgos.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-26"></a>

#### REP-26. Interfaz estructural sobre un contorno de región, y retirarla en una fase (resuelto en spec 042, v0.0.214)

- **Hecho (v0.0.214, 2027-01-02)**: la interfaz puede ir sobre un tramo del contorno de una región (D9). Retirarla en una fase, no (D15): el puntal que se quita es un muelle que deja de estar en la fase (v0.0.215).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Interfaz estructural sobre un contorno de región, y retirarla en una fase (I-81, I-82).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: EJ-EXC-01.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-27"></a>

#### REP-27. Fases con un pilote (resuelto en spec 040, v0.0.205)

- **Hecho (v0.0.205, 2027-01-01)**: era el mismo fallo que I-44: pilotes e interfaces siguen a las fases (D17).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Fases con un pilote (I-44).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: STR-31.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-28"></a>

#### REP-28. Masa sin peso como carga en el dinámico (resuelto en spec 042, v0.0.213)

- **Hecho (v0.0.213, 2027-01-02)**: la masa de un material sin peso se escribe en el diálogo cuando hay una fase dinámica (D8).
- **Plan (2026-12-17)**: spec 042, juntas, XFEM, leyes y modelo (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Masa sin peso como carga: un material con densidad para la dinámica sin que su peso actúe (I-55).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: DYN-10.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-29"></a>

#### REP-29. El caudal de un pozo axisimétrico como el del anillo entero (resuelto en spec 040, v0.0.202)

- **Hecho (v0.0.202, 2027-01-01)**: el valor ya era el del anillo; ahora lo dice su rótulo (D4).
- **Plan (2026-12-17)**: spec 041, agua, consolidación y térmico (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Caudal de un pozo axisimétrico como el del anillo entero (I-59).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: GW-15.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-30"></a>

#### REP-30. Gravedad con superficie real en axisimetría (resuelto en spec 042, v0.0.213)

- **Hecho (v0.0.213, 2027-01-02)**: el campo por la superficie real vale en axisimetría, con K = Kz. Con la superficie horizontal es el de estratos.
- **Plan (2026-12-17)**: decide la propietaria; mientras, en las dudas de la spec 042 (`spec/plan-de-cierre.md`, «La reproducción»).
- **Qué falta**: Gravedad con superficie real en axisimetría (I-31; la spec 010 D6 la excluye).
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia (2026-12-17).
- **Depende de**: decisión de la propietaria (la spec 010, D6, la excluye).
- **Casos/fichas que lo piden**: STR-15.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md` (fuera del repositorio), y `_interfaz/hallazgos_fem2d.md`.

<a id="p-rep-31"></a>

#### REP-31. El SSR puede contar como rotura llegar al tope de iteraciones (resuelto en spec 038, v0.0.186)

- **Hecho (v0.0.186, 2026-12-29)**: el resultado dice qué ensayos agotan las iteraciones y avisa si uno de ellos cierra el intervalo (D31).
- **Plan (2026-12-29)**: spec 038, robustez del motor (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: El SSR puede tomar por rotura una prueba que solo ha llegado al tope de iteraciones. Hay que decir si cada prueba falla por el tope o por divergencia, y no tomar el tope como rotura sin avisar.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: SLP-12 (el programa de referencia da 0,99 con 100 iteraciones y 1,10 con 500; el manual, 1,09); SLP-18 (0,61 con 100 y 1,47 con 500).
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/_inventario/diferencias_manual.csv` (fuera del repositorio).

<a id="p-rep-32"></a>

#### REP-32. Los 11 SRF del programa de referencia en duda

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: Averiguar por qué 11 SRF calculados por el programa de referencia se apartan del publicado antes de usar ninguno de los dos. JNT-03 y JNT-05 no tienen valor calculado.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: SLP-18 (1), SLP-28 (H = 61 y 62 m), SLP-29 (arcilla), SLP-51, SLP-64 (casos 7 a 11), JNT-14.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/_inventario/diferencias_manual.csv` y el `DIFERENCIAS_CON_EL_MANUAL.md` de cada caso (fuera del repositorio).

<a id="p-rep-33"></a>

#### REP-33. Las causas de los avisos de convergencia del programa de referencia

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: Revisar los avisos de convergencia del programa de referencia: 75 modelos y 106 fases, empezando por CON-02, que es elástico y avisa en 10 de sus 11 fases. Las 170 fases que el programa copió de la anterior al dejar de calcular no son resultados y no se usan como contraste.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: CON-02; STR-18, 19, 22, 23, 24, 27 y 32 (49 fases, ensayos hasta la rotura); los 20 ejemplos de `AVISOS_DE_CONVERGENCIA.md`.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/_inventario/avisos_convergencia.csv` (las 170 fases copiadas, en su columna `fases_sin_calcular`) y `fases_sin_converger.csv` (fuera del repositorio).

<a id="p-rep-34"></a>

#### REP-34. STR-31: asientos del programa de referencia 1,4–1,7 veces los de FEM2D

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: Los asientos de los pilotes de STR-31 en el programa de referencia son 1,4–1,7 veces los de FEM2D, con las cargas últimas iguales. Sin investigar.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: STR-31.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/VER-STR-31-axially-loaded-piles-cohesionless-soil/comparacion.md` (fuera del repositorio).

<a id="p-rep-35"></a>

#### REP-35. THM-01: el 200,109 del montaje a mano y su tramo sin condición

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: El modelo montado a mano por la interfaz da 200,109 °C en el centro. El exacto por simetría es 200 °C, y el manual da 200,11. Ese modelo dejó sin condición el tramo de 0,99 a 1 de los laterales (I-75). El caso 075 ya da 200 °C con las esquinas a 500 °C. Comprobar que la diferencia del montaje a mano viene de ese tramo.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: THM-01 (el caso 075 no cambia).
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/VER-THM-01-steady-state-heat-conduction/comparacion.md` (fuera del repositorio).

<a id="p-rep-36"></a>

#### REP-36. XFM-15 con la E y la ν del modelo distribuido

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (el deslizamiento que no termina es REP-06, de la 038) (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: El caso de FEM2D se montó con la E del manual (100 000 kPa). El modelo distribuido lleva E = 2,5·10⁷ kPa y ν = 0,25, y con él el programa de referencia desliza con c = 100 kPa. Repetir FEM2D con esos datos.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: XFM-15.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/VER-XFM-15-harmonic-shear-wave/comparacion.md` (fuera del repositorio).

<a id="p-rep-37"></a>

#### REP-37. Los datos del manual que no coinciden con los del modelo distribuido

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: En GW-17 (k = 4,9·10⁻⁵ en el modelo frente a 10⁻⁵ en el manual), en XFM-15 (E y ν) y en STR-03 (sus elementos infinitos llevan E = 6777,9 MPa y ν = 0,21, frente a E = 10 GPa y ν = 0,25 del medio homogéneo del manual; añadido el 2026-12-29 con la D-C del análisis), los datos del manual no coinciden con los del modelo distribuido. Revisar el resto antes de usar un modelo como contraste.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: GW-17, XFM-15, STR-03; el resto, sin revisar.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_INFORME.md` §5 (fuera del repositorio).

<a id="p-rep-38"></a>

#### REP-38. El traductor de modelos: lo que falta traducir y calcular

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: De 396 modelos, el traductor ha traducido 346 y calculado 96. Falta agruparlos por la función de FEM2D que los bloquea y separar los huecos de FEM2D de los del traductor. Huecos de FEM2D: la retención obligatoria en el transitorio (26, I-60) y φ_b (20, cerrada en 018-05). Solo del traductor: la filtración que cambia por fases (26) y el agua embalsada (25), que FEM2D ya tiene. Lo mirado en el código está en las specs 041 y 042.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: nada (solo tiempo).
- **Casos/fichas que lo piden**: Los modelos de `_scripts/fea_a_fem2d_avisos.md`.
- **Dónde está anotado**: `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/_scripts/fea_a_fem2d_avisos.md` y `fea_a_fem2d_resultados.json` (fuera del repositorio).

<a id="p-rep-39"></a>

#### REP-39. EJ-UNS-01: la cota superior del SRF en los modelos 1-2, 1-4 y 1-8

- **Plan (2026-12-29)**: spec 052, contraste con la reproducción (`spec/analisis-reproduccion-2026-12-29.md`, §5).
- **Qué falta**: Tres de los nueve modelos de EJ-UNS-01 cerrados al llegar al tope de 4 h solo tienen un SRF mínimo. Repetirlos con más tiempo, lo que necesita la licencia del programa de referencia: se avisa antes a la propietaria.
- **Por qué quedó fuera**: no estaba anotado; lo encontró la reproducción de los ejemplos del programa de referencia, terminada el 2026-12-29.
- **Depende de**: decisión de la propietaria (la licencia y el tiempo de máquina).
- **Casos/fichas que lo piden**: EJ-UNS-01.
- **Dónde está anotado**: el estado del lote y `_inventario/anulados_sin_converger.csv`, en `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/` (fuera del repositorio).

## Notas transversales de cada bloque

Lo que cada lectura encontró común a varias specs (los identificadores enlazan arriba).

### Specs 001 a 009

- **Núcleo (OGR-Core u OGR-GUI)**: INF-05, 003-07, 004-05, 004-08, 006-06, 006-08, 006-10, 006-11, 008-02, 009-09, TRA-02, TRA-04.
- **Rust**: 001-01, 002-03, 002-06, 003-04, INF-03, 007-08, 008-01, 008-09, TRA-01.
- **Fuente**: 001-04, 001-06, 001-07, 002-01, 002-04, 002-08, 003-05, 003-06, 004-04, 004-07, 005-04, 005-05, 006-01, 007-03 a 007-06, 008-02 a 008-06, 008-08, 008-10, 008-12, 009-01, 009-02, 009-04, 009-06 a 009-08.
- **Caso de validación**: 002-04, 002-05, 003-08, 005-04, 008-03 a 008-05, 008-10, 008-11, 009-07.
- **Plataforma/CI**: INF-02, INF-06, 006-09, 008-09.
- **Decisión de la propietaria (para abrir o cerrar)**: 001-01, 002-01, 002-03, 003-01 a 003-05, INF-01, INF-02, INF-06, 004-01 a 004-05, 005-01 a 005-04, 006-01 a 006-05, 006-10, 006-12, 007-01 a 007-04, 007-09, 008-01, 008-02, 008-04, 008-06, 009-02 a 009-05, TRA-01 a TRA-04.

### Specs 010 a 018

- **Del núcleo (OGR-Core)**:
  - abiertas: 010-08, 010-10, 011-15, 014-08, 015-04, 015-15, 017-07, 017-11, 017-15, 017-17, 018-02, 018-08, 018-09;
  - resueltas: 010-15, 017-16, 018-03.
- **De Rust**: 011-01, 011-11, 011-12, 012-08, 013-07, 015-13, 015-14, 016-01, 018-05.
- **De la decisión de la propietaria**: 010-04, 010-05, 010-14, 011-07, 011-08, 011-14, 011-16, 015-06, 016-02, 017-01, 017-13, 018-01, 018-07, 018-15.
- **De una fuente que falta**: casi todas las de leyes y casos. La lista de cada spec va en su última entrada: 010-13, 011-02, 012-05, 013-09, 014-09, 015-16, 016-12, 017-19 y 018-16.
- **De la plataforma o la CI**: 011-13, 017-18.

**Inconsistencias documentales**: las specs 010 y 017 están cerradas, pero sus «Criterios de finalización» siguen sin marcar (010-14 y 017-01). Muchas «Dudas abiertas» siguen escritas como `[NECESITA ACLARACIÓN]` aunque ya se convirtieron en decisiones.

### Specs 019 a 027

- **Rust.** Las leyes de los tipos 4 a 10 están solo en Python: la curva potencial, la anisótropa, Duncan-Chang, Cam-Clay, el endurecimiento, la roca diaclasada y Hardening Soil. Lo mismo el acoplamiento de la 019. Cada una dice que llevarla a `rust/` es una rama `dev/…` que elige la propietaria. Véanse 020-01, 022-07, 023-05, 024-05, 025-05 y 026-05.
- **Se niega con…** Con el acoplamiento de la 019, el SSR, las variaciones con la profundidad y los valores por punto se niegan en la 022 (Duncan-Chang), la 023, la 024, la 025 y la 026. La anisótropa de la 022 se niega con el acoplamiento y con las variaciones de E.
- **T3 y Q4 sin validar** con las leyes de la 023 y la 024 (y con la 026, por la D14), y la plasticidad de la 021 limitada.
- **Regularización del ablandamiento:** falta en la 023 y en la 024.

### Specs 028 a 037

- **El plan de desarrollo está desfasado.** En `spec/constitution/plan_de_desarrollo.md` (líneas 71–72), las filas de la **033** y la **034** siguen diciendo «Borrador … ninguna de sus fuentes está en la carpeta», aunque las dos están cerradas (2026-12-16). Las filas de la 031 y la 032 siguen «a falta del OK».
- **Lo que depende de OGR-Core:**
  - 034-01: flotabilidad en el flujo;
  - 034-02: permeabilidad relativa por elemento dada desde fuera, y acoplamiento en dos direcciones;
  - 034-08: la velocidad solo al final de la fase;
  - 034-09: el flujo solo con triángulos;
  - 032-10: publicar las ruedas;
  - 032-12: el hijo de un trabajo en el programa congelado;
  - 036-07: el flujo a lo largo de una junta (elementos de flujo de una dimensión en el núcleo).
- **Lo que depende de OGR-GUI:** 037-02 y, en parte, 032-10.
- **Rust (`rust/`):** ningún pendiente depende de Rust. Todas las specs de la 028 a la 034 y la 037 declaran «`rust/` no cambia». La masa (028, D5) y el solver térmico (029, D3) son solo de la referencia en Python, por diseño y no como pendiente.
- **Lo que solo se ha revisado con tests sin pantalla:** 029-02, 030-01, 031-14 y 037-01.

## Fichas

Las fichas de `Referencias/Ejemplos/Casos_por_problema` (transcritas del manual de un programa de
referencia; no son fuente) son los candidatos a caso de validación. **Estado real al 2026-12-16** (y con los casos 099 y 101, del 2027-01-02), cruzando
cada ficha con el campo `ficha` de los `esperado.json` y la «Ficha de trabajo» de los `caso.md` de
`validacion/casos`:

| Familia | Fichas | Con caso | Sin caso |
|---|---|---|---|
| EJ-EXC | 1 | 0 | 1 |
| EJ-SEE | 4 | 0 | 4 |
| EJ-THM | 8 | 0 | 8 |
| EJ-UNS | 1 | 0 | 1 |
| VER-CNS | 1 | 1 | 0 |
| VER-CON | 11 | 6 | 5 |
| VER-DYN | 18 | 5 | 13 |
| VER-GW | 23 | 7 | 16 |
| VER-JNT | 23 | 1 | 22 |
| VER-SLP | 120 | 22 | 98 |
| VER-STR | 32 | 23 | 9 |
| VER-THM | 16 | 10 | 6 |
| VER-XFM | 16 | 0 | 16 |
| **Total** | **274** | **75** | **199** |

### Lo que las fichas con caso dicen que falta

El campo «Falta por implementar» de su «Seguimiento», copiado tal cual (**alguno está desfasado**: los
cuadriláteros de VER-STR-01, -02 y -05 llegaron con la spec 021; `TI-GRAV` de VER-SLP-01, -10 y -47, con
la 010):

- **EJ-SEE-03**: los campos aleatorios espaciales (y su fuente), la permeabilidad variable en el espacio.
- **VER-CNS-01**: la formulación de Pietruszczak (2010) del programa de referencia (su ley hiperbólica en tan φ con el parámetro A, la deformación plástica desviadora, el potencial logarítmico de compactación-dilatancia): el libro no está.
- **VER-CON-01**: la rampa de la ficha no se reproduce tal cual (la carga instantánea da la condición inicial de la serie); se puede con una fase de consolidación de Tv0.
- **VER-CON-04**: la curva drenada elastoplástica completa (Yu 1992, no está).
- **VER-CON-05**: la curva carga–asiento de Small (numérica: sería una comparación).
- **VER-CON-09**: Aitchison, Kohgo y las tablas de χ, si se consiguen sus fuentes.
- **VER-DYN-14**: el error del punto lejano es del contorno viscoso (no sostiene la parte estática de una onda esférica); con el contorno más lejos baja.
- **VER-JNT-23**: el modelo hiperbólico y la dilatancia con límite (fuera de la spec 015).
- **VER-SLP-01**: la tensión inicial por gravedad (`TI-GRAV`, spec 010); el caso carga el peso desde cero.
- **VER-SLP-07**: nada del programa; falta la fuente (Giam y Donald 1989) con los valores de la rejilla.
- **VER-SLP-104**: nada (γsat y el agua embalsada están desde la spec 010); falta una referencia que dé un factor crítico.
- **VER-SLP-10**: `TI-GRAV` (spec 010). La versión con agua es SLP-12 (spec 010).
- **VER-SLP-21**: la carga sobre los 10 m de la ficha con su talud no se ha modelado (no cambia lo que se valida).
- **VER-SLP-47**: `TI-GRAV` (spec 010).
- **VER-SLP-48**: el elemento de tracción y su interfaz (spec 013 y 016); la fuente, Leshchinsky y Han (2004), que no tenemos.
- **VER-SLP-91**: Perry (1993); la cota de la superficie izquierda; d y c de la ley.
- **VER-STR-01**: cuadriláteros de 8 nudos (`EL-Q8`, fuera de la fase 1; los casos usan T6); la línea de resultados (`POST-LINEA`), de la interfaz. La malla general (`MALLA-GRAD`), hecha en la spec 003.
- **VER-STR-02**: cuadriláteros de 4 nudos (`EL-Q4`, fuera de la fase 1); la línea de resultados y la zona plástica (`POST-LINEA`, `POST-PLAST`), de la interfaz; la malla general, de la spec 003; Mohr-Coulomb con T3 o en axisimetría, rechazado hasta que un caso lo valide (spec 002, D6).
- **VER-STR-03**: nada para este caso. Con él, Hoek-Brown en axisimetría queda abierto a los modelos de usuario (spec 008, D12 enmendada). El mismo problema con Hoek-Brown generalizado (a = 0.55, perfectamente plástico y frágil) frente a Carranza-Torres (2004) sí cumple: 1.3–1.4 % con 32 elementos y 0.3–0.4 % con 64.
- **VER-STR-04**: la línea de resultados (`POST-LINEA`) y los contornos (figuras 4.3–4.7) son de la interfaz (specs 004–006); la malla graduada general con discretización del contorno (`MALLA-GRAD`), del generador de la spec 003 (hoy, malla estructurada de prueba).
- **VER-STR-05**: los cuadriláteros de 8 nudos de la figura 5.3 no están previstos.
- **VER-STR-09**: la línea de resultados (`POST-LINEA`) y los contornos (figuras 9.2–9.6), de la interfaz; la malla con contorno rectangular y 80 divisiones en la cavidad (`MALLA-GRAD`), del generador de la spec 003.
- **VER-STR-14**: la estrategia de cálculo con la ley de la fuente (decisión de la propietaria).
- **VER-STR-15**: la estrategia de cálculo con la ley de la fuente (decisión de la propietaria).
- **VER-STR-30**: nada para este caso. En un modelo general de dos dimensiones el resultado frágil depende de la malla, y el programa lo avisa junto al resultado.
- **VER-THM-11**: la saturación desde el flujo no saturado (spec 034).
- **VER-THM-12**: la ley de Lu et al. (2007) (sin su fuente: sus α y β) y la saturación desde el flujo (spec 034).

### Las fichas sin caso, por familia

Para elegir el siguiente caso: la función que piden está en la tabla maestra del `00_INDICE.md`.

#### EJ-EXC (1)

| Ficha | Título |
|---|---|
| EJ-EXC-01 | Undrained analysis for deep excavation in clayey soils (with the reference program) |

#### EJ-SEE (4)

| Ficha | Título |
|---|---|
| EJ-SEE-01 | From Classical to Cutting-Edge: A Comparative Examination of Seepage Analysis Techniques |
| EJ-SEE-02 | Permeability Variation on Rock Tunneling Analysis |
| EJ-SEE-03 | Spatial Permeability for Drawdown Slope Analysis |
| EJ-SEE-04 | Staging Spatial Permeability in Seepage Analysis |

#### EJ-THM (8)

| Ficha | Título |
|---|---|
| EJ-THM-01 | Artificial Ground Freezing in Tunnel Construction |
| EJ-THM-02 | Convection Embankment |
| EJ-THM-03 | Effect of flowing water on freezing around a pipe |
| EJ-THM-04 | Frozen Containment Wall |
| EJ-THM-05 | Hill Slope with Seasonal Freezing |
| EJ-THM-06 | Geological Repository for Used Nuclear Fuel |
| EJ-THM-07 | Heat Loss from Basement |
| EJ-THM-08 | Effects of Climates on Slope Stability |

#### EJ-UNS (1)

| Ficha | Título |
|---|---|
| EJ-UNS-01 | Effect of Concentrated Rainfall on Slope Stability (with the reference program) |

#### VER-CON (5)

| Ficha | Título |
|---|---|
| VER-CON-03 | Flexible Strip Footing on Finite Layer |
| VER-CON-06 | Strip Footing with Associated and Non-associated Flow Rules |
| VER-CON-08 | Uncoupled Two-Dimensional Consolidation |
| VER-CON-10 | Porous Medium Consolidation with Liakpolous's Experiment |
| VER-CON-11 | Unit Weights under Different Soil Conditions |

#### VER-DYN (13)

| Ficha | Título |
|---|---|
| VER-DYN-03 | Simply Supported Beam with Constant Uniform Loading |
| VER-DYN-04 | Timoshenko Beams Subjected to a Harmonic Point Load |
| VER-DYN-05 | Simply Supported Beam Subjected to a Harmonic Point Load |
| VER-DYN-06 | Cantilever Beam Under Harmonic Load |
| VER-DYN-07 | Cantilever Beam Subjected to a Constant Point Load |
| VER-DYN-09 | Two Element Model with Imposed Motion |
| VER-DYN-11 | Lamb's Problem: S-Wave and P-Wave Propagation |
| VER-DYN-12 | Hysteretic Damping |
| VER-DYN-13 | Harmonic Shear Wave |
| VER-DYN-15 | Machine Foundation |
| VER-DYN-16 | Seismic Response Case |
| VER-DYN-17 | Free Field |
| VER-DYN-18 | Dynamic Pore-Pressure Generation |

#### VER-GW (16)

| Ficha | Título |
|---|---|
| VER-GW-01 | Shallow Unconfined Flow With Rainfall |
| VER-GW-02 | Flow Around a Cylinder |
| VER-GW-05 | Unsaturated Flow Behind an Embankment |
| VER-GW-06 | Steady-State Seepage Analysis Through Saturated-Unsaturated Soils |
| VER-GW-07 | Seepage Within Layered Slope |
| VER-GW-08 | Flow Through Ditch-Drained Soils |
| VER-GW-09 | Seepage Through Dam |
| VER-GW-10 | Steady-State Unconfined Flow Using Van Genuchten Permeability Function |
| VER-GW-11 | Earth and Rock-Fill Dam Using Gardner Permeability Function |
| VER-GW-12 | Seepage from Trapezoidal Ditch into Deep Horizontal Drainage Layer |
| VER-GW-13 | Seepage from a Triangular Ditch into a Deep Horizontal Drainage Layer |
| VER-GW-16 | Radial Flow to a Well in an Unconfined Aquifer |
| VER-GW-19 | Transient Seepage Through an Earth Fill Dam with Toe Drain |
| VER-GW-20 | Transient Seepage Through an Earth Fill Dam |
| VER-GW-21 | Seepage Below a Lagoon |
| VER-GW-22 | Seepage in a Layered Slope |

#### VER-JNT (22)

| Ficha | Título |
|---|---|
| VER-JNT-01 | Goodman and Bray Block Toppling Example #1 |
| VER-JNT-02 | Alejano and Alonso Block Toppling |
| VER-JNT-03 | Lorig and Varona Forward Block Toppling |
| VER-JNT-04 | Lorig and Varona Flexural Toppling |
| VER-JNT-05 | Lorig and Varona Backward Block Toppling |
| VER-JNT-06 | Lorig and Varona Plane Failure with Daylighting Discontinuities |
| VER-JNT-07 | Lorig and Varona Plane Failure with Non-Daylighting Discontinuities |
| VER-JNT-08 | Flexural Toppling in Base Friction Model |
| VER-JNT-09 | Alejano et al. Bilinear Slab Failure Example 1a |
| VER-JNT-10 | Alejano et al. Bilinear Slab Failure Example 1b |
| VER-JNT-11 | Alejano et al. Ploughing Sliding Slab Failure |
| VER-JNT-12 | Alejano et al. Ploughing Toppling Slab Failure |
| VER-JNT-13 | Alejano et Al. Ploughing Sliding Slab Failure |
| VER-JNT-14 | Alejano et al. Ploughing Sliding Slab Failure |
| VER-JNT-15 | Alejano et Al. Partially Joint - Controlled Footwall Slope Failure |
| VER-JNT-16 | Barla et al. Partially Joint - Controlled Footwall Slope Failure |
| VER-JNT-17 | Step-Path Failure with En-Echelon Joints |
| VER-JNT-18 | Step-Path Failure with Continuous Joints |
| VER-JNT-19 | Bi-Planar Step-Path Failure |
| VER-JNT-20 | Hammah and Yacoub Slope with Voronoi Joints |
| VER-JNT-21 | Shallow Excavation - Tunnel |
| VER-JNT-22 | Joint Constitutive Model: Hyperbolic Softening |

#### VER-SLP (98)

| Ficha | Título |
|---|---|
| VER-SLP-02 | Non-Homogeneous Slope |
| VER-SLP-03 | Non-Homogeneous Slope with Seismic Load |
| VER-SLP-04 | Dry Slope Stability Assessment of Talbingo Dam |
| VER-SLP-05 | Water Table with Weak Seam |
| VER-SLP-06 | Slope with Load and Pore Pressure Defined by Water Table |
| VER-SLP-07 | Slope with Pore Pressure Defined by Digitized Total Head Grid |
| VER-SLP-08 | Slope Stability with a Pore Pressure Grid |
| VER-SLP-09 | Pore Pressure Grid with Two Limit Sets |
| VER-SLP-102 | Verification Problem #63: Slope, (3) materials, seismic |
| VER-SLP-103 | Verification Problem #64: Embankment, (4) materials, water table, tension crack |
| VER-SLP-104 | Verification Problem #65: Embankment, (4) materials, water table, ponded water |
| VER-SLP-105 | Verification Problem #66: Embankment, (4) materials, water table, ponded water |
| VER-SLP-106 | Verification Problem #67: Embankment, (2) materials |
| VER-SLP-107 | Verification Problem #68: Slope, homogeneous |
| VER-SLP-108 | Verification Problem #69: Embankment, (2) materials, water table, ponded water |
| VER-SLP-109 | Verification Problem #70: Submerged slope, homogeneous, water table, ponded water |
| VER-SLP-111 | Verification Problem #72: Embankment dam, (4) materials, finite element groundwater seepage analysis, ponded water |
| VER-SLP-112 | Verification Problem #74: Embankment, (2) materials |
| VER-SLP-113 | Verification Problem #75: Dyke, (4) materials |
| VER-SLP-114 | Verification Problem #76: Embankment dam, homogeneous, finite element groundwater seepage analysis, ponded water |
| VER-SLP-115 | Verification Problem #78: Slope, homogeneous |
| VER-SLP-116 | Verification Problem #79: Slope, (2) materials, infinite slope failure |
| VER-SLP-117 | Verification Problem #81: Embankment, (2) materials, infinite slope failure |
| VER-SLP-118 | Verification Problem #82: Embankment, (2) materials, water table |
| VER-SLP-119 | Verification Problem #83: Embankment, (2) materials |
| VER-SLP-11 | Layered Slope Stability Assessment |
| VER-SLP-120 | Verification Problem #102: Embankment dam, homogeneous, rapid drawdown |
| VER-SLP-13 | Simple Slope III |
| VER-SLP-15 | Layered Slope II |
| VER-SLP-16 | Layered Slope and a Water Table with Weak Seam |
| VER-SLP-17 | Slope with Three Different Pore Pressure Conditions |
| VER-SLP-18 | Slope with 3 Different Pore Pressure Conditions and a Weak Seam |
| VER-SLP-19 | Undrained Layered Slope |
| VER-SLP-20 | Slope with Vertical Load (Prandtl's Wedge) |
| VER-SLP-22 | Layered Slope with Undulating Bedrock |
| VER-SLP-23 | Underwater Slope with Linearly Varying Cohesion |
| VER-SLP-25 | Syncrude Tailings Dyke with Multiple Phreatic Surfaces |
| VER-SLP-26 | Clarence Cannon Dam |
| VER-SLP-27 | Homogeneous Slope with Pore Pressure Defined by Ru |
| VER-SLP-28 | Finite Element Analysis with Groundwater and Stress |
| VER-SLP-29 | Homogeneous Slope Stability with Power Curve Strength Criterion |
| VER-SLP-30 | Geosynthetic Reinforced Embankment on Soft Soil |
| VER-SLP-32 | Homogeneous Slope with Tension Crack and Water Table |
| VER-SLP-33 | Homogeneous Slope Analysis Comparing Mohr-Coulomb and Power Curve Strength Criteria II |
| VER-SLP-37 | Seepage Analysis of Earth Embankment with Layered Foundation |
| VER-SLP-38 | Cohesionless Earth Embankment with Saturated Clay Foundation |
| VER-SLP-39 | Earth Embankment with Infinite Slope Mechanism |
| VER-SLP-40 | Seepage Analysis of a Dam with Impermeable Foundation |
| VER-SLP-41 | Earth Embankment with Infinite Slope Mechanism |
| VER-SLP-42 | Planned Cross Section of James Dike |
| VER-SLP-43 | Earth Embankment with Infinite Slope Mechanism II |
| VER-SLP-44 | Seepage Analysis for an Earth Embankment |
| VER-SLP-45 | Earth Embankment with Varying Undrained Shear Strength Profiles |
| VER-SLP-47 | Simple Purely Cohesive Slope with Varying Thickness |
| VER-SLP-48 | Multi-Tiered Wall (3 Tiers) |
| VER-SLP-49 | Multi-Tiered Wall (Effects of Fill Quality) |
| VER-SLP-50 | Multi-Tiered Wall (Effects of Reinforcement Length) |
| VER-SLP-51 | Multi-Tiered Wall (Effects of Reinforcement Type) |
| VER-SLP-52 | Multi-Tiered Wall (Effects of Foundation Strength) |
| VER-SLP-53 | Multi-Tiered Wall (Effects of Water Seepage) |
| VER-SLP-54 | Multi-Tiered Wall (Effects of Surcharge) |
| VER-SLP-55 | Multi-Tiered Wall (Effects of Tier Numbers) |
| VER-SLP-56 | Homogeneous Slope, Comparison with three other programs |
| VER-SLP-57 | Homogeneous Slope, Comparison with three other programs II |
| VER-SLP-58 | Homogeneous Slope, Comparison with three other programs III |
| VER-SLP-59 | Stability of a Three-Layered Soil Slope |
| VER-SLP-60 | Generalized Hoek-Brown Failure Criterion for a Homogeneous Slope |
| VER-SLP-61 | Local and Global Minima Studied for a Homogeneous Slope |
| VER-SLP-62 | Stability of a Three Layered Slope with a Soft Band |
| VER-SLP-63 | Slope Stability Assessment of a Homogeneous Slope |
| VER-SLP-64 | Slope Stability Assessment of Three Homogeneous Landslides |
| VER-SLP-65 | Slope Stability Assessment of a Tailings Dam |
| VER-SLP-66 | Embankment Basal Stability |
| VER-SLP-71 | Verification Problem #3: Slope, (3) materials |
| VER-SLP-72 | Verification Problem #4: Slope, (3) materials, seismic |
| VER-SLP-73 | Verification Problem #5: Dam, (4) materials |
| VER-SLP-74 | Verification Problem #6: Dam, (4) materials, predefined slip surface |
| VER-SLP-75 | Verification Problem #7: Slope, (2) materials, weak layer |
| VER-SLP-76 | Verification Problem #9: Slope, (2) materials, weak layer, water table, distributed load |
| VER-SLP-77 | Verification Problem #10: Slope, homogeneous, pore pressure grid, ponded water |
| VER-SLP-79 | Verification Problem #15: Slope, (3) materials, weak layer |
| VER-SLP-80 | Verification Problem #16: Slope, homogeneous, water table |
| VER-SLP-81 | Verification Problem #17: Slope, homogeneous |
| VER-SLP-82 | Verification Problem #19: Slope, (4) materials |
| VER-SLP-83 | Verification Problem #21: Slope, homogeneous, ru pore pressure |
| VER-SLP-84 | Verification Problem #22: Slope, (2) materials, weak layer, ru pore pressure |
| VER-SLP-85 | Verification Problem #24: Slope, (3) materials |
| VER-SLP-86 | Verification Problem #25: Bearing capacity test slope, homogenous, distributed load, predefined slip surface |
| VER-SLP-88 | Verification Problem #32: Reinforced Embankment, (7) materials, geosynthetic |
| VER-SLP-89 | Verification Problem #38: Excavated slope, homogeneous, finite element groundwater seepage analysis, matric suction |
| VER-SLP-90 | Verification Problem #39: Reinforced embankment, (2) materials, tension crack, geosynthetic |
| VER-SLP-91 | Verification Problem #40: Slope, homogeneous, sensitivity analysis |
| VER-SLP-92 | Verification Problem #41: Slope, homogeneous, ru pore pressure |
| VER-SLP-93 | Verification Problem #42: Dam, (3) materials, water table, ponded water, tension crack |
| VER-SLP-95 | Verification Problem #45: Slope, homogeneous |
| VER-SLP-96 | Verification Problem #51: Slope, (4) materials, water table, tension crack, seismic |
| VER-SLP-97 | Verification Problem #56: Slope, homogeneous, water table, tension crack |
| VER-SLP-98 | Verification Problem #57: Slope, homogeneous |

#### VER-STR (9)

| Ficha | Título |
|---|---|
| VER-STR-10 | Axisymmetric Bending of a Spherical Dome |
| VER-STR-11 | Lined Circular Tunnel in a Plastic Medium |
| VER-STR-17 | Tunnel Stability in Purely Cohesive Soil |
| VER-STR-18 | Circular Load on Surface of a Single-Layered Half-Space |
| VER-STR-19 | Circular Load on Surface of a Two-Layered Mohr-Coulomb Material |
| VER-STR-22 | Bearing Capacity of Foundation on a Slope of Cohesive Soil Material |
| VER-STR-23 | Bearing Capacity of Undrained Footing on Clayey Soil |
| VER-STR-24 | Passive Load Bearing Capacity of a Simple Retaining Wall |
| VER-STR-32 | Undrained behaviour modelling in consolidation analysis of strip footing |

#### VER-THM (6)

| Ficha | Título |
|---|---|
| VER-THM-02 | Steady State Heated Strip |
| VER-THM-06 | Phase Change - Freezing Analysis of a Buried Pipeline |
| VER-THM-09 | Natural Convection |
| VER-THM-10 | Surface Energy Balance |
| VER-THM-13 | Thermosyphon - Laboratory Test |
| VER-THM-14 | Thermosyphons in Pipeline Piles |

#### VER-XFM (16)

| Ficha | Título |
|---|---|
| VER-XFM-01 | Joint Network 1 |
| VER-XFM-02 | Joint Network 2 |
| VER-XFM-03 | Joint Network 3 |
| VER-XFM-04 | Joint Network 4 |
| VER-XFM-05 | Joint Network 5 |
| VER-XFM-06 | Joint Network 6 |
| VER-XFM-07 | Joint Network 7 |
| VER-XFM-08 | Joint Network 8 |
| VER-XFM-09 | Joint Network 9 |
| VER-XFM-10 | Joint Network 10 |
| VER-XFM-11 | Groundwater Seepage |
| VER-XFM-12 | Slope Stability (SSR) |
| VER-XFM-13 | Wick Drains |
| VER-XFM-14 | Dynamic Slope Stability |
| VER-XFM-15 | Harmonic Shear Wave |
| VER-XFM-16 | Joint-Liner Interaction |

## Las fuentes por conseguir

La lista viva está en `Referencias/Bibliografia/00_LEEME.md` (fuera del repositorio), en sus secciones
«Por conseguir» (spec 008, spec 009, spec 033 y spec 034) y en las filas de cada carpeta temática; cada
spec la repite en su entrada «Fuentes no conseguidas» del detalle de arriba. Lo que más desbloquearía:

- **Johansen (1977)** y **Farouki (1981)** (DTIC, de dominio público, desde un navegador): la k del cuarzo,
  de Vries y Kersten (033).
- **Lu et al. (2007)**: sus α y β (033; VER-THM-12).
- **Kurylyk y Watanabe (2013)** y **Frind (1982)**: el bloqueo por hielo y la convección natural (034).
- **Voss y Provost (2002)**, el manual de SUTRA (USGS): la dispersión térmica (034).
- **Benz, Schwab, Kauther y Vermeer (2008)**: Hoek-Brown en el SSR (009, D9).
- **Booker (1974)**: CON-03 (019).
- **Leshchinsky y Han (2004)** y **Borges y Cardoso (2002)**: los geosintéticos de SLP-48 y SLP-24 (010, 016).
- **Pietruszczak (2010)**: VER-CNS-01 (024).
- **Khoei et al. (2014)**: XFEM con agua (036).
- **Reed (1986)**, **Brown et al. (1983)**, **Chen (1975)**: los huecos frágiles y la espiral logarítmica (008).
- **Zienkiewicz, Taylor y Nithiarasu (2005, vol. 3)** o **Brooks y Hughes (1982)**: la estabilización de la
  convección (034, D9).
