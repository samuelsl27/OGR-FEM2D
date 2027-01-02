# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the messages of the operations (``api/messages.py``,
``FEM_MESSAGES``): the key is the English template, its fields kept."""

ES = {
    "The model refuses it ({count} problems): {first}":
        "El modelo lo rechaza ({count} problemas): {first}",
    "The model refuses it: {first}": "El modelo lo rechaza: {first}",
    "Every problem, with its rule and where, is in the details.":
        "Cada problema, con su regla y dónde, está en los detalles.",
    "The file cannot be read ({count} problems): {first}":
        "El archivo no se puede leer ({count} problemas): {first}",
    "The file cannot be read: {first}": "El archivo no se puede leer: {first}",
    "{name}: OGR FEM2D opens .ogrfem2d, .ogr (OGR Slip2D) and .dxf files.":
        "{name}: OGR FEM2D abre archivos .ogrfem2d, .ogr (OGR Slip2D) y .dxf.",
    "{name}: a model is saved as .ogrfem2d.": "{name}: un modelo se guarda como .ogrfem2d.",
    "Model {model} has no file yet.": "El modelo {model} todavía no tiene archivo.",
    "Give the path to save it to.": "Da la ruta donde guardarlo.",
    "Model {model} has unsaved changes.": "El modelo {model} tiene cambios sin guardar.",
    "Save it (project_save), or close it with discard_changes=true.":
        "Guárdalo (project_save), o ciérralo con discard_changes=true.",
    "history action": "acción de la historia",
    "steps must be between 1 and 200.": "steps tiene que estar entre 1 y 200.",
    "{where} must be text.": "{where} tiene que ser texto.",
    "argument of {op}": "argumento de {op}",
    "A stretch of a boundary needs both its start and its end, or neither (all of it).":
        "Un tramo de un contorno necesita su inicio y su fin, o ninguno (todo el contorno).",
    "Give a stretch of a boundary (boundary, start, end) or a vertex, one of the two.":
        "Da un tramo de un contorno (boundary, start, end) o un vértice, uno de los dos.",
    'variations is a list of {{"parameter", "reference", "datum", "rate", "cutoff", "table"}}, '
    'the table a list of rows [elevation, value].':
        'variations es una lista de {{"parameter", "reference", "datum", "rate", "cutoff", '
        '"table"}}, y la tabla, una lista de filas [cota, valor].',
    "{what} is a list of {{\"inclination\", \"property\"}}: degrees from x to the trace of the "
    "planes, anticlockwise, and the id of a joint property.":
        "{what} es una lista de {{\"inclination\", \"property\"}}: los grados desde x hasta la "
        "traza de los planos, en sentido antihorario, y el id de una propiedad de junta.",
    "sh_table is a list of rows [kappa, phi, c] of numbers (phi in degrees, c in kPa).":
        "sh_table es una lista de filas [kappa, phi, c] de números (phi en grados, c en kPa).",
    'arcs[{index}] must be {{"segment": k, "centre": [x, y]}}.':
        'arcs[{index}] tiene que ser {{"segment": k, "centre": [x, y]}}.',
    "Give the vertices of the boundary: a list of two points or more.":
        "Dé los vértices del contorno: una lista de dos puntos o más.",
    "Give the radius or a point the circle goes through, one of the two.":
        "Da el radio o un punto por el que pase el círculo, uno de los dos.",
    "There is no place {index} for a stage: there are {count} stages, from 0 to {count}.":
        "No hay lugar {index} para una fase: hay {count} fases, de 0 a {count}.",
    'strata[{index}] must be {{"bottom", "unit_weight", "k", "kz"}}.':
        'strata[{index}] tiene que ser {{"bottom", "unit_weight", "k", "kz"}}.',
    "A point load is at a vertex: give vertex, not boundary.":
        "Una carga puntual está en un vértice: da vertex, no boundary.",
    "A distributed load is on a stretch of a boundary: give boundary (and start, end), not vertex.":
        "Una carga repartida está en un tramo de un contorno: da boundary (y start, end), no "
        "vertex.",
    "Job {job} is not one of meshing.": "El trabajo {job} no es de mallado.",
    "Job {job} has not made its mesh: it is {state}.":
        "El trabajo {job} no ha hecho su malla: está {state}.",
    "Model {model} changed while it was being meshed.":
        "El modelo {model} cambió mientras se mallaba.",
    "Mesh it again (mesh_generate).": "Vuelve a mallarlo (mesh_generate).",
    "{name} is both given and cleared.": "{name} se da y se borra a la vez.",
    'windows[{index}] must be {{"polygon": [[x, y], ...], "size": h}}.':
        'windows[{index}] tiene que ser {{"polygon": [[x, y], ...], "size": h}}.',
    'automatic must be {{"desired_iterations", "first", "largest", "smallest"}}.':
        'automatic tiene que ser {{"desired_iterations", "first", "largest", "smallest"}}.',
    "Give the stage or last_stage, not both.": "Da la fase o last_stage, no las dos.",
    "Give correlated_with or uncorrelated, not both.":
        "Da correlated_with o uncorrelated, no los dos.",
    "A statistic at a point needs its x and y.": "Un estadístico en un punto necesita su x y su y.",
    "Give a sample or a trial, not both.": "Da una muestra o una prueba, no las dos.",
    "A curve of error along a line needs its points_xy.":
        "Una curva de error a lo largo de una línea necesita sus points_xy.",
    "These results keep no sample: Statistics > Probabilistic Settings, «Keep every "
    "sample», then Compute.":
        "Estos resultados no guardan ninguna muestra: Estadística > Ajustes del análisis "
        "probabilístico, «Guardar cada muestra», y luego Calcular.",
    "The results have no statistics to give: {what}.":
        "Los resultados no tienen estadísticos que dar: {what}.",
    "Statistics > Probabilistic Settings: activate the analysis, give its random "
    "variables (Statistics > Random Variables) and compute.":
        "Estadística > Ajustes del análisis probabilístico: actívalo, da sus variables "
        "aleatorias (Estadística > Variables aleatorias) y calcula.",
    "Give hu or clear it, not both.": "Da hu o bórralo, no las dos cosas.",
    "Clear the hydraulic property alone, without values.":
        "Borra la propiedad hidráulica sola, sin valores.",
    "A condition {kind} needs its value.": "Una condición {kind} necesita su valor.",
    "A condition {kind} has no value.": "Una condición {kind} no tiene valor.",
    "Give max_switches or core_switches, not both.":
        "Da max_switches o core_switches, no las dos cosas.",
    "A new annotation needs its kind and its points.":
        "Una anotación nueva necesita su clase y sus puntos.",
    "A new discharge section needs its vertices.":
        "Una sección de descarga nueva necesita sus vértices.",
    "Stage {stage} has no flow: no material takes its pore pressure from it.":
        "La fase {stage} no tiene flujo: ningún material toma de él su presión intersticial.",
    "Give points_xy or count, one of the two.": "Da points_xy o count, uno de los dos.",
    "A quantity of the flow is asked at a point (kind at, with x and y): flow_section and "
    "flow_lines ask the rest.":
        "Una magnitud del flujo se pregunta en un punto (kind at, con x e y): flow_section y "
        "flow_lines preguntan lo demás.",
    "The flow cannot be solved: {what}": "El flujo no se puede resolver: {what}",
    "Stage {stage} has no heat: the thermal analysis is not enabled, or the stage was not "
    "solved.":
        "La fase {stage} no tiene calor: el análisis térmico no está activado, o la fase no se "
        "resolvió.",
    "The heat cannot be solved: {what}": "El calor no se puede resolver: {what}",
    "The thermal analysis is not enabled (thermal_settings, enabled=true).":
        "El análisis térmico no está activado (thermal_settings, enabled=true).",
    "values is {{stage id: value}}.": "values es {{id de la fase: valor}}.",
    "points_xyt is a list of [x, y, T].": "points_xyt es una lista de [x, y, T].",
    "freezing is an object of the water that freezes (an empty one removes it).":
        "freezing es un objeto con el agua que se hiela (uno vacío la quita).",
    "A quantity of the heat is asked at a point (kind at, with x and y) or along a polyline "
    "(kind line, with points_xy).":
        "Una magnitud del calor se pide en un punto (kind at, con x e y) o a lo largo de una "
        "polilínea (kind line, con points_xy).",
    "Give surface (one for every stage) or surfaces (a list, one per stage), not both.":
        "Da surface (una para todas las fases) o surfaces (una lista, una por fase), no las dos.",
    "materials is a list of the ids of the materials that take the water surface.":
        "materials es una lista con los id de los materiales que toman la superficie de agua.",
    "The points of the grid are [[x, y, value], ...].":
        "Los puntos de la rejilla son [[x, y, valor], ...].",
    "Give the stage or the trial, not both.": "Da la fase o la prueba, no las dos.",
    "These results have no strength reduction: activate it (ssr_configure) and calculate again.":
        "Estos resultados no tienen reducción de resistencia: actívala (ssr_configure) y calcula "
        "otra vez.",
    "Trial {trial} (F = {factor}) did not converge: it has no fields, only its row "
    "(results_open).":
        "La prueba {trial} (F = {factor}) no convergió: no tiene campos, solo su fila "
        "(results_open).",
    "Model {model} has no file: the results are written beside it.":
        "El modelo {model} no tiene archivo: los resultados se escriben junto a él.",
    "Save it first (project_save).": "Guárdalo antes (project_save).",
    "Model {model} has changes that are not in its file.":
        "El modelo {model} tiene cambios que no están en su archivo.",
    "Save it first (project_save): the results carry the file's fingerprint, and would be "
    "stale at once.":
        "Guárdalo antes (project_save): los resultados llevan la huella del archivo, y nacerían "
        "obsoletos.",
    "The results are {status} ({message}).": "Los resultados están {status} ({message}).",
    "A value at a point needs x and y.": "Un valor en un punto necesita x e y.",
    "Calculate the model again (analysis_run), or read them as they are with "
    "allow_invalid=true: every answer then says their state.":
        "Calcula otra vez el modelo (analysis_run), o léelos como están con allow_invalid=true: "
        "cada respuesta dice entonces su estado.",
    "The field cannot be drawn so: {what}": "El campo no se puede dibujar así: {what}",
    "These results have no mode of failure (they are of before v0.0.20): calculate again":
        "Estos resultados no tienen modo de rotura (son de antes de la v0.0.20): calcula otra vez",
    "The query cannot be made so: {what}": "La consulta no se puede hacer así: {what}",
    "A calculation is running in the window ({job}): {op} would change the model it "
    "calculates.":
        "Hay un cálculo en marcha en la ventana ({job}): {op} cambiaría el modelo que calcula.",
    "Wait for it to end (job_get, job_id={job}), or stop it (job_cancel).":
        "Espera a que termine (job_get, job_id={job}), o páralo (job_cancel).",
    "The sections of the report are not written to a file: ask for text or html.":
        "Las secciones del informe no se escriben en un archivo: pide texto o html.",
    # the lines of the report of a conversion (model/import_messages.py)
    "distributed load {name}: its ends are not on the external boundary":
        "carga repartida {name}: sus extremos no están en el contorno externo",
    "a vertex inserted in the external boundary at {point}, an end of the distributed load "
    "{name}":
        "un vértice añadido al contorno externo en {point}, un extremo de la carga repartida "
        "{name}",
    "line load {name}: its point is not on the external boundary":
        "carga lineal {name}: su punto no está en el contorno externo",
    "a vertex inserted in the external boundary at {point}, the point of the line load {name}":
        "un vértice añadido al contorno externo en {point}, el punto de la carga lineal {name}",
    "a region with no material in Slip2D": "una región sin material en Slip2D",
    "the region with material {material} at {point} had no assignment of its own in Slip2D "
    "(inherited, or Slip2D's first material)":
        "la región con el material {material} en {point} no tenía asignación propia en Slip2D "
        "(heredada, o el primer material de Slip2D)",
    "distributed load {name}: Slip2D's normal pointed out of the ground; brought with the sign "
    "changed (D6)":
        "carga repartida {name}: la normal de Slip2D apuntaba fuera del terreno; traída con el "
        "signo cambiado (D6)",
    "distributed load {name}: runs the other way round the external boundary; its angle to the "
    "boundary + 180 degrees":
        "carga repartida {name}: recorre el contorno externo al revés; su ángulo respecto al "
        "contorno + 180 grados",
    "line load {name}: {orientation} at a corner of the boundary, where the boundary has no one "
    "direction":
        "carga lineal {name}: {orientation} en una esquina del contorno, donde el contorno no "
        "tiene una sola dirección",
    "line load {name}: {orientation} turned into an angle of {angle} degrees from the horizontal":
        "carga lineal {name}: {orientation} convertida en un ángulo de {angle} grados desde la "
        "horizontal",
    "conditions: the sides and the bottom of the external boundary fixed in x and y, the surface "
    "free (as the reference program)":
        "condiciones: los lados y la base del contorno externo fijos en x e y, la superficie "
        "libre (como el programa de referencia)",
    "materials: E and nu not given; the model is not translated to the engine until they are "
    "(D16)":
        "materiales: E y nu sin dar; el modelo no pasa al motor hasta que se den (D16)",
    "field stress: none (constant, zero); the gravitational field under the real ground surface "
    "is Loading > Field Stress (spec 010)":
        "tensión de campo: ninguna (constante, cero); el campo gravitatorio bajo la superficie "
        "real del terreno está en Cargas > Tensión de campo (spec 010)",
    "one stage; the mesh settings by default (graded, six-node triangles, B = sqrt 2), "
    "boundary_nodes to be given":
        "una fase; los ajustes de malla por defecto (graduada, triángulos de seis nudos, "
        "B = raíz de 2), los nudos del contorno por dar",
    "{count} boundaries (1 external, {materials} material)":
        "{count} contornos (1 externo, {materials} de material)",
    "{count} materials (name, colour, unit weight)":
        "{count} materiales (nombre, color, peso específico)",
    "1 material (name, colour, unit weight)": "1 material (nombre, color, peso específico)",
    "{count} regions with their material": "{count} regiones con su material",
    "1 region with its material": "1 región con su material",
    "{count} loads": "{count} cargas",
    "1 load": "1 carga",
    "{count} water tables and piezometric lines": "{count} niveles freáticos y líneas piezométricas",
    "1 water table or piezometric line": "1 nivel freático o línea piezométrica",
    "the water surface {surface}: its vertices turned round (x growing)":
        "la superficie de agua {surface}: sus vértices dados la vuelta (x creciente)",
    "the water surface {surface}: its x goes back, more than one level over an x":
        "la superficie de agua {surface}: su x vuelve atrás, más de un nivel sobre una x",
    "the grid of pressures ({kind}, {count} points)": "la rejilla de presiones ({kind}, {count} puntos)",
    "the grid of pressures, which its groundwater method ({method}) does not read":
        "la rejilla de presiones, que su método de agua ({method}) no lee",
    "the suction of the grid: here u >= 0 (spec 010, D10)":
        "la succión de la rejilla: aquí u ≥ 0 (spec 010, D10)",
    "the conditions of its finite-element groundwater: they go by the nodes of its own "
    "mesh (spec 017, D14); give them again on the boundaries (Groundwater > Flow "
    "Conditions)":
        "las condiciones de su agua por elementos finitos: van por los nudos de su propia malla "
        "(spec 017, D14); dalas otra vez sobre los contornos (Agua > Condiciones del flujo)",
    "the hydraulic properties of the materials: Ks, K2/K1, the angle of K1 and the "
    "function k(psi) (spec 017, D14), and the retention and mv = Ss / gamma_w its file "
    "has (spec 018, D16)":
        "las propiedades hidráulicas de los materiales: Ks, K2/K1, el ángulo de K1 y la "
        "función k(ψ) (spec 017, D14), y la retención y mv = Ss/γw que trae su archivo "
        "(spec 018, D16)",
    "material {material}: its finite-element pore pressure, without a hydraulic property: it "
    "comes without water":
        "material {material}: su presión intersticial por elementos finitos, sin propiedad "
        "hidráulica: llega sin agua",
    "material {material}: its function k(psi) Simple has no published source: it comes "
    "constant (spec 017, D4)":
        "material {material}: su función k(ψ) Simple no tiene fuente publicada: llega "
        "constante (spec 017, D4)",
    "the excess pore pressure (B-bar)": "el exceso de presión intersticial (B-bar)",
    "the rapid drawdown": "el desembalse rápido",
    "the transient groundwater: its stages and their conditions go by the nodes of its "
    "own mesh; give the times of the stages and the conditions again (spec 018, D16)":
        "el agua transitoria: sus etapas y sus condiciones van por los nudos de su propia "
        "malla; da otra vez los tiempos de las fases y las condiciones (spec 018, D16)",
    "material {material}: its pore pressure method is not one this program knows: it comes "
    "without water":
        "material {material}: su método de presión intersticial no es uno que este programa "
        "conozca: llega sin agua",
    "material {material}: no water surface of its kind: it comes without water":
        "material {material}: ninguna superficie de agua de su clase: llega sin agua",
    "material {material}: it named no water surface; it takes {surface}, the first of its kind, "
    "as the core resolves it, now written (spec 010, D11)":
        "material {material}: no nombraba superficie de agua; toma {surface}, la primera de su "
        "clase, como la resuelve el núcleo, ahora escrita (spec 010, D11)",
    "material {material}: the unsaturated strength (phi_b)":
        "material {material}: la resistencia no saturada (phi_b)",
    "material {material}: the undrained behaviour": "material {material}: el comportamiento no drenado",
    "the water of the materials: method, Hu, ru, constant u, grid switch, saturated weight; "
    "gamma_w and Hu of the model":
        "el agua de los materiales: método, Hu, ru, u constante, uso de la rejilla, peso saturado; "
        "γw y Hu del modelo",
    "material {material}: its {criterion} strength, as the {law} law (spec 008, RF-15)":
        "material {material}: su resistencia {criterion}, como la ley {law} (spec 008, RF-15)",
    "material {material}: its strength ({criterion}) has no law here: it comes elastic":
        "material {material}: su resistencia ({criterion}) no tiene ley aquí: llega elástico",
    "material {material}: dilatancy 0 and no tension cut-off (spec 008, D4), as Slip2D":
        "material {material}: dilatancia 0 y sin límite de tracción (spec 008, D4), como Slip2D",
    "{count} boundaries of type {kind}": "{count} contornos del tipo {kind}",
    "1 boundary of type {kind}": "1 contorno del tipo {kind}",
    "{count} supports": "{count} soportes",
    "1 support": "1 soporte",
    "the seepage mesh and its results": "la malla de filtración y sus resultados",
    "the seismic coefficients, in the stage: kh {kh} (x to the right), kv {kv} (up) "
    "(spec 020, D5)":
        "los coeficientes sísmicos, en la fase: kh {kh} (x a la derecha), kv {kv} (arriba) "
        "(spec 020, D5)",
    "the excess pore pressure of the seismic load (limit equilibrium)":
        "el exceso de presión intersticial del sismo (equilibrio límite)",
    "{count} seismic records": "{count} registros sísmicos",
    "1 seismic record": "1 registro sísmico",
    "the tension crack {name}, its water {water} (spec 020, D2, D3)":
        "la grieta de tracción {name}, su agua {water} (spec 020, D2, D3)",
    "the water of the tension crack by {mode}: it comes dry (spec 020, D21)":
        "el agua de la grieta de tracción por {mode}: llega seca (spec 020, D21)",
    "the tension crack {name}: its x goes back, and a crack here has one bottom in every "
    "vertical (spec 020, D2)":
        "la grieta de tracción {name}: su x retrocede, y aquí una grieta tiene un fondo en cada "
        "vertical (spec 020, D2)",
    "the analysis settings: methods, searches, statistics":
        "los ajustes del análisis: métodos, búsquedas, estadística",
    "layer {layer} ({count} entities): not one of the four kinds of boundary":
        "capa {layer} ({count} entidades): no es de ninguno de los cuatro tipos de contorno",
    "layer {layer} (1 entity): not one of the four kinds of boundary":
        "capa {layer} (1 entidad): no es de ninguno de los cuatro tipos de contorno",
    "layer {layer}: {count} SPLINE came as straight pieces (the core's reader flattens them; the "
    "mid-side nodes will be on the chords)":
        "capa {layer}: {count} SPLINE llegaron como tramos rectos (el lector del núcleo las "
        "aplana; los nudos intermedios quedarán en las cuerdas)",
    "{count} {key}: {reason}; not read": "{count} {key}: {reason}; no leído",
    "not in the plane of the drawing (its extrusion leans away from Z)":
        "fuera del plano del dibujo (su extrusión se aparta de Z)",
    "could not be read (a malformed entity)": "no se pudo leer (una entidad mal formada)",
    "fewer than two distinct points": "menos de dos puntos distintos",
    "the core's reader does not read this type": "el lector del núcleo no lee este tipo",
    "{count} boundaries: {kinds}; {arcs} pieces of arc":
        "{count} contornos: {kinds}; {arcs} trozos de arco",
    "1 boundary: {kinds}; {arcs} pieces of arc": "1 contorno: {kinds}; {arcs} trozos de arco",
    "{count} external": "externos: {count}",
    "{count} material": "de material: {count}",
    "{count} excavation": "excavaciones: {count}",
    "1 excavation": "excavaciones: 1",
    "{count} stage": "de fase: {count}",
    "normal to the boundary": "normal al contorno",
    "vertical": "vertical",
    "horizontal": "horizontal",
    "at an angle from the horizontal": "con un ángulo desde la horizontal",
    "at an angle to the boundary": "con un ángulo respecto al contorno",
    "materials, assignments, stages, conditions and loads: none, the user's to give":
        "materiales, asignaciones, fases, condiciones y cargas: ninguno, los da el usuario",
    "components: a list of objects, each with E, nu, thickness or area and inertia, and "
    "optionally tension, compression and unit_weight":
        "components: una lista de objetos, cada uno con E, nu, thickness o area e inertia, y "
        "si se quiere tension, compression y unit_weight",
    "hinges: a list of points [x, y]": "hinges: una lista de puntos [x, y]",
    # the dynamic analysis (spec 028)
    "{name} cannot be read as a record: {what}.": "{name} no se puede leer como registro: {what}.",
    "Give one point (at), or a line of them (start, end and n).":
        "Da un punto (at) o una línea de ellos (start, end y n).",
    "Ask for at least one frequency.": "Pide al menos una frecuencia.",
    "N, V and M are kept at the history points on a liner, and this one is on none that is "
    "installed in a dynamic stage.":
        "N, V y M se guardan en los puntos de historia que están sobre un revestimiento, y este no "
        "está sobre ninguno instalado en una fase dinámica.",
    "Add a history point on the liner and calculate again.":
        "Añada un punto de historia sobre el revestimiento y calcule otra vez.",
    "The results have no dynamic stage.": "Los resultados no tienen ninguna fase dinámica.",
    "Make a stage dynamic (stage_dynamic), add history points and calculate.":
        "Haz dinámica una fase (stage_dynamic), añade puntos de control y calcula.",
    'A liner property is not well given: its components need E, ν and a thickness (or an area and an inertia), and the J of a geosynthetic counts only with Geosynthetic chosen in Beam: Support > Liner Properties.':
        'Una propiedad de revestimiento no está bien dada: sus componentes necesitan E, ν y un espesor (o un área y una inercia), y la J de un geosintético solo cuenta con Geosintético elegido en Viga: Soporte > Propiedades de revestimiento.',
    'The kind of mesh is not one the program knows: Mesh > Mesh Setup.':
        'El tipo de malla no es uno que el programa conozca: Malla > Ajustes de la malla.',
    'The element does not go with this mesh: quadrilaterals are only of a mapped mesh: Mesh > Mesh Setup.':
        'El elemento no va con esta malla: los cuadriláteros son solo de una malla mapeada: Malla > Ajustes de la malla.',
    'The quality bound B is not one the mesher takes (√2 or more, and only in a graded or uniform mesh): Mesh > Mesh Setup.':
        'La cota de calidad B no es una que el mallador acepte (√2 o más, y solo en una malla graduada o uniforme): Malla > Ajustes de la malla.',
    'The size of the elements is missing or is not well given: «Element size» or «Number of elements» in Mesh > Mesh Setup.':
        'El tamaño de los elementos falta o no está bien dado: «Tamaño del elemento» o «Número de elementos» en Malla > Ajustes de la malla.',
    'The largest size is not a length above 0, or is not of this kind of mesh: Mesh > Mesh Setup.':
        'El tamaño máximo no es una longitud mayor que 0, o no es de este tipo de malla: Malla > Ajustes de la malla.',
    'The number of nodes of the boundaries is missing or is not enough: «Nodes on the external» (or «Nodes on the excavations») in Mesh > Mesh Setup.':
        'El número de nudos de los contornos falta o no llega: «Nudos en el externo» (o «Nudos en las excavaciones») en Malla > Ajustes de la malla.',
    'A refinement window is not well given: Mesh > Mesh Setup.':
        'Una ventana de refinamiento no está bien dada: Malla > Ajustes de la malla.',
    'A mapped mesh needs regions of four sides and no hole: divide this one into blocks with material boundaries, or choose a graded mesh in Mesh > Mesh Setup.':
        'Una malla mapeada necesita regiones de cuatro lados y sin huecos: divide esta en bloques con contornos de material, o elige una malla graduada en Malla > Ajustes de la malla.',
    'The opposite sides of a block of a mapped mesh take the same divisions, and two sides here have others: Mesh > Segment Divisions.':
        'Los lados opuestos de un bloque de una malla mapeada llevan las mismas divisiones, y aquí dos lados llevan otras: Malla > Divisiones del segmento.',
    'A point of the model, at y = %s m, is above the surface of the field stress, %s m: give the surface of the ground in Loading > Field Stress.':
        'Un punto del modelo, en y = %s m, está por encima de la superficie de la tensión inicial, %s m: da la superficie del terreno en Cargas > Tensión de campo.',
    'The field stress with the real ground surface needs the K and the Kz of the material: Properties > Define Materials.':
        'La tensión inicial con la superficie real del terreno necesita la K y la Kz del material: Propiedades > Definir materiales.',
    'With the real ground surface, a material whose water comes from the finite-element flow cannot weigh saturated: Properties > Define Materials.':
        'Con la superficie real del terreno, un material cuya agua sale del flujo por elementos finitos no puede pesar saturado: Propiedades > Definir materiales.',
    'A geosynthetic needs its stiffness J: Support > Liner Properties.':
        'Un geosintético necesita su rigidez J: Soporte > Propiedades de revestimiento.',
    'Its component %s has no E or no ν. Give them or, when it is a geosynthetic, choose Geosynthetic in Beam: Support > Liner Properties.':
        'A su componente %s le falta E o ν. Dalos o, si es un geosintético, elige Geosintético en Viga: Soporte > Propiedades de revestimiento.',
    'This region has no material yet: assign one to it first, in Properties > Assign Properties.':
        'Esta región no tiene material todavía: asígnale uno antes, en Propiedades > Asignar propiedades.',
    'The model has no mesh yet: Mesh > Discretize and Mesh.':
        'El modelo no tiene malla todavía: Malla > Discretizar y mallar.',
    '(and %d more: Analysis > Check Model)': '(y %d más: Análisis > Comprobar el modelo)',
    'The drawing is not finished: %s': 'El dibujo está a medias: %s',
    'Not meshed: %s': 'Sin mallar: %s',
    'Checking the model': 'Comprobando el modelo',
    'Check Model...': 'Comprobar el modelo...',
    'Problems of the Model': 'Problemas del modelo',
    'Where': 'Dónde',
    'What, and where it is put right': 'Qué pasa y dónde se arregla',
    'Detail': 'Detalle (en inglés)',
    'Check Again': 'Comprobar otra vez',
    'Show on the Model': 'Enseñar en el modelo',
    'What has to be put right:': 'Lo que hay que arreglar:',
    'The model cannot be calculated yet. What has to be put right:':
        'El modelo todavía no se puede calcular. Lo que hay que arreglar:',
    'The model can be calculated. What to know before:':
        'El modelo se puede calcular. Lo que conviene saber antes:',
    'The model can be calculated: no problems.':
        'El modelo se puede calcular: no hay problemas.',
    'The model has changed since: Check Again.':
        'El modelo ha cambiado desde entonces: pulsa Comprobar otra vez.',
    'This problem is not of one place of the model.':
        'Este problema no es de un sitio concreto del modelo.',
    'This boundary does not divide a region yet: its ends have to meet another boundary.':
        'Este contorno todavía no divide ninguna región: sus extremos tienen que llegar a otro contorno.',
    '    The stage did not converge with its whole strength (F = 1): these trials say whether it does with a factor below 1.':
        '    La fase no ha convergido con toda su resistencia (F = 1): estos ensayos dicen si converge con un factor menor que 1.',
    'the iterations ran out': 'se acabaron las iteraciones',
    'a point could not be updated': 'un punto no se pudo actualizar',
    'the tangent is singular': 'la tangente es singular',
    'the line search failed': 'falló la búsqueda lineal',
    'the regularized path failed': 'falló el camino regularizado',
    'at (%.5g, %.5g) %s': 'en (%.5g, %.5g) %s',
    '{where} must be {{"insert": index}} or {{"delete": index}}.':
        '{where} tiene que ser {{"insert": índice}} o {{"delete": índice}}.',
    '{where} must be an object with some of name, time, consolidation, dynamic, initial_excess.':
        '{where} tiene que ser un objeto con alguno de name, time, consolidation, dynamic, initial_excess.',
    'stages_values has {given} entries, and the table has {count} stages: give one for each.':
        'stages_values tiene {given} entradas, y la tabla tiene {count} fases: da una por cada una.',
    'Give the id of a boundary; a list of them only for {ops}.':
        'Dé el identificador de un contorno; una lista de ellos solo para {ops}.',
    'material {material}: the points of its discrete function, as a table of c by elevation: those at the same elevation, by their mean, as its own interpolation does (spec 042, D32)':
        'material {material}: los puntos de su función discreta, como una tabla de c por cota: los de la misma cota, por su media, como hace su propia interpolación (spec 042, D32)',
}
