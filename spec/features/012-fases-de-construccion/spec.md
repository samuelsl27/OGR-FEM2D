# Spec 012 — Fases de construcción completas

> **Cerrada el 2026-12-07 por la propietaria**, con las tareas T0 a T16 hechas (v0.0.40 a
> v0.0.43), cada parte con la suite entera en verde. Lo medido y lo encontrado, en `tasks.md` y en
> los changelogs de la v0.0.40 a la v0.0.43: el caso 024 cumple con la malla del 002 (+0.96 % y
> −1.19 %); el motor rechazaba también el relleno, no solo la reactivación; el informe de un modelo
> con superficies de agua salía con `TypeError` (regla 6: dicho en la v0.0.41 y corregido, con el OK
> de la propietaria, en la v0.0.44).
>
> **Revisada el 2026-12-07 y aprobada por la propietaria el mismo día, con D1–D13** (sección
> «Revisión del 2026-12-07», más abajo). Las cuatro decisiones de fondo (qué reparte la relajación,
> con qué estado entra un elemento, qué pasa al cambiar de material y el alcance) las eligió ella
> entre las opciones propuestas; el resto sale de ellas. El cómo, en `plan.md`; las tareas, en
> `tasks.md`. Versiones (D13): **v0.0.40** (A, el motor), **v0.0.41** (B, el modelo, el archivo,
> las operaciones y los resultados), **v0.0.42** (C, la interfaz) y **v0.0.43** (D, el caso 024 y
> el cierre). Lo que sigue a esa sección es el borrador de alcance de siempre; donde no coincida,
> mandan las decisiones (RF-4 y RF-7/RF-8 salen por D4 y D5).
>
> **Borrador de alcance (2026-11-23), sin aprobar.** Fase 3 del plan de desarrollo
> (`spec/constitution/plan_de_desarrollo.md`, «Spec 012 — Fases de construcción completas»). Solo
> el **qué** y el **porqué**, sin fórmulas ni decisiones tomadas. **Antes de abrirla hay que
> reevaluarla** (sección siguiente); después, plan y tareas con el OK de la propietaria.

## Antes de abrirla: reevaluar esta spec

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

*(Todos hechos el 2026-12-07: lo encontrado, en «Revisión del 2026-12-07».)*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - Aquí: `docs/motor/entrada.md` y `ogr_fem2d/engine/analysis.py`. `Stage.active` por fase;
        un elemento que vuelve a activarse se rechaza (spec 002, T9); `element_material` es uno
        para todo el cálculo; los nudos sin elementos salen del sistema (`removed_nodes`); cargas
        y desplazamientos impuestos ya llegan en totales (spec 001, D2).
      - Spec `004-modelo-y-proyecto`: RF-3 (la fase como dimensión del modelo, factor por fase),
        RF-4 (rechaza reactivar y cambiar de material «hasta la 012») y su duda 11 (qué hereda
        una fase y si un cambio vale solo para ella: la referencia propaga a las siguientes, P20).
      - El núcleo no tiene fases de construcción: solo las de filtración transitoria
        (`ogr_core/fem/seepage.py`, `TransientStage`), que no sirven para esto.
      - Lo observado: carpeta A del análisis de interfaz, `reproducciones/P20` (fases, cambio de material,
        revestimiento diferido, reparto de la tensión de campo), `P19` (columna *Free* de los
        desplazamientos por fase), `P13`; `dialogos/D08` §6 (diálogo de reparto, opciones por
        material), `D03` (propiedades y carga inicial por material), `D04` §3 y `D05` §2
        (instalación y retirada de soportes).
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Revisión del 2026-12-07

### Lo que hay hoy en el código (v0.0.39) y lo que cambió desde el borrador

