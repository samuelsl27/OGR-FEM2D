# Spec 042 — Juntas, XFEM, leyes y modelo

> **Hecha el 2027-01-02** (v0.0.213 a v0.0.217, una versión por parte). **D1–D35, revisadas el mismo día contra sus
> fuentes por encargo de la propietaria**: el resultado, una a una, en `docs/changelog/CHANGELOG_v0.0.218.md`, que corrige
> D26 (con la 042-01) y D30. Lo que deja abierto: de [042-02](../../pendientes.md#p-042-02) a
> [042-05](../../pendientes.md#p-042-05) (la 042-06, sobre la apertura de un `.ogr` de D2, resuelta en la v0.0.219).
>
> **Abierta y adaptada el 2027-01-02** sobre la v0.0.212, por encargo de la propietaria («evalúa el código existente y
> adapta la spec en función del estado actual del código, así como de la bibliografía y la documentación existente.
> Redacta el plan, las tareas y empieza con las tareas hasta completar la spec»). Las decisiones D1–D35 y las dudas se
> han tomado en la sesión, sin su OK una a una, **y quedan para su revisión**: lo que cambia respecto al borrador está
> en «Revisión del 2027-01-02», que manda sobre lo de abajo donde no coincidan.
>
> **Nota (2027-01-01)**: la 040 ya hizo REP-27 (v0.0.205: insertar y borrar fases con pilotes e interfaces; D7 y T2 de aquí quedan hechas) y
> las unidades de la variación con la profundidad (REP-10).

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**, de
> `spec/analisis-reproduccion-2026-12-29.md`:
> N4 (XFM-15) en REP-14 y D6, lo que bloquea al traductor en juntas y modelo (N12) en su apartado; núcleo, ruta y
> versiones al día.
>
> Recoge **31 entradas** de `spec/pendientes.md`:
> - las 24 de su tabla en `spec/plan-de-cierre.md`, §1: [003-08](../../pendientes.md#p-003-08),
>   [004-06](../../pendientes.md#p-004-06), [006-01](../../pendientes.md#p-006-01),
>   [006-05](../../pendientes.md#p-006-05), [008-04](../../pendientes.md#p-008-04),
>   [012-07](../../pendientes.md#p-012-07), [015-03](../../pendientes.md#p-015-03),
>   [016-06](../../pendientes.md#p-016-06), [020-07](../../pendientes.md#p-020-07),
>   [020-10](../../pendientes.md#p-020-10), [021-06](../../pendientes.md#p-021-06),
>   [022-03](../../pendientes.md#p-022-03), [022-08](../../pendientes.md#p-022-08),
>   [023-01](../../pendientes.md#p-023-01), [024-07](../../pendientes.md#p-024-07),
>   [028-01](../../pendientes.md#p-028-01), [028-09](../../pendientes.md#p-028-09),
>   [031-05](../../pendientes.md#p-031-05), [031-10](../../pendientes.md#p-031-10),
>   [031-11](../../pendientes.md#p-031-11), [036-08](../../pendientes.md#p-036-08),
>   [036-09](../../pendientes.md#p-036-09), [036-10](../../pendientes.md#p-036-10) y
>   [037-08](../../pendientes.md#p-037-08);
> - siete de la reproducción de los ejemplos del programa de referencia
>   (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio; su `00_NECESIDADES.md`):
>   [REP-11](../../pendientes.md#p-rep-11), [REP-12](../../pendientes.md#p-rep-12),
>   [REP-13](../../pendientes.md#p-rep-13),
>   [REP-14](../../pendientes.md#p-rep-14), [REP-26](../../pendientes.md#p-rep-26),
>   [REP-27](../../pendientes.md#p-rep-27) y [REP-28](../../pendientes.md#p-rep-28).
>
> Las cuatro que la reproducción asocia a casos suyos (037-08, 021-06, 020-07 y 022-03) ya estaban en la tabla.
> En «Dudas abiertas», para la propietaria: [REP-30](../../pendientes.md#p-rep-30) y el material propio de los
> elementos infinitos, que la reproducción pone bajo [016-07](../../pendientes.md#p-016-07) y
> [016-11](../../pendientes.md#p-016-11).
>
> **Es demasiado grande para una sesión.** Una sola carpeta, cinco partes por tema y tres sesiones (D1). Lo
> primero es lo que da un resultado equivocado sin avisar: las restricciones por defecto (REP-11).

## Revisión del 2027-01-02

Contrastado con el código de la v0.0.212 y el núcleo v0.2.42, leyéndolo, midiendo y con las fuentes delante (T1).

### Lo que ya no es como decía el borrador

- **REP-27 (D7, RF-6) está hecha** en la 040 (v0.0.205, su D17). Aquí solo se marca.
- **031-11 (D22) está hecha**: el SSR con una junta XFEM tiene su test desde la v0.0.191
  (`test_xfem_slivers_v0191`), contra la solución del bloque que desliza, que es más que la identidad pedida.
- **La junta abierta (spec 053, v0.0.196)** ya lleva su abertura en el estado: Bandis (D16) se escribe sobre ella.
- **El archivo está en la versión 36** (la 041): esta spec lo pasa a la **37**.
- **Las versiones van de la v0.0.213 en adelante**, una por parte.
- **El núcleo es la v0.2.42**: `DiscreteFunction` y `UndrainedDistanceToSlope` siguen ahí.

### Lo que salió de medir y de leer (T1)

| Qué | Lo que se encontró |
|---|---|
| D2, el contorno | Griffiths y Lane (1999), pág. 391: rodillos verticales en el lateral y base fija del todo. Es la regla de D2 |
| D2, el menú | *External Default…* **falla** en un modelo con el defecto infinito: busca `infinite` en una lista que no lo tiene. Se corrige aquí |
| D16 | Bandis, por Jaeger, Cook y Zimmerman (2007), pág. 370, ecs. 12.18–12.20: σ = κ₀δ/(1 − δ/δm), κn = κ₀/(1 − δ/δm)². κ₀ es la rigidez con tensión baja, y δm, el cierre máximo. Es para juntas encajadas |
| D17 | Con la junta sin tracción y el terreno en equilibrio con su agua, la pared no se mueve, la junta se abre y el anillo lleva justo p: **N = p·r, sin depender del terreno**. Si la junta aguanta tracción, N es menor |
| D19 | SLP-99 no falló por FEM2D: el script de la reproducción no traduce bulones. El modelo publicado trae los datos que el manual no da (E = 10⁶ psf, ν = 0.4, clavos de 0.0625 ft cada 5 ft). Su propio programa da hoy 1.03 con ese modelo, no el 0.98 del manual |
| D29 | Potts y Zdravković (1999), tabla 9.3, pág. 263: la solución de su §9.7.2 lleva **G/p0′ = 100**, con p0′ el tamaño de la superficie, que crece al endurecer. La solución cerrada está en su apéndice VII.2 |
| D30 | Duncan et al. (1980), ec. 12: φ = φ₀ − Δφ log₁₀(σ3/pa), para suelos sin cohesión y dentro de las presiones ensayadas. De un módulo volumétrico en rotura no dice nada |
| D31 | Hoek y Martin (2014) **sí dan una regla**: σc/abs(σt) = 8.62 + 0.7 mi (fig. 10, pág. 292, roca intacta, r² = 0.96), y rotura a tracción cuando σ3 = σt (pág. 291). Con mi > 25 la corrección no se nota |
| La opción PWP | El programa de referencia la describe como la presión de agua calculada por cualquier método, normal a la junta. **Es lo que FEM2D ya pone siempre** (036, D2). Lo que allí se puede apagar, aquí no: no es un hueco |

### Las decisiones que cambian

- **D1**: las cinco partes en una sesión y una carpeta: A (v0.0.213), B (v0.0.214), C (v0.0.215), D (v0.0.216) y E con
  el cierre (v0.0.217).
- **D2**: el valor nuevo es `sides_base`. Nacen con él los modelos que crea el programa (`project_new`, la ventana y
  la apertura de un DXF). La clase `Model` sigue con `xy`. **Con un campo constante que no es nulo fija todo el contorno
  en x e y**: es una caja cortada a profundidad, sin superficie del terreno, y una cara libre la descarga. Lo cazó el
  primer tutorial (Kirsch) al rehacerlo.
- **D5**: abrir un extremo exige una cara libre a los dos lados de la junta; sobre el resto de contornos, cerrado.
- **D7 y D22**: hechas antes; fuera de las tareas.
- **D16**: la hipérbola se corta en el 99.9 % de δm y sigue recta con su tangente: más allá la tensión no está
  definida, y una iteración puede pasarse. A tracción, recta con κ₀.
- **D30**: con cohesión, la regla del modelo rechaza φ variable: la fuente la da sin ella. El módulo volumétrico en
  rotura sigue cerrado: no hay fuente.
- **D31**: se hace, como un corte a tracción dado por el usuario en la propiedad de Hoek-Brown. La ayuda da la regla de
  Hoek y Martin; el programa no la aplica sola. Va en Python, sin tocar `rust/`: sin corte, la ley es la de hoy.
- **D32**: la tabla y la distancia al talud, para E y c, como las variaciones de hoy.
- **D26**: solo una junta **con resistencia** lleva el exceso de agua y trabaja en efectivas. Una elástica sigue en
  tensiones totales: llevarlo cambia el cierre instantáneo del caso 094, ya validado, y eso lo decide la propietaria
  ([042-01](../../pendientes.md#p-042-01)).
- **REP-30 entra en la parte A**: el campo es el peso de la columna, y no usa la deformación plana.

### Las dudas, resueltas en la sesión

- *REP-30*: se hace. *El módulo volumétrico de Duncan-Chang*: cerrado. *Cómo se parte la spec*: una carpeta. *La opción
  PWP*: no es un hueco.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Este apartado es de la v0.0.178, con el
núcleo v0.2.26. Desde la v0.0.181, FEM2D y OGR Slip2D fijan los dos `ogr-core` **v0.2.36**; entre medias solo han
entrado la v0.0.180 (Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (el núcleo). Lo que se apoya en el
núcleo (`DiscreteFunction`, `UndrainedDistanceToSlope` y `UndrainedDepthFromDatum` de D32) queda **a revisar al
abrir**, y el resto se vuelve a mirar entonces.

**El modelo: restricciones, juntas y fases**

- **El contorno externo, fijo en X e Y por defecto** (REP-11). Es `Model.default_restraint = XY`
  (`model/model.py`), aplicado en `model/conditions.py::stage_conditions` a todo tramo del externo que ninguna
  condición cubre. Lo decidió la spec 004 (D16) por lo observado en el programa de referencia.
  - El defecto sale en el informe (`report/info.py`, «restricción por defecto») y en el lienzo (`gui/canvas/
    marks.py`), pero **ningún resultado avisa de que la superficie del terreno está fija**.
  - La reproducción lo midió en SLP-68: con todo fijo, el SSR da F = 20.5 sin sismo; con la superficie libre,
    2.66. Con kh = 0.413, 2.21 sin aviso. En SLP-36 se vio otra vez (hallazgo I-69).
  - **Ya existe la regla que se pide**, pero solo al abrir un `.ogr` de OGR Slip2D
    (`model/import_slip2d.py`, spec 004, D16): los tramos verticales en la x mínima y la máxima y los
    horizontales en la y mínima quedan con el defecto, y el resto, la superficie, con una condición `free`.
    Allí los laterales van fijos en X e Y.
  - El archivo guarda `default_restraint` siempre (es una clave obligatoria de `model/ogr_file.py`): cambiar el
    defecto de un modelo nuevo no cambia ningún archivo guardado.
- **Un desplazamiento impuesto en una sola componente** (REP-13) sustituye solo la restricción de esa componente
  en sus nudos (`conditions.py`, paso 4 del módulo). La otra sigue con lo que diga el tramo, también el defecto.
  El diálogo (`gui/dialogs/loads.py`) rotula la casilla vacía «(not imposed)», y eso hizo pensar en JNT-23 que
  uy quedaba libre (I-62). **El código hace lo que documenta; lo que engaña es el rótulo.**
- **Los extremos de una junta, cerrados por defecto** (REP-12): `Joint.open_start = open_end = False`
  (`model/model.py`), como el programa de referencia (spec 015, D3). Un extremo cerrado une las dos caras en ese
  nudo (`mesh/joints.py`). Las juntas de una red, igual (`JointNetwork.open_ends`).
  - El valor de cada extremo **ya sale con el resultado** («lo que decide el programa»,
    `model/translate.py`, `fem.deciding.joint_ends`): la regla 12 se cumple. Lo que sorprende es el defecto.
  - En JNT-23 (dos bloques rígidos y una junta de lado a lado), la carga pasó por las dos esquinas: σn = 0.6 kPa
    en vez de 3000 (I-61).
- **REP-14 no parece un fallo del motor.**
  - La comprobación de los movimientos libres (`engine/analysis.py`, `free_motions` e
    `InsufficientRestraintError`) une las piezas a través de las juntas, conformes y XFEM (`_joint_links`).
  - El modelo de la reproducción (`VER-XFM-15/fem2d/VER-XFM-15_columna.ogrfem2d`, leído) tiene solo condiciones
    `y` en los laterales y la base, y la cabeza libre. Sin nada que fije x, **el modelo entero** se puede
    trasladar en x, con junta o sin ella.
  - Lo que confunde es el mensaje: `results/calculate.py` añade «the piece is the region of the assignment at
    …» también cuando la pieza es el modelo entero (`whole`). Con una sola región parece que la junta separa una
    pieza.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* **El caso de FEM2D se montó con otros
    datos (N4)**, de `VER-XFM-15…/comparacion.md`:
    - Se montó con la E del manual, 100 000 kPa (ν = 0,4). El modelo que se distribuye lleva **E = 2,5·10⁷ kPa y
      ν = 0,25**.
    - Con esos datos, el programa de referencia desliza con c = 100 kPa y reproduce su manual: a la cabeza llega
      un 8 % de la velocidad de la base (|vx| 0,292 en la base y 0,0232 m/s en la cabeza).
    - En FEM2D, con E = 100 000 kPa, la junta de c = 100 kPa no desliza (la cabeza recibe todo).
    - **FEM2D no se ha repetido con los datos del modelo**: eso es REP-36, de la 052 (y la 038, D26, para el
      deslizamiento).
    - Lo que esta spec mira (T1.a) es la fase estática y el mensaje; los datos no cambian la restricción, así que
      N4 no mueve D6. Pero si T1.a calcula el modelo, que sea con la E y la ν del modelo distribuido.
    - Aparte, y ya en la comparación: con E = 100 000 kPa la fase dinámica no termina con c = 5 kPa, ni con c =
      10 kPa y ks = 10⁷ (spec 038, robustez del motor).
- **Insertar o borrar una fase con una interfaz o un pilote se rechaza** (REP-27, I-44).
  `model/stages.py::_each_stage_table` amplía las tablas por fase de asignaciones, condiciones, cargas,
  materiales, revestimientos, bulones, juntas, redes, flujo, dinámico y térmico, **pero no las de `interfaces`
  (`installed`) ni las de `piles` (`installed`, `head_loads`)**. La validación (`model.py`, «needs one flag per
  stage») rechaza entonces el modelo. Le pasa también a la interfaz, aunque la reproducción solo lo vio con el
  pilote. Es un fallo de la spec 016, cerrada.
- **La masa sin peso ya la calcula el motor** (REP-28): `model/translate.py::_materials` da al motor la inercia
  de un material cuyo peso no actúa (`inertia`, spec 028, D6). Lo que la impide es el diálogo:
  `gui/dialogs/materials.py::_show_weight` desactiva «Unit weight» si la carga inicial no lleva el peso (I-55).

**La geometría y la malla**

- **Un tramo en común entre dos contornos** se rechaza (`model/cuts.py::cut`, regla `overlap`: «run along each
  other without being the same side»; 006-05). `_same_side` exige los mismos dos extremos. Es lo que rechazó en
  EJ-EXC-01 la interfaz de la pantalla dibujada sobre la línea de fase (I-82, la mitad de REP-26): la línea de
  fase tiene vértices en cada contacto y la interfaz no.
- **Un punto sobre la cuerda de un arco** (004-06): `model/regions.py::region_of` lo rechaza como si cayera
  sobre el contorno.
- **No hay contorno externo automático** (006-01): se dibuja a mano.
- **La malla mapeada** (`mesh/mapped.py`, Z&T §9.12) reparte cada segmento en partes iguales (o ángulos iguales
  en un arco). No hay razón de crecimiento por segmento (021-06, I-15).
  - **La progresión geométrica ya está programada** en `engine/mesh_radial.py::graded_radii`, de la malla
    radial de verificación (`mesh/radial.py`, spec 003, RF-8), que no se ofrece en el modelo.
  - Las ventanas con la malla mapeada y el círculo de cuatro arcos siguen rechazados.
- **Las dos mutaciones sin test** (003-08, 012-07):
  - `mesh/pslg.py::interior_point` con los casquetes de los vacíos;
  - el cambio de los ids de `materials` por su lugar en `model/fingerprint.py::_by_place`.

**Juntas y sostenimiento**

- **Los muelles solo existen en una fase dinámica**: `engine/dynamic.py::NodeElement` (muelle, amortiguador y masa
  por componente en un nudo, spec 028, D13), montados por `model/dynamic.py` (037-08). En una fase estática no
  hay muelles.
  - La reproducción (EJ-EXC-01) tuvo que poner los puntales y forjados como interfaces estructurales.
  - Dos diferencias con el programa de referencia: no se puede retirar el puntal 1 en la fase 5 (I-81), y sus
    muelles actúan sobre el desplazamiento total, no sobre el que hay desde que se instalan.
- **La interfaz estructural y el pilote no se retiran** (spec 016, D9, tomado de la documentación del programa de
  referencia; `model.py`: «is installed from one stage to the last: it is not taken out»). Esa es la otra mitad
  de REP-26.
- **Barton-Bandis** existe como resistencia de la junta, con kn constante (015-03). Las juntas solo están en la
  referencia en Python (015, D13), **no en Rust**: lo que el plan de cierre condicionaba a que fuera «barato en
  Rust» no toca `rust/`.
- **La presión del agua en una junta con una cara de revestimiento** la pone el motor desde la 036 (D2):
  `engine/analysis.py::joint_pressures` toma la presión del terreno, y la de la media de las dos caras donde no
  es continua. Falta el test y el caso (016-06).
- **Los bulones** entran en una fase dinámica por el mismo camino del `solve_stage`, pero ningún test lo prueba
  (028-01). Las juntas en el dinámico ya las cubre el caso 093.
- **Las historias del dinámico** son de puntos (u, v, a, σ, ε), no de los esfuerzos de las vigas (028-09).
- **El banco de ensayos** (`engine/laboratory.py`) hace el cortante libre (025) y el volumen constante. No hace
  el corte directo de una junta, que el caso 032 hace fuera del banco (022-08).
- **Los clavos en el SSR** (020-10): el bulón con interfaz de la 014 existe. SLP-99 no se ha calculado: la
  reproducción lo tradujo y dio error.

**XFEM**

- **Negativas de hoy, con su regla**:
  - con cuadriláteros (`model.py`, «XFEM joints need triangles», 031-05);
  - con el análisis probabilístico (`model.py`, 031-10);
  - con elementos infinitos (`engine/model.py`, «out of spec 031 (D1)», 031-10);
  - con deformación térmica (`engine/model.py::_xfem_stage_problems`, «out of spec 036 (D7)», 036-10);
  - con un contorno dinámico sobre el lado de un elemento cortado (la misma función, «(D6)», 036-09);
  - una junta plástica, conforme o XFEM, junto a un elemento acoplado (`engine/model.py`, regla
    `joint_coupled`, 036-08).
- **Los cuadriláteros no admiten ninguna junta**: `model.py::_quadrilateral_problems` (spec 021, D12) rechaza
  con Q4 y Q8 las juntas, las interfaces, los pilotes, los bulones, los revestimientos, el flujo y la
  consolidación. XFEM con cuadriláteros sería la única junta sobre ellos.
- **El SSR con juntas XFEM** pasa por `strength_reduction.trial_model`, sin test propio (031-11).
- 036-12, la anomalía térmico-XFEM, se corrigió en la v0.0.173: 036-10 ya no depende de ella.

**Leyes**

- **Hoek-Brown**: la tracción es la del criterio, σt = s σci / mb (008-04).
- **Duncan-Chang** (`engine/reference/duncan_chang.py`): en rotura, E = E_f; con ν constante, el módulo
  volumétrico cae con E. Con la forma E–B, B queda entre E/3 y 17 E (Duncan et al. 1980, pág. 18): también cae.
  φ es constante (022-03).
- **Cam-Clay modificado** (`engine/reference/cam_clay.py`, Potts y Zdravković 1999) con G constante o ν
  constante. No tiene G = g p0′ (023-01).
- **La probeta con las dos direcciones en deformación** (024-07): fallaba con «zero-size array». La v0.0.138
  corrigió justo eso en `factorise_tangent`, una fase sin grados libres. Falta el test que lo diga.
- **Las propiedades que varían con la profundidad** (`model/variations.py`): E y c, desde una cota o desde la
  cima del estrato, con la ley lineal del núcleo (`UndrainedDepthFromDatum`). El núcleo tiene también
  `DiscreteFunction` y `UndrainedDistanceToSlope` (`ogr_core.materials.builtin_models`), sin usar aquí (020-07).
  - **SLP-46 no pide nada nuevo de 020-07**: su cu = 300 + cz·z es la variación lineal que ya hay, y el modelo
    hecho a mano la usó.
  - Lo que «pierde el traductor» es del script de la reproducción (`_scripts/fea_a_fem2d.py`, que solo traduce
    la variación de E), fuera de este repositorio. Las unidades de esa variación son REP-10, de la 040.

### Lo que el traductor deja aproximado en juntas y modelo

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* El traductor de modelos de la reproducción
(`_scripts/fea_a_fem2d.py`, fuera del repositorio; el recuento, en `_scripts/fea_a_fem2d_avisos.md`) deja como
aproximados estos cuatro grupos (N12 del análisis). Ninguno bloquea la traducción. Leído el código de `ogr_fem2d`
(v0.0.182), sin calcular nada:

- **Los extremos de las juntas**: 42 modelos. El traductor los abre donde tocan el contorno exterior y los cierra
  dentro, sin traducir la «condición de extremo» del programa de referencia. **Hueco solo del traductor.**
  - FEM2D tiene los dos extremos de cada junta (`Joint.open_start`, `open_end`, `model/model.py:1186-1187`).
  - Abrir un extremo dentro de un material no cambia nada (un solo sector), y por eso es un error
    (`mesh/joints.py:23-27` y `183-185`; 015, D3). Que el traductor no lo abra ahí no aproxima nada.
  - Lo que sí pierde es un extremo sobre un contorno libre interior, una excavación o un hueco: FEM2D lo abriría
    (`mesh/joints.py:14-15`) y el traductor lo deja cerrado. Con D5, una junta creada con `add_joint` nacería
    abierta ahí.
  - 13 modelos de geotextiles llevan el mismo aviso para las juntas de sus caras.
- **La presión del agua en la junta** (la opción PWP de la junta del programa de referencia): 4 modelos. **Por
  aclarar en T1**: lo que FEM2D hace está claro, y lo que esa opción significa, no.
  - FEM2D lleva siempre a la junta la presión del terreno, o la media de sus dos caras donde no es continua
    (`engine/analysis.py:621-628`, `joint_pressures`; 036, D2). No hay interruptor por junta.
  - El traductor avisa cuando la opción está puesta. No se sabe si en el programa de referencia significa lo mismo
    que FEM2D ya hace, u otra presión.
- **Los desplazamientos o restricciones por fase**: 17 modelos, y 10 más en los que cambian las restricciones de
  una fase a otra. El traductor usa los de una sola fase en todas. **Hueco solo del traductor.**
  - FEM2D los tiene por fase: `Condition` lleva `active` (restricción) y `factors` (desplazamiento impuesto) por
    fase (`model/model.py:888-905`).
- **Los revestimientos**: 16 modelos. El traductor supone qué es cada cifra de las propiedades del revestimiento y
  no traduce su peso. **Hueco solo del traductor.**
  - FEM2D tiene el peso de cada componente (`LinerComponent.unit_weight`, `model/model.py:963`).
  - El revestimiento va sobre un tramo (`Liner.span`, `model/model.py:992-1000`). Por eso un modelo con una viga
    sobre una línea que no es tramo de ningún contorno queda sin traducir (1 modelo); habría que dibujar ese tramo.

Ninguno pide nada nuevo a esta spec. D5 ya cubre los extremos sobre un contorno libre interior. Agrupar los modelos
sin traducir por la función de FEM2D que los bloquea es REP-38, de la 052.

### Las fuentes

En `Referencias/Bibliografia` (índice en `00_LEEME.md`):

- **Potts y Zdravković (1999)**: G = g p0′, ec. (7.51), (VII.20) y §7.10.3, págs. 172–173 y 189–190; la solución
  de la §9.7.2, q = 390.1 kPa y εv = 5.18 % a εa = 20 % (tabla 9.3), págs. 263 y 290. Citadas así por la spec
  023; **por leer en T1** lo de G = g p0′.
- **Duncan et al. (1980)**, págs. 30–31: φ0 y Δφ, localizados y no usados (022, D33). **Por leer en T1.**
- **Hoek y Martin (2014)**: conseguido el 2026-12-03, sin leer. **Por leer en T1** (008-04).
- **Jaeger, Cook y Zimmerman (2007)**, ecs. 12.18–12.20: la rigidez normal de Bandis (015-03). **Por leer en T1.**
  Bandis, Lumsden y Barton (1983), el original, **no está**.
- **de Borst (2017)**, leído en la 036: la fuerza ∫B_dᵀ(t_d − p n) dΓ (ecs. 39, 47–48) y la media de p⁻ y p⁺
  como hipótesis más simple (pág. 13).
- **Jaeger, Cook y Zimmerman (2007)**, ecs. 8.78–8.81 (Lamé), ya usadas: el anillo con presión exterior de 016-06.
- **Griffiths y Lane (1999)**, leído entero: por comprobar en T1 qué contorno usan en sus taludes (D2).
- **Zienkiewicz y Taylor (2000)**, §9.12: la malla mapeada.
- Sin fuente, porque no la necesitan: la regla de los lados y la base (D2), el muelle (D14), la progresión
  geométrica (D11) y las identidades de la parte D.

### Decisiones

**Alcance y orden**

- **D1. Las 31 entradas, en cinco partes**, por este orden:
  - **A, el modelo que engaña o se rompe**: REP-11, REP-13, REP-12, REP-14, REP-27 y REP-28 (D2–D8);
  - **B, la geometría y la malla**: 006-05 con la mitad de REP-26 (I-82), 004-06, 006-01, 021-06, 003-08 y
    012-07 (D9–D13);
  - **C, juntas y sostenimiento**: 037-08 con la otra mitad de REP-26 (I-81), 015-03, 016-06, 020-10, 022-08,
    028-01 y 028-09 (D14–D21);
  - **D, XFEM**: 031-11, 031-10, 036-10, 036-09, 036-08 y 031-05 (D22–D27);
  - **E, leyes**: 024-07, 023-01, 022-03, 008-04 y 020-07 (D28–D32).
  - **Tres sesiones**: A y B (el modelo), C y E (juntas, sostenimiento y leyes), D (XFEM). Una carpeta, con la
    versión de cada parte. *Alternativa*: partirla en dos specs, 042 (A, B) y una nueva para C, D y E.
  - **REP-27 puede ir antes**, en una versión puntual que cite su identificador (AGENTS.md: un fallo de una spec
    cerrada). Recomiendo eso: es una línea y un test, y hoy impide añadir fases.

**A — El modelo que engaña o se rompe**

- **D2. Un defecto nuevo del externo, «laterales y base»** (REP-11):
  - **base fija en X e Y**: los tramos horizontales en la y mínima;
  - **laterales fijos en X**: los tramos verticales en la x mínima y en la máxima;
  - **el resto libre**: la superficie.
  - Se calcula de la geometría en cada fase, con la regla de `import_slip2d.py`, que pasa a un sitio común.
  - Es un valor más de `default_restraint`, guardado y dibujado como los demás (regla 12). **Un modelo nuevo nace
    con él**, en la interfaz y en `project_new`. Los archivos guardados no cambian.
  - La clase `Model` sigue con `XY` por defecto: así no cambia ningún test que la construya ni ningún caso
    (regla 9).
  - La apertura de un `.ogr` de Slip2D sigue como está (laterales en X e Y, spec 004, D16).
  - *Alternativa*: laterales también en X e Y, como la apertura de Slip2D. *Otra*: cambiar el defecto de la
    clase y revisar los tests.
- **D3. Un aviso en el SSR con la superficie fija** (REP-11, regla 12):
  - si una fase de SSR tiene fijo en alguna componente un tramo del externo que la regla de D2 llama superficie,
    el factor sale con la nota «superficie fija» y sus tramos;
  - vale con cualquier defecto o condición explícita;
  - **un aviso, no un rechazo**: hay modelos en que se quiere así.
- **D4. Lo impuesto en una componente no libera la otra** (REP-13): la semántica no cambia (cambiarla movería
  casos). Cambian:
  - el rótulo de la casilla vacía: «(not imposed: the restraint of the segment holds)»;
  - una línea en «lo que decide el programa» cuando una componente no impuesta queda fija por el defecto.
  - Con D2, la cara de arriba de JNT-23 ya nace libre.
  - *Alternativa*: que «no impuesto» libere esa componente.
- **D5. Los extremos de una junta que llegan a un contorno libre nacen abiertos** (REP-12): el externo, una
  excavación o un hueco.
  - Lo hacen `add_joint` y `add_joint_network` al crearla. Dentro de un material sigue cerrado (abierto ahí es un
    error, 015, D3).
  - Los archivos guardados no cambian; la línea de «lo que decide el programa» ya lo dice.
  - Con un extremo cerrado sobre un contorno libre (porque el usuario lo cerró), una nota en el resumen de la
    fase.
  - *Alternativa*: dejar el defecto cerrado, como el programa de referencia, y dar solo la nota.
- **D6. REP-14 se cierra como «no es un fallo»**, si T1 lo confirma: con la base fija en X, la fase estática de
  XFM-15 se calcula.
  - Se corrige el mensaje de `results/calculate.py`: con `whole`, «the model is free to move: …», sin «the
    piece is the region …».
  - Si T1 enseña que una junta sí parte la comprobación, se para y se reporta (regla 6).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* N4 no cambia D6: es de los datos del
    material (E = 2,5·10⁷ kPa y ν = 0,25 en el modelo distribuido, no 100 000 kPa), no de las restricciones. T1.a
    usa esos datos si calcula la fase; la comparación del deslizamiento es REP-36 (052).
- **D7. REP-27**: `_each_stage_table` amplía también `interfaces.installed`, `piles.installed` y
  `piles.head_loads`.
  - El test recorre todas las tablas por fase del modelo con un elemento de cada tipo: insertar y borrar una
    fase no añade ningún problema. Así no se olvida la siguiente tabla que se añada.
  - Una fase nueva copia la anterior, como el resto (004, D10).
- **D8. La masa sin peso, en el diálogo** (REP-28):
  - en un modelo con una fase dinámica, «Unit weight» sigue activo aunque la carga inicial no lleve el peso, con
    el rótulo «Unit weight (gives mass only)»;
  - sin fase dinámica, como hoy.
  - **Regla 7**: un test enseña que ese peso cambia el periodo de una columna sin cambiar su asiento estático.
  - Es sobre todo de la interfaz: podría ir a la 040. Queda aquí porque es una línea y su test.

**B — La geometría y la malla**

- **D9. Un tramo en común entre dos contornos se resuelve** (006-05, I-82):
  - `cut` pone en cada uno los vértices del otro que caen en el tramo común, y el tramo queda como lados
    compartidos;
  - un lado con divisiones forzadas que haría falta partir sigue siendo un error que lo nombra.
  - Así una interfaz o una junta sobre una línea de fase o un contorno de material se dibuja de una vez (EJ-EXC-01).
  - Sobre el contorno exterior sigue el error de la 015 (D3).
- **D10. El punto sobre la cuerda de un arco** (004-06) cuenta en el casquete del lado del arco, el arreglo
  propuesto. Test con la asignación original del caso 007.
- **D11. La razón de crecimiento por segmento** (021-06):
  - con las divisiones forzadas de un segmento, una razón r opcional (r = 1, iguales: lo de hoy);
  - las longitudes, en progresión geométrica como `graded_radii`;
  - vale en la malla graduada y en la mapeada; en la mapeada, los lados opuestos pueden llevar razones
    distintas (la interpolación de Z&T, ec. 9.49, las respeta);
  - las ventanas y el círculo de cuatro arcos siguen rechazados, y la ayuda dice cómo se rodean (núcleo
    cuadrado y cuatro bloques).
  - **Regla 7**: un test enseña que r cambia los nudos; **regla 1**: la suma de las partes es el segmento y su
    razón es r.
- **D12. El contorno externo automático** (006-01), como ayuda opcional:
  - un rectángulo alrededor de los contornos dibujados, con los márgenes que dé el usuario;
  - **sin margen por defecto**: el tamaño no tiene fuente, y un número inventado cambiaría el resultado;
  - el diálogo lo dice.
  - *Alternativa*: márgenes por defecto en múltiplos del tamaño del modelo, dichos junto al resultado.
- **D13. Las dos mutaciones** (003-08, 012-07):
  - un test que renombre un material de una tabla y mate la de `_by_place`;
  - para la de `pslg`, una geometría con un vacío cuyo punto candidato caiga en un casquete; si no existe,
    se documenta como equivalente.
  - *Nota*: son tests sin función nueva; podrían ir a la 043.

**C — Juntas y sostenimiento**

- **D14. Muelles estáticos en los vértices** (037-08), sobre `NodeElement`:
  - kx y ky (kN/m por metro), por fase: se instalan y **se retiran**;
  - actúan **sobre el desplazamiento desde su instalación**, como un revestimiento que entra sin tensión.
    *Alternativa*: sobre el total, como el programa de referencia (EJ-EXC-01).
  - En el dinámico siguen los de la 028; uno estático en una fase dinámica entra como su muelle.
  - Del resto de 037-08: las juntas con agua ya las hizo la 036 (D2); los «tipos de carga y de restricción
    nuevos» no nombran ninguno, y se cierran salvo que la propietaria nombre uno.
- **D15. La interfaz sigue sin retirarse** (la otra mitad de REP-26, I-81): el puntal que se retira es un muelle
  (D14).
  - *Alternativa*: «Taken out in» también para las interfaces. Pediría decidir qué pasa con las caras de sus
    juntas al quitarla, y no hay fuente.
- **D16. La rigidez normal de Bandis** (015-03): kn(σn) hiperbólica, de JCZ ecs. 12.18–12.20 (T1), en la ley de
  la junta de Python, con su test en un punto (regla 8) y en el banco (D18).
  - El plan de cierre la condicionaba al coste en Rust, y las juntas no están en Rust.
  - Ningún caso la pide. *Alternativa*: cerrarla.
- **D17. La presión del agua en una interfaz** (016-06):
  - un test y un caso deducido: un revestimiento circular con presión de agua exterior uniforme p;
  - el axil del anillo, N = p r, y su comprobación con Lamé (JCZ 8.78–8.81) en el límite de pared delgada;
  - **por deducir en T1**.
- **D18. El corte directo de una junta en el banco** (022-08):
  - la identidad con el caso 032, que hoy lo hace fuera;
  - el ensayo no drenado con u y guardar los ensayos en el proyecto se cierran (ningún caso los pide).
  - *Nota*: podría ir a la 043.
- **D19. Los clavos en el SSR** (020-10): un caso SSR con el bulón con interfaz de la 014, como **comparación**
  con OGR Slip2D (SLP-99). Antes, T1 dice por qué falló la traducción de la reproducción.
- **D20. Un test de una fase dinámica con bulones** (028-01): una carga lenta da lo mismo que la estática, como
  `test_a_slow_load_is_the_static_one`.
- **D21. Historias de los esfuerzos de las vigas** (028-09): N, V y M en un punto de un revestimiento, con el
  registro de las historias de puntos. Es del resultado: podría ir a la 040.

**D — XFEM**

Todas por identidad: una junta XFEM cerrada (de rigidez alta y sin rotura) da lo mismo que el modelo sin junta,
y una que desliza, lo mismo que la junta conforme sobre la misma línea.

- **D22. El SSR con XFEM** (031-11): test del factor con la junta XFEM y con la misma junta conforme en la misma
  geometría; deben coincidir dentro de la tolerancia de la búsqueda.
- **D23. XFEM con elementos infinitos** (031-10): se levanta la negativa, con la identidad. **El probabilístico
  con XFEM se cierra**: sus puntos varían de elemento a elemento.
- **D24. XFEM con deformación térmica** (036-10): se levanta la negativa; la expansión libre con la junta cerrada
  es la de sin junta.
- **D25. Los contornos dinámicos sobre el lado de un elemento cortado** (036-09): un reparto por partes como
  `_cut_edge_forces`; la identidad con la junta cerrada.
- **D26. La junta plástica junto a un elemento acoplado** (036-08):
  - la ley actúa sobre la tracción efectiva t_d (de Borst 2017, ec. 31: σ⁺·n = t_d − p n), con p la media de
    las presiones de sus caras (pág. 13) y la fuerza de las ecs. 47–48; el signo, con el convenio del motor
    (regla 10), en T1;
  - se levanta `joint_coupled`;
  - un caso propio sencillo antes de VER-XFM-13: un bloque que desliza sobre una junta con presión de poro
    impuesta, τ = c + (σn − p) tan φ (por deducir en T1).
- **D27. XFEM con cuadriláteros se cierra** (031-05): los cuadriláteros no admiten ninguna junta (021, D12). Sería
  la única, sin caso que lo pida.
  - El plan de cierre lo aceptaba «solo si se quiere coherencia con la 021», y la coherencia es no hacerlo.

**E — Leyes**

- **D28. La probeta a volumen constante** (024-07): un test en el banco con las dos direcciones en deformación.
  Si pasa, la v0.0.138 lo resolvió y se cierra; si no, se para y se reporta.
- **D29. G = g p0′ en Cam-Clay** (023-01), la tercera opción de Potts y Zdravković:
  - la §9.7.2 pasa de comparación a **validación** (su solución cerrada usa G = g p0′);
  - el original y M(θ) se cierran: no está Peric (2006).
- **D30. φ variable con σ3 en Duncan-Chang** (022-03), de Duncan et al. (1980), págs. 30–31 (T1):
  - test en un punto contra la fórmula (regla 8);
  - opción con φ0 y Δφ; Δφ = 0 por defecto, que es lo de hoy.
  - **El módulo volumétrico en rotura**: el plan de cierre lo cerraba sin fuente, y **ahora STR-15 lo pide**
    (comparación; la zapata se hunde a q = 2.5 por el ν constante). Sin fuente no se inventa: sigue cerrado salvo
    que T1 la encuentre (Potts y Zdravković, §5.7.4, ya leída, critica el ν constante). Pregunta para la
    propietaria.
- **D31. El corte a tracción de Hoek-Brown** (008-04): se lee Hoek y Martin (2014) en T1. Si da una regla
  explícita, una opción con su caso y su línea junto al resultado (regla 12). Si no, se cierra.
- **D32. Las variaciones del núcleo** (020-07):
  - `DiscreteFunction` (una tabla de valores por profundidad) y `UndrainedDistanceToSlope` (RF-6 de la 020),
    con un caso sintético;
  - la identidad: una tabla de dos puntos da la ley lineal de hoy;
  - φ, la residual y Hoek-Brown variables, y E variable con la consolidación, se cierran.
  - SLP-46 no lo pide (arriba). *Alternativa*: cerrar 020-07 entera, ya que ningún caso lo pide.

**La interfaz, las versiones y lo que no se toca**

- **D33. Lo que se ve**, con su traducción (regla 2) y en un menú (regla 3):
  - el defecto «laterales y base» en *Displacements > External Default…*;
  - la nota de la superficie fija en el SSR (D3);
  - el rótulo de lo no impuesto (D4);
  - el rótulo del peso (D8);
  - la razón de crecimiento en *Mesh > Segment Divisions…* (D11);
  - *Boundaries > Add External Around…* (D12);
  - los muelles en *Support > Springs…*, con su columna por fase (D14);
  - Bandis en *Joint Properties* (D16);
  - φ variable en Duncan-Chang, G = g p0′ en Cam-Clay y las variaciones nuevas, en *Define Materials* (D29, D30,
    D32);
  - las historias de las vigas junto a los puntos de historia del menú *Dynamic* (D21).
- **D34. Versiones**, una por parte: A, B, C, D y E.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Regla nueva: **las versiones se numeran
    al abrir la spec, a partir de la que tenga `main` ese día** (hoy, v0.0.182), en el orden en que se cierran. Con
    el de D1 (REP-27 antes, y las sesiones A y B; C y E; D): REP-27 es la v0.0.N, A la v0.0.N+1, B la v0.0.N+2, C la
    v0.0.N+3, E la v0.0.N+4 y D la v0.0.N+5. Sin la versión puntual de REP-27, todas una menos.
- **D35. Lo que no se toca**: OGR-Core, OGR-GUI y Slip2D. `DiscreteFunction` y `UndrainedDistanceToSlope` se usan
  como están. `rust/` tampoco: nada de esta spec lo pide.

## Contexto y objetivo

Esta spec junta lo que quedó abierto del modelo, las juntas, el XFEM y las leyes. Lo más urgente lo trajo la
reproducción de los ejemplos del programa de referencia: un modelo nuevo nace con la superficie del terreno fija,
y el SSR da un factor sin avisar (F = 20.5 en lugar de 2.66 en SLP-68). Una junta que llega al contorno nace con
los extremos cerrados y un ensayo de corte no carga la junta. Con un pilote o una interfaz no se pueden añadir
fases. Lo demás son funciones que el plan de cierre aprobó hacer: muelles estáticos, tramos comunes, la
progresión de la malla, Bandis, G = g p0′, φ variable, y levantar seis negativas del XFEM con identidades.

## Usuarios / actores

El ingeniero que modela taludes, excavaciones con puntales, macizos con juntas y sostenimiento; el agente vía MCP,
que crea modelos con `project_new`; quien valida el motor.

## Historias de usuario

- H1: Como ingeniero quiero que un modelo nuevo tenga la superficie libre, para no calcular un talud con la
  superficie fija sin saberlo.
- H2: Como ingeniero quiero que el SSR me diga si la superficie estaba fija, para no fiarme de un factor así.
- H3: Como ingeniero quiero que una junta que aflora nazca abierta, para que un ensayo de corte cargue la junta.
- H4: Como ingeniero quiero añadir fases a un modelo con un pilote o una interfaz.
- H5: Como ingeniero quiero puntales y forjados como muelles que se instalan y se retiran por fase.
- H6: Como ingeniero quiero dibujar una pantalla sobre la línea que separa la excavación.
- H7: Como ingeniero quiero graduar las divisiones de un segmento con una razón.
- H8: Como investigador quiero usar XFEM con elementos infinitos, con deformación térmica, con contornos dinámicos
  y junto a un suelo acoplado.
- H9: Como ingeniero quiero dar masa sin peso a un material en el dinámico.

## Requisitos funcionales (EARS)

- RF-1: CUANDO se crea un modelo nuevo, EL SISTEMA le pone el defecto «laterales y base» (D2) y lo dibuja.
- RF-2: MIENTRAS una fase de SSR tenga fija una parte de la superficie, EL SISTEMA lo dice con el factor (D3).
- RF-3: SI una componente no impuesta de un desplazamiento queda fija por el defecto, ENTONCES EL SISTEMA lo dice en
  el diálogo y en «lo que decide el programa» (D4).
- RF-4: CUANDO se añade una junta o una red, EL SISTEMA abre los extremos que llegan a un contorno libre (D5).
- RF-5: SI la pieza libre de una fase es el modelo entero, ENTONCES EL SISTEMA lo dice así (D6).
- RF-6: CUANDO se inserta o se borra una fase, EL SISTEMA amplía o recorta todas las tablas por fase, también las de
  interfaces y pilotes (D7).
- RF-7: MIENTRAS el modelo tenga una fase dinámica, EL SISTEMA deja dar el peso de un material sin carga inicial
  de peso, como masa (D8).
- RF-8: CUANDO dos contornos comparten un tramo, EL SISTEMA lo resuelve como lados comunes (D9).
- RF-9: EL SISTEMA reparte las divisiones forzadas de un segmento con la razón que se le dé (D11).
- RF-10: CUANDO el usuario da los márgenes, EL SISTEMA crea el contorno externo alrededor de lo dibujado (D12).
- RF-11: EL SISTEMA admite muelles estáticos en los vértices, por componente, instalados y retirados por fase (D14).
- RF-12: EL SISTEMA ofrece la rigidez normal de Bandis en la junta (D16) y el corte directo en el banco (D18).
- RF-13: EL SISTEMA guarda la historia de N, V y M en un punto de un revestimiento en el dinámico (D21).
- RF-14: EL SISTEMA calcula juntas XFEM con elementos infinitos, con deformación térmica, con contornos dinámicos
  en un elemento cortado y junto a un elemento acoplado (D23–D26).
- RF-15: EL SISTEMA ofrece G = g p0′ en Cam-Clay (D29), φ variable en Duncan-Chang (D30) y las variaciones por
  tabla y por distancia al talud (D32).

## Validación numérica

- **D2–D3**: el talud de Griffiths y Lane (1999) de los casos 018 y 019, montado desde cero sin ninguna condición
  a mano, da su factor validado con el defecto nuevo; con el de hoy (`XY`), otro, y la nota de D3. SLP-68 no
  sirve de validación mientras no se resuelva 011-01 (su caso 2 cae en el vértice viscoso).
- **D5**: un corte directo de dos bloques con la junta de lado a lado y los extremos abiertos: σn = la carga
  aplicada (equilibrio), contra el 0.6 kPa de hoy.
- **D7, D9, D10, D12, D13**: identidades de geometría y de modelo (sin número).
- **D8**: el periodo de una columna con masa sin peso, T = 4H/Vs (ya en el caso 073).
- **D11**: la suma y la razón de las partes (identidad).
- **D14**: un muelle k frente a una barra de rigidez EA/L = k (la equivalencia que usó la reproducción), y un
  grado de libertad con u = F/k.
- **D16**: la hipérbola de Bandis en un punto (JCZ, T1).
- **D17**: el anillo con presión exterior, N = p r (por deducir en T1).
- **D18**: el corte directo del banco igual al del caso 032.
- **D19**: SLP-99 frente a OGR Slip2D: comparación, no validación.
- **D20, D22–D26**: identidades (carga lenta igual a estática; XFEM cerrada igual a sin junta; XFEM igual a
  conforme).
- **D26**: τ = c + (σn − p) tan φ en un bloque que desliza (por deducir en T1).
- **D29**: la solución cerrada de Potts y Zdravković con G = g p0′ (§9.7.2): q = 390.1 kPa y εv = 5.18 % a εa =
  20 %.
- **D30**: φ = f(σ3) en un punto, contra la fórmula de Duncan et al. (1980).
- **D31**: lo que dé Hoek y Martin (2014); si no da una regla, no hay nada que validar.
- **D32**: la tabla de dos puntos igual a la ley lineal.

## Requisitos no funcionales

- Ningún caso de validación cambia: los defectos nuevos (D2, D5) solo valen para lo que se crea desde ahora
  (regla 9).
- Las identidades XFEM, a la tolerancia de las de la 031 y la 036.

## Casos límite

- Un externo sin tramos verticales ni horizontales en sus extremos (un círculo): todo superficie, libre; la
  comprobación de movimientos libres lo rechaza con su mensaje (D2, D6).
- Un modelo axisimétrico: el eje es un lateral, fijo en X, como ya lo tiene el motor.
- Un modelo con contorno infinito: el defecto `infinite` no cambia.
- Una junta con un extremo en un contorno libre y el otro dentro de un material: abierto y cerrado (D5).
- Un tramo común con divisiones forzadas que habría que partir: error que lo nombra (D9).
- r = 1 en la progresión: lo de hoy (D11).
- Un muelle con k = 0: no hace nada, y es un error (regla 7) (D14).
- Una fase sin grados libres en la probeta (D28).

## Fuera de alcance

- La retirada de interfaces y pilotes (D15).
- El ensayo no drenado del banco y guardar ensayos (D18).
- El probabilístico con XFEM (D23) y XFEM con cuadriláteros (D27).
- Cam-Clay original y M(θ) (D29).
- El módulo volumétrico de Duncan-Chang en rotura, salvo fuente (D30).
- φ, residual y Hoek-Brown variables, y E variable con la consolidación (D32).
- Los «tipos de carga y de restricción nuevos» de 037-08 sin nombrar (D14).
- Las unidades de la variación con la profundidad (REP-10, spec 040) y los mensajes de la interfaz (REP-16,
  spec 040).
- REP-30 y el material propio de los elementos infinitos, salvo que la propietaria los pida (abajo).

## Criterios de finalización

- [x] Todos los RF con su test en verde
- [x] El corte directo con la junta cargada y los casos nuevos (100, 102 y 103), dentro de tolerancia. El 101 es una
  comparación, sin tolerancia, y su factor no converge con la malla. **SLP-68 no se ha vuelto a montar**: el talud sin la
  superficie fija se comprueba con el del caso 018, que es una validación; el 2.66 de SLP-68 es de la reproducción
- [x] Ningún caso de validación cambiado
- [x] Todo texto nuevo con traducción española
- [x] Toda acción nueva en un menú
- [x] Lo que queda fuera, anotado en `spec/pendientes.md`; las 31 entradas y REP-30, marcadas
- [x] La carpeta pasa a `spec/completed/` al completarla, como encargó la propietaria

## Dudas abiertas

- [NECESITA ACLARACIÓN] **REP-30, la gravedad con la superficie real en axisimetría.**
  - Hoy se rechaza (`model/model.py`, «the gravitational field with the real surface is of plane strain (spec 010,
    D6)»). La D6 de la 010 no dice por qué; solo la regla lo cita.
  - El campo es el peso de la columna sobre el punto: σv = Σγh, σ′h = K σ′v y σ′z = Kz σ′v, con z la dirección
    circunferencial en axisimetría. No depende de la deformación plana.
  - STR-15 lo pide (comparación): sin él, la zapata sobre el terreno obliga a subir la superficie y dar peso
    ficticio al suelo de alrededor.
  - Si la propietaria lo quiere, entra en la parte A como entrada nueva: levantar la negativa y una identidad
    (superficie horizontal = campo de estratos). Recomiendo sí: es pequeño.
- ~~**El material propio de los elementos infinitos** (I-19, STR-03).~~ *Decidido el 2026-12-29 por encargo de la propietaria.* Queda fuera, sin
  entrada: el elemento infinito continúa el mismo medio (Zienkiewicz y Taylor 2000, §9.13). El material distinto de
  STR-03 va a REP-37 (052) (D-C del análisis, §7).
  - **Ni 016-07 ni 016-11 dicen eso**: 016-07 es el elemento de orden superior y en axisimetría (sin fuente), y
    016-11, los casos con contorno infinito que se dejaron fuera. El material propio no tiene entrada.
  - Hoy el elemento infinito toma la E y la ν del triángulo de dentro (`engine/reference/infinite.py`).
  - Si la propietaria lo quiere, entra como entrada nueva en la parte C: un material opcional en la condición
    infinita, con la identidad «el mismo material da lo de hoy». Ningún caso validado lo necesita: STR-03 ya se
    valida con contorno lejano (016-11). Recomiendo no hacerlo salvo que se quiera la comparación con STR-03.
- [NECESITA ACLARACIÓN] **D30, el módulo volumétrico de Duncan-Chang en rotura**: ¿se busca una fuente, ahora que
  STR-15 lo pide, o se deja cerrado?
- [NECESITA ACLARACIÓN] **D1**: ¿tres sesiones con una carpeta, o partirla en dos specs?
- [NECESITA ACLARACIÓN] *Completado con la reproducción terminada (2026-12-29, sin aprobar).* **La opción PWP de
  la junta** (4 modelos del traductor, arriba): ¿qué presión pone el programa de referencia con ella? Si no es la
  que FEM2D ya pone (036, D2), es un hueco de FEM2D sin entrada. *Recomiendo*: mirarlo en T1 con su documentación y
  no abrir nada sin un caso que lo pida.
