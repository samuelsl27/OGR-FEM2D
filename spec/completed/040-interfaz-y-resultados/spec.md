# Spec 040 — Interfaz y resultados

> **Hecha el 2027-01-01** (v0.0.202 a v0.0.208, una versión por parte). D1–D43 quedan para la revisión de la
> propietaria. Lo que deja abierto: [040-01](../../pendientes.md#p-040-01) a [040-04](../../pendientes.md#p-040-04).
>
> **Abierta y adaptada el 2027-01-01** sobre la v0.0.201, por encargo de la propietaria («evalúa el código existente
> y adapta la spec… redacta el plan, las tareas y empieza con las tareas hasta completar la spec»). Las decisiones
> D1–D43 y las ocho dudas se han tomado en la sesión, sin su OK una a una, **y quedan para su revisión**: lo que
> cambió respecto al borrador está en «Revisión del 2027-01-01», que manda sobre lo de abajo donde no coincidan.
>
> Borrador del 2026-12-17, completado el 2026-12-29 con la reproducción terminada.
>
> Es la tercera de las specs nuevas del plan de cierre (`spec/plan-de-cierre.md`, §1). Recoge:
> - **19 entradas de `spec/pendientes.md`**: [005-01](../../pendientes.md#p-005-01),
>   [005-02](../../pendientes.md#p-005-02), [005-03](../../pendientes.md#p-005-03),
>   [006-02](../../pendientes.md#p-006-02), [007-07](../../pendientes.md#p-007-07),
>   [008-07](../../pendientes.md#p-008-07), [018-12](../../pendientes.md#p-018-12),
>   [018-15](../../pendientes.md#p-018-15), [027-04](../../pendientes.md#p-027-04),
>   [029-01](../../pendientes.md#p-029-01), [029-02](../../pendientes.md#p-029-02),
>   [030-01](../../pendientes.md#p-030-01), [031-14](../../pendientes.md#p-031-14),
>   [033-19](../../pendientes.md#p-033-19), [036-11](../../pendientes.md#p-036-11),
>   [037-01](../../pendientes.md#p-037-01), [037-03](../../pendientes.md#p-037-03),
>   [037-04](../../pendientes.md#p-037-04) y [037-05](../../pendientes.md#p-037-05).
> - **12 de la reproducción** de los ejemplos del programa de referencia
>   (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio; su `00_NECESIDADES.md`, §3 y §4):
>   [REP-10](../../pendientes.md#p-rep-10) y [REP-15](../../pendientes.md#p-rep-15), de prioridad alta, y los diez
>   temas de interfaz [REP-16](../../pendientes.md#p-rep-16) a [REP-25](../../pendientes.md#p-rep-25), con 74
>   hallazgos I-NN distintos dentro (los de su `_interfaz/hallazgos_fem2d.md`).

## Revisión del 2027-01-01

Contrastado con el código de la v0.0.201, leyéndolo y con guiones sobre los modelos de la reproducción (T1 y T2).

### Lo que ya no es como decía el borrador

- **La 038 está hecha** (v0.0.184–0.0.188), y con ella todo lo que D7 y D10 esperaban:
  - `results/calculate.py`, `start_problems` y `start_warnings`, son la única función de reglas; la usan el arranque,
    `project_validate` y `analysis_run`, que rechaza con la lista entera y devuelve los avisos;
  - ningún `Problem` cruza ya el proceso del trabajo (REP-02), y el núcleo v0.2.40 resolvió el punto 11 bis del
    pedido. **D7 no depende de nada**;
  - el registro del SSR ya dice si el factor lo decidió el tope, si la rotura es local y si cambió un material
    (D25, D28 y D31 de la 038). De D10 queda la fase base que no se resuelve y el sitio de cada ensayo que falla.
- **La 038 (D29) rehizo `_each_stage_table`** (`model/stages.py`), pero sigue sin alargar `installed` y `head_loads`
  de pilotes e interfaces: I-44 y REP-27 siguen abiertos (D17).
- Mesh Setup ya deshabilita «Integration» sin Q8 (038, D15): es el patrón de D13.
- El núcleo es la v0.2.42 y OGR-GUI la 0.2. Las versiones de esta spec van de la v0.0.202 en adelante.

### Lo que salió de reproducir (T1) y de medir (T2)

| Hallazgo | Qué es |
|---|---|
| I-29 | **Un fallo, y son dos.** `clicked` de Qt manda un «False» que `export(path=None)` toma por la ruta, y vuelve sin hacer nada. Lo tienen el Exportar del ensayo de laboratorio y **el de las tablas de soportes** de Interpretar (`gui/interpret/supports.py`), que nadie había visto. Define Materials recibe el mismo «False» como material. Un test recorre la ventana entera buscando la clase (D39) |
| I-12 | `mesh_state` llama a `regions.build`, que lanza: como decía el borrador (D8) |
| I-28 | Un evento de rueda sin giro vertical, o con menos de un paso (ruedas finas, panel táctil), cuenta como un paso entero, y el que trae 0 **aleja**. El paso pasa a ser proporcional al giro (D24) |
| I-22, I-23 | Las 17 columnas miden 67 px y cortan la cabecera. La casilla **sí se ve** con los cuatro estilos probados; con el de Windows 11 la marca depende de una fuente de símbolos del sistema. La celda dirá además «yes» o «no» (D6) |
| I-49 | La casilla se marca solo sobre el propio cuadro, no en la celda (D18) |
| I-78 | Lo escrito en la fila nueva se guarda; **se pierde si el editor de la celda sigue abierto** al aceptar (D18) |
| I-39 | **No son las marcas del campo** (`ResultsView` no las dibuja desde la 006). No se reproduce, y ningún objeto de la escena sale del modelo en los dos modelos probados. Se cierra sin cambio, dicho |
| I-45 | Los 2 minutos de STR-31 **no son la traducción ni el pilote**: 113 de 114 s son el campo gravitatorio con la superficie real, que corta con Shapely una vertical por cada punto de integración y tramo (`model/water.py`, `surface_field`). Y se hace dos veces, en la ventana y en el proceso. Esta spec quita la congelación (D20); la lentitud se anota en `pendientes.md` |
| I-47 | No es un fallo: `solved: false` es «no cambia nada, no había nada que resolver» (002). Se dice: la historia añade el porqué (D39) |
| I-05 | De los trece diálogos medidos, no caben en 1080 px Define Materials (1237 px de mínimo), Thermal Properties (1158) y Solver Settings (930, más el marco); Joint Properties y Thermal Settings, justos. Ya no son 2804 px |
| I-07, I-08, I-09, I-38, I-53, I-57 | Como los describe el código |
| I-13, I-26, I-43, I-65 | El código no los explica y no se reproducen sin pantalla: se dejan dichos en cada parte |

- **La transformación del tensor** (D32), leída en JCZ, cap. 2, p. 19: ecs. (2.26) y (2.27), con θ el ángulo de la
  línea.

### Las decisiones que cambian

- **D2: no se parte.** Una sola spec con siete partes, una versión por parte, cada una con su changelog, su suite y
  su commit. El encargo es completarla.
- **D7**: usa `start_problems` y `start_warnings`. Las dos notas de dependencia quedan sin efecto.
- **D10**: la v0.0.184 ya no ensaya si no se resuelve una fase **anterior** a la de la reducción. Si la que no
  converge con F = 1 es la propia fase de la reducción, sí se ensaya, porque un factor menor que 1 es un resultado
  legítimo; el registro dice ahora qué son esos ensayos (I-68).
- **D12**: el desplazamiento se pone en todos los diálogos que no caben, con un solo ayudante, y el test mide **todos**
  los de la ventana, no cinco. El tope es de 640 px, lo que deja una pantalla de 1080 al 150 %.
- **D14**: se amplía a las juntas, los bulones y las funciones de tiempo, que perdían lo escrito igual.
- **D15**: las casillas térmicas son las validadas al escribir de los demás diálogos de propiedades, no
  `fields.Number`: pueden quedar vacías y van de 1e-8 a 1e8, lo que una casilla de decimales fijos no enseña.
- **D16**: lo de la malla graduada se recuerda **en la ventana**, mientras el modelo está abierto. El modelo no lo
  guarda: la regla 7 no deja un ajuste que no hace nada. El número de nudos no recibe un valor por defecto: el botón y
  el mensaje dicen qué campo falta (I-70), y quien modela lo elige.
- **D18**: la tabla es la de Análisis > Fases y se escribe con una operación nueva, `stage_table`, en un paso.
- **D20**: en el hilo va la traducción, que es lo que tarda; `analysis_run` se llama después y ya la encuentra hecha.
- **D21**: F9 (I-43) e I-65 no se reproducen; la ventana se restaura y se trae al frente.
- **D23**: se hace la alternativa (FEM2D escucha Enter sobre su línea), porque el pedido a OGR-GUI no está enviado.
- **D25**: «Whole Boundary» está también en el menú Boundaries (regla 3): con ella, el siguiente contorno pinchado
  recibe entero lo que se coloca. Las condiciones dinámicas se dan en su diálogo, no con clics.
- **D26**: los cuatro van en el menú como Move, Copy, Rotate y Scale **by Points**, sobre los contornos seleccionados.
  Slip2D pide el contorno, el pivote y luego el valor en un diálogo; aquí el valor se escribe en el campo X, Y.
  `boundary_edit` admite una lista de contornos: todos en un paso, o ninguno.
- **D28**: `ContourSettings.automatic` no admite los decimales; se ponen después de llamarlo.
- **D29**: sin las marcas del campo (I-39, arriba).
- **D32**: dos órdenes de Query, con sus puntos pinchados o escritos. No están en la lista de magnitudes del mapa,
  porque sin una línea no son nada.
- **D33**: la superficie es toda la cadena superior del contorno exterior. No se eligen sus extremos: con una parte de la
  cubeta, V_s no es comparable con el área perdida.
- **D34**: el motor no cambia; la fase lleva ahora el número que el solver ya daba. Un archivo anterior no lo tiene, y
  entonces no se dice nada.
- **D37**: el caso 092 lleva una presión constante, no hidrostática. La validación va en un modelo de test con agua en
  reposo, con la junta conforme y XFEM.
- **D38**: con las partes que el motor ya tiene, sin recortar. El caso elegido es ese mismo modelo, donde d_n ≠ 0.

### Las dudas, resueltas en la sesión

1. No se parte (D2).
2. REP-11 y REP-13, a la 042.
3. El fallo de las fases con pilotes (I-44) se arregla aquí, y REP-27 se cierra con él.
4. REP-29 se cierra con D4: es solo el rótulo, el valor ya era el del anillo.
5. Lo dinámico sigue en segundos.
6. 006-02 se hace con la identidad. Peck (1969) y Mair et al. (1993) siguen por conseguir, y no se cita ningún valor
   típico.
7. Basta la revisión de la reproducción para 029-02, 030-01 y 031-14.
8. Los tres puntos se añaden al pedido a OGR-GUI, sin enviarlo.

## El borrador del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

Comprobado leyendo el código; las rutas son de `ogr_fem2d/`. Lo que la reproducción vio y el código no explica
va a T1 para reproducirlo antes de tocar nada (regla 6).

*Completado con la reproducción terminada (2026-12-29, sin aprobar)*: entre la v0.0.178 y hoy solo han entrado la
v0.0.180 (sin institución en «Acerca de», los instaladores, los READMEs y las cabeceras) y la v0.0.181 (núcleo
`ogr-core` v0.2.36, antes v0.2.26). Ninguna toca lo que se dice abajo, salvo la versión del núcleo de la paleta
(REP-25); aun así, este apartado se vuelve a mirar al abrir cada parte.

**Unidades (REP-10, REP-21, 018-15)**

- El modelo guarda SI y la ventana convierte en un sitio, `gui/units.py` (`to_user_value`, `from_user_value`,
  con `ogr_core.units`).
- **`VariationsDialog` (`gui/dialogs/complements.py`) no convierte nada** (REP-10, I-73). Escribe y lee el datum,
  la tasa y el corte tal cual (`_text`, `_read`), y la columna dice «Rate per metre». En un modelo imperial,
  20 ft se guardan como 20 m y 5 psf/ft como 5 kPa/m. En SLP-46, perfil II, la cimentación arrancaría con
  cu ≈ 84 kPa en vez de 14.4 kPa.
- **Hallazgo nuevo, de la misma clase**: `CrackWaterDialog`, en el mismo archivo, tampoco convierte la cota ni
  la profundidad del agua de una grieta de tracción.
- Siguen en SI fijo, sin convertir y con la unidad SI en el rótulo (I-72):
  - `gui/dialogs/flow.py`: las condiciones de flujo (`KINDS`: altura total y de presión en m, caudal en
    m³/s por metro, infiltración en m/s), los parámetros de la retención (`PARAMETERS`, `RETENTION`: ψb y a en
    kPa, α en 1/m, mv en 1/kPa), la tolerancia y la altura de presión inicial;
  - `gui/dialogs/water_settings.py`, `dynamic.py`, `interfaces.py` y la nota «per metre» de
    `project_settings.py`;
  - en el lienzo, `gui/canvas/view.py` (`_draw_flow`) rotula «H=», «hp=» y «Q=» sin unidad.
- La permeabilidad tiene su propia unidad mostrada (spec 037, D19), pero solo m/s, cm/s y m/d
  (`model/model.py`, `PERMEABILITY_UNITS`): un modelo en pies no puede verla en pies.
- `gui/dialogs/fields.py`, `Number`, da tres decimales fijos por defecto: E = 1e-5 kPa no se puede ver (I-35).
- En axisimetría, el caudal de `flow_run_text` (`flow.py`) dice «m³/s per metre», y es el del anillo entero
  (I-59; GW-15 da 0.125 m³/s, el del pozo).
- **El tiempo del proyecto ya existe** (hallazgo: 018-15 está hecha en parte). La spec 037, D19, puso
  `Model.time_unit` (s, min, h, d; `model/model.py`, `TIME_UNITS`) y `units.time_to_user`, pero solo lo usan la
  tabla de fases (`gui/dialogs/stages.py`) y Tiempos de las fases (`flow.py`, `StageTimesDialog`). Siguen en
  segundos:
  - lo dinámico (`gui/dialogs/dynamic.py` y `gui/interpret/dynamic.py`), como decidió la 037;
  - la pestaña de cada fase en Interpretar, «(t = … s)» (`gui/interpret/window.py`, l. 804);
  - las funciones de tiempo, «Points (t, value)».
- Cuánto tarda un transitorio de cinco años como EJ-UNS-01 **no consta medido**. Sus modelos están en la carpeta
  `fem2d/` del caso, en la reproducción.

**Factores por fase (REP-15)**

- `StageFactorsDialog` (`gui/dialogs/loads.py`) pone cada restricción como una casilla marcada donde actúa
  (`setCheckState`, con `active` que falta tomado como verdadero). **El código no explica I-23** (las filas en
  blanco con 17 fases).
- Hipótesis para T1: las 17 columnas van en `Stretch` sin ancho mínimo ni desplazamiento, así que se estrechan
  hasta cortar la casilla, igual que corta las cabeceras («tage», I-22).
- Dos detalles más:
  - la fila dice «restraint %s» con el tipo interno sin traducir (regla 2);
  - la celda de una restricción sigue siendo editable como texto, aunque lo escrito se ignora.
- I-23 es de VER-STR-05; `00_NECESIDADES.md` pone STR-03 en la fila de REP-15.

**Los mensajes (REP-16, 029-01)**

- **Un cálculo rechazado** solo se dice en la barra de estado, 15 s, y solo con el primer problema:
  `MainWindow._said_compute_refusal` (`gui/main_window.py`), con `problem_text`.
  - `gui/problems.py` traduce cada regla a una frase y a su menú (`RULE_TEXT`, `where_text`). La frase sustituye al
    mensaje concreto, así que I-32 pierde «y = 12.4689 is above the surface 12.192».
- **Un mallado rechazado** (`act_discretize`) va a la barra con `fem_i18n.say(err.message)`: el texto crudo
  del primer problema, sin `problem_text` y sin la lista (I-14, I-41).
- **No hay ventana de problemas ni acción de validar**: la ventana nunca llama a `project_validate`
  (`api/ops/project.py`). La única lista de problemas es el informe de importación (`dialogs/import_report.py`).
- **`MainWindow.refresh` puede lanzar.** Con un contorno de material suelto y una malla ya hecha, `mesh_state`
  (`api/ops/project.py`) llama a `regions.build`, que lanza `ModelError` («dangling», `model/regions.py`). Nadie
  lo coge: es I-12, y el lienzo deja de dibujar. Sin malla no pasa.
- **Los avisos del motor térmico** son cadenas en inglés (`engine/reference/thermal.py`,
  `result.warnings.append`, siete sitios) que se guardan tal cual en las notas (`model/thermal.py`, `_said`) y
  salen tal cual en el informe (`report/info.py`).
  - `translate.thermal_values` (`model/translate.py`), que cita 029-01, **no traduce avisos**: lista los valores
    que deciden el resultado (regla 12).
  - El resto de los mensajes ya va con códigos (`ogr_core.messages.Coded`, `model/report_messages.py`,
    `gui/i18n.say`).

**Los diálogos (REP-17, 033-19)**

- Ningún diálogo de `gui/` lleva `QScrollArea`.
  - `open_at_content_size` (de OGR-GUI, `ogr_ui/dialog_size.py`) solo fija el tamaño al abrir, con el tope de la
    pantalla.
  - Pero el mínimo del layout manda, y así Define Materials mide 2804 px (I-05). Sus botones Apply y Close van al
    pie de la misma columna.
- **Cambios sin aplicar**:
  - Define Materials aplica en silencio al cambiar de material (`_chosen`). Si el material se rechaza, enseña el
    siguiente igual: el `False` de `apply_shown` se ignora;
  - Esc o la X descartan sin decir nada (I-52);
  - Thermal Properties, Hydraulic Property (Flow) (`flow.py`, `HydraulicPropertyDialog`), Hydraulic Properties
    (`hydraulic.py`) y Liner Properties (`liners.py`) descartan al cambiar de material o de propiedad.
- **Los formularios esconden filas** con `setRowVisible`, y la disposición salta (I-88). La guía, §11, pide
  deshabilitar con su porqué, no ocultar.
- Ningún diálogo valida mientras se escribe con un mensaje.
  - El único control que filtra al teclear es `NumberBox` (OGR-GUI, `ogr_ui/widgets/number_box.py`), envuelto
    en `fields.Number`, que no enseña ningún estado de error.
  - Los diálogos térmicos usan `QLineEdit` y leen al aplicar (033-19).
  - «A box does not hold a number» sale en nueve sitios (`thermal.py`, `flow.py`, `complements.py`) y nunca
    dice qué casilla (I-84).
- **Detalles**:
  - la casilla «No thermal property» (`thermal.py`, `ThermalPropertyDialog.clear`) no se desmarca al escribir k,
    y marcada hace que se ignore lo escrito (I-74);
  - «J of a geosynthetic» se ve y se edita con cualquier viga (`liners.py`; I-66, I-67);
  - Mesh Setup (`dialogs/mesh_setup.py`):
    - **en Mapped, `changes()` borra del modelo** los nudos de los contornos, el tamaño máximo y las ventanas
      (I-16: no es solo el diálogo);
    - ofrece Q4 y Q8 con la malla graduada;
    - deja el botón Mesh apagado hasta Discretize (I-06, I-70).

**Fases, cálculo y cola (REP-20, REP-23, REP-24, 007-07)**

- **Insertar o borrar una fase con un pilote o una interfaz se rechaza siempre** (I-44, un fallo).
  `model/stages.py`, `_each_stage_table`, no alarga `installed` ni `head_loads` de pilotes e interfaces, y
  `model/model.py` exige uno por fase. Es el mismo defecto que REP-27 (spec 042).
- **El tiempo de una fase se escribe en tres sitios**: la tabla de fases (`stages.py`, `StagesTableDialog`),
  Tiempos de las fases (`flow.py`) y Fases dinámicas (`dynamic.py`, en segundos fijos). Los textos remiten a
  sitios distintos (I-77).
- `StagesTableDialog` aplica Insertar en el momento y rehace la tabla:
  - lo escrito antes en otras filas se pierde;
  - Cancelar no deshace lo insertado;
  - la fase nueva no tiene nombre (`insert_stage` pone «»; I-24).
  - I-78 («lo escrito en la fila nueva no se guarda») no casa del todo con el código: T1.
- **El cálculo se prepara en el hilo de la ventana.** `analysis_run` traduce el modelo (`translate.to_engine`),
  el SSR y la estadística antes de lanzar el proceso, de forma síncrona: es I-45, de 1 a 2 min con un pilote y
  11 fases.
- **El progreso** (`gui/compute_window.py`, `iteration_text`) dice «Step %d of %d» aunque los escalones
  automáticos pasen del número previsto (I-17), y «load … of the stage's» también en la consolidación (I-51).
- **La cola** recalcula el nombre de cada trabajo en cada sondeo con el título o la ruta de hoy, así que cambia
  tras Guardar como o Nuevo (I-17, I-20).
- **F9 es la misma acción que el menú**, y la ventana de cálculo se abre siempre (`compute`, `win.show()`).
  I-43 e I-65 dicen lo contrario: T1.
- **Cancelar desde la ventana** solo se prueba con un modelo elástico (`tests/test_gui_compute_v0015.py`) y
  durante un SSR (`test_gui_ssr_progress_v0028.py`). A media fase plástica, solo una capa más abajo
  (`test_results_increments_v0017.py`; 007-07).

**Dibujar y elegir (REP-18, REP-19, 037-04, 037-05)**

- **El teclado al dibujar** (`gui/canvas/controller.py`):
  - la barra anuncia «Enter: finish» y «a: arc»;
  - Enter solo termina si el foco está en el lienzo;
  - con la línea de coordenadas vacía, Enter no hace nada: `_submit` de OGR-GUI (`ogr_ui/widgets/status_bar.py`)
    vuelve sin emitir;
  - «a» en esa línea se rechaza como punto;
  - lo tecleado en el lienzo no pasa a la línea (I-02, I-04, I-18).
- **Elegir un tramo**: `PICK_PX = 8` (`canvas/tools.py`); `place_at` prueba antes el vértice que el tramo, y no
  dice cuál tomó (I-27, I-76).
- **Una vuelta entera de un contorno cerrado no se puede dar desde la ventana.**
  - El modelo la admite (`md.span_indices` con inicio y fin nulos), pero `MainWindow.place` y `place_liner`
    mandan siempre inicio y fin. El último tramo de la vuelta da inicio = fin y se rechaza («is not a stretch»).
    Es I-25 en los revestimientos e I-85 en las condiciones.
  - Solo los patrones de bulones ofrecen la vuelta entera (`place_bolt_pattern`).
- Esc tras añadir un revestimiento dice «Cancelled.» (`ToolController.cancel`; I-37).
- El zoom de la rueda es ×1.15 por evento (`canvas/view.py`, `ZOOM_STEP`), lo que no explica I-28 (T1). **Zoom
  Window ya existe** (spec 037, D16; `gui/navigation.py`), lo que I-76 pedía.
- **Las transformaciones** (037-04): mover, copiar, girar y escalar solo por valores (`OffsetDialog`,
  `RotateDialog`, `ScaleDialog` en `dialogs/boundary_edit.py`), con el pivote tecleado. Por clics solo existe
  arrastrar un vértice (037, D11).
- **La tabla de coordenadas** (`EditCoordinatesDialog`, 037-05) tiene Add Row, Delete Row y Paste. Le faltan
  Importar y Exportar.

**Interpretar y resultados (REP-22, 005-01, 005-02, 005-03, 006-02, 008-07, 018-12, 027-04, 036-11, 037-03)**

- **La leyenda**: dos decimales fijos (`ogr_ui/contours.py`, `ContourSettings.automatic(decimals=2)`;
  `gui/interpret/window.py`, `_legend`), así que una leyenda de milímetros en metros dice «0.00» (I-07).
- **La ventana de Interpretar**:
  - se encuadra solo en el primer `open()`, antes de mostrarse, y no al maximizar (I-08);
  - los puntos de una línea de consulta solo se pinchan (I-09);
  - Liner Table and Charts y Through the Stages rotulan los ejes sin unidad (`gui/interpret/supports.py`; I-38);
  - la línea sin rótulo de I-39 es, con toda probabilidad, la marca del campo gravitatorio (`canvas/paths.py`,
    `field_marks`), encendida también al interpretar (T1);
  - la lista de magnitudes (`_fill_quantities`) sigue el catálogo y esconde grupos según el modelo, así que la
    misma posición es otra magnitud en otro modelo (I-53);
  - el flujo va al final, tras el catálogo (I-57).
- **γ_max ya dice «engineering»** en su nombre (`results/quantities.py`): I-11 está resuelto.
- **005-01**:
  - **las isolíneas ya están** (`gui/interpret/drawn.py`, `ContourMode.LINES` y `FILLED_LINES`, en Results >
    Contour Options);
  - no hay magnitudes por fórmula ni trayectorias de tensiones; solo el ángulo de σ1, `theta_1`, como contorno.
- **005-02**: el informe sale en texto y HTML (`report/info.py`; `gui/info_window.py`, Guardar como HTML o
  texto). No hay PDF, ni impresión, ni animación.
- **005-03**:
  - la consulta por línea (`results/queries.py`, `line`) da cualquier magnitud del catálogo;
  - ninguna gira el tensor a la dirección de la línea;
  - σn y τ de las juntas salen de la ley de la junta, no de girar el tensor;
  - las magnitudes del flujo solo se consultan «at» (`api/ops/results.py`, `fem.flow.at_only`).
- **006-02**: nada sobre la pérdida de volumen.
- **008-07**: `StageResult.repeats` (`engine/reference/solver.py`) no llega al `.h5` (`results/store.py`) ni al
  informe. Rust no lo tiene.
- **018-12**:
  - la historia de un punto (`queries.history`) admite el catálogo, la presión de poro incluida, pero no la altura
    total, la velocidad ni el resto del flujo (`results/flow.py`, `CATALOGUE`), ni la temperatura;
  - la gráfica pone las fases en el eje, no el tiempo (`gui/interpret/queries.py`, `chart`).
- **027-04**:
  - hay estadística de revestimientos y bulones (`results/statistics.py`, `supports`; `gui/interpret/
    statistics.py`), pero no de juntas;
  - las tablas de estadística no se exportan; solo las muestras y la curva (`statistics_table`).
- **036-11**: `analysis.joint_pressures` (`engine/analysis.py`) se usa solo para la fuerza del agua en la junta.
  `_write_joints` no la guarda.
- **037-03**: los resultados sí guardan las copias de los nudos XFEM (`results/calculate.py`, `mesh_data`), pero
  `act_deformed_mesh` dibuja con la malla del modelo, sin copias. **Contradicción**: los docstrings de
  `results/drawing.py` y de `results_deformed` dicen que la deformada abre la junta, y la leyenda dice que no.

**Lo demás (REP-25)**

- **Las ventanas de guardar y abrir** pasan «» como carpeta en los trece sitios: abren donde diga Qt, no en la
  del modelo (I-10).
- **Cada material nuevo nace `#d4a373`** (`model/model.py`, `Material.color`; I-33).
  - **El núcleo fijado ya trae la paleta**: `ogr_core.materials.palette.next_material_color`, desde la v0.2.26.
    Slip2D la usa desde su D297. *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: sigue en la
    v0.2.36, la fijada desde la v0.0.181 (mirado en el núcleo instalado el 2026-12-29).
- **Lo térmico**:
  - borrar una condición térmica cierra el diálogo (`ThermalConditionsDialog._delete`; I-86);
  - una función de tiempo nueva trae puntos de verdad y no un texto de ayuda (I-87).
- **El ensayo de laboratorio** no se recuerda entre aperturas (`act_laboratory` crea uno nuevo; su spec, D12, no
  lo guarda en el proyecto; I-30). Su Exportar llama a `laboratory_run` con ruta, y lo que vio I-29 está por
  reproducir.

**Las revisiones a mano (029-02, 030-01, 031-14)**: **ya están hechas.** La reproducción las hizo con la
aplicación, en EJ-THM-01, THM-01, THM-05, THM-15 y XFM-15. Sus defectos son I-74 a I-79 e I-84 a I-87:
- I-74, I-76, I-77, I-78 e I-84 a I-87 van a esta spec;
- I-75 va a la 038 (REP-02 y REP-04);
- I-79 va a la 042 (REP-14).

### Las fuentes

- **Jaeger, Cook y Zimmerman (2007)**, `Bibliografia/04_Elasticidad_y_mecanica_de_rocas/`:
  - cap. 2, la transformación del tensor en dos dimensiones (ya usada en la 005). ecs. (2.26) y (2.27), p. 19, leídas;
  - §8.4, ecs. (8.90)–(8.92), Kirsch, la referencia del caso 005. Es la validación de 005-03.
- **La pérdida de volumen** (006-02): Peck (1969) o Mair, Taylor y Bracegirdle (1993), **no están en la
  carpeta: por conseguir**. D33 se apoya en una identidad que no los necesita (el teorema de la divergencia, por
  deducir).
- **Ferris**, a través de Tao y Xi (2006), la del caso 045 (GW-23, en pies y horas): valida la historia de la
  altura total (018-12) y las unidades de tiempo.
- **Las conversiones de unidades**: las definiciones exactas (1 ft = 0.3048 m, 1 lbf) que ya usa `ogr_core.units`.
- **La interfaz**: la guía (`spec/constitution/guia-de-interfaz.md`), §8 (entradas tolerantes y validación en
  línea), §9 (confirmar solo lo irreversible), §11 (deshabilitar, no ocultar) y la lista por componente.
- Ninguna otra decisión necesita una fuente de cálculo.

### Decisiones

**Alcance y forma**

- **D1. Las 31 entradas, en siete partes por tema**, de más a menos prioridad:
  - **A, lo que cambia el número sin avisar**: REP-10, REP-15, REP-21 y 018-15 (D3–D6);
  - **B, los mensajes**: REP-16 y 029-01 (D7–D11);
  - **C, los diálogos**: REP-17 y 033-19 (D12–D16);
  - **D, fases, cálculo y cola**: REP-20, REP-23, REP-24 y 007-07 (D17–D22);
  - **E, dibujar y elegir**: REP-18, REP-19, 037-04 y 037-05 (D23–D27);
  - **F, interpretar y resultados**: REP-22, 005-01, 005-02, 005-03, 006-02, 008-07, 018-12, 027-04, 036-11 y
    037-03 (D28–D38);
  - **G, lo menor y el repaso**: REP-25, 037-01 y el cierre de 029-02, 030-01 y 031-14 (D39, D40).
  - **No entran**, porque son de otra spec:
    - I-81, I-82 (REP-26) e I-15 (021-06): spec 042;
    - I-61 (REP-12), I-79 (REP-14), I-55 (REP-28) e I-31 (REP-30): spec 042, o lo decide la propietaria;
    - I-36 (REP-07), I-75 (REP-02, REP-04), I-83 (REP-03), I-90, I-91 (REP-04) e I-92 (REP-09): spec 038;
    - I-40: 020-15, spec 039;
    - I-60 (034-04, 034-05) y REP-29: spec 041;
    - I-89 (018-09): spec 048;
    - I-19 (016-07, 016-11): queda fuera, sin entrada (D-C del análisis, §7, decidido el 2026-12-29).
  - **REP-11 (I-69) y REP-13 (I-62)** vienen marcados «040/042». No se dieron a esta spec: son valores por defecto
    del modelo y se proponen para la 042 (duda 2).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: repasados los 92 hallazgos de
    `_interfaz/hallazgos_fem2d.md` contra esta spec y el reparto de `00_NECESIDADES.md`, todos tienen sitio salvo
    tres, que se asignan aquí:
    - **I-01** (File > New crea el modelo sin preguntar; gravedad «ninguna», anotado por completitud, y la
      referencia hace lo mismo): no pide nada y se cierra sin hacer, diciéndolo en el cierre de REP-25;
    - **I-11** (la leyenda no dice si γ_max es la ingenieril, REP-22): ya resuelto, γ_max dice «engineering» en su
      nombre (arriba, «Interpretar y resultados»); se marca en el cierre de REP-22 sin cambiar nada;
    - **I-72** (en un modelo imperial, la permeabilidad, la propiedad hidráulica del flujo, las condiciones de flujo,
      el rótulo «H=» del lienzo y la nota «per metre» de Project Settings siguen en SI, caso SLP-36; REP-21): estaba
      descrito arriba («Unidades») pero ninguna decisión lo nombraba; va en la auditoría de D4.
- **D2. Partirla en cuatro sesiones**, con esta carpeta como propuesta común y una subcarpeta de tareas por
  sesión al abrir cada una:
  - **040a** (A y B): lo que engaña y los mensajes. **Va primero**;
  - **040b** (C y D): los diálogos, las fases y el cálculo;
  - **040c** (E y G): dibujar, elegir y lo menor;
  - **040d** (F): los resultados nuevos.
  - Cada sesión empieza por el OK a sus decisiones y cierra con su parte de `pendientes.md`.
  - *Alternativa*: una sola spec con siete versiones. Es más difícil de revisar y de cerrar.

**A. Lo que cambia el número sin avisar (prioridad alta)**

- **D3. Variation with Depth convierte (REP-10, I-73)**:
  - el datum es una longitud, el corte una tensión, y la tasa una tensión por longitud (E y c), las tres con
    `units`;
  - las cabeceras llevan la unidad del sistema: «Datum (ft)», «Rate (psf/ft)», «Cut-off (psf)»;
  - **lo mismo en `CrackWaterDialog`**, la cota y la profundidad (hallazgo).
  - Validación:
    - el caso 054 (SLP-46 en SI) se monta en pies con los datos de su ficha, y lo guardado tiene que dar lo mismo
      que el `modelo_*.ogrfem2d` del caso;
    - con el perfil II, cu = 300 psf (14.4 kPa) en la superficie de la cimentación (I-73).
- **D4. Todas las magnitudes en las unidades del proyecto (REP-21)**:
  - T1 hace una **auditoría con `grep`** de cada campo, tabla, rótulo y texto del lienzo con una unidad SI
    escrita a mano. Cada uno pasa por `units` o dice por qué no: una velocidad sísmica sigue en m/s solo si el
    sistema no tiene otra;
  - **la permeabilidad** suma `ft/s` y `ft/d` a `PERMEABILITY_UNITS`. No cambia sola al elegir pies: cambiar de
    unidades no toca los valores (004, D5; la guía, «colar»);
  - **los números** de `fields.Number` dan los decimales que pide su valor (al menos tres cifras
    significativas), y no tres fijos (I-35);
  - **en axisimetría**, el caudal dice «m³/s (whole ring)» (I-59). No es un cambio de cálculo: el valor ya es el
    del anillo;
  - *Alternativa* para los números: pedir a OGR-GUI un `NumberBox` en cifras significativas (D41) y no tocar los
    decimales aquí.
- **D5. El tiempo, en la unidad del proyecto (018-15)**: lo que la 037 dejó en segundos.
  - Pasan a la unidad del proyecto: la pestaña de cada fase en Interpretar, el eje de la historia de un punto
    (D35), las funciones de tiempo del flujo y del térmico, y el progreso de la consolidación (D21).
  - **Lo dinámico sigue en segundos** (Δt, registros, periodos), como decidió la 037: un sismo en horas no tiene
    sentido. Se dice en el rótulo, «(s)».
  - **La medida**: el EJ-UNS-01 v4 de la reproducción, con el equipo libre. Cuánto tarda el transitorio de cinco
    años y cada fase de lluvia va al changelog.
    - No se fija un umbral: el requisito decía «razonable» sin cifra.
    - Si tarda horas, se abre una entrada en `pendientes.md` con el perfil.
  - *Alternativa*: también lo dinámico en la unidad del proyecto.
- **D6. Factors by Stage enseña lo que actúa (REP-15, I-23, I-22)**:
  - T1 lo reproduce con el modelo de STR-05 de la reproducción, antes de cambiar nada;
  - las columnas tienen un ancho mínimo que deja ver la casilla, con desplazamiento horizontal;
  - la cabecera es el número de la fase, con el nombre en el tooltip;
  - la celda de una restricción deja de ser editable como texto;
  - la fila se traduce («restraint fixed», sin el tipo interno; regla 2);
  - pegar con tabuladores reparte por columnas, como la tabla de coordenadas.

**B. Los mensajes (prioridad alta)**

- **D7. Una ventana de problemas del modelo (REP-16)**: Analysis > Check Model (regla 3).
  - Lista todos los problemas: la frase de `problems.py`, **el mensaje concreto del problema** (sus valores) y el
    menú donde se arregla.
  - Doble clic selecciona el objeto en el lienzo.
  - **Un cálculo o un mallado rechazado la abre** con su lista, una vez por intento, en lugar de la barra sola
    (I-14, I-32, I-41, I-64). La barra sigue diciendo la primera frase.
  - **Usa la misma función de reglas que el arranque**: la de la 038, D24 (REP-04). **Depende de ella.** Si la 038
    no la ha hecho al abrir la 040a, la ventana usa `project_validate`, y lo que solo ve el arranque sale al
    calcular.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **depende también de REP-02** (I-75).
    Mientras los `details` de un rechazo lleven objetos `Problem`, el proceso del trabajo cae al escribir su resultado
    y la ventana solo dice «ended without saying why», sin nada que enseñar. FEM2D deja de pasar `Problem` en la 038
    (D22); en el núcleo, `_write_json` (`ogr_core/api/jobs/worker.py`) sigue en la v0.2.36 llamando a `json.dumps` sin
    tratar lo que no sabe serializar (mirado en el núcleo instalado el 2026-12-29), así que **el punto 11 bis del
    pedido a OGR-Core** (`spec/pedidos/pedido-ogr-core-2026-12-17.md`) sigue haciendo falta. El test de D7 con un
    rechazo del arranque se escribe con la 038 hecha, o lo dice.
  - *Alternativa*: un cuadro de mensaje con el primer problema y un botón «Ver todos».
- **D8. Refrescar la ventana nunca lanza (I-12, I-41)**:
  - `MainWindow.refresh` recoge el `ModelError` del estado de la malla;
  - la barra dice el problema del dibujo a medias («Material boundary not yet dividing a region»);
  - el lienzo marca el contorno suelto con el trazo de lo pendiente;
  - el test es la corona de STR-02, con el primer radio dibujado y una malla ya hecha.
- **D9. Cada frase nombra el dato y su diálogo**:
  - K y Kz en Define Materials, no en Field Stress (I-63);
  - «asigna antes un material a esta región» (I-42);
  - «elige Geosynthetic en Beam» (I-66);
  - el campo que falta en Mesh Setup (I-70).
  - Donde el problema trae valores, la frase los dice (I-32).
- **D10. El registro del SSR**:
  - si la fase base no se resuelve, el SSR no ensaya y lo dice (I-68);
  - cada ensayo que no converge dice el elemento y la región donde se paró (I-71). La marca «rotura local» y su
    criterio son de la 038, D25 (REP-05); aquí solo se enseña.
  - Si no ensayar pide tocar el motor, va a la 038.
- **D11. Los avisos del motor térmico se traducen (029-01)**:
  - el motor deja un código y sus valores, no una frase (regla 11: sigue sin saber de idiomas);
  - el catálogo está en `model/report_messages.py`, y la ventana y el informe lo dicen en el idioma del lector
    (`gui/i18n.say`);
  - el `.h5` guarda el código y los valores. Un archivo viejo, con la frase, la enseña tal cual.

**C. Los diálogos (prioridad alta)**

- **D12. Ningún diálogo más alto que la pantalla (REP-17; I-05, I-34)**:
  - el formulario de Define Materials, Thermal Properties, Hydraulic Property (Flow), Liner Properties y Field
    Stress va en un `QScrollArea`;
  - los botones quedan fijos debajo, fuera del desplazamiento;
  - el test abre cada diálogo en una pantalla de 1080 px y comprueba que los botones caben.
- **D13. Deshabilitar, no ocultar (I-88, I-66, I-67, I-16; la guía, §11)**:
  - las filas que no aplican (la retención de van Genuchten, J del geosintético, los componentes de una viga con
    geosintético, Q4 y Q8 con la malla graduada) se deshabilitan con un tooltip que dice qué hacer;
  - así la disposición no se mueve;
  - el mensaje de error tiene un alto fijo y no agranda el diálogo.
- **D14. Nada se aplica ni se pierde en silencio (I-52, I-88)**:
  - con cambios sin aplicar, cambiar de material o de propiedad, cerrar o Esc preguntan una vez: «Apply», «Discard
    changes», «Cancel». La guía, §9: descartar lo escrito es irreversible;
  - **Define Materials deja de aplicar en silencio** al cambiar de material, y un rechazo se queda en el material
    rechazado (hoy pasa al siguiente).
  - *Alternativa*: aplicar siempre al cambiar, como hoy, pero pararse en el rechazo. Es menos pregunta y más
    sorpresa.
- **D15. Validación en línea (033-19, I-84)**:
  - los diálogos térmicos pasan a `fields.Number`, como el resto;
  - las tablas (k(T) y las demás) se validan celda a celda al editar: la celda se marca y el mensaje dice fila y
    columna;
  - **los nueve «A box does not hold a number» nombran la casilla**;
  - el par «T, k» acepta coma, punto y coma, tabulador o espacios como separador, igual que Paste. El separador
    decimal sigue siendo el punto (D12 de la propietaria, 2026-11-28);
  - el estado de error del `NumberBox` es de OGR-GUI y se pide (D41). Mientras, el mensaje va bajo el campo.
- **D16. Los detalles**:
  - «No thermal property» pasa arriba y deshabilita el formulario: marcada, no hay nada que escribir (I-74);
  - la tabla de componentes vuelve a la primera columna al cambiar de propiedad (I-80);
  - **Mesh Setup no borra los valores de la malla graduada al pasar a Mapped** (I-16, un fallo: hoy se pierden en
    el modelo);
  - el botón Mesh se enciende cuando los ajustes son válidos (I-06);
  - un modelo nuevo trae un valor por defecto de nudos en el contorno exterior, o el mensaje dice qué campo falta
    (I-70).

**D. Fases, cálculo y cola**

- **D17. Las fases con pilotes e interfaces (I-44, I-48)**:
  - insertar o borrar una fase alarga o acorta `installed` y `head_loads` de pilotes e interfaces, como las demás
    tablas por fase (`_each_stage_table`). Es un fallo, y **va primero en la 040b**;
  - REP-27 (spec 042) es el mismo defecto: se cierra con este (duda 3);
  - la fuerza en cabeza de los pilotes, en una tabla con una columna por fase (I-48).
- **D18. Una sola tabla de fases (I-24, I-49, I-54, I-77, I-78)**:
  - Analysis > Stages lleva el nombre, el tiempo (en la unidad del proyecto), la consolidación, lo dinámico y el Δt
    de las fases dinámicas;
  - Groundwater > Stage Times y Dynamic > Dynamic Stages abren esa misma tabla, y sus textos la citan igual;
  - Insertar y Borrar trabajan sobre la tabla y todo se aplica con OK, en **un paso de deshacer**: Cancelar no deja
    nada;
  - las fases nuevas se llaman «Stage N»;
  - las casillas se ven siempre con su estado; T1 reproduce I-49.
- **D19. El agua de un material, desde Define Materials (I-50, I-56, I-58)**:
  - una sección «Water» dice el método de la presión de poro, la propiedad hidráulica y χ, con un botón a cada
    diálogo, abierto en ese material;
  - «Finite-element flow» se admite sin la propiedad hidráulica, y lo que falte lo dice la ventana de problemas
    (D7) al calcular;
  - el aviso «No stage has flow» dice dónde se cambia.
  - *Alternativa*: mover los campos del agua a Define Materials. Es un cambio mayor.
- **D20. Preparar el cálculo no congela la ventana (I-45)**:
  - `analysis_run` va en un hilo, con «Preparing the calculation: translating the model…» y Cancelar;
  - la API no cambia;
  - T1 mide antes con STR-31 (11 fases y un pilote) dónde se van los minutos.
  - Si es la traducción, se dice; si es otra cosa, se reporta antes de tocarla.
- **D21. El progreso y la cola (I-17, I-20, I-43, I-51, I-65)**:
  - con escalones automáticos, «Step 21 (automatic steps)», sin «of 20», y la barra por la fracción de la carga;
  - en la consolidación, «time t of T», en la unidad del proyecto;
  - **la cola guarda el nombre del modelo al lanzar** el trabajo;
  - F9 e I-65 (la ventana de cálculo que no se abre) se reproducen en T1. El código dice que se abre: si es que
    queda detrás, se trae al frente.
- **D22. Cancelar a media fase plástica, desde la ventana (007-07)**: un test con un modelo plástico de usuario y
  una fase larga. Comprueba que se para, que el `.h5` dice «cancelado» y que la ventana sigue.

**E. Dibujar y elegir**

- **D23. El teclado al dibujar (I-02, I-04, I-18)**:
  - con una orden de dibujo activa, una tecla imprimible en el lienzo va a la línea de coordenadas;
  - **Enter con la línea vacía termina**, como dice la barra. Necesita que el `StatusBar` de OGR-GUI avise de un
    Enter vacío: se pide (D41);
  - «a» en la línea pide el arco. Es FEM2D quien lee lo tecleado (`point_refused`).
  - *Alternativa* mientras llega el pedido: un filtro de eventos de FEM2D sobre su línea.
  - **I-03** (pegar una lista en la línea) se cierra con D27: la tabla ya la acepta.
- **D24. Elegir y ver (I-27, I-76, I-28, I-13)**:
  - al pasar el cursor, se resalta lo que se tomaría, vértice o tramo, y la barra lo dice;
  - en una orden de colocar, un punto tecleado elige el tramo que lo contiene (hoy, «Typed points are for
    drawing»);
  - T1 reproduce I-28 (la rueda) e I-13 (los atajos tras Guardar como), que el código no explica.
- **D25. La vuelta entera de un contorno cerrado (I-25, I-85, I-26, I-37)**:
  - en revestimientos y condiciones (desplazamientos, flujo, térmicas, dinámicas), elegir el último tramo que
    cierra la vuelta manda inicio y fin nulos, «toda la frontera», como los patrones de bulones;
  - el menú contextual ofrece «Whole boundary»;
  - Esc tras añadir dice cuántos se añadieron, no «Cancelled» (I-37);
  - deshacer refresca la vista de lo excavado (I-26, a reproducir en T1).
- **D26. Mover, copiar, girar y escalar con clics (037-04)**:
  - mover y copiar: punto base y segundo punto, pinchados o tecleados;
  - girar: pivote y ángulo, o un segundo punto;
  - escalar: pivote y factor;
  - con las mismas operaciones de `boundary_edit` y un paso de deshacer cada una;
  - en el menú Boundaries, junto a las de por valores (regla 3). Antes, T1 mira cómo lo hace Slip2D, y se copia su
    forma (la guía, §1).
- **D27. Importar y exportar las coordenadas de un contorno (037-05)**:
  - CSV con cabecera x, y, en las unidades del modelo (D3);
  - importar sustituye la tabla, que se puede deshacer antes de aplicar.

**F. Interpretar y resultados**

- **D28. La leyenda, con las cifras que pide su rango (I-07)**:
  - los decimales salen del paso entre marcas: las cifras justas para que dos marcas seguidas no se escriban igual
    (por deducir en el plan);
  - notación científica fuera de 1e-3 a 1e5;
  - FEM2D pasa los decimales a `ContourSettings.automatic`, que ya los admite;
  - el formato en cifras significativas para todos los programas se pide a OGR-GUI (D41).
- **D29. La vista de Interpretar (I-08, I-09, I-38, I-39, I-53, I-57)**:
  - se encuadra al mostrarse y al maximizar, hasta que el usuario mueve la vista;
  - los puntos de una línea de consulta se pueden teclear;
  - los ejes de Liner Table and Charts y de Through the Stages llevan unidad;
  - las marcas del campo gravitatorio, apagadas al interpretar, y con rótulo al modelar (T1 confirma que son
    ellas);
  - la lista de magnitudes va en un orden fijo de grupos con título (tensiones, efectivas y agua, desplazamientos,
    deformaciones, flujo, térmico, estados de la ley); los grupos que no aplican se esconden;
  - la elección se recuerda por su nombre, no por la posición;
  - la leyenda dice qué capas están encendidas (los puntos plastificados, I-53);
  - lo de Compute Flow Only sin resultados (I-57) se reproduce en T1.
- **D30. 005-01: las isolíneas ya están** (`drawn.py`): se marca resuelta esa parte.
  - Las magnitudes por fórmula y las trayectorias de tensiones, **cerrar sin hacer**: ningún caso las pide, como
    ya recomendaba el plan.
  - *Alternativa*: las direcciones principales como trazos sobre la malla. Es barato, porque `theta_1` ya existe.
- **D31. El informe en PDF (005-02)**:
  - Guardar como PDF en la ventana del informe, desde el mismo HTML, con `QTextDocument` y `QPdfWriter` de
    PySide6. **Sin dependencias nuevas**;
  - solo en la ventana: en la API haría falta Qt sin pantalla;
  - imprimir y animar, cerrar sin hacer.
- **D32. Tensión normal y tangencial a lo largo de una línea de consulta (005-03)**:
  - dos magnitudes nuevas de la consulta por línea, del tensor recuperado girado a la dirección de cada tramo
    (plan);
  - la normal, con compresión positiva (regla 10);
  - la tangencial, con el signo del sentido de la línea, del primer punto al segundo.
  - **Validación**: el caso 005 (Kirsch, JCZ §8.4) a lo largo de un radio. La normal a un radio es la dirección
    tangencial, así que σn = σθ y τ = τrθ, (8.90)–(8.92).
- **D33. La pérdida de volumen (006-02)**: Interpret > Query > Volume Loss.
  - Se elige la excavación y la línea de la superficie.
  - Da V_s, el área de la cubeta: la integral del asiento a lo largo de la superficie, donde baja.
  - Da también ΔA, el área que pierde la excavación, y V_L = V_s / A_0.
  - Las definiciones se dicen en la ventana y en la ayuda.
  - **Validación por identidad** (el teorema de la divergencia, por deducir en el plan): con un material
    incompresible y la base y los laterales sin movimiento normal, V_s = ΔA. La tolerancia, con ν = 0.495, se
    escribe antes de medir.
  - La fuente del uso en túneles (Peck 1969; Mair et al. 1993), **por conseguir**: sin ella no se cita ningún
    valor típico.
  - *Alternativa*: cerrarla sin hacer.
- **D34. Las repeticiones de la caída frágil, en el `.h5` (008-07)**:
  - un atributo por fase, y una línea en el informe: «increments repeated by the brittle drop: N» (regla 12);
  - con Rust, 0, que es lo que pasa: el frágil solo está en la referencia.
- **D35. La historia de un punto con el flujo y el tiempo (018-12)**:
  - la historia admite las magnitudes del flujo y la temperatura, en las fases que las tienen;
  - si las fases tienen tiempo, el eje es el tiempo en la unidad del proyecto; si no, la fase.
  - **Validación**: el caso 045 (Ferris; GW-23, en pies y horas), la historia de h en x = 50 ft frente a
    h0 + ΔH erfc(x/√(4Dt)), con las tolerancias del caso.
  - *Alternativa*: solo el flujo, sin la temperatura.
- **D36. La estadística de las juntas (027-04)**:
  - σn, τ, el deslizamiento y la apertura de cada junta (media, desviación y fracción plastificada o abierta),
    como los revestimientos;
  - las tablas de estadística se exportan a CSV;
  - **Excel no**: el CSV basta y no hay dependencia nueva.
  - La validación es una identidad: la media y la desviación de las muestras guardadas.
- **D37. La presión del agua en cada punto de junta (036-11)**:
  - se guarda en el `.h5` junto a σn efectiva y se dibuja como «Pore pressure in the joint» en Joint Values y en
    la tabla.
  - **Validación**: el caso 092 (columna con junta y presión de poro), en una fase hidrostática, contra
    u = γw (h_w − y) en cada punto. T1 comprueba que el caso la tiene; si no, un modelo de test con agua en reposo.
- **D38. La deformada abre las juntas XFEM (037-03)**:
  - se dibuja con la malla del motor, con sus copias;
  - cada copia de un elemento cortado se recorta, solo para dibujarla, por la junta (Shapely) y se queda en su
    lado;
  - **se corrigen los docstrings** de `drawing.py` y `results_deformed`, que dicen otra cosa que la leyenda;
  - **Validación**: en un caso XFEM de la suite con la junta abierta (081 a 083 o 094; T1 elige uno con d_n ≠ 0),
    la apertura dibujada es d_n × la escala, una identidad con el resultado de la junta.
  - *Alternativa*: cerrarla con la leyenda de hoy.

**G. Lo menor y el repaso**

- **D39. REP-25, uno a uno**:
  - las ventanas de archivo abren en la carpeta del modelo, o en la última usada (I-10), con un solo ayudante;
  - los materiales nuevos con `next_material_color` del núcleo (I-33), como Slip2D;
  - un símbolo propio del contorno infinito (I-21);
  - Add Pile sin propiedades abre su diálogo, como Add Joint (I-46);
  - borrar condiciones térmicas, varias a la vez y sin cerrar el diálogo (I-86);
  - una función de tiempo nueva, vacía y con texto de ayuda (I-87);
  - el ensayo de laboratorio se recuerda durante la sesión, sin guardarlo en el proyecto (I-30; su D12);
  - lo que no explica el código, a T1: Exportar del ensayo (I-29) y la fase 1 con `solved: false` en la historia
    de `results_query` (I-47). Si es un fallo, se corrige aquí.
- **D40. Las revisiones y la guía**:
  - **029-02, 030-01 y 031-14 se marcan resueltas** por la revisión de la reproducción, con sus defectos en las
    partes de arriba o en su spec (D1);
  - **037-01**: el último paso de la 040c pasa la lista por componente de la guía por cada componente de la 037 y
    por cada uno de esta spec, y marca el criterio.
  - *Alternativa*: una revisión a mano nueva, con capturas, al final de la 040b.

**Lo de otros repositorios, versiones y lo que no se toca**

- **D41. Lo que se pide a OGR-GUI**, añadido al pedido (`spec/pedidos/pedido-ogr-gui-2026-12-17.md`), sin enviarlo
  sin el OK de la propietaria:
  - que `StatusBar` avise de un Enter con la línea vacía (D23);
  - un estado de error en `NumberBox` (D15);
  - el formato en cifras significativas de las leyendas (D28) y del `NumberBox` (D4).
  - Mientras no llegue, lo de aquí funciona sin ello (D4, D15, D28) o con su alternativa (D23).
- **D42. Versiones**: una por parte y en el orden de D1, «(versión al abrirla)». Cada parte con su suite entera y
  su commit. Si se parte (D2), cada sesión numera las suyas.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: las versiones se numeran al abrir la spec
    (o cada sesión, si se parte), a partir de la que tenga `main` ese día: v0.0.N, v0.0.N+1… El 2026-12-29, `main`
    está en la v0.0.182.
- **D43. Lo que no se toca**: el motor (salvo los códigos de los avisos térmicos, D11, y lo que D10 encuentre, que
  va a la 038), OGR-Core, OGR-GUI y Slip2D. Las reglas de validar son de la 038 (D24 de la 038).

## Contexto y objetivo

Montar a mano por la interfaz los casos de la reproducción dejó 92 hallazgos, y enseñó dos cosas.
- **Cosas que cambian el número sin avisar**: una variación con la profundidad que no convierte unidades, unas
  restricciones que no se ven, un tiempo en segundos donde el proyecto está en horas.
- **Una ventana que dice menos que la API**: un rechazo en la barra durante 15 s, un mallado que no dice nada,
  diálogos más altos que la pantalla, formularios que saltan mientras se escribe, cambios que se pierden.

Además quedan por hacer resultados pedidos desde la 005: la tensión normal y tangencial en una línea, la pérdida
de volumen, la historia del flujo, el PDF, la estadística de juntas y la deformada XFEM.

Esta spec arregla lo primero, hace la ventana tan explícita como la API y añade esos resultados.

## Usuarios / actores

El ingeniero que monta y lee un modelo por la ventana, en SI o en pies; el agente vía MCP, que ya recibe los
problemas completos y no cambia; quien mantiene la interfaz.

## Historias de usuario

- H1: Como ingeniero en pies quiero que todo lo que escribo se lea en pies, para que el cálculo sea el de mi
  modelo.
- H2: Como ingeniero quiero saber por qué no se calcula o no se malla mi modelo, con el dato y el sitio, sin
  buscarlo en un registro.
- H3: Como ingeniero quiero que un diálogo quepa en mi pantalla y no pierda ni mueva lo que escribo.
- H4: Como ingeniero quiero añadir fases a un modelo con pilotes, y escribir el tiempo de las fases en un solo
  sitio.
- H5: Como ingeniero quiero dibujar con el teclado como dice la barra, y revestir un túnel circular entero de una
  vez.
- H6: Como ingeniero quiero la tensión normal a lo largo de una línea, la pérdida de volumen de un túnel y la
  historia de la altura total en un punto.

## Requisitos funcionales (EARS)

- RF-1: CUANDO el usuario escribe un valor con unidad en cualquier diálogo, EL SISTEMA lo lee en las unidades
  del proyecto y lo guarda en SI (D3, D4).
- RF-2: EL SISTEMA enseña cada tiempo, salvo el dinámico, en la unidad de tiempo del proyecto (D5).
- RF-3: EL SISTEMA enseña en Factors by Stage, con cualquier número de fases, dónde actúa cada restricción (D6).
- RF-4: CUANDO se rechaza un cálculo o un mallado, EL SISTEMA abre la lista de problemas con el mensaje concreto
  y el diálogo donde se arregla (D7, D9).
- RF-5: SI el modelo está a medio dibujar, ENTONCES EL SISTEMA lo dice en la barra y sigue dibujando, sin
  excepción (D8).
- RF-6: EL SISTEMA dice los avisos del motor térmico en el idioma del lector (D11).
- RF-7: EL SISTEMA mantiene los botones de cada diálogo dentro de la pantalla (D12).
- RF-8: SI hay cambios sin aplicar, ENTONCES EL SISTEMA pregunta antes de descartarlos o aplicarlos (D14).
- RF-9: MIENTRAS el usuario escribe un número, EL SISTEMA dice si no lo es, en qué casilla (D15).
- RF-10: CUANDO el usuario inserta o borra una fase, EL SISTEMA ajusta las tablas por fase de pilotes e
  interfaces (D17).
- RF-11: MIENTRAS se prepara un cálculo, EL SISTEMA no congela la ventana (D20).
- RF-12: CUANDO el usuario pulsa Enter con la línea vacía durante un dibujo, EL SISTEMA termina el contorno (D23).
- RF-13: CUANDO el usuario elige todos los tramos de un contorno cerrado, EL SISTEMA crea una sola condición o un
  solo revestimiento de toda la frontera (D25).
- RF-14: EL SISTEMA escribe la leyenda con las cifras que distinguen sus marcas (D28).
- RF-15: CUANDO el usuario consulta una línea, EL SISTEMA da la tensión normal y la tangencial a ella (D32).
- RF-16: CUANDO el usuario pide la pérdida de volumen, EL SISTEMA da V_s, ΔA y V_L con su definición (D33).
- RF-17: EL SISTEMA guarda en el `.h5` las repeticiones de la caída frágil (D34) y la presión del agua en cada
  punto de junta (D37).
- RF-18: EL SISTEMA da la historia de un punto con las magnitudes del flujo y el tiempo en el eje (D35).
- RF-19: EL SISTEMA dibuja la deformada con las juntas XFEM abiertas (D38).
- RF-20: EL SISTEMA guarda el informe en PDF (D31) y exporta las tablas de estadística a CSV (D36).

## Validación numérica

- **Unidades** (D3, D4): las definiciones exactas de `ogr_core.units`. El caso 054 (SLP-46) montado en pies con
  los datos de su ficha guarda lo mismo que su modelo en SI.
- **Tiempo** (D5, D35): el caso 045 (Ferris, GW-23), en pies y horas, con la historia de h frente a la analítica.
- **005-03** (D32): el caso 005, Kirsch (Jaeger et al. 2007, ecs. 8.90–8.92), a lo largo de un radio.
- **006-02** (D33): una identidad (el teorema de la divergencia con un material incompresible, por deducir). La
  integral, además, contra un campo impuesto con área exacta.
- **036-11** (D37): la hidrostática en el caso 092.
- **037-03** (D38): la apertura dibujada igual a d_n × escala en un caso XFEM de la suite.
- **027-04** (D36) y **008-07** (D34): identidades con lo que el motor ya da.
- Lo demás es interfaz: no hay cálculo que validar. Cada opción nueva lleva su test de la regla 7.
- Lo que la reproducción del programa de referencia mida después con la ventana es una **comparación**, nunca
  una validación (AGENTS.md).

## Requisitos no funcionales

- Ningún diálogo pasa de la altura de una pantalla de 1080 px con los botones a la vista (D12).
- Preparar el cálculo de STR-31 no deja la ventana sin responder (D20).
- El tiempo de EJ-UNS-01 queda medido y dicho (D5).
- Todo texto nuevo con `tr()` y su traducción (regla 2); toda acción nueva en un menú (regla 3).
- Los tests de la ventana, sin pantalla y sin `exec()` (la guía, lista por componente).

## Casos límite

- Un modelo antiguo sin `time_unit` ni las unidades de permeabilidad nuevas: abre con s y m/s, como hoy.
- Un `.h5` antiguo sin códigos de avisos, sin repeticiones o sin presiones de junta: se lee y lo dice.
- Una variación con la profundidad con el datum vacío («bajo la capa»): solo convierte lo que hay.
- Una vuelta entera de un contorno con un solo tramo (un círculo de un arco): toda la frontera.
- Una línea de consulta que pasa por un vértice: cada tramo usa su dirección.
- La pérdida de volumen sin asiento (todo sube): V_s = 0, y se dice.
- Un elemento XFEM cortado en una esquina: el recorte puede dar una sola pieza.
- Factors by Stage con una sola fase y con 50.

## Fuera de alcance

- Lo que D1 manda a otras specs (REP-26, REP-12, REP-14, REP-28, REP-30, REP-07, REP-02 a REP-04, REP-09, I-40,
  I-60, REP-29, 018-09, I-19) y REP-11 y REP-13 (duda 2).
- Las reglas de validar el modelo (038, D24): aquí solo se enseñan.
- Imprimir y animar (D31); las magnitudes por fórmula y las trayectorias (D30); Excel (D36).
- Lo dinámico en la unidad del proyecto (D5, salvo que se elija la alternativa).
- Lo que se pide a OGR-GUI (D41).

## Criterios de finalización

- [x] Todos los RF con su test en verde
- [x] Los casos 005 (D3, D32), 045 (D35) y 054, dentro de su tolerancia, en la suite. La presión de las juntas y las
      caras XFEM (D37, D38) se miden en un modelo de test con agua en reposo: el caso 092 lleva una presión constante
      y no las pone a prueba
- [x] Todo texto nuevo con traducción española
- [x] La lista por componente de la guía, pasada por cada componente nuevo o cambiado y por los de la 037 (037-01):
      `lista-de-la-guia.md`
- [x] Lo que queda fuera, anotado en `spec/pendientes.md` (040-01 a 040-04); las 31 entradas, y REP-27 y REP-29,
      marcadas
- [x] Toda acción nueva en un menú
- [x] La carpeta, en `spec/completed/` con las rutas que la citan, por el encargo de la propietaria

## Dudas abiertas

Ninguna: las ocho, resueltas en «Revisión del 2027-01-01».