- **El motor excava y nada más** (`engine/analysis.py`). Cada fase se resuelve sobre sus elementos
  activos; la carga de la excavación es el desequilibrio que dejan los que se quitan (Z&T, ec.
  2.13b), sin calcularla aparte; los nudos sin elementos salen del sistema y guardan el
  desplazamiento que tenían (`removed_nodes`). **Un elemento inactivo en una fase y activo en la
  siguiente se rechaza** (`_not_yet`, `NotImplementedError`): eso incluye el relleno de una región
  que no estaba al empezar, no solo la reactivación. `EngineModel.element_material` es uno para todo
  el cálculo. Las cargas y los desplazamientos impuestos llegan en totales (001, D2), con el agua por
  fase de la 010 (`Stage.pore_pressures`, `unit_weights`).
- **El solver ya sabe devolver a la superficie unas tensiones de partida** (`solve_stage`,
  `project_start`, de la 009, D4; Ugai 1989, fig. 1): lo que hace falta para el cambio de material
  (D3), sin nada nuevo en Rust.
- **El modelo ya tiene casi todo lo de la 004** (`model/model.py`, `model/stages.py`): las fases con
  id y nombre; por región, `excavated` por fase; **por condición, `active` por fase, el tipo `free`
  (liberar) y los factores de los desplazamientos impuestos; por carga, un factor por fase**
  (total = factor × valor). Lo de RF-6 está hecho: aquí solo faltan sus identidades (D6). Lo que el
  modelo rechaza «hasta la spec 012»: una región excavada que vuelve (regla `reactivated`) y un
  cambio de material entre fases (`material_change`, en las ediciones; la región tiene un solo
  `material`).
- **La interfaz ya tiene** pestañas de fase y el panel de asignación con *Excavar*, *Rellenar* y
  «Solo esta fase» (006, T26); *Rellenar* hoy solo deshace una excavación de la misma fase.
- **No hay ningún soporte** (vigas, bulones, juntas, interfaces llegan en la 013–016): la
  instalación y la retirada no tienen todavía a qué aplicarse (D5).
- **El archivo** va por la versión 6 (011, H1); el `.h5`, por la 1, con grupos opcionales.
- **El SSR** (009) resuelve cada prueba con `stage_from` desde el estado de la fase anterior y un
  modelo de prueba (`trial_model`) que cambia la tabla de materiales y `element_material`: con un
  material por fase (D3) tiene que cambiar también el de cada fase.
- **Textos que quedarán viejos** (regla 6, anotados y sin tocar hasta la parte B): el «hasta la
  spec 012» de `model.py`, `stages.py`, `assign_panel.py`, `gui/problems.py` y
  `docs/motor/entrada.md`.

### El núcleo (`ogr_core` v0.2.23) y OGR Slip2D

- **El núcleo no tiene fases de construcción**: solo las de la filtración transitoria
  (`fem/seepage.py`) y las del desembalse, que no sirven aquí. **No se le pide nada.**
- **OGR Slip2D** (equilibrio límite) no tiene ni excavación ni relleno por fases: nada que
  reutilizar ni que mantener igual.

### Las fuentes, leídas y comprobadas

