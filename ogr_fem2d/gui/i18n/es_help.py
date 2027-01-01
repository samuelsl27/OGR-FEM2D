# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the help (spec 006, T36; ``gui/help``). The names of the
menus and of their entries are those of ``es_menus``."""

ES = {
    # the pages' titles
    "The work, in order": "El trabajo, en orden",
    "Drawing the model": "Dibujar el modelo",
    "Meshing": "Mallar",
    "Calculating": "Calcular",
    "Interpreting the results": "Interpretar los resultados",
    "Units, signs and what decided a result": "Unidades, signos y lo que decidió un resultado",
    "The agent bridge": "El puente con el agente",
    "The validation cases": "Los casos de validación",
    "Materials, stages, loads and conditions": "Materiales, fases, cargas y condiciones",
    # start
    "2-D geotechnical analysis by finite elements: stresses and displacements in plane strain "
    "or axisymmetry, by stages of construction.":
        "Análisis geotécnico 2D por elementos finitos: tensiones y desplazamientos en "
        "deformación plana o en axisimetría, por fases de construcción.",
    "The materials are elastic, isotropic or anisotropic, or follow a plastic law: Mohr-Coulomb, "
    "Drucker-Prager, Hoek-Brown, Cam-Clay, Duncan-Chang, the hardening-softening law, the jointed "
    "rock and Hardening Soil. The elements are triangles and quadrilaterals, linear or quadratic. "
    "The water is hydrostatic or comes from the finite-element flow, steady or transient, "
    "saturated or not; a material can be undrained or consolidate. The supports are liners, "
    "bolts, structural interfaces, piles and infinite boundaries; the joints follow the mesh or "
    "cut the elements (XFEM). The factor of safety by strength reduction, the dynamic analysis, "
    "the heat and the probabilistic analysis complete it.":
        "Los materiales son elásticos, isótropos o anisótropos, o siguen una ley plástica: "
        "Mohr-Coulomb, Drucker-Prager, Hoek-Brown, Cam-Clay, Duncan-Chang, la ley con "
        "endurecimiento y ablandamiento, la roca diaclasada y Hardening Soil. Los elementos son "
        "triángulos y cuadriláteros, lineales o cuadráticos. El agua es hidrostática o sale del "
        "flujo por elementos finitos, estacionario o transitorio, saturado o no; un material "
        "puede ser no drenado o consolidar. Los sostenimientos son revestimientos, bulones, "
        "interfaces estructurales, pilotes y contornos infinitos; las juntas siguen la malla o "
        "cortan los elementos (XFEM). El factor de seguridad por reducción de resistencia, el "
        "análisis dinámico, el calor y el análisis probabilístico lo completan.",
    "Each calculation has its page under Calculations, with its sources, the values by default "
    "that change its result and the validation cases that check it; each menu has its page, with "
    "every entry; F1 in a dialog opens the page of what it sets.":
        "Cada cálculo tiene su página en Cálculos, con sus fuentes, los valores por defecto que "
        "cambian su resultado y los casos de validación que lo comprueban; cada menú tiene su "
        "página, con todas sus entradas; F1 en un diálogo abre la página de lo que ajusta.",
    # the model
    "Analysis > Project Settings sets the analysis (plane strain or axisymmetry), the units "
    "shown and the title. Every value is kept in m, kN and kPa; the units shown only change "
    "how they are written.":
        "Análisis > Ajustes del proyecto fija el análisis (deformación plana o axisimetría), "
        "las unidades que se muestran y el título. Todo valor se guarda en m, kN y kPa; las "
        "unidades que se muestran solo cambian cómo se escribe.",
    "Boundaries > Add External, Add Excavation, Add Material Boundary, Add Stage Boundary and "
    "Add Circular Excavation draw by clicks or by typed points. In the X, Y field of the status "
    "bar: x, y (decimals with a point), @dx, dy from the last point, or @distance<angle "
    "in degrees, then Enter. A (Arc) draws an arc through a point; T (Enter Coordinates) takes "
    "a table; Enter finishes, Esc cancels, Backspace undoes the last vertex.":
        "Contornos > Añadir externo, Añadir excavación, Añadir contorno de material, Añadir "
        "contorno de fase y Añadir excavación circular dibujan con clics o con puntos "
        "escritos. En el campo X, Y de la barra de estado: x, y (los decimales con punto), "
        "@dx, dy desde el último punto, o @distancia<ángulo en grados, y después Intro. A "
        "(Arco) dibuja un arco por un punto; T (Introducir coordenadas) toma una tabla; Intro "
        "termina, Esc cancela y Retroceso deshace el último vértice.",
    "Where a boundary cuts another, a vertex is put in both.":
        "Donde un contorno corta a otro, se pone un vértice en los dos.",
    "Properties > Define Materials gives E, nu, the unit weight and the initial loading of "
    "each material; Assign Properties puts one in a region by a click, or excavates or fills "
    "a region, from the stage shown on or in that stage only.":
        "Propiedades > Definir materiales da E, nu, el peso específico y la carga inicial de "
        "cada material; Asignar propiedades pone uno en una región con un clic, o excava o "
        "rellena una región, desde la fase que se muestra o solo en esa fase.",
    "Each material has its law, chosen in the same dialog, with its parameters and their "
    "defaults written: the dilatancy 0 (below the associated flow the result says it can "
    "depend on the steps and the mesh), no tension cut-off, the plane strain match of "
    "Drucker-Prager. Hoek-Brown is given by mb, s and a or by GSI, mi and D. In the "
    "interpretation, View > Yielded Points marks the points that yielded, a cross for shear "
    "and a circle for tension, and the strength factor is one more quantity.":
        "Cada material tiene su ley, que se elige en el mismo diálogo, con sus parámetros y sus "
        "valores por defecto escritos: la dilatancia 0 (por debajo del flujo asociado el "
        "resultado dice que puede depender de los escalones y de la malla), sin límite de "
        "tracción, el ajuste en deformación plana de Drucker-Prager. Hoek-Brown se da por mb, s "
        "y a o por GSI, mi y D. En la interpretación, Ver > Puntos plastificados marca los "
        "puntos que plastificaron, una cruz el corte y un círculo la tracción, y el factor de "
        "resistencia es una magnitud más.",
    "Analysis > Add Stage, Rename Stage and Delete Stage make the stages; the tabs below the "
    "canvas choose the one shown.":
        "Análisis > Añadir fase, Renombrar fase y Borrar fase hacen las fases; las pestañas "
        "bajo el lienzo eligen la que se muestra.",
    "Loading > Field Stress gives the initial stresses; Add Distributed Load and Add Point "
    "Load go on segments or vertices, with Factors by Stage. Displacements restrains or "
    "imposes them on the boundaries; External Default is what the external boundary has "
    "where nothing else is said.":
        "Cargas > Tensión de campo da las tensiones iniciales; Añadir carga repartida y "
        "Añadir carga puntual van en tramos o en vértices, con Factores por fase. "
        "Desplazamientos los restringe o los impone en los contornos; Por defecto del externo "
        "es lo que tiene el contorno externo donde no se dice otra cosa.",
    "Loads and imposed displacements are given in totals for each stage: the program works "
    "out what changes from one stage to the next.":
        "Las cargas y los desplazamientos impuestos se dan en totales de cada fase: el programa "
        "calcula lo que cambia de una fase a la siguiente.",
    # the mesh
    "Mesh > Mesh Setup chooses the mesh type (graded or uniform), the element type (triangles "
    "of three or six nodes), the quality bound, the nodes on the excavations or the element "
    "size, and the refinement windows. Segment Divisions fixes the nodes of a segment.":
        "Malla > Ajustes de la malla elige el tipo de malla (graduada o uniforme), el tipo de "
        "elemento (triángulos de tres o seis nudos), la cota de calidad, los nudos en las "
        "excavaciones o el tamaño del elemento, y las ventanas de refinado. Divisiones del "
        "segmento fija los nudos de un segmento.",
    "Meshing is two steps: Discretize puts the nodes on the boundaries, and Discretize and "
    "Mesh (Ctrl+M) makes the elements. A mesh is part of the model and is saved with it; "
    "Reset Mesh removes it.":
        "Mallar son dos pasos: Discretizar pone los nudos en los contornos, y Discretizar y "
        "mallar (Ctrl+M) hace los elementos. La malla es parte del modelo y se guarda con él; "
        "Quitar la malla la quita.",
    "A case fixes its mesh: a different mesh is a different case.":
        "Un caso fija su malla: otra malla es otro caso.",
    # calculating
    "Analysis > Compute (F9) calculates the saved model (it asks to save it first if it has "
    "changes) in a process of its own: the window goes on, and Window > Calculation shows the "
    "queue, the stage being solved with its step, its iteration and its residual, the log and "
    "the summary. Cancel stops it at its next iteration, or stops the process.":
        "Análisis > Calcular (F9) calcula el modelo guardado (si tiene cambios, pide guardarlo "
        "antes) en un proceso propio: la ventana sigue, y Ventana > Cálculo muestra la cola, "
        "la fase que se resuelve con su escalón, su iteración y su residuo, el registro y el "
        "resumen. Cancelar lo para en su próxima iteración, o para el proceso.",
    "Analysis > Calculation Settings sets how every stage is solved: the tolerance, the "
    "iterations of an increment, the steps of a stage (equal, by load factors or of automatic "
    "size), the cuts of an increment that does not converge and the line search. They change "
    "the result once a material yields, and are written with it; in a model whose materials "
    "are all elastic every stage is solved in one step and they change nothing.":
        "Análisis > Ajustes del cálculo fija cómo se resuelve cada fase: la tolerancia, las "
        "iteraciones de un incremento, los escalones de una fase (iguales, por factores de "
        "carga o de tamaño automático), las particiones de un incremento que no converge y la "
        "búsqueda lineal. Cambian el resultado en cuanto un material plastifica, y se escriben "
        "con él; en un modelo con todos los materiales elásticos cada fase se resuelve con un "
        "escalón y no cambian nada.",
    "Below the associated flow (psi < phi) a stage may not converge on a fine mesh. Then it is "
    "solved again by the regularized path: a viscous term in the return of those materials, "
    "relaxed with the load held and closed with the laws without it. It is on by default "
    "(Analysis > Calculation Settings > Non-associated flow), and the results say which stages "
    "took it. A stage above the collapse load still does not converge. Mohr-Coulomb and "
    "Drucker-Prager have it; Hoek-Brown and the brittle drop do not.":
        "Por debajo del flujo asociado (psi < phi) una fase puede no converger en una malla "
        "fina. Entonces se resuelve otra vez por el camino regularizado: un término viscoso en "
        "el retorno de esos materiales, relajación con la carga quieta y cierre con las leyes "
        "sin él. Va encendido por defecto (Análisis > Ajustes del cálculo > Flujo no asociado), "
        "y el resultado dice qué fases lo tomaron. Una fase por encima de la carga de colapso "
        "sigue sin converger. Lo tienen Mohr-Coulomb y Drucker-Prager; Hoek-Brown y la caída "
        "frágil no.",
    "The results go to a file next to the model, with the same name and .h5. It carries the "
    "fingerprint of the model it is of: results of a model that changed since are said to be "
    "of another model, and shown as such, never as valid. A calculation that stopped keeps "
    "the stages it solved, and says so.":
        "Los resultados van a un archivo junto al modelo, con el mismo nombre y .h5. Lleva la "
        "huella del modelo del que son: los de un modelo que cambió después se dicen de otro "
        "modelo y se muestran así, nunca como válidos. Un cálculo que se paró guarda las fases "
        "que resolvió, y lo dice.",
    # interpreting
    "Analysis > Interpret (F10) opens the results: a tab per stage, the quantity chosen in the "
    "list, its contours and its legend. The legend says the quantity, its unit, its "
    "convention, the stage and where the values come from.":
        "Análisis > Interpretar (F10) abre los resultados: una pestaña por fase, la magnitud "
        "elegida en la lista, sus contornos y su leyenda. La leyenda dice la magnitud, su "
        "unidad, su convenio, la fase y de dónde salen los valores.",
    "Stresses and strains are recovered at the nodes, material by material (superconvergent "
    "patch recovery, Zienkiewicz and Taylor 2000, §14.4): a contact between two materials "
    "keeps a value on each side. Displacements are the finite-element field.":
        "Las tensiones y las deformaciones se recuperan en los nudos, material a material "
        "(recuperación por parches superconvergente, Zienkiewicz y Taylor 2000, §14.4): un "
        "contacto entre dos materiales guarda un valor a cada lado. Los desplazamientos son el "
        "campo de elementos finitos.",
    "Results > Contour Options sets the intervals, the palette and the range; the range is "
    "that of the stage, that of all stages, or one of your own, and always the whole range: a "
    "peak is never cut. Absolute Value draws the absolute value.":
        "Resultados > Opciones de contorno fija los intervalos, la paleta y el rango; el rango "
        "es el de la fase, el de todas las fases o uno propio, y siempre el rango entero: un "
        "pico nunca se recorta. Valor absoluto dibuja el valor absoluto.",
    "The value under the cursor is interpolated exactly at the point, not read off the "
    "colours.":
        "El valor bajo el cursor se interpola exactamente en el punto, no se lee de los "
        "colores.",
    "Query: along a line or a polyline, on a boundary (or at a distance to one side of it), at "
    "every node, or at a point through the stages. Each query has its table, its chart and its "
    "export, and says what decided it.":
        "Consulta: a lo largo de una línea o de una polilínea, sobre un contorno (o a una "
        "distancia a un lado de él), en todos los nudos, o en un punto a lo largo de las fases. "
        "Cada consulta tiene su tabla, su gráfico y su exportación, y dice lo que la decidió.",
    # conventions
    "Units: kept in m, kN and kPa; shown in the units of Project Settings.":
        "Unidades: se guardan en m, kN y kPa; se muestran en las de Ajustes del proyecto.",
    "Stresses and strains are shown compression positive and shortening positive, as is the "
    "custom in geotechnics; displacements are positive along +x and +y. The engine works "
    "tension positive: the change is made in one place.":
        "Las tensiones y las deformaciones se muestran con la compresión y el acortamiento "
        "positivos, como es costumbre en geotecnia; los desplazamientos son positivos según +x "
        "y +y. El motor trabaja con la tracción positiva: el cambio se hace en un solo sitio.",
    "In axisymmetry x is the radius and y the axis; the circumferential stress is sigma z, and "
    "reactions are of the whole ring.":
        "En axisimetría x es el radio e y el eje; la tensión circunferencial es sigma z, y las "
        "reacciones son del anillo entero.",
    "A value that changes the result without being drawn (the analysis, the default "
    "restraint, the initial loading, the settings of the mesh and of the engine) is said with "
    "the result: in the panel What decided it of the interpretation, in each query and in the "
    "report.":
        "Un valor que cambia el resultado sin estar dibujado (el análisis, la restricción por "
        "defecto, la carga inicial, los ajustes de la malla y del motor) se dice con el "
        "resultado: en el panel Lo que lo decidió de la interpretación, en cada consulta y en "
        "el informe.",
    # the bridge
    "Tools > Agent Bridge (MCP) lets the MCP server of this program work on the model of this "
    "window: what an agent does is drawn here and is undone with Edit > Undo. The bridge "
    "listens only on this computer, and only to who has its key, which is in a file only you "
    "can read.":
        "Herramientas > Puente con el agente (MCP) deja que el servidor MCP de este programa "
        "trabaje sobre el modelo de esta ventana: lo que hace un agente se dibuja aquí y se "
        "deshace con Edición > Deshacer. El puente solo escucha en este equipo, y solo a quien "
        "tiene su clave, que está en un archivo que solo tú puedes leer.",
    "While a calculation is running an agent can ask and follow it, but not edit: the results "
    "being written are of the model as it was.":
        "Con un cálculo en marcha un agente puede preguntar y seguirlo, pero no editar: los "
        "resultados que se escriben son del modelo tal como estaba.",
    # the cases
    "Each case is checked against an external reference (a closed solution, a published case "
    "or an identity), with a tolerance fixed before measuring. Their sheets are written in "
    "Spanish.":
        "Cada caso se comprueba contra una referencia externa (una solución cerrada, un caso "
        "publicado o una identidad), con una tolerancia fijada antes de medir. Sus fichas están "
        "escritas en español.",
    "The cases are not with this copy of the program: they are in the folder validacion/casos "
    "of its source repository.":
        "Los casos no están con esta copia del programa: están en la carpeta validacion/casos "
        "de su repositorio de fuentes.",
    "%s %% relative": "%s %% relativa",
    "%s absolute (over the case's scale)": "%s absoluta (sobre la escala del caso)",
    "a comparison, with no tolerance": "una comparación, sin tolerancia",
    "Case": "Caso",
    "Source": "Fuente",
    "Tolerance": "Tolerancia",
    "Sheet": "Ficha",
    "Open a copy of the model": "Abrir una copia del modelo",
    "Where the copy of the case goes": "Dónde va la copia del caso",
    "There is already a file %s: choose another folder.":
        "Ya hay un archivo %s: elige otra carpeta.",
    "The help follows no link out of it: %s": "La ayuda no sigue enlaces fuera de ella: %s",
    # the menu entry
    "Help Topics": "Temas de ayuda",
    # the strength reduction (spec 009, T19)
    "The strength reduction (SSR)": "La reducción de resistencia (SSR)",
    "The factor of safety by strength reduction (Griffiths and Lane 1999): the largest factor F "
    "with which the strengths c / F, tan φ / F and tan ψ / F still carry the stage. Each trial "
    "solves the stage of the SSR again, from the end of the stage before it, with the strengths "
    "reduced; a trial that does not converge is a failure, with the calculation settings of the "
    "model.":
        "El factor de seguridad por reducción de resistencia (Griffiths y Lane 1999): el mayor "
        "factor F con el que las resistencias c / F, tan φ / F y tan ψ / F todavía aguantan la "
        "fase. Cada prueba resuelve otra vez la fase del SSR, desde el final de la fase "
        "anterior, con las resistencias reducidas; una prueba que no converge es una rotura, con "
        "los ajustes del cálculo del modelo.",
    "Analysis > Strength Reduction turns it on, chooses its stage (the last by default) and how "
    "the factor is searched: up by the step and then halving down to the tolerance, or a sweep "
    "from the first factor to the last. Properties > Define Materials marks which materials are "
    "reduced; an elastic material is never reduced, and Hoek-Brown cannot be.":
        "Análisis > Reducción de resistencia la activa, elige su fase (por defecto la última) y "
        "cómo se busca el factor: subir con el paso y luego partir en dos hasta la tolerancia, o "
        "un barrido del primer factor al último. Propiedades > Definir materiales marca qué "
        "materiales se reducen; un material elástico no se reduce nunca, y Hoek-Brown no se "
        "puede reducir.",
    "Analysis > Add Search Area draws an area: the elements wholly outside every area are "
    "elastic in the trials, so the factor is that of the zone. An area of exclusion is the "
    "other way round. The areas do not enter the mesh.":
        "Análisis > Añadir área de búsqueda dibuja un área: los elementos enteros fuera de todas "
        "las áreas son elásticos en las pruebas, así que el factor es el de esa zona. Un área de "
        "exclusión es al revés. Las áreas no entran en la malla.",
    "Analysis > Calculation Settings > Processors to use: the trials run at once in that many "
    "processes; it changes no number, only the time.":
        "Análisis > Ajustes del cálculo > Procesadores a usar: las pruebas corren a la vez en esos "
        "procesos; no cambia ningún número, solo el tiempo.",
    "Compute does the stages and then the SSR: the window of the calculation shows each trial "
    "and the interval. In Interpret, the selector Trial shows the critical trial with the "
    "maximum shear strain by default; View > Displacement Vectors and Results > Strength "
    "Reduction Curve show its mechanism and the factor against the largest displacement of "
    "each trial.":
        "Calcular hace las fases y después el SSR: la ventana del cálculo enseña cada prueba y el "
        "intervalo. En Interpretar, el selector Prueba enseña por defecto la prueba crítica con "
        "la deformación de corte máxima; Ver > Vectores de desplazamiento y Resultados > Curva "
        "de la reducción de resistencia enseñan su mecanismo y el factor frente al mayor "
        "desplazamiento de cada prueba.",
    "The hardening-softening law (Vermeer and de Borst 1984) is Mohr-Coulomb with the friction and the cohesion mobilised with κ, the effective plastic strain: the source's law, with the limit φ, the intact c, εᶠ and εᶜ, or a table of κ, φ, c; the limit ψ gives φcv of Rowe's dilatancy, which contracts below it. Its state is in the interpretation: κ and the mobilised friction, cohesion and dilatancy, and Yielded Points marks in orange the points softening, where the result depends on the mesh.":
        'La ley de endurecimiento y ablandamiento (Vermeer y de Borst 1984) es un Mohr-Coulomb con el rozamiento y la cohesión movilizados con κ, la deformación plástica efectiva: la ley de la fuente, con el φ límite, la c intacta, εᶠ y εᶜ, o una tabla de κ, φ, c; el ψ límite da el φcv de la dilatancia de Rowe, que contrae por debajo de él. Su estado está en la interpretación: κ y el rozamiento, la cohesión y la dilatancia movilizados, y Puntos plastificados marca en naranja los que ablandan, donde el resultado depende de la malla.',
    'Modified Cam-Clay is given by M, λ, κ and N, the specific volume of the virgin line at p′ = p_ref (1 kPa by default), with G or ν constant and the initial surface by the OCR or by the preconsolidation pressure. Its state is in the interpretation: the preconsolidation pressure, the specific volume, the OCR and 2p′/pc (above 1 the wet side, below 1 the dry side), and Yielded Points marks in blue the points yielding on the dry side, where it softens and the result depends on the mesh.':
        'Cam-Clay modificado se da con M, λ, κ y N, el volumen específico de la línea virgen a p′ = p_ref (1 kPa por defecto), con G o ν constantes y la superficie inicial por el OCR o por la presión de preconsolidación. Su estado está en la interpretación: la presión de preconsolidación, el volumen específico, el OCR y 2p′/pc (por encima de 1 el lado húmedo, por debajo el seco), y Puntos plastificados marca en azul los que plastifican del lado seco, donde ablanda y el resultado depende de la malla.',
    # spec 032 (D8): the tree, the pages of the menus and of the calculations
    "Getting started": "Primeros pasos",
    "Calculations": "Cálculos",
    "Menus of the model window": "Menús de la ventana del modelo",
    "Menus of the interpretation": "Menús de la interpretación",
    "Validation cases": "Casos de validación",
    "Sources": "Fuentes",
    "Values by default that change the result": "Valores por defecto que cambian el resultado",
    "a comparison, not a validation": "una comparación, no una validación",
    "A menu of %s.": "Un menú de %s.",
    "the window of the model": "la ventana del modelo",
    "the interpretation window": "la ventana de interpretación",
    "Entry": "Entrada",
    "Key": "Tecla",
    "What it does": "Qué hace",
    "The models opened last, kept on this computer; Clear the List empties it.":
        "Los últimos modelos abiertos, guardados en este equipo; Vaciar la lista la vacía.",
    # spec 032 (D5, D19): About and Check for Updates
    "Core: ogr-core %s. Interface pieces: ogr-gui %s.":
        "Núcleo: ogr-core %s. Piezas de interfaz: ogr-gui %s.",
    "Licence: AGPL-3.0-or-later. This program comes with no warranty.":
        "Licencia: AGPL-3.0-or-later. Este programa se ofrece sin ninguna garantía.",
    "The source of this version: %s": "El código fuente de esta versión: %s",
    "Third-Party Notices...": "Avisos de terceros...",
    "Third-Party Notices": "Avisos de terceros",
    "This is OGR FEM2D %s.": "Esto es OGR FEM2D %s.",
    "The versions, with their installers and their notes, are published at %s.":
        "Las versiones, con sus instaladores y sus notas, se publican en %s.",
    "The program does not look for them itself: it contacts no server.":
        "El programa no las busca por su cuenta: no contacta con ningún servidor.",
    # spec 037 (D8)
    "The windows of the program open now; choosing one brings it to the front.":
        "Las ventanas del programa abiertas ahora; elegir una la trae al frente.",
    'The normal and the shear stress on a line (Query): those of the plane of the line, the normal one compression positive, the shear one positive from its first point to its last. At a corner of a polyline there is a value for each stretch.':
        'La tensión normal y la tangencial a una línea (Consulta): las del plano de la línea; la normal, con compresión positiva, y la tangencial, positiva desde su primer punto hasta el último. En una esquina de una polilínea hay un valor por cada tramo.',
    'Query > Volume Loss: V_s, the net settlement of the ground surface along x; the area the excavation loses, the displacement of its walls into the hole; and V_s over the area of the excavation. The first two are equal in a ground that does not change its volume, with base and sides that do not move along their normal.':
        'Consulta > Pérdida de volumen: V_s, el asiento neto de la superficie del terreno a lo largo de x; el área que pierde la excavación, el desplazamiento de sus paredes hacia el hueco; y V_s entre el área de la excavación. Los dos primeros son iguales en un terreno que no cambia de volumen, con una base y unos lados que no se mueven según su normal.',
    'Analysis > Report (F11) writes the model, the mesh, what decided the result and the results, and saves them as HTML, PDF or text.':
        'Análisis > Informe (F11) escribe el modelo, la malla, lo que decidió el resultado y los resultados, y los guarda en HTML, PDF o texto.',
}