| Fuente | Dónde | Qué da |
|---|---|---|
| **Zienkiewicz y Taylor (2000)**, vol. 1, §2.2, ec. (2.13b) y pág. 25 | `Bibliografia/01_…` | El término de tensión inicial: autoequilibrado salvo cuando se quita material, que da el desequilibrio de la excavación. Es lo que el motor ya hace; la fuerza de excavación de D1 es ese término |
| **Alcoverro (2009)**, «Curvas de convergencia en materiales elastoplásticos», en Alonso y Arroyo (eds.), *Jornada técnica: mecánica de rocas aplicada a túneles*, §1, págs. 1–2 | `Bibliografia/06_…/Alonso_Arroyo_2009…`, PDF 8–9 | **El método de convergencia-confinamiento** (Hoek y Brown 1980; AFTES 1993; Panet 1995): la excavación se simula **disminuyendo de forma monótona la presión en la pared desde la inicial**, en dos fases: sin sostenimiento, hasta un valor que representa el efecto del frente, y con él, el resto. Tracción positiva y presiones positivas en compresión, como aquí |
| **Hoek y Brown (1980)**, cap. 8, «Rock-support interaction analysis», ecs. (94)–(108) | `Bibliografia/06_…`, PDF 127–128 | La presión de sostenimiento pi en la pared, desde p0; la zona rota existe solo si pi < pi,cr (ec. 106); el desplazamiento elástico por la reducción de σr desde p0 (ec. 107) |
| **Clausen (2007)**, §6.7.1, págs. 76–77, fig. 6.11 | `Bibliografia/01_…`, PDF 90–91 | **En elementos finitos**: la excavación del túnel se simula reduciendo la presión p en la pared desde la hidrostática inicial hasta 0, y la curva desplazamiento–presión |
| **Salençon (1969)**, §5, ecs. (2″), (3″) y (9″) | `Bibliografia/04_…` (ya leída en la 001) | La solución del hueco en Mohr-Coulomb con **presión interior pi cualquiera**: el radio plástico depende de (p0 + H)/(pi + H). Es la referencia analítica del caso 024 (D11), con la zona de arista de la 001, D8 |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Panet (1995) y AFTES (1993), que
llegan a través de Alcoverro (2009); **ninguna fuente para el estado con que entra un elemento**
(relleno): Potts y Zdravković (1999), que lo trata, no está. D2 se apoya en el equilibrio (Z&T, ec.
2.13b: una tensión inicial que no se equilibra es una carga) y no programa ninguna fórmula.

### Las fichas releídas

- **Ningún caso del índice pide de forma explícita relleno, reactivación ni cambio de material**
  (lo que ya decía el borrador): los de `FASES` las usan para cargar por escalones (STR-05, STR-14,
  STR-18…) o necesitan otras specs (STR-07 con su revestimiento, 013; JNT-21, EJ-EXC-01, XFM-16,
  EJ-SEE-02).
- **VER-STR-02** (caso 002): con presión interior la solución de Salençon sigue siendo cerrada; de
  ahí sale el caso 024 (D11).
- **P20** (variante de STR-07 con *load split*): el programa de referencia reparte la tensión de
  campo (*Initialize* y *Add*). En elástico es lo mismo que retener la fuerza de excavación (D1);
  su identidad (esfuerzos del revestimiento a la mitad) espera a la 013.

### Decisiones (propuestas y aprobadas por la propietaria el 2026-12-07)

Z&T es Zienkiewicz y Taylor (2000); A09, Alcoverro (2009); H&B, Hoek y Brown (1980).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Duda 4, RF-5: qué se reparte | **La fuerza de excavación, no la tensión de campo** (elegido por la propietaria). Cuando un elemento deja de estar activo, el motor calcula **su fuerza de excavación**, E = f_int(σ′) − f_masa − f_presión del elemento con el estado al empezar la fase en que se quita y la carga que llevaba en la anterior (en la primera fase, el estado inicial y la carga que tendría en ella): lo que el elemento aportaba al equilibrio de los nudos que se quedan, una vez, con las fuerzas internas de la referencia (los mismos números en las dos variantes). Cada fase dice, **en totales**, qué fracción de esa fuerza **sigue retenida** en cada elemento inactivo (`held`, de 1 a 0); la carga total de la fase es f_ext − Σ held·E en los nudos que siguen en el sistema (con held = 1, la fase no ve esa excavación). Sin `held`, todo como hoy, bit a bit. La fracción retenida no sube mientras el elemento sigue fuera (la presión de la pared baja de forma monótona, A09), y un elemento no vuelve con fuerza retenida. En el modelo, **por región y por fase, la fracción liberada** (de 0 a 1, por defecto 1, acumulada), solo donde la región está excavada | A09, §1: la excavación como disminución monótona de la presión en la pared desde la inicial, en dos fases (sin y con sostenimiento); H&B, cap. 8; Clausen (2007), §6.7.1, en elementos finitos. Retener una fracción de E es mantener esa fracción de la presión de la pared. En elástico da lo mismo que repartir la tensión de campo (P20); en plástico no: repartir el campo carga el terreno alrededor de un hueco abierto, y eso no es el método |
| D2 | Dudas 1 y 2, RF-1, RF-2: lo que entra | **Un elemento que entra en una fase** (no activo en la anterior: relleno o reactivación) **empieza con tensión y variables internas nulas**; su peso entra como carga de esa fase según la carga inicial de su material, como hoy. **Los nudos que entran en el sistema empiezan la fase con desplazamiento cero**: su desplazamiento es el de después de su colocación. El resultado guarda, por fase, los nudos que entraron, y con el resultado se dice (regla 12). El motor deja de rechazar la reactivación; el modelo deja de rechazar una región que vuelve (regla `reactivated`, fuera) (elegido por la propietaria) | El equilibrio: una tensión inicial en un elemento nuevo no se equilibra con nada y sería una carga sin causa (Z&T, ec. 2.13b). El desplazamiento de un nudo nuevo no tiene un valor anterior; el de uno que vuelve es el del terreno que se quitó, y no el del relleno. La deformación sale de los incrementos de la fase, así que el convenio no cambia ninguna tensión |
| D3 | Duda 3, RF-3: el cambio de material | **Un material por elemento y por fase** (`Stage.element_material`, opcional; sin él, el del modelo). Cuando un elemento activo cambia de material: **se conserva la tensión, las variables internas vuelven a cero**, y las tensiones de los puntos que cambian se devuelven a la superficie de la ley nueva al empezar la fase (la proyección de la 009, D4, solo en esos puntos); el desequilibrio que deja es carga de la fase. El peso es el del material de la fase. Con el resultado se dice qué regiones cambiaron (elegido por la propietaria) | La tensión es la del equilibrio y nada físico la quita; las variables internas son de una ley y de su historia, y el material nuevo empieza la suya. La proyección ya está en el solver y en las dos variantes (Ugai 1989, fig. 1) |
| D4 | Duda 5, RF-4: propiedades por fase | **Fuera.** Se cubren con D3: un material «tratado» asignado desde la fase que toca | Una sola forma de hacer lo mismo y ningún ajuste nuevo que probar (regla 7). La rejilla de factores del programa de referencia no se llegó a observar con varias fases (S06) |
| D5 | Dudas 6 y 7, RF-7, RF-8: instalación y retirada de soportes | **A cada spec de soporte (013–016)**, con el convenio fijado aquí y escrito en `docs/motor/fases.md`: cada objeto estructural lleva su fase de instalación y, si la admite, la de retirada, editables sin borrarlo; la retirada después de la instalación; **retirarlo devuelve su fuerza como una excavación** (el mismo término de D1, que el motor ya tiene); qué pasa con un objeto cuya región se excava, en su spec | No hay todavía ningún objeto al que aplicarlo, y un mecanismo sin usuario no se puede probar con dientes. El motor ya devuelve la fuerza de lo que quita |
| D6 | Duda 8, RF-6: condiciones y cargas por fase | **Ya hechas en la 004** (activo por fase, liberar, factores en totales). Aquí, sus identidades: **soltar un apoyo = aplicar su reacción cambiada de signo**; una fase que solo cambia un factor | Están en el modelo, en el archivo y en la interfaz desde la 004 y la 006 |
| D7 | RF-9: partes sin sujetar | En cada fase, **los elementos activos se parten en piezas conexas** (que comparten un nudo), y **cada pieza tiene que estar sujeta por sus propios grados de libertad**; si no, el error nombra la fase, el movimiento libre y **las regiones de la pieza** | Hoy solo se mira el modelo entero, y una pieza suelta (un relleno sobre un hueco, una isla que deja una excavación) solo se vería como una matriz singular, sin nombre |
| D8 | RF-10: lo que cambia en cada fase | **Un resumen por fase** (función pura del modelo y operación `stage_summary`): regiones excavadas, que entran y que cambian de material, fracciones liberadas, condiciones que se encienden o se apagan, factores de carga y de desplazamiento que cambian. En el informe y en la interfaz (*Fases → Resumen*) | H5 y RF-10; P20 vio que el programa de referencia propaga los cambios sin decirlo |
| D9 | RF-11: Python y Rust | **No se toca `rust/`**: E, la fracción retenida, el estado de lo que entra, el material por fase y la proyección por puntos se montan en Python y llegan a las dos variantes como tensiones, leyes y cargas. Todas las identidades, con las dos variantes, iguales a redondeo | Como el agua de la 010 (su D1) |
| D10 | El archivo | **Versión 7**, que lee la 6: por región, `materials` (el material de cada fase, si cambia) y `released` (la fracción liberada de cada fase, si no es 1). El `.h5` gana, por fase y opcional, los nudos que entraron y la fracción retenida de cada elemento, sin cambiar `format_version` | Como la 010 con el agua |
| D11 | Los casos | **Caso 024, Salençon con relajación** (analítico, el modelo del 002 con ψ = 0, su malla de 8 × 32 y sus ajustes): fase 1, el hueco con el **80 %** de su fuerza liberado (pi = 0.2·p0 = 6 MPa), comparado con Salençon a esa pi (ur(a) y R0); fase 2, el resto, comparado con los valores del 002. **Tolerancias, las del 002** (2 % en ur(a), R0 dentro de un elemento), escritas antes de medir. Con el reparto de la tensión de campo, R0 en la fase 1 sería 1.58 m y no 1.23 m: el caso tiene dientes | Es la única referencia analítica de la relajación en plástico que tenemos, y la que distingue D1 de la otra opción. Salençon admite pi cualquiera (§5) |
| D12 | Identidades (en la suite, mallas pequeñas) | 1) **Excavar en una fase o en varias**, en elástico: el mismo estado final. 2) **Relajación en elástico (Kirsch)**: con λ liberado, desplazamientos λ veces los de liberarlo todo, y λ y luego el resto = todo de una vez. 3) **Cambio de material sin cambio de carga**: con la tensión dentro de la superficie nueva y el mismo peso, la fase no se mueve; con otro peso, se mueve lo que manda el peso. 4) **Soltar un apoyo** = su reacción cambiada de signo como carga (D6). 5) **Relleno de una columna** sobre terreno elástico: el asiento del terreno es el de la carga γ t sobre él (edométrico, exacto), las tensiones del relleno σv = γ (t − z) y su asiento desde la colocación el de su propio peso. 6) **Rellenar lo excavado**: los nudos interiores empiezan en cero, no con el desplazamiento de antes. 7) **Una pieza sin sujetar**, nombrada (D7). 8) **El SSR** en una fase con relajación o con cambio de material: el mismo resultado con 1 y con W procesos. 9) **Rust = la referencia** en todas. **Regla 7**: la fracción liberada, el material por fase y el reparto mueven el número | 1), 2) y 5) son exactos salvo redondeo (lineales; el T6 representa exacto el campo lineal de la columna). Las tolerancias, en el plan antes de medir |
| D13 | Partes y versiones | **Cuatro partes, todas en `main`** (no tocan `rust/`): **A, v0.0.40**, el motor (D1, D2, D3, D7) con sus identidades; **B, v0.0.41**, el modelo, el archivo (D10), las ediciones, la traducción, las operaciones, el resumen (D8), los resultados y el informe; **C, v0.0.42**, la interfaz: el panel de asignación sin el rechazo, el color de cada región en cada fase, el diálogo de la relajación, el resumen por fase, la interpretación del desplazamiento desde la colocación; **D, v0.0.43**, el caso 024, `docs/motor/fases.md` con el convenio de D5 y el cierre | Como en la 008, la 009 y la 010: primero lo que no cambia ningún número, y cada parte cerrada y en verde |

### Consecuencias en el resto del proyecto

- **Specs 013 a 016**: reciben la instalación y la retirada de sus objetos con el convenio de D5; la
  013, además, la identidad de P20 (el revestimiento con la mitad de la carga).
- `plan_de_desarrollo.md`, «Spec 012»: sin propiedades por fase ni instalación de soportes; la
  relajación sobre la fuerza de excavación; el caso 024.
- Los textos «hasta la spec 012» (arriba), en la parte B y la C.
- Ficha VER-STR-02, en su «Seguimiento»: la variante con relajación es el caso 024.

## Depende de

- Spec 002: la excavación por desactivación (Zienkiewicz y Taylor 2000, ec. 2.13b) y las fases en
  totales. Esta spec levanta sus dos límites: reactivar y cambiar de material.
- Spec `004-modelo-y-proyecto`: la fase en el modelo y el contorno de fase; spec 007: escalones y
  fases de carga; spec 008: leyes con estado (lo que se conserva al cambiar de material).
- Las specs 013 a 016 usan el mecanismo de instalación y retirada que se define aquí.

## Contexto y objetivo

El motor ya excava: quita elementos y aplica la carga que dejan. Una obra real también rellena,
vuelve a rellenar lo excavado, mejora el terreno o pone hormigón que cambia de rigidez, relaja la
tensión de campo antes de sostener (el frente de un túnel en 2D) y coloca y retira soportes fase a
fase. Esta spec completa la secuencia constructiva en el motor y en el modelo, sin la interfaz: lo
que activa y desactiva cada fase, el material de cada región en cada fase, el reparto de la tensión
de campo entre fases y el momento en que entra y sale cada elemento estructural.

## Usuarios / actores

- **El ingeniero** que modela un túnel por fases, un relleno por tongadas o una excavación al
  abrigo de una pantalla; **el modelo** (004), que traduce fases a datos discretos; **las specs de
  soporte** (013–016), que heredan la instalación por fase; **los casos de validación**.

## Historias de usuario

- H1: Como ingeniero quiero rellenar por tongadas una región, para seguir la construcción de un
  terraplén o el relleno de una zanja.
- H2: Como ingeniero quiero relajar una parte de la tensión de campo antes de colocar el
  revestimiento, para representar en 2D el avance del frente.
- H3: Como ingeniero quiero cambiar el material de una región en una fase (tratamiento, hormigón),
  para no dibujar dos modelos.
- H4: Como ingeniero quiero cambiar la fase de instalación o de retirada de un soporte sin borrarlo
  (en la referencia no se puede, P20).
- H5: Como ingeniero quiero soltar en una fase una condición que puse en otra, y ver por fase qué
  cambia y con qué factores.

## Requisitos funcionales (EARS)

**Activación y material**

- RF-1: EL SISTEMA activa en una fase elementos que no estaban activos (relleno), y CUANDO lo hace
  fija su tensión y el desplazamiento de referencia de sus nudos según lo que se decida (dudas 1
  y 2), y lo dice con el resultado (regla 12).
- RF-2: EL SISTEMA reactiva elementos excavados en una fase anterior, con el mismo material o con
  otro.
- RF-3: EL SISTEMA admite un material por elemento **y por fase**; CUANDO el material cambia,
  conserva o no el estado del punto de integración según la duda 3, y SI el estado no es admisible
  para la ley nueva, ENTONCES actúa como se decida en esa duda y lo informa.
- RF-4: EL SISTEMA admite propiedades por fase de un material (duda 5), cada una con el test que
  demuestra que mueve el número (regla 7).

**Tensión de campo, condiciones y cargas**

- RF-5: EL SISTEMA reparte la tensión de campo entre fases con un factor por fase (duda 4); SI los
  factores no cumplen la regla que se fije (suma, signo), ENTONCES lo rechaza o avisa; el reparto
  usado se escribe con el resultado (regla 12).
- RF-6: EL SISTEMA da a cada condición y carga un valor por fase, como total o como factor sobre
  una magnitud, y permite **liberar** en una fase una condición de otra; el motor sigue recibiendo
  totales y calcula él el incremento (spec 001, D2; S06, duda 12, ya fijada).

**Instalación y retirada**

- RF-7: EL SISTEMA da a todo objeto que se instala (soporte, junta, interfaz, carga, condición) una
  fase de instalación y, si la admite, una de retirada, que se pueden editar sin borrar el objeto;
  SI la retirada es anterior a la instalación o el objeto queda sobre una región excavada, ENTONCES
  error que nombra el objeto y la fase.
- RF-8: CUANDO se retira un elemento cargado, EL SISTEMA devuelve su esfuerzo al terreno como hace
  con la excavación, y lo dice en el resultado.

**Comprobación y motor**

- RF-9: SI una fase deja una parte del modelo sin sujetar o un nudo sin elementos con carga,
  ENTONCES el error nombra la fase y la región, no solo el nudo (spec 002, RF-2).
- RF-10: EL SISTEMA da un resumen por fase de lo que cambia: regiones activadas y desactivadas,
  materiales, factores, objetos instalados y retirados.
- RF-11: EL SISTEMA ofrece todo lo anterior en la referencia en Python y en Rust, con la identidad
  entre las dos (ADR-0001); el motor sigue sin saber de regiones (regla 11).

## Validación numérica

Ningún caso del índice pide de forma explícita relleno, reactivación ni propiedades por fase: con
lo leído, esta spec se valida sobre todo con identidades, y con la variante de STR-07 cuando exista
el revestimiento (013).

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| Variante de `VER-STR-07` con relajación (P20) | Einstein y Schwartz (1979), como el caso | Con terreno y revestimiento elásticos, mitad de la tensión sin sostener y mitad con él: esfuerzos del revestimiento, la mitad de los del caso sin relajación. Necesita la 013 |
| Relajación en un hueco sin sostener | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.4 | Con un factor f en la fase de excavación, desplazamientos f veces los de Kirsch (la referencia da −0.4 %, P20: no es valor esperado) |
| Excavación en una fase o en varias | — (linealidad) | En elástico, el estado final no depende del número de fases |
| Cambio de material sin cambio de carga | — (equilibrio) | Si el estado se conserva, el incremento de desplazamiento es nulo; si no, no: el test tiene dientes |
| Liberar un apoyo | — (superposición) | Soltar una restricción equivale a aplicar la reacción cambiada de signo |
| Retirar un soporte elástico | — (superposición) | Instalar y retirar sin cambiar nada más devuelve el estado sin el soporte |
| Relleno y reactivación | Por diseñar al abrirla (duda 1) | Identidades que distingan las opciones de las dudas 1 y 2 |
| Variantes | — | Referencia en Python y Rust idénticas a redondeo en todo lo anterior |

Casos del índice con fases y excavación que piden además otras specs, y que esta no cierra:
`VER-JNT-21` (juntas y SSR; solo comparación con otro programa), `EJ-EXC-01` (pantalla, puntales y
forjados por fase, no drenado y modelos de la fase 5; referencia de campo), `VER-XFM-16` y
`EJ-SEE-02`.

## Fuentes por conseguir

- Ningún manual de teoría describe las fases de construcción (`C_teoria/T00`, §3.1). Falta fuente
  para el tratamiento de un elemento que entra en una fase (tensión y desplazamiento de partida) y
  para el reparto de la tensión de campo como representación del frente en 2D; las dos, por
  localizar en la literatura de túneles y de elementos finitos.

## Requisitos no funcionales

- El motor recibe por fase datos discretos: elementos activos, material por elemento, factor de la
  tensión de campo, objetos activos (regla 11). Sin dependencias nuevas.
- Mismo modelo, misma entrada del motor bit a bit (spec 004, RF-12). Los mensajes llevan una clave
  traducible (regla 2).

## Casos límite

- Rellenar sobre un terreno ya deformado; nudos que salieron del sistema al excavar y vuelven.
- Cambiar de ley (elástico a Mohr-Coulomb) en una región ya cargada, o en una plastificada.
- Factores de reparto que no suman uno, negativos o todos nulos; reparto con tensión gravitatoria.
- Soporte instalado y retirado en la misma fase; instalado en una fase en que su región está
  excavada; retirado cuando su región ya no existe.
- Fase sin cambios (incremento nulo, spec 002); una fase que solo cambia un factor.

## Fuera de alcance

- Los elementos estructurales y las juntas (013–016); aquí solo su fase de instalación y retirada.
- Agua por fase (niveles, permeabilidad por fase de `EJ-SEE-04`): 010 y fase 4; tiempo y
  consolidación (019); SSR por fase (009); fases dinámicas (fase 7).
- La interfaz de las fases (pestañas, propagación al editar): 006, con la semántica que fije la 004.

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1–D13, 2026-12-07)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo: RF-1 a RF-3
      (`test_stages_engine_v0040`, `test_stages_model_v0041`), RF-5 (ídem y el caso 024), RF-6
      (identidad 4), RF-9 (identidad 7 y la pieza por sus regiones), RF-10 (el resumen y su
      ventana), RF-11 (todas con Rust); RF-4 fuera (D4); RF-7 y RF-8, a la 013–016 (D5)
- [x] Las identidades de la tabla, en verde y con dientes (mutaciones en `tasks.md`); la de P20,
      cuando exista la 013
- [x] Referencia y Rust idénticas a redondeo
- [x] Changelog con lo encontrado; ficha VER-STR-02 con su «Seguimiento»

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. Desplazamiento de partida de lo que se rellena**: (a) los nudos nuevos
  parten de cero y se informa el desplazamiento desde su activación; (b) heredan el de la
  superficie sobre la que se apoyan; (c) los dos, como magnitudes distintas. Afecta a los
  asientos que se comparan en los casos de terraplén.
- [NECESITA ACLARACIÓN] **2. Tensión de partida de un elemento que se activa**: (a) nula; (b) la de
  la tensión de campo o la gravitatoria; (c) por material, como la «carga inicial» que la
  referencia elige por material (D03). La regla 12 pide que se vea.
- [NECESITA ACLARACIÓN] **3. Cambio de material**: (a) se conservan tensiones y variables internas;
  (b) se conservan las tensiones y se reinician las variables; (c) se parte de cero. Si el estado
  queda fuera de la superficie nueva: retorno en la primera iteración, error o aviso.
- [NECESITA ACLARACIÓN] **4. Qué se reparte**: (a) la tensión de campo, como la referencia (P20:
  «inicializar» en la primera fase y «añadir» en las demás); (b) la carga de excavación de la ec.
  (2.13b). ¿Reparto por material y opciones de fuerzas de masa y tensiones de elemento (D08 §6)?
  ¿Qué hacer si los factores no suman uno?
- [NECESITA ACLARACIÓN] **5. Propiedades por fase**: factores sobre los parámetros (la referencia
  usa factores por fase) o valores; qué parámetros; aquí o en cada spec de ley. Pendiente de S06:
  el diálogo de propiedades por fase con varias fases no se llegó a observar.
- [NECESITA ACLARACIÓN] **6. La instalación de soportes antes de que existan** (el plan la pone aquí
  y la 012 va antes que la 013): (a) mecanismo genérico aquí, probado con regiones y cargas, y cada
  spec de soporte añade su test; (b) pasarla a cada spec de soporte.
- [NECESITA ACLARACIÓN] **7. Retirada automática**: la referencia elimina una junta si se excava uno
  de sus lados (D07) y no permite retirar una interfaz estructural (D04 §6). ¿Qué hace este
  programa con cada objeto cuya región desaparece: error, aviso o retirada?
- [NECESITA ACLARACIÓN] **8. Condiciones y cargas «en totales»** ya son del motor (spec 002): lo que
  queda aquí es el modelo (total o factor por fase, liberar). ¿Esta viñeta del plan sigue siendo
  de la 012 o ya la cubre la 004 (RF-3)?

Las referencias D03, D04, D05, D07 y D08 son de la carpeta A del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`, `dialogos/`); P13, P19 y P20, de
`reproducciones/`.
