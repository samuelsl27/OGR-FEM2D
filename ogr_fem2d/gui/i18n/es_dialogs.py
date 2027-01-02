# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the dialogs of the model (spec 006, T23 onward)."""

ES = {
    # the Analysis menu and the stages
    "Project Settings...": "Ajustes del proyecto...",
    "Add Stage": "Añadir fase",
    "Rename Stage...": "Renombrar fase...",
    "Delete Stage": "Borrar fase",
    "Rename Stage": "Renombrar fase",
    "Stage %s": "Fase %s",
    "Name of the stage:": "Nombre de la fase:",
    "The only stage cannot be deleted: add another first.":
        "La única fase no se puede borrar: añade antes otra.",
    # the project settings
    "Project Settings": "Ajustes del proyecto",
    "General": "General",
    "Project Summary": "Resumen del proyecto",
    "A section of a long body: no strain out of the plane; a load is per metre out of the plane.":
        "Una sección de un cuerpo largo: sin deformación fuera del plano; una carga es por metro "
        "fuera del plano.",
    "A body of revolution: x is the radius and the axis is x = 0, so the model lies on x ≥ 0; "
    "a point load is of the whole ring.":
        "Un cuerpo de revolución: x es el radio y el eje es x = 0, así que el modelo está en "
        "x ≥ 0; una carga puntual es la de todo el anillo.",
    "Units": "Unidades",
    "Shown in": "Se muestra en",
    "The values are kept in m, kN and kPa: the unit system changes what is shown and how what is "
    "typed is read, never the values.":
        "Los valores se guardan en m, kN y kPa: el sistema de unidades cambia lo que se muestra y "
        "cómo se lee lo que se escribe, nunca los valores.",
    "Title": "Título",
    "Author": "Autor",
    "Date": "Fecha",
    "Notes": "Notas",
    "Apply": "Aplicar",
    # the calculation settings (spec 007, T14)
    "Calculation Settings...": "Ajustes del cálculo...",
    "Calculation Settings": "Ajustes del cálculo",
    "How every stage of the model is solved. These settings change the result once a material "
    "yields, and go with it.":
        "Cómo se resuelve cada fase del modelo. Estos ajustes cambian el resultado en cuanto un "
        "material plastifica, y van con él.",
    "Convergence": "Convergencia",
    "Tolerance": "Tolerancia",
    "The unbalanced force over the load of the stage (no unit).":
        "La fuerza desequilibrada entre la carga de la fase (sin unidad).",
    "Iterations allowed in one increment": "Iteraciones permitidas en un incremento",
    "Line search (Crisfield 1991)": "Búsqueda lineal (Crisfield 1991)",
    "Steps of a stage": "Escalones de una fase",
    "Equal steps": "Escalones iguales",
    "Load factors": "Factores de carga",
    "Increasing, between 0 and 1, the last one 1, with spaces between them: 0.25 0.5 1":
        "Crecientes, entre 0 y 1, el último 1, separados por espacios: 0.25 0.5 1",
    "Automatic size (Crisfield 1991)": "Tamaño automático (Crisfield 1991)",
    "Iterations desired in an increment": "Iteraciones deseadas en un incremento",
    "First increment": "Primer incremento",
    "Largest increment": "Mayor incremento",
    "Smallest increment": "Menor incremento",
    "The increments, as fractions of the load of the stage. Each one is sized by the "
    "iterations the one before took.":
        "Los incrementos, como fracciones de la carga de la fase. El tamaño de cada uno sale "
        "de las iteraciones que tomó el anterior.",
    "Cuts allowed in a stage": "Particiones permitidas en una fase",
    "An increment that does not converge is cut in two, this many times at most in the whole "
    "stage.":
        "Un incremento que no converge se parte en dos, como mucho este número de veces en "
        "toda la fase.",
    "In a model whose materials are all elastic, every stage is solved in one step and none "
    "of these settings changes the result.":
        "En un modelo con todos los materiales elásticos, cada fase se resuelve con un escalón "
        "y ninguno de estos ajustes cambia el resultado.",
    "Non-associated flow (psi < phi)": "Flujo no asociado (psi < phi)",
    "Regularized path": "Camino regularizado",
    "Apex without dilatancy": "Vértice sin dilatancia",
    "The regularized path": "El camino regularizado",
    "Regularized path when a stage does not converge":
        "Camino regularizado cuando una fase no converge",
    "Viscous term over its threshold (kappa)": "Término viscoso sobre su umbral (kappa)",
    "Relaxations allowed": "Relajaciones permitidas",
    "A stage with a material of psi < phi that does not converge is solved again with a viscous "
    "term in its return, relaxed with the load held and closed without it. A stage above the "
    "collapse load still does not converge.":
        "Una fase con un material de psi < phi que no converge se resuelve otra vez con un "
        "término viscoso en su retorno, se relaja con la carga quieta y se cierra sin él. Una "
        "fase por encima de la carga de colapso sigue sin converger.",
    "Regularized path %s, kappa %s, %d relaxations.":
        "Camino regularizado %s, kappa %s, %d relajaciones.",
    "Defaults of the program: tolerance %s, %d iterations, %d equal steps, %d cuts, line "
    "search %s.":
        "Valores por defecto del programa: tolerancia %s, %d iteraciones, %d escalones iguales, "
        "%d particiones, búsqueda lineal %s.",
    "on": "activada",
    "off": "desactivada",
    "Restore Defaults": "Restaurar los valores por defecto",
    "Writes the defaults of the program in the dialog; Apply puts them in the model.":
        "Escribe en el diálogo los valores por defecto del programa; Aplicar los pone en el "
        "modelo.",
    "The tolerance must be a number, as 1e-7.": "La tolerancia tiene que ser un número, como 1e-7.",
    "The load factors must be numbers with spaces between them, as 0.25 0.5 1.":
        "Los factores de carga tienen que ser números separados por espacios, como 0.25 0.5 1.",
    "The load factors are still to be given.": "Faltan por dar los factores de carga.",
    "The automatic size needs its desired iterations and its first and largest increments.":
        "El tamaño automático necesita sus iteraciones deseadas y sus incrementos primero y "
        "mayor.",
    # the field stress
    "Field Stress...": "Tensión de campo...",
    "Field Stress": "Tensión de campo",
    "Constant": "Constante",
    "Gravity": "Gravitatoria",
    "Field stress type:": "Tipo de tensión de campo:",
    "Constant field (compression positive)": "Campo constante (compresión positiva)",
    "σ1, major in the plane (compression +)": "σ1, mayor en el plano (compresión +)",
    "σ3, minor in the plane (compression +)": "σ3, menor en el plano (compresión +)",
    "σz, out of the plane (compression +)": "σz, fuera del plano (compresión +)",
    "Angle of σ1 from the horizontal (anticlockwise)":
        "Ángulo de σ1 con la horizontal (antihorario)",
    "In axisymmetry σz is the hoop stress σθ: the field needs σr = σθ and τrz = 0 (radial "
    "equilibrium), so σ1 horizontal at 0° (or σ3 at 90°) equal to σz.":
        "En axisimetría σz es la tensión circunferencial σθ: el campo necesita σr = σθ y "
        "τrz = 0 (equilibrio radial), así que σ1 horizontal a 0° (o σ3 a 90°) igual a σz.",
    "Gravitational field (compression positive)": "Campo gravitatorio (compresión positiva)",
    "Elevation of the ground surface": "Cota de la superficie del terreno",
    "The strata from the top down, each to its bottom: σv is the weight of what is above, "
    "σh = K σv in the plane and σz = Kz σv out of it.":
        "Los estratos de arriba abajo, cada uno hasta su base: σv es el peso de lo que hay "
        "encima, σh = K σv en el plano y σz = Kz σv fuera de él.",
    "Bottom (%s)": "Base (%s)",
    "Unit weight (%s)": "Peso específico (%s)",
    "K": "K",
    "Kz": "Kz",
    "Add Stratum": "Añadir estrato",
    "Remove Stratum": "Quitar estrato",
    "Stratum %d: write its %s.": "Estrato %d: escribe su %s.",
    # the mesh
    "Mesh Setup...": "Ajustes de la malla...",
    "Mesh Setup": "Ajustes de la malla",
    "Discretize": "Discretizar",
    "Discretize and Mesh": "Discretizar y mallar",
    "Reset Mesh": "Quitar la malla",
    "There is no mesh.": "No hay malla.",
    "Graded": "Graduada",
    "Uniform": "Uniforme",
    "Mesh type": "Tipo de malla",
    "3-noded triangles": "Triángulos de 3 nudos",
    "6-noded triangles": "Triángulos de 6 nudos",
    "4-noded quadrilaterals": "Cuadriláteros de 4 nudos",
    "8-noded quadrilaterals": "Cuadriláteros de 8 nudos",
    "Quadrilaterals only with the mapped mesh.": "Cuadriláteros solo con la malla mapeada.",
    "Mapped": "Mapeada",
    "not used by the mapped mesh": "no se usa en la malla mapeada",
    "Element type": "Tipo de elemento",
    "Reduced (2 × 2)": "Reducida (2 × 2)",
    "Complete (3 × 3)": "Completa (3 × 3)",
    "Only for 8-noded quadrilaterals. The reduced rule has 4 points and lets an element "
    "alone bend without energy; the complete one has 9 points, takes longer and is "
    "stiffer when the material flows without changing its volume.":
        "Solo para cuadriláteros de 8 nudos. La regla reducida tiene 4 puntos y deja que un "
        "elemento solo se doble sin energía; la completa tiene 9 puntos, tarda más y es más "
        "rígida cuando el material fluye sin cambiar de volumen.",
    "Quality bound B": "Cota de calidad B",
    "smallest angle guaranteed: %.1f°": "ángulo mínimo garantizado: %.1f°",
    "(to be given)": "(por dar)",
    "(none)": "(ninguna)",
    "Nodes on the excavations": "Nudos en las excavaciones",
    "Nodes on the external": "Nudos en el externo",
    "Longest edge (optional)": "Lado máximo (opcional)",
    "Element size": "Tamaño del elemento",
    "Number of elements (about)": "Número de elementos (aproximado)",
    "Refinement windows": "Ventanas de refinamiento",
    "x min (%s)": "x mín (%s)",
    "y min (%s)": "y mín (%s)",
    "x max (%s)": "x máx (%s)",
    "y max (%s)": "y máx (%s)",
    "Size (%s)": "Tamaño (%s)",
    "Add Window": "Añadir ventana",
    "Remove Window": "Quitar ventana",
    "a polygon of %d vertices": "un polígono de %d vértices",
    "Window %d: its corners and its size must be numbers.":
        "Ventana %d: sus esquinas y su tamaño tienen que ser números.",
    "No mesh: Mesh > Discretize and Mesh": "Sin malla: Malla > Discretizar y mallar",
    "Mesh of another geometry: Mesh > Discretize and Mesh":
        "Malla de otra geometría: Malla > Discretizar y mallar",
    "Mesh: %d nodes, %d elements T%d": "Malla: %d nudos, %d elementos T%d",
    "Mesh: %d nodes, %d elements Q%d": "Malla: %d nudos, %d elementos Q%d",
    "Eight-node quadrilaterals with the reduced 2 x 2 Gauss rule":
        "Cuadriláteros de ocho nudos con la regla de Gauss 2 × 2 reducida",
    "Eight-node quadrilaterals with the complete 3 x 3 Gauss rule":
        "Cuadriláteros de ocho nudos con la regla de Gauss 3 × 3 completa",
    "Four-node quadrilaterals with the 2 x 2 Gauss rule":
        "Cuadriláteros de cuatro nudos con la regla de Gauss 2 × 2",
    "Quality bound B = %.4g (smallest angle guaranteed %.1f°)":
        "Cota de calidad B = %.4g (ángulo mínimo garantizado %.1f°)",
    "Smallest angle of the mesh: %.2f°": "Ángulo mínimo de la malla: %.2f°",
    "Warning of the mesher: %s": "Aviso del mallador: %s",
    "Discretized: %d nodes on %d segments. Then: Mesh > Discretize and Mesh.":
        "Discretizado: %d nudos en %d segmentos. Después: Malla > Discretizar y mallar.",
    "Meshing...": "Mallando...",
    "Meshed: %d nodes, %d elements, mapped.": "Mallado: %d nudos, %d elementos, malla mapeada.",
    "Meshed: %d nodes, %d elements; smallest angle %.1f° (B = %.4g).":
        "Mallado: %d nudos, %d elementos; ángulo mínimo %.1f° (B = %.4g).",
    "Warnings of the mesher: %d (see the mesh on the status bar).":
        "Avisos del mallador: %d (mira la malla en la barra de estado).",
    # the materials and the assignment
    "Define Materials...": "Definir materiales...",
    "Define Materials": "Definir materiales",
    "Assign Properties...": "Asignar propiedades...",
    "Add": "Añadir",
    "Delete": "Borrar",
    "Name": "Nombre",
    "Colour": "Color",
    "Initial element loading": "Carga inicial del elemento",
    "Field stress only": "Solo tensión de campo",
    "Field stress and body force": "Tensión de campo y peso propio",
    "Body force only": "Solo peso propio",
    "None": "Ninguna",
    "Unit weight": "Peso específico",
    "Elastic properties (isotropic)": "Propiedades elásticas (isótropo)",
    "Young's modulus E": "Módulo de Young E",
    "Poisson's ratio ν": "Coeficiente de Poisson ν",
    "(E and ν to be given)": "(E y ν por dar)",
    "The unit weight acts only with an initial loading that has the body force.":
        "El peso específico solo actúa con una carga inicial que tenga el peso propio.",
    "Material %d": "Material %d",
    "Assign": "Asignar",
    "Choose, then click inside the regions:": "Elige y haz clic dentro de las regiones:",
    "Excavate": "Excavar",
    "Fill": "Rellenar",
    "This stage only": "Solo esta fase",
    "An excavation, a fill or a material in the stage shown only; without it, from "
    "that stage on.":
        "Una excavación, un relleno o un material solo en la fase que se ve; sin marcar, desde "
        "esa fase en adelante.",
    "Click inside the regions [Esc: stop].": "Haz clic dentro de las regiones [Esc: "
        "terminar].",
    "Assigned in the stage shown.": "Asignado en la fase que se ve.",
    "Assign Material": "Asignar material",
    "%s cannot be taken away once given: write its value.":
        "%s no se puede quitar una vez dado: escribe su valor.",
    # the conditions and the loads
    "Restrain X": "Restringir X",
    "Restrain Y": "Restringir Y",
    "Restrain X, Y": "Restringir X, Y",
    "Free": "Liberar",
    "Add Spring...": "Añadir muelle...",
    "Add Spring": "Añadir muelle",
    "Horizontal stiffness kx": "Rigidez horizontal kx",
    "Vertical stiffness ky": "Rigidez vertical ky",
    "It has no force when it is installed: its force is that of the displacement since then. "
    "Factors by Stage, in the Loading menu, says in which stages it is. In axisymmetry it is that "
    "of the whole ring. Then click the vertices where it goes.":
        "Se instala sin fuerza: la suya es la del desplazamiento desde entonces. En qué fases está "
        "se dice en Factores por fase, en el menú Cargas. En axisimetría es la de todo el anillo. "
        "Después, pulse los vértices donde va.",
    "Give kx or ky a stiffness above 0.": "Dé a kx o a ky una rigidez mayor que 0.",
    "A spring goes on a vertex.": "Un muelle va en un vértice.",
    "spring": "muelle",
    "Impose Displacement...": "Imponer desplazamiento...",
    "Impose Displacement": "Imponer desplazamiento",
    "External Default...": "Por defecto del externo...",
    "External Default": "Por defecto del externo",
    "Where no condition says otherwise, the external is:":
        "Donde ninguna condición diga otra cosa, el externo está:",
    "Restrained in X": "Restringido en X",
    "Restrained in Y": "Restringido en Y",
    "Restrained in X and Y": "Restringido en X e Y",
    "Free (no restraint)": "Libre (sin restricción)",
    "Sides fixed in X, base in X and Y, surface free (all fixed with a constant field)":
        "Laterales fijos en X, base en X e Y, superficie libre (todo fijo con un campo constante)",
    "Infinite (Displacements > Infinite Boundary...)":
        "Infinito (Desplazamientos > Contorno infinito...)",
    "With this initial loading the unit weight does not act: it gives the mass of the dynamic "
    "stages only.":
        "Con esta carga inicial el peso específico no actúa: solo da la masa de las fases "
        "dinámicas.",
    "Open where they reach the external boundary": "Abiertos donde llegan al contorno externo",
    "Ends": "Extremos",
    "All closed": "Todos cerrados",
    "All open": "Todos abiertos",
    "Delete Condition": "Borrar condición",
    "Add Distributed Load...": "Añadir carga repartida...",
    "Add Distributed Load": "Añadir carga repartida",
    "Add Point Load...": "Añadir carga puntual...",
    "Add Point Load": "Añadir carga puntual",
    "Delete Load": "Borrar carga",
    "Factors by Stage...": "Factores por fase...",
    "Factors by Stage": "Factores por fase",
    "Click the segments or vertices (within %d pixels) [Esc: stop].":
        "Haz clic en los segmentos o vértices (a menos de %d píxeles) [Esc: terminar].",
    "Nothing of that kind there.": "Ahí no hay nada de ese tipo.",
    "A point load goes on a vertex.": "Una carga puntual va en un vértice.",
    "A distributed load goes on a segment.": "Una carga repartida va en un segmento.",
    "(not imposed: the restraint of the segment holds)":
        "(no impuesto: sigue la restricción del segmento)",
    "ux (+ towards +x)": "ux (+ hacia +x)",
    "uy (+ upward)": "uy (+ hacia arriba)",
    "Then click the segments or vertices where it goes.":
        "Después haz clic en los segmentos o vértices donde va.",
    "Choose where": "Escoger dónde",
    "of the whole ring": "del anillo entero",
    "per metre out of the plane": "por metro fuera del plano",
    "Magnitude (%s)": "Magnitud (%s)",
    "(as at the start)": "(como al inicio)",
    "Magnitude at the start": "Magnitud al inicio",
    "Magnitude at the end": "Magnitud al final",
    "Normal to the boundary (+ into the ground)": "Normal al contorno (+ hacia el terreno)",
    "Vertical (+ downward)": "Vertical (+ hacia abajo)",
    "Horizontal (+ towards +x)": "Horizontal (+ hacia +x)",
    "At an angle from the horizontal (anticlockwise)":
        "Con un ángulo desde la horizontal (antihorario)",
    "At an angle to the boundary (anticlockwise)":
        "Con un ángulo respecto al contorno (antihorario)",
    "Orientation": "Orientación",
    "Angle": "Ángulo",
    "Only for an orientation at an angle.": "Solo para una orientación con ángulo.",
    "Then click the vertices where it goes.": "Después haz clic en los vértices donde va.",
    "Then click the segments where it goes (start to end, in the order of the boundary's "
    "vertices).":
        "Después haz clic en los segmentos donde va (del inicio al final, en el orden de los "
        "vértices del contorno).",
    "The total in a stage is factor × value (0 takes a load off); a restraint is ticked where "
    "it acts; an imposed displacement with no factor does not act there.":
        "El total en una fase es factor × valor (0 quita una carga); una restricción va "
        "marcada donde actúa; un desplazamiento impuesto sin factor no actúa ahí.",
    "point load": "carga puntual",
    "distributed load": "carga repartida",
    "imposed displacement": "desplazamiento impuesto",
    "Row %d, %s: write a number.": "Fila %d, %s: escribe un número.",
    # files: importing, recent, the report
    "Import OGR Slip2D Model...": "Importar un modelo de OGR Slip2D...",
    "Import DXF...": "Importar DXF...",
    "Import": "Importar",
    "Open Recent": "Abrir reciente",
    "Clear the List": "Vaciar la lista",
    "(no model opened yet)": "(todavía ningún modelo)",
    "The list is empty.": "La lista está vacía.",
    "%s is no longer there: taken off the list.": "%s ya no está: quitado de la lista.",
    "Conversion Report": "Informe de la conversión",
    "Converted from %s": "Convertido desde %s",
    "What came": "Lo que vino",
    "What did not come": "Lo que no vino",
    "Defaults taken (they change the result: check them)":
        "Valores por defecto tomados (cambian el resultado: revísalos)",
    "What was changed": "Lo que se cambió",
    "Still to do in the model": "Lo que falta en el modelo",
    "Nothing.": "Nada.",
    # T29
    "Segment Divisions...": "Divisiones del segmento...",
    "Segment Divisions": "Divisiones del segmento",
    "Divisions (0: the mesher decides)": "Divisiones (0: decide el mallador)",
    "Growth": "Crecimiento",
    "Largest closure δm": "Cierre máximo δm",
    # the direct shear of a joint (D18)
    "Joint Shear Test...": "Corte directo de una junta...",
    "Joint Shear Test": "Corte directo de una junta",
    "Normal stress it is first loaded to (+ compression)":
        "Tensión normal a la que se carga primero (+ compresión)",
    "Legs (totals at the end of each leg)": "Tramos (totales al final de cada tramo)",
    "Normal direction": "Dirección normal",
    "Its target (%s or %s)": "Su objetivo (%s o %s)",
    "Slip d_s": "Deslizamiento d_s",
    "Opening d_n": "Abertura d_n",
    "Stress (+ compression)": "Tensión (+ compresión)",
    "Opening (+ opens)": "Abertura (+ se abre)",
    "τ – slide": "τ – deslizamiento",
    "Opening – slide": "Abertura – deslizamiento",
    "τ – σn": "τ – σn",
    "none: kn constant": "ninguno: kn constante",
    "The closure the joint cannot go past. With it, kn is the stiffness with no stress and grows "
    "as the joint closes (Bandis, Lumsden and Barton, 1983): σ = kn δ / (1 − δ/δm).":
        "El cierre que la junta no puede pasar. Con él, kn es la rigidez sin tensión y crece al "
        "cerrarse la junta (Bandis, Lumsden y Barton, 1983): σ = kn δ / (1 − δ/δm).",
    "They go on each segment clicked next. The growth is how many times each division is longer "
    "than the one before, in the direction the boundary was drawn: 1, all equal; less than 1, "
    "shorter and shorter.":
        "Van en cada segmento que se pulse después. El crecimiento es cuántas veces es más larga "
        "cada división que la anterior, en el sentido en que se dibujó el contorno: 1, todas "
        "iguales; menos de 1, cada vez más cortas.",
    "The divisions are a whole number, 0 or more.": "Las divisiones son un número entero, 0 o más.",
    "The growth must be positive.": "El crecimiento tiene que ser positivo.",
    "A growth needs two divisions or more.": "Un crecimiento necesita dos divisiones o más.",
    "Add External Around": "Añadir externo alrededor",
    "A rectangle around every boundary drawn, at these margins. They have no default: how far the "
    "external boundary is changes the result, and the program has no source for a rule.":
        "Un rectángulo alrededor de todos los contornos dibujados, con estos márgenes. No tienen "
        "valor por defecto: la distancia del contorno externo cambia el resultado, y el programa "
        "no tiene una fuente para una regla.",
    "Left margin (%s)": "Margen izquierdo (%s)",
    "Right margin (%s)": "Margen derecho (%s)",
    "Bottom margin (%s)": "Margen inferior (%s)",
    "Top margin (%s)": "Margen superior (%s)",
    "A margin cannot be negative.": "Un margen no puede ser negativo.",
    "Draw first what goes inside: Boundaries > Add.":
        "Dibuja antes lo que va dentro: Contornos > Añadir.",
    "The model has its external boundary already.": "El modelo ya tiene su contorno externo.",
    "Click a segment, not a vertex.": "Haz clic en un segmento, no en un vértice.",
    "The stretch grows to the segment clicked.": "El tramo crece hasta el segmento del clic.",
    # a problem of the model, by its rule (gui/problems.py)
    "The kind of analysis is not one the program knows.":
        "El tipo de análisis no es uno que el programa conozca.",
    "The unit system is not one the program knows.":
        "El sistema de unidades no es uno que el programa conozca.",
    "A boundary is not well formed: draw it again.": "Un contorno está mal formado: dibújalo otra vez.",
    "Two boundaries share an id, or one has none.":
        "Dos contornos comparten identificador, o uno no tiene.",
    "An arc or the divisions of a segment are not well given.":
        "Un arco o las divisiones de un segmento están mal dados.",
    "A model has exactly one external boundary: Boundaries > Add External.":
        "Un modelo tiene exactamente un contorno externo: Contornos > Añadir externo.",
    "In axisymmetry the model lies on x ≥ 0: move the vertex, or choose plane strain.":
        "En axisimetría el modelo está en x ≥ 0: mueve el vértice, o elige deformación plana.",
    "A material is not well given: Properties > Define Materials.":
        "Un material está mal dado: Propiedades > Definir materiales.",
    "Two materials share an id, or one has none.":
        "Dos materiales comparten identificador, o uno no tiene.",
    "A stage is not well given: Analysis > Project Settings.":
        "Una fase está mal dada: Análisis > Ajustes del proyecto.",
    "An assignment is not well given: Properties > Assign Properties.":
        "Una asignación está mal dada: Propiedades > Asignar propiedades.",
    "The fraction of an excavation released is not well given: Loading > "
    "Excavation Relaxation.":
        "La fracción liberada de una excavación está mal dada: Cargas > Relajación de la "
        "excavación.",
    "The field stress is not well given: Loading > Field Stress.":
        "La tensión de campo está mal dada: Cargas > Tensión de campo.",
    "The default restraint of the external is not one the program knows.":
        "La restricción por defecto del externo no es una que el programa conozca.",
    "A condition is not well given: Displacements.":
        "Una condición está mal dada: Desplazamientos.",
    "A load is not well given: Loading.": "Una carga está mal dada: Cargas.",
    "A calculation setting is not well given: Analysis > Calculation Settings.":
        "Un ajuste del cálculo está mal dado: Análisis > Ajustes del cálculo.",
    "The strength reduction is not well given: Analysis > Strength Reduction.":
        "La reducción de resistencia está mal dada: Análisis > Reducción de resistencia.",
    "An area of the strength reduction is not well given: a closed polygon that does not cross "
    "itself, and areas of one kind only.":
        "Un área de la reducción de resistencia está mal dada: un polígono cerrado que no se "
        "cruce, y áreas de una sola clase.",
    "The strength reduction has nothing it can reduce: mark a plastic material that is not "
    "Hoek-Brown (Properties > Define Materials) or a joint property that is not elastic "
    "(Properties > Joint Properties), and leave Hoek-Brown unmarked.":
        "La reducción de resistencia no tiene nada que pueda reducir: marca un material plástico "
        "que no sea Hoek-Brown (Propiedades > Definir materiales) o una propiedad de junta que no "
        "sea elástica (Propiedades > Propiedades de junta), y deja Hoek-Brown sin marcar.",
    "A water table or piezometric line is not well given: two vertices or more, with x growing "
    "(or falling) from one to the next: Groundwater.":
        "Un nivel freático o una línea piezométrica está mal dado: dos vértices o más, con la x "
        "creciendo (o bajando) de uno al siguiente: Agua.",
    "The water of a material or of the model is not well given: Groundwater.":
        "El agua de un material o del modelo está mal dada: Agua.",
    "A liner property is not well given: Support > Liner Properties.":
        "Una propiedad de revestimiento no está bien dada: Soporte > Propiedades de "
        "revestimiento.",
    "A liner is not well given: Support > Liners.":
        "Un revestimiento no está bien dado: Soporte > Revestimientos.",
    "A bolt property is not well given: Support > Bolt Properties.":
        "Una propiedad de bulón no está bien dada: Soporte > Propiedades de bulón.",
    "A bolt is not well given: Support > Edit Bolt.":
        "Un bulón no está bien dado: Soporte > Editar bulón.",
    "A joint property is not well given: Properties > Joint Properties.":
        "Una propiedad de junta no está bien dada: Propiedades > Propiedades de junta.",
    "A joint is not well given: Properties > Joints.":
        "Una junta no está bien dada: Propiedades > Juntas.",
    "A structural interface is not well given: Properties > Structural Interfaces.":
        "Una interfaz estructural no está bien dada: Propiedades > Interfaces estructurales.",
    "A pile is not well given: Properties > Piles.":
        "Un pilote no está bien dado: Propiedades > Pilotes.",
    "The infinite boundary is not well given: Boundaries > Infinite Boundary.":
        "El contorno infinito no está bien dado: Contornos > Contorno infinito.",
    "A joint network is not well given: Boundaries > Joint Networks.":
        "Una red de juntas no está bien dada: Contornos > Redes de juntas.",
    "The grid of pressures is not well given: Groundwater.":
        "La rejilla de presiones está mal dada: Agua.",
    "A tension crack or its water is not well given: Boundaries > Add Tension Crack or Tension "
    "Crack Water.":
        "Una grieta de tracción o su agua no está bien dada: Contornos > Añadir grieta de "
        "tracción o Agua de las grietas de tracción.",
    "A variation with depth is not well given: Properties > Define Materials > Variation with "
    "Depth.":
        "Una variación con la profundidad no está bien dada: Propiedades > Definir materiales > "
        "Variación con la profundidad.",
    "Warning: %s": "Aviso: %s",
    "material %s, at %s": "el material %s, en %s",
    "Its E changes more than ten times within one element, and the mesh may not resolve it: the "
    "settlement may depend on the mesh and the stresses may oscillate. Give the surface an E of "
    "its own (Properties > Define Materials > Variation with Depth) or refine the mesh there "
    "(Mesh > Mesh Setup).":
        "Su E cambia más de diez veces dentro de un elemento, y la malla puede no resolverlo: el "
        "asiento puede depender de la malla y las tensiones pueden oscilar. Dé a la superficie "
        "una E propia (Propiedades > Definir materiales > Variación con la profundidad) o afine "
        "ahí la malla (Malla > Ajustes de la malla).",
    "A seismic coefficient is not a number: Loading > Seismic Loading.":
        "Un coeficiente sísmico no es un número: Cargas > Carga sísmica.",
    "With quadrilaterals the model cannot have joints, interfaces, piles, an infinite boundary, "
    "bolts, liners, flow or consolidation: Mesh > Mesh Setup, triangles.":
        "Con cuadriláteros el modelo no puede tener juntas, interfaces, pilotes, un contorno "
        "infinito, bulones, revestimientos, flujo ni consolidación: Malla > Ajustes de la malla, "
        "triángulos.",
    "An anisotropic material cannot vary with depth, be undrained, consolidate or touch an "
    "infinite boundary: Properties > Define Materials, an isotropic law.":
        "Un material anisótropo no puede variar con la profundidad, ser no drenado, consolidar ni "
        "tocar un contorno infinito: Propiedades > Definir materiales, una ley isótropa.",
    "A Duncan-Chang material cannot vary with depth, be undrained, consolidate, touch an "
    "infinite boundary or take part in a strength reduction: Properties > Define Materials, "
    "another law, or Analysis > Strength Reduction.":
        "Un material de Duncan-Chang no puede variar con la profundidad, ser no drenado, "
        "consolidar, tocar un contorno infinito ni entrar en una reducción de resistencia: "
        "Propiedades > Definir materiales, otra ley, o Análisis > Reducción de resistencia.",
    "A Cam-Clay material cannot vary with depth, be undrained, consolidate, touch an "
    "infinite boundary or take part in a strength reduction: Properties > Define "
    "Materials, another law, or Analysis > Strength Reduction.":
        "Un material de Cam-Clay no puede variar con la profundidad, ser no drenado, "
        "consolidar, tocar un contorno infinito ni entrar en una reducción de resistencia: "
        "Propiedades > Definir materiales, otra ley, o Análisis > Reducción de resistencia.",
    "A jointed rock needs one to three families with a joint property that exists and has a "
    "strength, an elastic, Mohr-Coulomb or Hoek-Brown matrix, plane strain, and cannot vary "
    "with depth, be undrained or consolidate: Properties > Define Materials, Properties > "
    "Joint Properties, or another law.":
        "Una roca diaclasada necesita de una a tres familias con una propiedad de junta que "
        "exista y tenga resistencia, una matriz elástica, de Mohr-Coulomb o de Hoek-Brown y "
        "deformación plana, y no puede variar con la profundidad, ser no drenada ni consolidar: "
        "Propiedades > Definir materiales, Propiedades > Propiedades de junta, u otra ley.",
    "The ubiquitous joints need up to three families with a joint property that exists and "
    "has a strength: Joints > Ubiquitous Joints in the interpretation.":
        "Las juntas ubicuas necesitan hasta tres familias con una propiedad de junta que exista "
        "y tenga resistencia: Juntas > Juntas ubicuas, en la interpretación.",
    "A hardening-softening material cannot vary with depth, be undrained, "
    "consolidate or take part in a strength reduction: Properties > Define "
    "Materials, another law, or Analysis > Strength Reduction.":
        "Un material de endurecimiento y ablandamiento no puede variar con la profundidad, ser "
        "no drenado, consolidar ni entrar en una reducción de resistencia: Propiedades > "
        "Definir materiales, otra ley, o Análisis > Reducción de resistencia.",
    "The coupling to the pore water is not well given: Groundwater > Drainage and Pore Water, "
    "Analysis > Stages, or Analysis > Settings.":
        "El acoplamiento con el agua de los poros no está bien dado: Agua > Drenaje y agua de los "
        "poros, Análisis > Fases, o Análisis > Ajustes.",
    "A flow condition is not well given: Groundwater > Flow Conditions.":
        "Una condición del flujo no está bien dada: Agua > Condiciones del flujo.",
    "The settings of the flow are not well given: Groundwater > Flow Settings.":
        "Los ajustes del flujo no están bien dados: Agua > Ajustes del flujo.",
    "An annotation is not well given: Tools > Delete Annotation, and draw it again.":
        "Una anotación no está bien dada: Herramientas > Borrar anotación, y dibújela de nuevo.",
    "A discharge section is not well given: Groundwater > Discharge Sections.":
        "Una sección de descarga no está bien dada: Agua > Secciones de descarga.",
    "The mesh is not well formed: Mesh > Discretize and Mesh.":
        "La malla está mal formada: Malla > Discretizar y mallar.",
    "An arc is not well given: its centre must make an arc of its segment.":
        "Un arco está mal dado: su centro tiene que hacer un arco de su segmento.",
    "Two boundaries share a segment with different attributes.":
        "Dos contornos comparten un segmento con atributos distintos.",
    "Two boundaries cross where neither has a vertex.":
        "Dos contornos se cruzan donde ninguno tiene un vértice.",
    "A boundary ends inside the model without meeting another.":
        "Un contorno acaba dentro del modelo sin encontrar a otro.",
    "A boundary goes outside the external.": "Un contorno sale fuera del externo.",
    "A region has no material yet: Properties > Assign Properties.":
        "Una región todavía no tiene material: Propiedades > Asignar propiedades.",
    "A region has two assignments: keep one.": "Una región tiene dos asignaciones: deja una.",
    "An assignment point is in no region.": "Un punto de asignación no está en ninguna región.",
    "the region with outline through %s": "la región cuyo contorno pasa por %s",
    "segment %s of boundary %s": "el segmento %s del contorno %s",
    "boundary %s": "el contorno %s",
    "material %s": "el material %s",
    "stage %s": "la fase %s",
    "assignment at %s": "la asignación en %s",
    "condition %s": "la condición %s",
    "load %s": "la carga %s",
    "stratum %s": "el estrato %s",
    "point %s": "el punto %s",
    "the model": "el modelo",
    "the mesh settings": "los ajustes de la malla",
    "the calculation settings": "los ajustes del cálculo",
    "the calculation settings, %s": "los ajustes del cálculo, %s",
    "the strength reduction": "la reducción de resistencia",
    "the strength reduction, %s": "la reducción de resistencia, %s",
    "the strength reduction areas": "las áreas de la reducción de resistencia",
    "the strength reduction area %s": "el área de la reducción de resistencia %s",
    "the water surface %s": "la superficie de agua %s",
    "the water settings, %s": "los ajustes del agua, %s",
    "flow condition %s": "la condición del flujo %s",
    "the flow settings, %s": "los ajustes del flujo, %s",
    "discharge section %s": "la sección de descarga %s",
    "the flow settings": "los ajustes del flujo",
    "the water settings": "los ajustes del agua",
    "a water surface": "una superficie de agua",
    "the grid of pressures": "la rejilla de presiones",
    "the field stress": "la tensión de campo",
    "the mesh": "la malla",
    # meshing in a child process
    "Meshing": "Mallado",
    "Meshing cancelled: the model is as it was.": "Mallado cancelado: el modelo está como estaba.",
    "The mesher failed: %s": "El mallador falló: %s",
    # the calculation (T30)
    "Compute": "Calcular",
    "Calculation": "Cálculo",
    "Queue": "Cola",
    "Log": "Registro",
    "Kind": "Tipo",
    "State": "Estado",
    "Time (s)": "Tiempo (s)",
    "Queued": "En cola",
    "Running": "En marcha",
    "Done": "Terminado",
    "Failed": "Falló",
    "Cancelled": "Cancelado",
    "Crashed": "Interrumpido",
    "Close": "Cerrar",
    "Cancel the Calculation": "Cancelar el cálculo",
    "Closes this window; a calculation goes on: Window > Calculation shows it again.":
        "Cierra esta ventana; el cálculo sigue: Ventana > Cálculo la vuelve a mostrar.",
    "Cancelling: the calculation stops at its next iteration, or its process is stopped.":
        "Cancelando: el cálculo se para en su próxima iteración, o se para su proceso.",
    "Calculation started (%d stages).": "Cálculo empezado (%d fases).",
    "Calculation started (1 stage).": "Cálculo empezado (1 fase).",
    "Complete: the %d stages are solved, written in %s.":
        "Completo: las %d fases están resueltas, escritas en %s.",
    "Complete: the stage is solved, written in %s.":
        "Completo: la fase está resuelta, escrita en %s.",
    "Incomplete: stage %s could not be solved; the stage before it is written in %s. The "
    "engine says: %s":
        "Incompleto: la fase %s no se pudo resolver; la fase anterior está escrita en %s. El "
        "motor dice: %s",
    "Incomplete: stage %s could not be solved; the %d stages before it are written in %s. "
    "The engine says: %s":
        "Incompleto: la fase %s no se pudo resolver; las %d fases anteriores están escritas en "
        "%s. El motor dice: %s",
    "No calculation is running.": "No hay ningún cálculo en marcha.",
    "No calculation yet: Analysis > Compute.": "Todavía no hay cálculos: Análisis > Calcular.",
    "Cancelled: its process was stopped during a stage, and the results before it stay as "
    "they were.":
        "Cancelado: su proceso se paró durante una fase, y los resultados de antes quedan como "
        "estaban.",
    "Cancelled: the stages solved before are written, and the results say they are "
    "cancelled.":
        "Cancelado: las fases resueltas antes están escritas, y los resultados dicen que están "
        "cancelados.",
    # the progress by iteration and the stage that did not converge (spec 007, T14)
    "Step %d of %d": "Escalón %d de %d",
    "Step %d": "Escalón %d",
    "    step %d, iteration %d: residual %.3e": "    escalón %d, iteración %d: residuo %.3e",
    "(%d iterations between two readings are not in this log: the results keep them all.)":
        "(%d iteraciones entre dos lecturas no están en este registro: los resultados las "
        "guardan todas.)",
    "It reached %.4g of the stage's load; the smallest increment tried was %.4g of it.":
        "Llegó a %.4g de la carga de la fase; el incremento más pequeño probado fue %.4g de "
        "ella.",
    "Stage %s: %d steps, last iteration %d.": "Fase %s: %d escalones, última iteración %d.",
    "Stage %s solved.": "Fase %s resuelta.",
    "Stage %s solved: %d steps, last iteration %d.":
        "Fase %s resuelta: %d escalones, última iteración %d.",
    "Stage %s: nothing changes in it, nothing to solve.":
        "Fase %s: en ella no cambia nada, no hay nada que resolver.",
    "Stage %s of %d: solving...": "Fase %s de %d: resolviendo...",
    "The calculation failed: %s": "El cálculo falló: %s",
    "The calculation's process ended without saying why: %s":
        "El proceso del cálculo terminó sin decir por qué: %s",
    "The results are written beside the model's file, with its fingerprint: the model is "
    "saved first.":
        "Los resultados se escriben junto al archivo del modelo, con su huella: antes se guarda "
        "el modelo.",
    "Save and Compute": "Guardar y calcular",
    "Calculating: Window > Calculation shows how it goes.":
        "Calculando: Ventana > Cálculo muestra cómo va.",
    "A calculation is running": "Hay un cálculo en marcha",
    "Closing stops the calculation that is running: its results will not be complete.":
        "Cerrar para el cálculo en marcha: sus resultados no estarán completos.",
    "Stop it and Close": "Pararlo y cerrar",
    "Not calculated: %s": "No calculado: %s",
    "There is no mesh: Mesh > Discretize and Mesh.": "No hay malla: Malla > Discretizar y mallar.",
    "The mesh is of another geometry: Mesh > Discretize and Mesh.":
        "La malla es de otra geometría: Malla > Discretizar y mallar.",
    "The mesh is of another geometry or other settings: Mesh > Discretize and Mesh.":
        "La malla es de otra geometría o de otros ajustes: Malla > Discretizar y mallar.",
    "A material has no E or no ν, which the calculation needs: Properties > Define Materials.":
        "Un material no tiene E o ν, que el cálculo necesita: Propiedades > Definir materiales.",
    # the interpretation (T31)
    "Interpret": "Interpretar",
    "Legend": "Leyenda",
    "Results": "Resultados",
    "Quantity:": "Magnitud:",
    "Range:": "Rango:",
    "This stage": "Esta fase",
    "All stages": "Todas las fases",
    "Custom (Contour Options)": "A mano (Opciones de contorno)",
    "Contour Options...": "Opciones de contorno...",
    "Absolute Value": "Valor absoluto",
    "Absolute value": "Valor absoluto",
    "Read the Results Again": "Volver a leer los resultados",
    "Left on, the range is the one chosen in the window: this stage or all stages, from the "
    "least to the greatest value.":
        "Marcada, el rango es el elegido en la ventana: esta fase o todas las fases, del menor "
        "al mayor valor.",
    "dimensionless": "adimensional",
    "No results to show: %s": "No hay resultados que mostrar: %s",
    "Stage: %s": "Fase: %s",
    "Range: %s": "Rango: %s",
    "NOT VALID: %s": "NO VÁLIDOS: %s",
    "Stale": "Obsoletos",
    "Incomplete": "Incompletos",
    "Recovered at the nodes (SPR, material by material)":
        "Recuperados en los nudos (SPR, material a material)",
    "At the nodes (the finite-element field)": "En los nudos (el campo de elementos finitos)",
    "Compression positive": "Compresión positiva",
    "Shortening positive": "Acortamiento positivo",
    "Positive along +x and +y": "Positivo según +x y +y",
    "From +x, anticlockwise": "Desde +x, en sentido antihorario",
    "These results are of another model: it changed after the calculation. Calculate again: "
    "Analysis > Compute.":
        "Estos resultados son de otro modelo: cambió después del cálculo. Vuelve a calcular: "
        "Análisis > Calcular.",
    "Incomplete results: a stage could not be solved; only the stages before it are shown.":
        "Resultados incompletos: una fase no se pudo resolver; solo se muestran las fases "
        "anteriores.",
    "Cancelled results: only the stages solved before the cancel are shown.":
        "Resultados cancelados: solo se muestran las fases resueltas antes de cancelar.",
    "outside the mesh": "fuera de la malla",
    "in an excavated region": "en una región excavada",
    "no active element": "ningún elemento activo",
    "There are no results: Analysis > Compute.": "No hay resultados: Análisis > Calcular.",
    "Shows the results: Analysis > Interpret.": "Muestra los resultados: Análisis > Interpretar.",
    # the agent bridge (T34)
    "Agent Bridge (MCP)": "Puente con el agente (MCP)",
    "The agent bridge could not start: %s": "El puente con el agente no pudo arrancar: %s",
    "Agent bridge on (127.0.0.1:%d): the MCP server works on this window, and its edits are "
    "undone here.":
        "Puente con el agente activo (127.0.0.1:%d): el servidor MCP trabaja sobre esta ventana, "
        "y sus ediciones se deshacen aquí.",
    "Agent bridge off: the MCP server works on its own models.":
        "Puente con el agente apagado: el servidor MCP trabaja sobre sus propios modelos.",
    # the report and what decided a result (T33)
    "Report": "Informe",
    "Report...": "Informe...",
    "Save as HTML...": "Guardar como HTML...",
    "Save as Text...": "Guardar como texto...",
    "Read Again": "Volver a leer",
    "Save the Report": "Guardar el informe",
    "Saved: %s": "Guardado: %s",
    "Text": "Texto",
    "What decided it": "Lo que lo decidió",
    "The results": "Los resultados",
    "Solution of the stage": "Resolución de la fase",
    "Stage %s: not converged": "Fase %s: no convergida",
    "The mesh": "La malla",
    "What decides the result": "Lo que decide el resultado",
    "The drawing": "El dibujo",
    "Subdivision of each element": "Subdivisión de cada elemento",
    "Intervals": "Intervalos",
    "Palette": "Paleta",
    "Valid": "Válidos",
    # the queries (T32)
    "Query": "Consulta",
    "Query: %s": "Consulta: %s",
    "Line...": "Línea...",
    "Polyline...": "Polilínea...",
    "On a Boundary...": "Sobre un contorno...",
    "All Nodes": "Todos los nudos",
    "Through the Stages at a Point...": "En un punto, fase a fase...",
    "Clear the Queries Drawn": "Borrar las consultas dibujadas",
    "Query cancelled.": "Consulta cancelada.",
    "Click the two ends of the line (Esc: cancel).":
        "Haz clic en los dos extremos de la línea (Esc: cancelar).",
    "Click the vertices of the polyline; right click or Enter ends it (Esc: cancel).":
        "Haz clic en los vértices de la polilínea; clic derecho o Intro la terminan "
        "(Esc: cancelar).",
    "Click the point (Esc: cancel).": "Haz clic en el punto (Esc: cancelar).",
    "Points along it (0: at its vertices):": "Puntos a lo largo (0: en sus vértices):",
    "Query on a Boundary": "Consulta sobre un contorno",
    "Boundary:": "Contorno:",
    "Points per segment:": "Puntos por tramo:",
    "Distance:": "Distancia:",
    "Side:": "Lado:",
    "at the vertices": "en los vértices",
    "Points on each segment; at the vertices, the boundary's own.":
        "Puntos en cada tramo; en los vértices, los del propio contorno.",
    "Along the boundary's normal: 0 is on the boundary.":
        "Según la normal del contorno: 0 es sobre el contorno.",
    "A side is for a distance other than 0.": "El lado es para una distancia distinta de 0.",
    "inside": "dentro",
    "outside": "fuera",
    "left (of its direction)": "izquierda (de su sentido)",
    "right (of its direction)": "derecha (de su sentido)",
    "left": "izquierda",
    "right": "derecha",
    "on it": "sobre él",
    "%s per segment": "%s por tramo",
    "Line": "Línea",
    "Boundary": "Contorno",
    "All nodes": "Todos los nudos",
    "Through the stages": "Fase a fase",
    "Vertices": "Vértices",
    "Points": "Puntos",
    "Distance": "Distancia",
    "Side": "Lado",
    "Stage": "Fase",
    "Point": "Punto",
    "From": "Procedencia",
    "Distance (%s)": "Distancia (%s)",
    "At x = %s, y = %s (%s)": "En x = %s, y = %s (%s)",
    "Chart...": "Gráfico...",
    "Export Table...": "Exportar la tabla...",
    "Export Table": "Exportar la tabla",
    "Written: %s": "Escrita: %s",
    "A chart needs a line, a boundary or the stages.":
        "Un gráfico necesita una línea, un contorno o las fases.",
    "recovered (SPR)": "recuperado (SPR)",
    "its element's field": "el campo de su elemento",
    "recovered (SPR) and its element's field": "recuperado (SPR) y el campo de su elemento",
    "finite-element field": "campo de elementos finitos",
    "The finite-element field (shape functions).":
        "El campo de elementos finitos (funciones de forma).",
    "Superconvergent patch recovery, material by material (Zienkiewicz and Taylor 2000, §14.4), "
    "interpolated with the shape functions (Eq. 14.27).":
        "Recuperación superconvergente por parches, material a material (Zienkiewicz y Taylor "
        "2000, §14.4), interpolada con las funciones de forma (ec. 14.27).",
    # the catalogue of quantities (spec 005, D16), in plane strain and in axisymmetry
    "Sigma xx": "Sigma xx",
    "Sigma r (radial)": "Sigma r (radial)",
    "Sigma yy": "Sigma yy",
    "Sigma z (axial)": "Sigma z (axial)",
    "Sigma z (out of plane)": "Sigma z (fuera del plano)",
    "Sigma theta (circumferential)": "Sigma theta (circunferencial)",
    "Tau xy": "Tau xy",
    "Tau rz": "Tau rz",
    "Sigma 1 (in plane)": "Sigma 1 (en el plano)",
    "Sigma 1 (in the meridian plane)": "Sigma 1 (en el plano meridiano)",
    "Sigma 3 (in plane)": "Sigma 3 (en el plano)",
    "Sigma 3 (in the meridian plane)": "Sigma 3 (en el plano meridiano)",
    "Angle of sigma 1": "Ángulo de sigma 1",
    "Sigma I (greatest)": "Sigma I (mayor)",
    "Sigma II (intermediate)": "Sigma II (intermedia)",
    "Sigma III (least)": "Sigma III (menor)",
    "Mean stress": "Tensión media",
    "Von Mises stress": "Tensión de von Mises",
    "Differential stress": "Tensión diferencial",
    # the axes of the material (spec 022, D10)
    "Sigma 11 (material axes)": "Sigma 11 (ejes del material)",
    "Sigma 22 (material axes)": "Sigma 22 (ejes del material)",
    "Tau 12 (material axes)": "Tau 12 (ejes del material)",
    "Strain 11 (material axes)": "Deformación 11 (ejes del material)",
    "Strain 22 (material axes)": "Deformación 22 (ejes del material)",
    "Shear strain 12 (material axes, engineering)":
        "Deformación de corte 12 (ejes del material, ingenieril)",
    # the water (spec 010, part C)
    '%d points read.': '%d puntos leídos.',
    '(not given)': '(sin dar)',
    'A grid governs every material that does not switch it off (Hydraulic Properties) but those of Ru and of a constant u; a water table cuts it to 0 above itself; suction is cut to 0.': 'Una rejilla manda en todos los materiales que no la desactivan (Propiedades hidráulicas) salvo los de Ru y u constante; un nivel freático la corta a 0 por encima de él; la succión se corta a 0.',
    'A water surface has straight sides: no arcs.': 'Una superficie de agua tiene lados rectos: sin arcos.',
    'Automatic Hu for every material': 'Hu automática para todos los materiales',
    'Automatic: cos² of the slope of the surface': 'Automática: cos² de la pendiente de la superficie',
    'Click the vertex of the water surface to move.': 'Pulsa el vértice de la superficie de agua que quieres mover.',
    'Click the water surface to delete.': 'Pulsa la superficie de agua que quieres borrar.',
    'Constant pore pressure': 'Presión intersticial constante',
    'Delete Grid': 'Borrar la rejilla',
    'Gravitational field with the real ground surface': 'Campo gravitatorio con la superficie real del terreno',
    'Gravity, real ground surface': 'Gravitatorio, superficie real',
    'Hu': 'Coeficiente Hu',
    'Hu of a material that gives none': 'Hu de un material que no da la suya',
    'Hu of its own': 'Hu propia',
    'Hydraulic Properties': 'Propiedades hidráulicas',
    'Interpolation': 'Interpolación',
    'Its own': 'La suya',
    'K (field with the real surface)': 'K (campo con la superficie real)',
    'Kz (field with the real surface)': 'Kz (campo con la superficie real)',
    'No material uses it.': 'Ningún material la usa.',
    'No vertex of a water surface within %d pixels of the click.': 'Ningún vértice de una superficie de agua a menos de %d píxeles del clic.',
    'No water surface within %d pixels of the click.': 'Ninguna superficie de agua a menos de %d píxeles del clic.',
    'None in a stage: no water in it. Water surfaces are drawn with Groundwater > Add Water Table or Add Piezometric Line.': 'Ninguna en una fase: sin agua en ella. Las superficies de agua se dibujan con Agua > Añadir nivel freático o Añadir línea piezométrica.',
    'Or paste the points here: x, y, value per line': 'O pega aquí los puntos: x, y, valor en cada línea',
    'Piezometric line %s': 'Línea piezométrica %s',
    'Pore Pressure Grid': 'Rejilla de presiones',
    'Read the Pasted Points': 'Leer los puntos pegados',
    'Remove Row': 'Quitar fila',
    'Row %d is not three numbers.': 'La fila %d no son tres números.',
    'Ru coefficient': 'Coeficiente Ru',
    'Saturated unit weight': 'Peso específico saturado',
    'The grid of pressures governs it, when there is one': 'La rejilla de presiones manda en él, si la hay',
    'The model has no water surface of this kind: draw one first (Groundwater > Add Water Table or Add Piezometric Line).': 'El modelo no tiene superficies de agua de esta clase: dibuja una antes (Agua > Añadir nivel freático o Añadir línea piezométrica).',
    "The model's (Water Settings)": 'La del modelo (Ajustes del agua)',
    'The pore pressure of every point of a material, with the methods and the meaning of OGR Slip2D. The laws work in effective stresses.': 'La presión intersticial de cada punto de un material, con los métodos y el significado de OGR Slip2D. Las leyes trabajan en tensiones efectivas.',
    'The values are': 'Los valores son',
    'The vertical stress of each point is the weight of the soil column over it up to the ground (saturated below the water table of the first stage where the material asks for it) and of the ponded water; the horizontal ones are K and Kz of each material times the vertical effective stress. K and Kz are given in Properties > Define Materials. Under a slope it is not in equilibrium: the first stage, with field and weight, solves what is left.': 'La tensión vertical de cada punto es el peso de la columna de suelo sobre él hasta el terreno (saturado bajo el nivel freático de la primera fase donde el material lo pide) y del agua embalsada; las horizontales son K y Kz de cada material por la vertical efectiva. K y Kz se dan en Propiedades > Definir materiales. Bajo un talud no está en equilibrio: la primera fase, con campo y peso, resuelve lo que falta.',
    'There are no water surfaces: Groundwater > Add Water Table.': 'No hay superficies de agua: Agua > Añadir nivel freático.',
    'Unit weight of the water': 'Peso específico del agua',
    'Use it below the water table': 'Usarlo bajo el nivel freático',
    'Used by: %s': 'La usan: %s',
    'Value': 'Valor',
    'Water Settings': 'Ajustes del agua',
    'Water surface added: Groundwater > Hydraulic Properties gives it to the materials.': 'Superficie de agua añadida: Agua > Propiedades hidráulicas se la da a los materiales.',
    'Water surface in each stage': 'Superficie de agua en cada fase',
    'Water table %s': 'Nivel freático %s',
    'Weight below the water table and field stress': 'Peso bajo el nivel freático y tensión de campo',
    'u = γw · Hu · h, h the vertical distance to the surface. The automatic Hu is that of seepage parallel to the surface (Duncan, Wright and Brandon 2014, Eq. 7.15).': 'u = γw · Hu · h, con h la distancia vertical a la superficie. La Hu automática es la de una filtración paralela a la superficie (Duncan, Wright y Brandon 2014, ec. 7.15).',
    'None (dry)': 'Ninguna (seco)',
    'Water table': 'Nivel freático',
    'Piezometric line': 'Línea piezométrica',
    'Thin plate spline (reproduces a plane)': 'Spline de placa delgada (reproduce un plano)',
    'Inverse distance': 'Inverso de la distancia',
    'Add Water Table': 'Añadir nivel freático',
    'Add Piezometric Line': 'Añadir línea piezométrica',
    'Move Water Surface Vertex': 'Mover vértice de superficie de agua',
    'Delete Water Surface': 'Borrar superficie de agua',
    'Hydraulic Properties...': 'Propiedades hidráulicas...',
    'Water Settings...': 'Ajustes del agua...',
    'Pore Pressure Grid...': 'Rejilla de presiones...',
    "Effective sigma xx": "Sigma xx efectiva",
    "Effective sigma r": "Sigma r efectiva",
    "Effective sigma yy": "Sigma yy efectiva",
    "Effective sigma z": "Sigma z efectiva",
    "Effective sigma z (out of plane)": "Sigma z efectiva (fuera del plano)",
    "Effective sigma theta": "Sigma theta efectiva",
    "Effective sigma 1": "Sigma 1 efectiva",
    "Effective sigma 3": "Sigma 3 efectiva",
    "Effective mean stress": "Tensión media efectiva",
    "Pore pressure": "Presión intersticial",
    "Excess pore pressure": "Exceso de presión intersticial",
    "Strength factor": "Factor de resistencia",
    "Strength": "Resistencia",
    "Material type": "Tipo de material",
    "(no limit)": "(sin límite)",
    "No strength: the material stays elastic.": "Sin resistencia: el material es elástico.",
    "Elastic": "Elástico",
    "Mohr-Coulomb": "Mohr-Coulomb",
    "Drucker-Prager": "Drucker-Prager",
    "Generalized Hoek-Brown": "Hoek-Brown generalizado",
    "Plane strain match": "Ajuste en deformación plana",
    "Outer cone (compression)": "Cono exterior (compresión)",
    "Inner cone (extension)": "Cono interior (extensión)",
    "Cohesion c": "Cohesión c",
    "Friction angle φ": "Ángulo de rozamiento φ",
    "Dilation angle ψ": "Ángulo de dilatancia ψ",
    "Tensile strength σt": "Resistencia a tracción σt",
    "Residual cohesion": "Cohesión residual",
    "Residual friction angle": "Ángulo de rozamiento residual",
    "Residual tensile strength": "Resistencia a tracción residual",
    "Match to Mohr-Coulomb": "Ajuste a Mohr-Coulomb",
    "Intact uniaxial compressive strength σci": "Resistencia a compresión simple de la roca intacta σci",
    "mb": "mb",
    "s": "s",
    "a": "a",
    "GSI (instead of mb, s, a)": "GSI (en lugar de mb, s, a)",
    "mi": "mi",
    "Disturbance factor D": "Factor de alteración D",
    "Dilation parameter mg": "Parámetro de dilatancia mg",
    "Residual mb": "mb residual",
    "Residual s": "s residual",
    "Residual a": "a residual",
    "Residual GSI": "GSI residual",
    "Peak values": "Valores de pico",
    "Residual values": "Valores residuales",
    "%s from GSI: mb = %.4g, s = %.4g, a = %.4g": "%s de GSI: mb = %.4g, s = %.4g, a = %.4g",
    "Horizontal displacement": "Desplazamiento horizontal",
    "Radial displacement": "Desplazamiento radial",
    "Vertical displacement": "Desplazamiento vertical",
    "Axial displacement": "Desplazamiento axial",
    "Total displacement": "Desplazamiento total",
    "Strain xx": "Deformación xx",
    "Strain r (radial)": "Deformación r (radial)",
    "Strain yy": "Deformación yy",
    "Strain z (axial)": "Deformación z (axial)",
    "Strain z (out of plane)": "Deformación z (fuera del plano)",
    "Strain theta (circumferential)": "Deformación theta (circunferencial)",
    "Shear strain xy (engineering)": "Distorsión xy (ingenieril)",
    "Shear strain rz (engineering)": "Distorsión rz (ingenieril)",
    "Volumetric strain": "Deformación volumétrica",
    "Maximum shear strain (engineering, in plane)":
        "Distorsión máxima (ingenieril, en el plano)",
    "Maximum shear strain (engineering, in the meridian plane)":
        "Distorsión máxima (ingenieril, en el plano meridiano)",
    # the state of Cam-Clay (spec 023, D17)
    "Preconsolidation pressure (Cam-Clay)": "Presión de preconsolidación (Cam-Clay)",
    "Specific volume (Cam-Clay)": "Volumen específico (Cam-Clay)",
    "Overconsolidation ratio (Cam-Clay)": "Razón de sobreconsolidación (Cam-Clay)",
    "Wet or dry side, 2p'/p_c (Cam-Clay)": "Lado húmedo o seco, 2p′/pc (Cam-Clay)",
    "Plastic volumetric strain (Cam-Clay)": "Deformación volumétrica plástica (Cam-Clay)",
    # spec 024: the hardening-softening law
    'Angles in degrees; κ the effective plastic strain':
        'Ángulos en grados; κ la deformación plástica efectiva',
    'Mobilised friction (hardening-softening)':
        'Rozamiento movilizado (endurecimiento y ablandamiento)',
    'Mobilised cohesion (hardening-softening)':
        'Cohesión movilizada (endurecimiento y ablandamiento)',
    'Mobilised dilatancy (hardening-softening)':
        'Dilatancia movilizada (endurecimiento y ablandamiento)',
    'Hardening parameter kappa (hardening-softening)':
        'Parámetro de endurecimiento κ (endurecimiento y ablandamiento)',
    'Hardening-softening (Vermeer and de Borst)':
        'Endurecimiento y ablandamiento (Vermeer y de Borst)',
    "The source's law (φ, c, εᶠ, εᶜ)":
        'La ley de la fuente (φ, c, εᶠ, εᶜ)',
    'A table of κ, φ, c':
        'Una tabla de κ, φ, c',
    "Rowe's":
        'La de Rowe',
    "Rowe's, with no contraction":
        'La de Rowe, sin contracción',
    '(no softening)':
        '(sin ablandamiento)',
    'Hardening':
        'Endurecimiento',
    'Limit friction angle φ':
        'Ángulo de rozamiento límite φ',
    'Cohesion of the intact material c':
        'Cohesión del material intacto c',
    'Plastic strain of the full friction εᶠ':
        'Deformación plástica del rozamiento pleno εᶠ',
    'Plastic strain of the cohesion softening εᶜ':
        'Deformación plástica del ablandamiento de la cohesión εᶜ',
    'Plastic strain κ':
        'Deformación plástica κ',
    'Add Row':
        'Añadir fila',
    'Limit dilation angle ψ':
        'Ángulo de dilatancia límite ψ',
    "Vermeer and de Borst (1984): Mohr-Coulomb with the friction and the cohesion mobilised with κ, the effective plastic strain; the source's law hardens sin φ* hyperbolically up to εᶠ and softens c* = c exp(−(κ/εᶜ)²), c the cohesion of the intact material; a table gives φ and Mohr-Coulomb's c, linear in κ from κ = 0 and its last row beyond. The dilatancy is Rowe's, with φcv from the limit φ and ψ: it contracts while φ* < φcv. Where it softens, the result depends on the mesh. It is integrated by the reference in Python, also with the Rust engine: slower.":
        'Vermeer y de Borst (1984): Mohr-Coulomb con el rozamiento y la cohesión movilizados con κ, la deformación plástica efectiva; la ley de la fuente endurece sen φ* de forma hiperbólica hasta εᶠ y ablanda c* = c exp(−(κ/εᶜ)²), con c la cohesión del material intacto; una tabla da φ y la c de Mohr-Coulomb, lineales en κ desde κ = 0, y su última fila después. La dilatancia es la de Rowe, con φcv del φ y el ψ límite: contrae mientras φ* < φcv. Donde ablanda, el resultado depende de la malla. Lo integra la referencia en Python, también con el motor de Rust: más lento.',
    'Row %d of the table: every cell is a number.':
        'Fila %d de la tabla: cada celda es un número.',
    'The hardening-softening law is not reduced: the calculation refuses the strength reduction with it (spec 024, D13).':
        'La ley de endurecimiento y ablandamiento no se reduce: el cálculo rechaza la reducción de resistencia con ella (spec 024, D13).',
    'The hardening-softening law does not vary with depth (spec 024, D14).':
        'La ley de endurecimiento y ablandamiento no varía con la profundidad (spec 024, D14).',
    # spec 025: the jointed rock and the ubiquitous joints
    'Free shear (τ = 0; plane strain, lateral by stress)':
        'Cortante libre (τ = 0; deformación plana, lateral en tensión)',
    'For a law that couples the shear with the normal strains: the inclined planes of a jointed rock, an anisotropic material off its axes.':
        'Para una ley que acopla el cortante con las deformaciones normales: los planos inclinados de una roca diaclasada, un material anisótropo fuera de sus ejes.',
    'Plastic strains of the planes: the slip along the trace of the family, the opening positive':
        'Deformaciones plásticas de los planos: el deslizamiento a lo largo de la traza de la familia, la apertura positiva',
    'Plastic slip of family 1 (jointed rock)': 'Deslizamiento plástico de la familia 1 (roca diaclasada)',
    'Plastic slip of family 2 (jointed rock)': 'Deslizamiento plástico de la familia 2 (roca diaclasada)',
    'Plastic slip of family 3 (jointed rock)': 'Deslizamiento plástico de la familia 3 (roca diaclasada)',
    'Plastic opening of family 1 (jointed rock)': 'Apertura plástica de la familia 1 (roca diaclasada)',
    'Plastic opening of family 2 (jointed rock)': 'Apertura plástica de la familia 2 (roca diaclasada)',
    'Plastic opening of family 3 (jointed rock)': 'Apertura plástica de la familia 3 (roca diaclasada)',
    'Ubiquitous joints (factor)': 'Juntas ubicuas (factor)',
    'Planes of weakness (jointed rock)': 'Planos de debilidad (roca diaclasada)',
    'Inclination from x': 'Inclinación desde x',
    'Joint property': 'Propiedad de junta',
    'Add Family': 'Añadir familia',
    'Remove Family': 'Quitar familia',
    "Up to three families of parallel planes along z, smeared over the material, the inclination of their trace from x, anticlockwise; each slips or opens with the strength of its joint property (Mohr-Coulomb or Barton-Bandis; Properties > Joint Properties): its kn and ks do not act. Only with an elastic, Mohr-Coulomb or Hoek-Brown law, in plane strain; integrated by the reference in Python.":
        'Hasta tres familias de planos paralelos a z, difuminadas en el material, con la inclinación de su traza desde x, en sentido antihorario; cada una desliza o se abre con la resistencia de su propiedad de junta (Mohr-Coulomb o Barton-Bandis; Propiedades > Propiedades de junta): su kn y su ks no actúan. Solo con una ley elástica, de Mohr-Coulomb o de Hoek-Brown, en deformación plana; lo integra la referencia en Python.',
    'Family %d: its inclination is a number.': 'Familia %d: su inclinación es un número.',
    'Family %d: it needs a joint property with a strength (Properties > Joint Properties).':
        'Familia %d: necesita una propiedad de junta con resistencia (Propiedades > Propiedades de junta).',
    'Only an elastic, Mohr-Coulomb or Hoek-Brown material has planes of weakness.':
        'Solo un material elástico, de Mohr-Coulomb o de Hoek-Brown tiene planos de debilidad.',
    'Ubiquitous Joints': 'Juntas ubicuas',
    "The factor against slip on planes of each family, from the stresses already calculated: the shear strength of its joint property at the normal stress over the shear stress on the plane (the peak strength); none where a plane is beyond its tension cut-off. It changes no result. Joint properties: Properties > Joint Properties.":
        'El factor frente al deslizamiento en los planos de cada familia, con las tensiones ya calculadas: la resistencia al corte de su propiedad de junta con la tensión normal entre la tensión tangencial en el plano (la resistencia de pico); ninguno donde un plano supera su corte a tracción. No cambia ningún resultado. Las propiedades de junta: Propiedades > Propiedades de junta.',
    'Joints only': 'Solo juntas',
    'Joints and rock (the least with the strength factor)':
        'Juntas y roca (el menor con el factor de resistencia)',
    # the unit systems of the suite (ogr_core.units.unit_system.SYSTEMS)
    "Metric, stress as kPa": "Métrico, tensiones en kPa",
    "Metric, stress as MPa": "Métrico, tensiones en MPa",
    "Metric, stress as tonnes/m²": "Métrico, tensiones en toneladas/m²",
    "Imperial, stress as tons/ft²": "Imperial, tensiones en toneladas cortas/ft²",
    "Imperial, stress as ksf": "Imperial, tensiones en ksf",
    "Imperial, stress as psf": "Imperial, tensiones en psf",
    # the strength reduction in the calculation's window (spec 009, T17)
    "Last trial: F = %.6g converges.": "Última prueba: F = %.6g converge.",
    "Last trial: F = %.6g does not converge.": "Última prueba: F = %.6g no converge.",
    "Interval: [%s, %s].": "Intervalo: [%s, %s].",
    "Strength reduction: F = %.4g (%s).": "Reducción de resistencia: F = %.4g (%s).",
    "Warning: the trial that closes the interval used up the iterations allowed; the factor "
    "may be limited by them.":
        "Aviso: la prueba que cierra el intervalo agotó las iteraciones permitidas; el factor "
        "puede estar limitado por ellas.",
    "Warning: every trial that does not converge stops at the same element; the failure may be "
    "local and not a mechanism.":
        "Aviso: todas las pruebas que no convergen se paran en el mismo elemento; la rotura "
        "puede ser local y no un mecanismo.",
    "Warning: this stage changes materials; the factor measures that change too.":
        "Aviso: esta fase cambia materiales; el factor mide también ese cambio.",
    "Warning: the surface of the ground is fixed in this stage; the factor is not that of a free "
    "surface.":
        "Aviso: en esta fase la superficie del terreno está fija; el factor no es el de una "
        "superficie libre.",
    "found": "encontrado",
    "a lower bound: every trial converged up to the largest factor":
        "una cota inferior: todas las pruebas convergieron hasta el factor máximo",
    "no trial converged down to the smallest factor":
        "ninguna prueba convergió hasta el factor mínimo",
    "the trials allowed were used up": "se agotaron las pruebas permitidas",
    "Strength reduction not done: an earlier stage did not converge, and its trials start from "
    "the end of the stage before theirs.":
        "Reducción de resistencia sin hacer: una fase anterior no convergió, y sus pruebas parten "
        "del final de la fase anterior a la suya.",
    "Strength reduction on stage %s: searching the factor...":
        "Reducción de resistencia en la fase %s: buscando el factor...",
    "    trial %d: F = %.6g converges": "    prueba %d: F = %.6g converge",
    "    trial %d: F = %.6g does not converge": "    prueba %d: F = %.6g no converge",
    "Strength reduction: no factor (%s).": "Reducción de resistencia: sin factor (%s).",
    "Strength reduction: trial %d...": "Reducción de resistencia: prueba %d...",
    # the strength reduction (spec 009, T15)
    "Strength Reduction...": "Reducción de resistencia...",
    "Strength Reduction": "Reducción de resistencia",
    "The factor of safety by strength reduction: the largest factor F that the strengths c / F, "
    "tan φ / F and tan ψ / F still carry, where a trial that does not converge is a failure.":
        "El factor de seguridad por reducción de resistencia: el mayor factor F que todavía "
        "aguantan las resistencias c / F, tan φ / F y tan ψ / F, donde una prueba que no converge "
        "es una rotura.",
    "Do the strength reduction when computing": "Hacer la reducción de resistencia al calcular",
    "The last stage (%s)": "La última fase (%s)",
    "Every trial solves this stage again, with the strengths reduced, from the end of the stage "
    "before it.":
        "Cada prueba resuelve otra vez esta fase, con las resistencias reducidas, desde el final "
        "de la fase anterior.",
    "How the factor is searched": "Cómo se busca el factor",
    "Search: up by the step, then halving": "Búsqueda: subir con el paso y luego partir en dos",
    "Sweep: every factor from the first to the last":
        "Barrido: todos los factores del primero al último",
    "First factor": "Primer factor",
    "Step": "Paso",
    "Tolerance of the factor": "Tolerancia del factor",
    "Last factor of the sweep": "Último factor del barrido",
    "Smallest factor": "Factor mínimo",
    "Largest factor": "Factor máximo",
    "Trials allowed": "Pruebas permitidas",
    "Materials reduced: %d of %d plastic (Properties > Define Materials). Areas: %d.":
        "Materiales reducidos: %d de %d plásticos (Propiedades > Definir materiales). Áreas: %d.",
    "Defaults of the program: first factor %g, step %g, tolerance %g, factors from %g to %g, "
    "%d trials.":
        "Valores por defecto del programa: primer factor %g, paso %g, tolerancia %g, factores de "
        "%g a %g, %d pruebas.",
    "Only the search halves the interval.": "Solo la búsqueda parte el intervalo en dos.",
    "Only the sweep has a last factor.": "Solo el barrido tiene un último factor.",
    "Processors": "Procesadores",
    "Processors to use": "Procesadores a usar",
    "On this computer: %d of %d": "En este equipo: %d de %d",
    "The trials of the strength reduction run at once in that many processes. It changes no "
    "number, only the time.":
        "Las pruebas de la reducción de resistencia corren a la vez en esos procesos. No cambia "
        "ningún número, solo el tiempo.",
    "Apply the strength reduction (SSR)": "Aplicar la reducción de resistencia (SSR)",
    "An elastic material has no strength to reduce.":
        "Un material elástico no tiene resistencia que reducir.",
    "Hoek-Brown is not reduced (Benz et al. 2008 is not read yet): leave it unmarked; the "
    "calculation refuses it marked.":
        "Hoek-Brown no se reduce (Benz et al. 2008 aún no se ha leído): déjalo sin marcar; el "
        "cálculo lo rechaza marcado.",
    'Assign the Water Surface': 'Asignar la superficie de agua',
    'The materials that take the new water table, in every stage:': 'Los materiales que toman el nuevo nivel freático, en todas las fases:',
    'The materials that take the new piezometric line, in every stage:': 'Los materiales que toman la nueva línea piezométrica, en todas las fases:',
    'It has water already: checked, it takes this surface instead.': 'Ya tiene agua: marcado, toma esta superficie en su lugar.',
    'The surface of each stage, Hu and the other values are in Groundwater > Hydraulic Properties.': 'La superficie de cada fase, Hu y los demás valores están en Agua > Propiedades hidráulicas.',
    'Water surface added, taken by: %s': 'Superficie de agua añadida, la toman: %s',
    'Ponded water: a normal pressure on the ground under it': 'Agua embalsada: una presión normal sobre el terreno que cubre',
    # the construction by stages (spec 012, part C)
    "Stage Summary...": "Resumen de las fases...",
    "Excavation Relaxation...": "Relajación de la excavación...",
    "Excavation Relaxation": "Relajación de la excavación",
    "Stage Summary": "Resumen de las fases",
    "The fraction of the excavation force of each region released by the end of each stage (0 "
    "to 1, a total): the rest is held on its boundary, as a pressure on the wall brought down "
    "from the initial one. 1 releases it all. A region that comes back must have released it "
    "all in the stage before.":
        "La fracción de la fuerza de excavación de cada región liberada al final de cada fase "
        "(de 0 a 1, en total): el resto queda retenido en su contorno, como una presión en la "
        "pared que baja desde la inicial. 1 la libera entera. Una región que vuelve tiene que "
        "haberla liberado entera en la fase anterior.",
    "Region at %s": "Región en %s",
    "No region is excavated in any stage.": "Ninguna región se excava en ninguna fase.",
    "The region is not excavated in this stage.": "La región no está excavada en esta fase.",
    "Row %d, %s: write a number from 0 to 1.": "Fila %d, %s: escribe un número de 0 a 1.",
    "excavated: region at %s": "se excava: región en %s",
    "enters, unstressed: region at %s": "entra, sin tensión: región en %s",
    "region at %s: material %s to %s": "región en %s: material de %s a %s",
    "region at %s: %s of its excavation force released":
        "región en %s: liberado %s de su fuerza de excavación",
    "condition %d acts": "la condición %d actúa",
    "condition %d stops acting": "la condición %d deja de actuar",
    "load %d": "carga %d",
    "imposed displacement %d": "desplazamiento impuesto %d",
    "%s: factor %s to %s": "%s: factor de %s a %s",
    "nothing changes": "no cambia nada",
    "Placed in this stage": "Colocados en esta fase",
    "%d nodes: their displacement is that after their placement":
        "%d nudos: su desplazamiento es el de después de su colocación",
    "Excavation force held": "Fuerza de excavación retenida",
    "by %d elements out: part of their force is still on the boundary (spec 012, D1)":
        "por %d elementos fuera: parte de su fuerza sigue en el contorno (spec 012, D1)",
    # the liners (spec 013)
    "A hinge goes on a vertex inside a liner.":
        "Una rótula va en un vértice dentro de un revestimiento.",
    "A liner goes on a segment, not on a vertex.":
        "Un revestimiento va sobre un segmento, no sobre un vértice.",
    "A liner runs along its stretch from its start to its end: a positive moment pulls the face "
    "on its right. Its stages are changed here without deleting it; taken out, its force comes "
    "back as load.":
        "Un revestimiento va a lo largo de su tramo, de su principio a su final: un momento "
        "positivo tracciona la cara de su derecha. Sus fases se cambian aquí sin borrarlo; "
        "retirado, su fuerza vuelve como carga.",
    "Add Component": "Añadir componente",
    "Remove Component": "Quitar componente",
    "Applied.": "Aplicado.",
    "Beam": "Viga",
    "Define a liner property first: Support > Liner Properties.":
        "Primero, una propiedad de revestimiento: Soporte > Propiedades de revestimiento.",
    "Distance along the liner (%s)": "Distancia a lo largo del revestimiento (%s)",
    "Start held": "Principio empotrado",
    "End held": "Final empotrado",
    "Euler-Bernoulli by default; the program of reference takes Timoshenko. The result says "
    "which (rule 12).":
        "Euler-Bernoulli por defecto; el programa de referencia toma Timoshenko. El resultado "
        "dice cuál (regla 12).",
    "From (%s)": "Desde (%s)",
    "To (%s)": "Hasta (%s)",
    "Installed in": "Instalado en",
    "Taken out in": "Retirado en",
    "never": "nunca",
    "Layers": "Capas",
    "Layers of the plastic components: their elastic EI is 1 - 1/n² of that of the section.":
        "Capas de los componentes plásticos: su EI elástico es 1 - 1/n² del de la sección.",
    "Liner %d": "Revestimiento %d",
    "Liner Forces": "Esfuerzos de los revestimientos",
    "Liner Properties": "Propiedades de revestimiento",
    "Liner property:": "Propiedad de revestimiento:",
    "N start (%s)": "N al principio (%s)",
    "V start (%s)": "V al principio (%s)",
    "M start (%s)": "M al principio (%s)",
    "N end (%s)": "N al final (%s)",
    "V end (%s)": "V al final (%s)",
    "M end (%s)": "M al final (%s)",
    "No liner is installed in this stage.": "En esta fase no hay ningún revestimiento instalado.",
    "Not a number: %s": "No es un número: %s",
    "Per metre of tunnel, in plane strain (modulus E/(1 - ν²)). A component is given by its "
    "thickness, or by its area and inertia; with a tensile and a compressive strength it yields "
    "by layers (only with a thickness).":
        "Por metro de túnel, en deformación plana (módulo E/(1 - ν²)). Un componente se da por "
        "su espesor, o por su área y su inercia; con resistencia a tracción y a compresión "
        "plastifica por capas (solo con espesor).",
    "Property": "Propiedad",
    "Stage %s. N compression positive; a positive moment pulls the face on the right of the "
    "liner's direction (from the start of its stretch to its end); V = dM/ds. At a node between "
    "two beams, N and V on the bisector of the two. Per metre out of plane.":
        "Fase %s. N con compresión positiva; un momento positivo tracciona la cara de la derecha "
        "según el sentido del revestimiento (del principio de su tramo a su final); V = dM/ds. En "
        "un nudo entre dos vigas, N y V sobre la bisectriz de las dos. Por metro fuera del plano.",
    "Yielded": "Plastificado",
    "Thickness": "Espesor",
    "Tensile strength": "Resistencia a tracción",
    "Compressive strength": "Resistencia a compresión",
    "Axial force N (compression positive)": "Axil N (compresión positiva)",
    "Shear force V": "Cortante V",
    "Bending moment M": "Momento flector M",
    "State of the results: %s": "Estado de los resultados: %s",
    # the bolts (spec 014)
    "%d bolts added, one row (Support > Ungroup Bolt Pattern parts it).": "%d bulones añadidos, una fila (Soporte > Desagrupar patrón de bulones la separa).",
    "A bolt goes from its head (where it is put in, its plate) to its tail. Its stages are changed here without deleting it; taken out, its force comes back as load. The pull-out force acts on the head of a bolt with an interface and no plate, positive out of the ground, in every stage it is installed in.": "Un bulón va de su cabeza (por donde se introduce, su placa) a su cola. Sus fases se cambian aquí sin borrarlo; retirado, su fuerza vuelve como carga. La fuerza de arranque actúa sobre la cabeza de un bulón con interfaz y sin placa, positiva hacia fuera del terreno, en cada fase en que está instalado.",
    "A constant force in its stage of installation": "Una fuerza constante en su fase de instalación",
    "A property, a length and a spacing above 0 are needed.": "Hacen falta una propiedad, una longitud y una separación mayores que 0.",
    "A row of bolts goes from a vertex to another: click a vertex.": "Una fila de bulones va de un vértice a otro: haga clic en un vértice.",
    "Add Bolt": "Añadir bulón",
    "Add Bolt Pattern": "Añadir patrón de bulones",
    "At its limit": "En su límite",
    "Bolt": "Bulón",
    "Bolt %d": "Bulón %d",
    "Bolt Forces": "Fuerzas de los bulones",
    "Bolt Properties": "Propiedades de bulón",
    "Bolt added. Click or type the head of the next one [Esc: stop].": "Bulón añadido. Haga clic o escriba la cabeza del siguiente [Esc: terminar].",
    "Bolt property": "Propiedad de bulón",
    "Bolt property:": "Propiedad de bulón:",
    "Bond strength": "Resistencia de la adherencia",
    "Broken": "Roto",
    "Capacity": "Capacidad",
    "Checked (the default of the program of reference): in the stage it is installed in, the free length is the force alone, and from the next a bar that starts from it. Unchecked: a bar with that force from its installation, which loses what the ground gives.": "Marcado (el defecto del programa de referencia): en la fase en que se instala, el tramo libre es solo la fuerza, y desde la siguiente una barra que parte de ella. Sin marcar: una barra con esa fuerza desde su instalación, que pierde lo que cede el terreno.",
    "Click or type the head of the bolt [Esc: stop].": "Haga clic o escriba la cabeza del bulón [Esc: terminar].",
    "Click or type the tail of the bolt (or @length<angle) [Esc: stop].": "Haga clic o escriba la cola del bulón (o @longitud<ángulo) [Esc: terminar].",
    "Click the bolt (within %d pixels) [Esc: stop].": "Haga clic en el bulón (a menos de %d píxeles) [Esc: terminar].",
    "Click the vertex where the row ends (the same one: the whole boundary) [Esc: stop].": "Haga clic en el vértice donde acaba la fila (el mismo: el contorno entero) [Esc: terminar].",
    "Click the vertex where the row starts [Esc: stop].": "Haga clic en el vértice donde empieza la fila [Esc: terminar].",
    "Constant force": "Fuerza constante",
    "Define a bolt property first: Support > Bolt Properties.": "Defina antes una propiedad de bulón: Soporte > Propiedades de bulón.",
    "Distance from the head (%s)": "Distancia desde la cabeza (%s)",
    "N (%s)": "N (%s)",
    "N / A (%s)": "N / A (%s)",
    "No bolt is installed in this stage.": "No hay ningún bulón instalado en esta fase.",
    "No bolt within %d pixels of the click.": "Ningún bulón a menos de %d píxeles del clic.",
    "Only a bolt with an interface or a tieback has a bond.": "Solo un bulón con interfaz o un anclaje tiene adherencia.",
    "Only a tieback has a bonded length.": "Solo un anclaje tiene un tramo adherido.",
    "Only an end-anchored bolt or a tieback takes a pretension.": "Solo un bulón anclado en los extremos o un anclaje admite pretensado.",
    "Pattern": "Patrón",
    "Per bolt; the engine works per metre out of the plane and divides by the spacing. Tension positive. Empty capacity and residual: elastic; in compression the bolt is elastic. An empty bond strength: an elastic interface.": "Por bulón; el motor trabaja por metro fuera del plano y divide por la separación. Tracción positiva. Capacidad y residual vacías: elástico; a compresión el bulón es elástico. Una resistencia de la adherencia vacía: una interfaz elástica.",
    "Pick the Stretch": "Elegir el tramo",
    "Plate on the head (it moves with the ground)": "Placa en la cabeza (se mueve con el terreno)",
    "Point the bolts are radial from (x, y)": "Punto del que salen los bulones radiales (x, y)",
    "Residual": "Residual",
    "Show the capacities": "Mostrar las capacidades",
    "Stage %s. Per bolt (the engine's per metre times the spacing), tension positive; the distance from the head. The force of the interface acts along the bolt from its head to its tail: a pull-out gives it negative at the head.": 'Fase %s. Por bulón (lo del motor por metro por la separación), tracción positiva; la distancia desde la cabeza. La fuerza de la interfaz actúa a lo largo del bulón de la cabeza a la cola: un arranque la da negativa en la cabeza.',
    "That bolt is not of a row.": "Ese bulón no es de una fila.",
    "The other way (not into the ground)": "Al revés (no hacia el terreno)",
    "The tail is the head: a bolt needs a length.": "La cola es la cabeza: un bulón necesita longitud.",
    "The two vertices are not of one boundary.": "Los dos vértices no son de un mismo contorno.",
    "Then click the vertex where the row starts and the one where it ends, along the boundary's order; the same vertex twice: the whole closed boundary, with no bolt twice. The heads go every spacing along the boundary from the first vertex.": 'Después haga clic en el vértice donde empieza la fila y en el que acaba, en el orden del contorno; el mismo vértice dos veces: el contorno cerrado entero, sin repetir ningún bulón. Las cabezas van cada separación a lo largo del contorno desde el primer vértice.',
    "End anchored (also a strut)": "Anclado en los extremos (también puntal)",
    "Fully bonded": "Totalmente adherido",
    "With an interface (friction bolt, soil nail)": "Con interfaz (bulón de fricción, clavo)",
    "Tieback (free and bonded lengths)": "Anclaje (tramo libre y tramo adherido)",
    "Diameter": "Diámetro",
    "Area (instead of the diameter)": "Área (en lugar del diámetro)",
    "Tensile capacity": "Capacidad a tracción",
    "Residual tensile capacity": "Capacidad residual a tracción",
    "Spacing out of the plane": "Separación fuera del plano",
    "Bond stiffness (per length of bolt and of slip)": "Rigidez de la adherencia (por longitud de bulón y de deslizamiento)",
    "Bond strength (per length of bolt)": "Resistencia de la adherencia (por longitud de bulón)",
    "Bonded length (instead of the percent)": "Tramo adherido (en lugar del porcentaje)",
    "Bonded length (% of the bolt)": "Tramo adherido (% del bulón)",
    "Pretension": "Pretensado",
    "Bar": "Barra",
    "Interface": "Interfaz",
    "Tieback": "Anclaje",
    "Normal to the segment": "Normal al segmento",
    "Radial from a point": "Radial desde un punto",
    "At an angle from the horizontal": "Con un ángulo desde la horizontal",
    "Bolt length": "Longitud del bulón",
    "Spacing along the boundary": "Separación a lo largo del contorno",
    "Angle from the horizontal": "Ángulo desde la horizontal",
    "Pull-out force": "Fuerza de arranque",
    "Axial force N (tension positive)": "Axil N (tracción positiva)",
    "Force per length of the interface (along the bolt)": "Fuerza por longitud de la interfaz (a lo largo del bulón)",
    'Joint Properties': 'Propiedades de junta',
    'Criterion': 'Criterio',
    'The strength reduction (SSR) reduces it': 'La reducción de resistencia (SSR) la reduce',
    'Tension positive in the engine; an open joint carries no traction. The stiffnesses by default are those of the program of reference, and go with the result.': 'Tracción positiva en el motor; una junta abierta no transmite tracción. Las rigideces por defecto son las del programa de referencia, y van con el resultado.',
    'A joint is drawn with Boundaries > Add Joint and deleted with Boundaries > Delete Joint. Closed ends: its two faces are one node there; open, where it reaches a free boundary or another joint. A joint is drawn open where it reaches the external boundary. Before the stage it slips from, it is elastic. XFEM: the mesh does not follow the joint, which cuts the elements; its ends are then what the geometry gives (one inside the material stops at the last side of an element it crosses).': 'Una junta se dibuja con Contornos > Añadir junta y se borra con Contornos > Borrar junta. Extremos cerrados: sus dos caras son un nudo allí; abiertos, donde llega a un contorno libre o a otra junta. Una junta nace abierta donde llega al contorno externo. Antes de la fase desde la que desliza, es elástica. XFEM: la malla no sigue la junta, que corta los elementos; sus extremos son entonces los que da la geometría (uno dentro del material acaba en el último lado de elemento que cruza).',
    'XFEM': 'XFEM',
    'XFEM: the mesh does not follow its joints (they cut the elements)': 'XFEM: la malla no sigue sus juntas (cortan los elementos)',
    'Joint Networks': 'Redes de juntas',
    'New network': 'Red nueva',
    'Network': 'Red',
    'Inside the boundary': 'Dentro del contorno',
    'Angle from the horizontal (deg)': 'Ángulo desde la horizontal (°)',
    'Shift from a line to the next (fraction)': 'Desfase de una línea a la siguiente (fracción)',
    'Open ends': 'Extremos abiertos',
    'Slips from': 'Desliza desde',
    'Ungroup': 'Desagrupar',
    'Parallel joints with no randomness: the same data, the same network. Editing a network makes its joints again.': 'Juntas paralelas sin azar: los mismos datos, la misma red. Editar una red rehace sus juntas.',
    'Spacing (%s)': 'Separación (%s)',
    'A joint passes through x (%s)': 'Una junta pasa por x (%s)',
    'A joint passes through y (%s)': 'Una junta pasa por y (%s)',
    'Length (%s; empty: infinite)': 'Longitud (%s; vacía: infinita)',
    'Bridge between two of a line (%s)': 'Puente entre dos de una línea (%s)',
    'A residual strength after its peak (Barton-Bandis: JRC = 0)': 'Una resistencia residual tras su pico (Barton-Bandis: JRC = 0)',
    'Only Mohr-Coulomb takes it.': 'Solo la toma Mohr-Coulomb.',
    'Only Barton-Bandis takes it.': 'Solo la toma Barton-Bandis.',
    'A Mohr-Coulomb joint with a residual strength takes it.': 'La toma una junta de Mohr-Coulomb con resistencia residual.',
    'Its joints are on their own now.': 'Sus juntas son sueltas ahora.',
    'Deleted, with its joints.': 'Borrada, con sus juntas.',
    '%d joints added.': '%d juntas añadidas.',
    'Joint %d': 'Junta %d',
    'Joint Values': 'Valores de las juntas',
    'Stage %s. sigma_n compression positive; tau positive when the face on the left of the joint slides towards its end; d_n positive when it opens. The distance from its first vertex.': 'Fase %s. σn de compresión positiva; τ positiva cuando la cara de la izquierda de la junta desliza hacia su final; δn positivo al abrirse. La distancia, desde su primer vértice.',
    'Distance along the joint (%s)': 'Distancia a lo largo de la junta (%s)',
    'sigma_n (%s)': 'σn (%s)',
    'tau (%s)': 'τ (%s)',
    'd_n (%s)': 'δn (%s)',
    'd_s (%s)': 'δs (%s)',
    'Plastic slip (%s)': 'Deslizamiento plástico (%s)',
    'Define a joint property first: Properties > Joint Properties.': 'Define antes una propiedad de junta: Propiedades > Propiedades de junta.',
    'Joint property:': 'Propiedad de junta:',
    'No joint is in this stage.': 'Ninguna junta está en esta fase.',
    'Joint added, cut with the boundaries it crosses.': 'Junta añadida, cortada con los contornos que cruza.',
    'None (elastic)': 'Ninguno (elástica)',
    'Barton-Bandis': 'Barton-Bandis',
    'Stiffness': 'Rigidez',
    'Dilatancy': 'Dilatancia',
    'Normal stiffness kn': 'Rigidez normal kn',
    'Shear stiffness ks': 'Rigidez tangencial ks',
    'Friction angle phi (deg)': 'Ángulo de rozamiento φ (°)',
    'JRC': 'JRC',
    'JCS': 'JCS',
    'Residual friction angle phi_r (deg)': 'Ángulo de rozamiento residual φr (°)',
    'Largest angle phi_max (deg)': 'Ángulo máximo φmáx (°)',
    'Dilatancy angle psi (deg)': 'Ángulo de dilatancia ψ (°)',
    'Residual friction angle (deg)': 'Ángulo de rozamiento residual (°)',
    'First end open': 'Primer extremo abierto',
    'Last end open': 'Último extremo abierto',
    'Normal stress sigma_n (compression positive)': 'Tensión normal σn (compresión positiva)',
    'Shear stress tau': 'Tensión tangencial τ',
    'Normal jump d_n (opening positive)': 'Salto normal δn (apertura positiva)',
    'Shear jump d_s': 'Salto tangencial δs',
    'elastic': 'elástico',
    'slipping': 'desliza',
    # spec 016, part D
    'A liner with a joint on its plus face (on the left of the line, from its first vertex), on its minus face, on both or on none. With one joint the liner rides on the other face; with two it has nodes of its own. The line parts the mesh, not the regions. It is not taken out.':
        'Un revestimiento con una junta en su cara positiva (a la izquierda de la línea, desde su primer vértice), en la negativa, en las dos o en ninguna. Con una junta el revestimiento va sobre la otra cara; con dos tiene nudos propios. La línea parte la malla, no las regiones. No se retira.',
    'A pile needs a liner property of beams (Support > Liner Properties) and a joint property (Properties > Joint Properties).':
        'Un pilote necesita una propiedad de revestimiento de vigas (Soporte > Propiedades de revestimiento) y una propiedad de junta (Propiedades > Propiedades de junta).',
    'A row of piles, S apart out of the plane: its head at the first vertex of the line. Its section is given per pile and divided by S, as its tip and the force at its head; the joint of its shaft is scaled by perimeter / (2 S).':
        'Una fila de pilotes, separados S fuera del plano: su cabeza en el primer vértice de la línea. Su sección se da por pilote y se divide por S, como su punta y la carga en cabeza; la junta del fuste se escala por perímetro / (2 S).',
    'Add Pile':
        'Añadir pilote',
    'Add Structural Interface':
        'Añadir interfaz estructural',
    'All':
        'Todos',
    'An interface is drawn with Boundaries > Add Structural Interface and deleted with Boundaries > Delete Boundary, its line.':
        'Una interfaz se dibuja con Contornos > Añadir interfaz estructural y se borra con Contornos > Borrar contorno, su línea.',
    'At s =':
        'En s =',
    'Axial force N per bolt (tension positive)':
        'Axil N por bulón (tracción positiva)',
    'Bolt Table and Charts':
        'Tabla y gráficos de bulones',
    'Bolt Table and Charts...':
        'Tabla y gráficos de bulones...',
    'CSV (*.csv)':
        'CSV (*.csv)',
    'Choose one support to follow a point of it.':
        'Elija un soporte para seguir un punto suyo.',
    'Closed (a ring)':
        'Cerrada (un anillo)',
    'Empty: elastic.':
        'Vacío: elástico.',
    'Empty: the strength itself (perfectly plastic).':
        'Vacío: la propia resistencia (perfectamente plástico).',
    'Export':
        'Exportar',
    'Export...':
        'Exportar...',
    'Exported.':
        'Exportado.',
    'Geosynthetic':
        'Geosintético',
    'Geosynthetics, Pile Tips and Springs':
        'Geosintéticos, puntas de pilote y muelles',
    'Geosynthetics, Pile Tips and Springs...':
        'Geosintéticos, puntas de pilote y muelles...',
    'Give the two coordinates of the pole, or none.':
        'Dé las dos coordenadas del polo, o ninguna.',
    'Head open (on a free boundary)':
        'Cabeza abierta (en un contorno libre)',
    'Infinite Boundary':
        'Contorno infinito',
    'Infinite Boundary...':
        'Contorno infinito...',
    'Infinite elements on the external boundary (Zienkiewicz and Taylor 2000, §9.13): the displacement decays as 1/r from the pole, elastic. A span is free, fixed or infinite by its condition; this says what the rest is. In plane strain a load that is not self-equilibrated has no bounded displacement: the result says so.':
        'Elementos infinitos en el contorno exterior (Zienkiewicz y Taylor 2000, §9.13): el desplazamiento decae como 1/r desde el polo, elásticos. Un tramo es libre, fijo o infinito por su condición; esto dice qué es el resto. En deformación plana una carga que no está autoequilibrada no tiene un desplazamiento acotado: el resultado lo dice.',
    'Interface %d':
        'Interfaz %d',
    'J of a geosynthetic':
        'J de un geosintético',
    'Joint Table and Charts':
        'Tabla y gráficos de juntas',
    'Joint Table and Charts...':
        'Tabla y gráficos de juntas...',
    'Joint minus':
        'Junta negativa',
    'Joint of the minus face':
        'Junta de la cara negativa',
    'Joint of the plus face':
        'Junta de la cara positiva',
    'Joint of the shaft':
        'Junta del fuste',
    'Joint plus':
        'Junta positiva',
    'Liner Table and Charts':
        'Tabla y gráficos de revestimientos',
    'Liner Table and Charts...':
        'Tabla y gráficos de revestimientos...',
    'Nothing to chart in this stage.':
        'Nada que dibujar en esta fase.',
    'Pile %d':
        'Pilote %d',
    'Pile added.':
        'Pilote añadido.',
    'Piles':
        'Pilotes',
    'Piles...':
        'Pilotes...',
    'Pole x':
        'Polo x',
    'Pole y':
        'Polo y',
    'Section':
        'Sección',
    'Section (liner property)':
        'Sección (propiedad de revestimiento)',
    'Shaft':
        'Fuste',
    'Stage (from 0)':
        'Fase (desde 0)',
    'Strain':
        'Deformación',
    'Structural Interfaces':
        'Interfaces estructurales',
    'Structural Interfaces...':
        'Interfaces estructurales...',
    'Structural interface added.':
        'Interfaz estructural añadida.',
    'The axial stiffness J of a geosynthetic, per metre of width. It has no default: it moves the result.':
        'La rigidez axial J de un geosintético, por metro de ancho. No tiene valor por defecto: mueve el resultado.',
    'The distance along the support of the point to follow':
        'La distancia a lo largo del soporte del punto que se sigue',
    'The line closes from its last vertex to its first: a ring.':
        'La línea se cierra de su último vértice al primero: un anillo.',
    'The point has no value in any stage.':
        'El punto no tiene valor en ninguna fase.',
    'The rest of the external boundary is infinite':
        'El resto del contorno exterior es infinito',
    'There is none in this stage.':
        'No hay ninguno en esta fase.',
    'Through the Stages':
        'A lo largo de las fases',
    'Through the Stages...':
        'A lo largo de las fases...',
    'against %s':
        'frente a %s',
    'against the distance':
        'frente a la distancia',
    'against x':
        'frente a x',
    'against y':
        'frente a y',
    'empty: the centroid':
        'vacío: el centroide',
    'excavated':
        'excavado',
    'not installed':
        'sin instalar',
    'Support Diagram':
        'Diagrama de los soportes',
    # the flow (spec 017, T10-T12)
    'A boundary without a condition is impermeable. The box of the seepage face is unmarked by default: a flow is then a flow. Then click the segments or the vertices [Esc: stop].':
        'Un contorno sin condición es impermeable. La casilla de la cara de rezume va desmarcada por defecto: un caudal es entonces un caudal. Después pulsa los segmentos o los vértices [Esc: parar].',
    'A box does not hold a number.':
        'Una casilla no tiene un número.',
    'A discharge section is a polyline out of the mesh: the flux across it is positive to the left of the way it was drawn. Draw one with Groundwater > Add Discharge Section.':
        'Una sección de descarga es una polilínea fuera de la malla: el caudal a través de ella es positivo a la izquierda del sentido en que se dibujó. Se dibuja con Agua > Añadir sección de descarga.',
    'A flow at a node goes on a vertex.':
        'Un caudal en un nudo va en un vértice.',
    'Acts':
        'Actúa',
    'Add Flow Condition':
        'Añadir condición del flujo',
    'An infiltration goes on a segment.':
        'Una infiltración va en un segmento.',
    'Angle of K1 from x (anticlockwise)':
        'Ángulo de K1 desde x (antihorario)',
    'Compute Flow Only':
        'Calcular solo el flujo',
    'Delete the section selected':
        'Borrar la sección seleccionada',
    'Discharge Sections':
        'Secciones de descarga',
    'Discharge section %s: the flux across it is positive to its left':
        'Sección de descarga %s: el caudal a través de ella es positivo a su izquierda',
    'Discharge section added: it does not enter the mesh.':
        'Sección de descarga añadida: no entra en la malla.',
    'Floor of kr':
        'Suelo de kr',
    'Flow Conditions':
        'Condiciones del flujo',
    'Flow Settings':
        'Ajustes del flujo',
    'Flow condition %d: %s':
        'Condición del flujo %d: %s',
    'Hydraulic Property (Flow)':
        'Propiedad hidráulica (flujo)',
    'In the stage %s: a change acts from it on, or in it only.':
        'En la fase %s: un cambio actúa desde ella, o solo en ella.',
    'In this stage only':
        'Solo en esta fase',
    'NOT converged after %d passes':
        'NO converge tras %d pasadas',
    'Passes of the Picard loop':
        'Pasadas del bucle de Picard',
    'Permeability function k(ψ)':
        'Función de permeabilidad k(ψ)',
    'Relaxation':
        'Relajación',
    'Seepage face':
        'Cara de rezume',
    'Seepage face: the head may not rise above the elevation':
        'Cara de rezume: la altura no puede pasar de la cota',
    'Select a row first.':
        'Selecciona antes una fila.',
    'Switches of a node':
        'Conmutaciones de un nudo',
    "Switches of a node of a seepage face: the core's":
        'Conmutaciones de un nudo de una cara de rezume: las del núcleo',
    'Table of the user':
        'Tabla del usuario',
    'The flow is solved on the mesh: Mesh > Discretize and Mesh.':
        'El flujo se resuelve sobre la malla: Malla > Discretizar y mallar.',
    'The permeability of a material for the flow. Every material in the flow of a stage needs its Ks, which has no default.':
        'La permeabilidad de un material para el flujo. Todo material en el flujo de una fase necesita su Ks, que no tiene valor por defecto.',
    'There are no flow conditions: Groundwater > Add Flow Condition.':
        'No hay condiciones del flujo: Agua > Añadir condición del flujo.',
    'Where':
        'Dónde',
    'converged in %d passes':
        'converge en %d pasadas',
    'nodes of the seepage face held at P = 0: %d':
        'nudos de la cara de rezume sujetos a P = 0: %d',
    'Constant (the soil conducts with Ks above the free surface)':
        'Constante (el suelo conduce con Ks sobre la superficie libre)',
    'Brooks and Corey (1964)':
        'Brooks y Corey (1964)',
    'Fredlund and Xing (1994)':
        'Fredlund y Xing (1994)',
    'Gardner (1958)':
        'Gardner (1958)',
    'van Genuchten (1980)':
        'van Genuchten (1980)',
    'λ (pore size index)':
        'λ (índice de tamaño de poro)',
    'm (empty: 1 − 1/n)':
        'm (vacío: 1 − 1/n)',
    'Place':
        'Colocar',
    'A discharge section has straight sides: no arcs.':
        'Una sección de descarga tiene lados rectos: sin arcos.',
    'K2/K1':
        'K2/K1',
    'Zero pressure (P = 0)':
        'Presión nula (P = 0)',
    'Unknown: seepage face (P = 0 or Q = 0)':
        'Desconocida: cara de rezume (P = 0 o Q = 0)',
    'Finite-element flow':
        'Flujo por elementos finitos',
    'no flow in this stage':
        'sin flujo en esta fase',
    'The flow of the stage: linear in its triangles (heads), constant in each (velocities)':
        'El flujo de la fase: lineal en sus triángulos (alturas), constante en cada uno (velocidades)',
    'Heads in m; pressure compression positive; velocities along +x and +y':
        'Alturas en m; presión positiva en compresión; velocidades según +x y +y',
    'A discharge section is open: undo the last step.':
        'Una sección de descarga es abierta: deshaz el último paso.',
    'A discharge section needs two vertices.':
        'Una sección de descarga necesita dos vértices.',
    'Total head':
        'Altura total',
    'Pressure head':
        'Altura de presión',
    'Pressure of the flow':
        'Presión del flujo',
    'Horizontal discharge velocity':
        'Velocidad de descarga horizontal',
    'Radial discharge velocity':
        'Velocidad de descarga radial',
    'Vertical discharge velocity':
        'Velocidad de descarga vertical',
    'Axial discharge velocity':
        'Velocidad de descarga axial',
    'Total discharge velocity':
        'Velocidad de descarga total',
    'Hydraulic gradient':
        'Gradiente hidráulico',
    'Horizontal permeability':
        'Permeabilidad horizontal',
    'Radial permeability':
        'Permeabilidad radial',
    'Vertical permeability':
        'Permeabilidad vertical',
    'Axial permeability':
        'Permeabilidad axial',
    # spec 018: the transient flow and the suction
    'Water content':
        'Contenido de agua',
    'Degree of saturation':
        'Grado de saturación',
    'None: the suction is cut':
        'Ninguno: la succión se corta',
    'Bishop (1959): χ = Sr':
        'Bishop (1959): χ = Sr',
    'Bolzon et al. (1996): χ = Se':
        'Bolzon et al. (1996): χ = Se',
    'Gudehus (1995): χ = Sr (2 − Sr)':
        'Gudehus (1995): χ = Sr (2 − Sr)',
    'Khalili et al. (2004): χ = (s/se)^−0.55':
        'Khalili et al. (2004): χ = (s/se)^−0.55',
    'Suction in the effective stress':
        'Succión en la tensión efectiva',
    'Air-entry suction se':
        'Succión de entrada de aire se',
    "Bishop's σ′ = σ − χu over the free surface of the flow: the analysis takes χp where p < 0. "
    "A χ needs the retention of the material (Groundwater > Hydraulic Property (Flow)).":
        'La σ′ = σ − χu de Bishop sobre la superficie libre del flujo: el análisis toma χp donde '
        'p < 0. Un χ necesita la retención del material (Agua > Propiedad hidráulica (flujo)).',
    'θs (saturated water content)':
        'θs (contenido de agua saturado)',
    'θr (residual water content)':
        'θr (contenido de agua residual)',
    'n of the retention':
        'n de la retención',
    'The retention (van Genuchten 1980; with its function, its α and n are those above) and mv '
    'have no default: a transient flow needs mv, and the retention of every material that may lose its '
    'saturation; a χ needs the retention. Ss = γw mv, and from the elasticity Eoed = '
    'E(1 − ν)/((1 + ν)(1 − 2ν)).':
        'La retención (van Genuchten 1980; con su función, su α y su n son los de arriba) y mv no '
        'tienen valor por defecto: un flujo transitorio necesita mv, y la retención de todo material '
        'que pueda dejar de estar saturado; un χ necesita la retención. Ss = γw mv, y de la elasticidad, '
        'Eoed = E(1 − ν)/((1 + ν)(1 − 2ν)).',
    # spec 041 (D5, D6, D7, D18)
    'From its elasticity: 1/Eoed + n/Kw':
        'De su elasticidad: 1/Eoed + n/Kw',
    'Given':
        'Dado',
    'Where mv comes from':
        'De dónde sale mv',
    'The flow takes it from the elasticity of the material.':
        'El flujo lo toma de la elasticidad del material.',
    'This material has no constant elasticity for it: its law, its E with depth, or no E and ν. The calculation would refuse it.':
        'Este material no tiene una elasticidad constante para ello: por su ley, por su E con la profundidad o porque no tiene E y ν. El cálculo lo rechazaría.',
    'The head of a water table':
        'La altura de un nivel freático',
    'Initial water table':
        'Nivel freático inicial',
    'Only with the head of a water table as the initial field.':
        'Solo con la altura de un nivel freático como campo inicial.',
    'The model has no water table: Groundwater > Add Water Table.':
        'El modelo no tiene ningún nivel freático: Agua > Añadir nivel freático.',
    'Initial excess':
        'Exceso inicial',
    'Only in a stage that is a consolidation.':
        'Solo en una fase que es una consolidación.',
    'Counted from':
        'Contado desde',
    'Degree of consolidation U':
        'Grado de consolidación U',
    'Duration (%s)':
        'Duración (%s)',
    'Elements coupled':
        'Elementos acoplados',
    'Largest excess':
        'Mayor exceso',
    'U = 1 − ∫pₑ dV / ∫pₑ₀ dV, with pₑ the excess of the coupled ground at the end of the stage and pₑ₀ that at the start of the first of the consolidations in a row. It is that of the dissipation, not of the settlement. With excesses of both signs, or loads that go in along the way, it may leave 0 to 1.':
        'U = 1 − ∫pₑ dV / ∫pₑ₀ dV, con pₑ el exceso del terreno acoplado al final de la fase y pₑ₀ el del comienzo de la primera de las consolidaciones seguidas. Es el de la disipación, no el del asiento. Con excesos de los dos signos, o con cargas que entran por el camino, puede salir de 0 a 1.',
    'none: an instant':
        'ninguno: un instante',
    'none: no excess at the start':
        'ninguno: sin exceso al comienzo',
    'This model is not coupled to its pore water: Analysis > Stages makes a stage a consolidation, and Groundwater > Drainage and Pore Water a material undrained.':
        'Este modelo no está acoplado con el agua de sus poros: Análisis > Fases hace de una fase una consolidación, y Agua > Drenaje y agua de los poros, no drenado un material.',
    'Transient flow':
        'Flujo transitorio',
    'Each stage evolves over its time from the stage before':
        'Cada fase evoluciona en su tiempo desde la anterior',
    'The steady flow of the first stage':
        'El flujo estacionario de la primera fase',
    'A uniform pressure head':
        'Una altura de presión uniforme',
    'Initial field':
        'Campo inicial',
    'Time steps of a stage (0: automatic)':
        'Pasos de tiempo de una fase (0: automático)',
    'Picard passes of a time step':
        'Pasadas de Picard de un paso de tiempo',
    'The time of each stage is in Analysis > Stages; every material of the flow needs '
    'its mv, and its retention unless it stays saturated.':
        'El tiempo de cada fase está en Análisis > Fases; todo material del flujo '
        'necesita su mv, y su retención salvo que siga saturado.',
    'Consolidation':
        'Consolidación',
    'Theta of the scheme in time (1/2 to 1)':
        'θ del esquema en el tiempo (de 1/2 a 1)',
    '1 is backward Euler, the default: it does not oscillate in a short first step. The steps of a consolidation are its steps of time, even when every material is elastic.':
        '1 es Euler implícito, el valor por defecto: no oscila en un primer paso corto. Los escalones de una consolidación son sus pasos de tiempo, aunque todos los materiales sean elásticos.',
    'Drainage and Pore Water':
        'Drenaje y agua de los poros',
    'The coupling of a material to its pore water: in a stage that is an instant an undrained material builds up an excess with its volumetric strain; in a consolidation every material with a hydraulic property is coupled, with its permeability.':
        'El acoplamiento de un material con el agua de sus poros: en una fase que es un instante, un material no drenado genera un exceso con su deformación volumétrica; en una consolidación se acopla todo material con propiedad hidráulica, con su permeabilidad.',
    'Drainage':
        'Drenaje',
    'Drained':
        'Drenado',
    'Undrained':
        'No drenado',
    'Porosity n':
        'Porosidad n',
    'Incompressible':
        'Incompresible',
    'Bulk modulus of the water Kw':
        'Módulo volumétrico del agua Kw',
    '1/M = n/Kw, the grains incompressible. With no Kw the water is incompressible, the default; the results say it. The permeability is that of the hydraulic property; which stages are consolidations, in Analysis > Stages.':
        '1/M = n/Kw, los granos incompresibles. Sin Kw el agua es incompresible, el valor por defecto; los resultados lo dicen. La permeabilidad es la de la propiedad hidráulica; qué fases son consolidaciones, en Análisis > Fases.',
    # spec 020 (D17)
    'Seismic Loading':
        'Carga sísmica',
    'The pseudo-static coefficients of each stage, in the axes of the model: kh positive to the right (+x), kv positive up (+y). The body force of every point of the ground is γ (kh, kv − 1), with the unit weight its stage gives it; the loads, the ponded water and the supports carry none. They are totals by stage: a stage at 0 has none. A slope that fails to the left takes kh < 0.':
        'Los coeficientes pseudoestáticos de cada fase, en los ejes del modelo: kh positivo hacia la derecha (+x), kv positivo hacia arriba (+y). La fuerza de masa de cada punto del terreno es γ (kh, kv − 1), con el peso específico que le da su fase; las cargas, el agua embalsada y los soportes no llevan ninguna. Son totales por fase: una fase a 0 no tiene sismo. Un talud que rompe hacia la izquierda lleva kh < 0.',
    'Tension Crack Water':
        'Agua de las grietas de tracción',
    'Above a tension crack the ground has no tensile strength (σt = 0 of Mohr-Coulomb, d = 0 of the power curve). The water of the crack is a pore pressure in that zone, γw times the depth below its level, the larger with any other; the level lies between the bottom of the crack (its line) and the ground. The zone acts wherever it is drawn: under the toe it also weakens the passive side, so draw it where cracks are expected, behind the crest.':
        'Por encima de una grieta de tracción el terreno no tiene resistencia a tracción (σt = 0 de Mohr-Coulomb, d = 0 de la curva potencial). El agua de la grieta es una presión intersticial en esa zona, γw por la profundidad bajo su nivel, la mayor con cualquier otra; el nivel está entre el fondo de la grieta (su línea) y el terreno. La zona actúa allí donde se dibuja: bajo el pie debilita también el lado pasivo, así que dibújela donde se esperan las grietas, detrás de la coronación.',
    'Crack':
        'Grieta',
    'Water':
        'Agua',
    'Percentage':
        'Porcentaje',
    'Elevation':
        'Cota',
    'Depth':
        'Profundidad',
    'Dry':
        'Seca',
    'Filled':
        'Llena',
    'Percentage filled':
        'Llena en un porcentaje',
    'Filled below an elevation':
        'Llena bajo una cota',
    'Filled to a depth':
        'Llena hasta una profundidad',
    'Up to a water table':
        'Hasta un nivel freático',
    'Up to a piezometric line':
        'Hasta una línea piezométrica',
    'Water surface':
        'Superficie de agua',
    'Only with the water of a crack up to a water table or a piezometric line.':
        'Solo con el agua de una grieta hasta un nivel freático o una línea piezométrica.',
    'The model has no water surface of that kind: Groundwater > Add Water Table or Add Piezometric Line.':
        'El modelo no tiene ninguna superficie de agua de ese tipo: Agua > Añadir nivel freático o Añadir línea piezométrica.',
    'There are no tension cracks: Boundaries > Add Tension Crack.':
        'No hay grietas de tracción: Contornos > Añadir grieta de tracción.',
    'Variation with Depth':
        'Variación con la profundidad',
    'Variation with Depth...':
        'Variación con la profundidad...',
    'Parameter':
        'Parámetro',
    'Reference':
        'Referencia',
    'Datum':
        'Cota',
    'Cut-off':
        'Corte',
    'Below a datum':
        'Bajo una cota',
    'Below the top of the layer':
        'Bajo la cima del estrato',
    'Only the cohesion of Mohr-Coulomb or Drucker-Prager varies.':
        'Solo varía la cohesión de Mohr-Coulomb o de Drucker-Prager.',
    'Power curve':
        'Curva potencial',
    'a (stress to the power 1 − b)':
        'a (tensión elevada a 1 − b)',
    'b':
        'b',
    'd':
        'd',
    'Dilatancy ratio r = ψ/φ':
        'Razón de dilatancia r = ψ/φ',
    "τ = a (σn + d)^b, compression positive, 1/2 < b ≤ 1: Mohr's envelope, with the flow of the Mohr-Coulomb of its tangent (ψ = r φ). It is integrated by the reference in Python, also with the Rust engine: slower.":
        'τ = a (σn + d)^b, compresión positiva, 1/2 < b ≤ 1: la envolvente de Mohr, con el flujo del Mohr-Coulomb de su tangente (ψ = r φ). La integra la referencia en Python, también con el motor de Rust: más lento.',
    'kh':
        'kh',
    'kv':
        'kv',
    # spec 022: the anisotropic material and the laboratory test
    'Elastic, anisotropic':
        'Elástico anisótropo',
    'Transversely isotropic':
        'Transversalmente isótropo',
    'Orthotropic':
        'Ortótropo',
    '(constants to be given)':
        '(constantes por dar)',
    'E1 (along axis 1)':
        'E1 (a lo largo del eje 1)',
    'E2 (along axis 2)':
        'E2 (a lo largo del eje 2)',
    'E3 (out of the plane)':
        'E3 (fuera del plano)',
    'ν12':
        'ν12',
    'ν13':
        'ν13',
    'ν23':
        'ν23',
    'Shear modulus G12':
        'Módulo de corte G12',
    'Angle of axis 1 from x (anticlockwise)':
        'Ángulo del eje 1 desde x (antihorario)',
    'νij = −εj/εi under a stress along i (Jaeger, Cook and Zimmerman 2007, §5.10): ν12 is the contraction along 2 over the extension along 1, loading along 1, and ν21 = ν12 E2/E1. Axes 1 and 2 are in the plane, axis 3 out of it (z; θ in axisymmetry). Transversely isotropic: the plane 1–3 is the plane of isotropy, so E3 = E1 and ν23 = ν12 E2/E1. Elastic only. It is integrated by the reference in Python, also with the Rust engine: slower.':
        'νij = −εj/εi bajo una tensión en la dirección i (Jaeger, Cook y Zimmerman 2007, §5.10): ν12 es la contracción en 2 sobre la extensión en 1, cargando en 1, y ν21 = ν12 E2/E1. Los ejes 1 y 2 están en el plano y el 3 fuera de él (z; θ en axisimetría). Transversalmente isótropo: el plano 1–3 es el de isotropía, así que E3 = E1 y ν23 = ν12 E2/E1. Solo elástico. Lo integra la referencia en Python, también con el motor de Rust: más lento.',
    'The anisotropic law has its own constants: below.':
        'La ley anisótropa tiene sus propias constantes: abajo.',
    # spec 022, part F: Duncan-Chang
    'Duncan-Chang (hyperbolic)':
        'Duncan-Chang (hiperbólico)',
    'Constant ν':
        'ν constante',
    'Bulk modulus B':
        'Módulo volumétrico B',
    '(parameters to be given)':
        '(parámetros por dar)',
    'Modulus number K':
        'Número de módulo K',
    'Unloading-reloading modulus number Kur':
        'Número de módulo de descarga y recarga Kur',
    'Modulus exponent n':
        'Exponente del módulo n',
    'Failure ratio Rf':
        'Razón de rotura Rf',
    'Modulus past failure E_f':
        'Módulo tras la rotura E_f',
    'Reference pressure pa (1 atm)':
        'Presión de referencia pa (1 atm)',
    "Poisson's ratio":
        'Coeficiente de Poisson',
    'Bulk modulus number Kb':
        'Número de módulo volumétrico Kb',
    'Bulk modulus exponent m':
        'Exponente del módulo volumétrico m',
    'Duncan and Chang (1970): Et = (1 − Rf S)² K pa (σ3/pa)^n in primary loading, with S = (σ1 − σ3)/(σ1 − σ3)f and the strength of Mohr-Coulomb; Eur = Kur pa (σ3/pa)^n below the largest deviator so far. Past the strength, and with σ3 ≤ 0, the modulus is E_f, with no plasticity. ν constant is the ν above; the bulk modulus is B = Kb pa (σ3/pa)^m within E/3 and 17 E (Duncan et al. 1980). The result depends on the number of steps of each stage. It is integrated by the reference in Python, also with the Rust engine: slower.':
        'Duncan y Chang (1970): Et = (1 − Rf S)² K pa (σ3/pa)^n en carga primaria, con S = (σ1 − σ3)/(σ1 − σ3)f y la resistencia de Mohr-Coulomb; Eur = Kur pa (σ3/pa)^n por debajo del mayor desviador hasta entonces. Tras la rotura, y con σ3 ≤ 0, el módulo es E_f, sin plasticidad. El ν constante es el ν de arriba; el módulo volumétrico es B = Kb pa (σ3/pa)^m entre E/3 y 17 E (Duncan et al. 1980). El resultado depende del número de escalones de cada fase. Lo integra la referencia en Python, también con el motor de Rust: más lento.',
    'Duncan-Chang has its own modulus: below.':
        'Duncan-Chang tiene su propio módulo: abajo.',
    'Duncan-Chang is not reduced: the calculation refuses the strength reduction with it (spec 022, D29).':
        'Duncan-Chang no se reduce: el cálculo rechaza la reducción de resistencia con él (spec 022, D29).',
    # spec 023: modified Cam-Clay
    'Modified Cam-Clay':
        'Cam-Clay modificado',
    'Shear modulus G constant':
        'Módulo de corte G constante',
    "Poisson's ratio ν constant":
        'Coeficiente de Poisson ν constante',
    'Overconsolidation ratio OCR':
        'Razón de sobreconsolidación OCR',
    'Preconsolidation pressure pc':
        'Presión de preconsolidación pc',
    'Slope of the critical state line M':
        'Pendiente de la línea de estado crítico M',
    'Slope of the virgin line λ':
        'Pendiente de la línea virgen λ',
    'Slope of the swelling line κ':
        'Pendiente de la línea de hinchamiento κ',
    'Specific volume of the virgin line N':
        'Volumen específico de la línea virgen N',
    'Pressure of N, p_ref':
        'Presión de N, p_ref',
    'Shear':
        'Corte',
    'Shear modulus G':
        'Módulo de corte G',
    'Initial surface':
        'Superficie inicial',
    'OCR = pc/p′ at each point':
        'OCR = pc/p′ en cada punto',
    'Potts and Zdravković (1999): the yield surface q²/M² + p′(p′ − pc) = 0, associated; the virgin line v + λ ln p′ = N, with N the specific volume at p′ = p_ref (1 kPa by default); the swelling lines of slope κ and the bulk modulus K = v p′/κ. The initial surface is set at each point from its stress when it starts; where the stress lies outside it, it is enlarged to the stress and the result says so. On the dry side it softens, and the result depends on the mesh. It is integrated by the reference in Python, also with the Rust engine: slower.':
        'Potts y Zdravković (1999): la superficie de fluencia q²/M² + p′(p′ − pc) = 0, asociada; la línea virgen v + λ ln p′ = N, con N el volumen específico a p′ = p_ref (1 kPa por defecto); las líneas de hinchamiento de pendiente κ y el módulo volumétrico K = v p′/κ. La superficie inicial se fija en cada punto con su tensión al empezar; donde la tensión queda fuera, se agranda hasta ella y el resultado lo dice. Del lado seco ablanda, y el resultado depende de la malla. Lo integra la referencia en Python, también con el motor de Rust: más lento.',
    'Cam-Clay has its own stiffness: below.':
        'Cam-Clay tiene su propia rigidez: abajo.',
    'Cam-Clay is not reduced: the calculation refuses the strength reduction with it (spec 023, D13).':
        'Cam-Clay no se reduce: el cálculo rechaza la reducción de resistencia con él (spec 023, D13).',
    'Laboratory Test':
        'Ensayo de laboratorio',
    'Axisymmetric (triaxial specimen)':
        'Axisimétrico (probeta triaxial)',
    'Plane strain (biaxial specimen)':
        'Deformación plana (probeta biaxial)',
    'Point and specimen':
        'Punto y probeta',
    'Point only':
        'Solo el punto',
    'Specimen only':
        'Solo la probeta',
    'Stress':
        'Tensión',
    'Triaxial compression (axial strain)':
        'Compresión triaxial (deformación axial)',
    'Triaxial extension (axial strain)':
        'Extensión triaxial (deformación axial)',
    'Constant volume (axial strain)':
        'Volumen constante (deformación axial)',
    'Oedometer (axial stress)':
        'Edómetro (tensión axial)',
    'Uniaxial (axial strain)':
        'Uniaxial (deformación axial)',
    'p-q path (q at p = initial stress)':
        'Trayectoria p-q (q con p = tensión inicial)',
    'q – axial strain':
        'q – deformación axial',
    'Volumetric strain – axial strain':
        'Deformación volumétrica – deformación axial',
    'p – q':
        'p – q',
    'σ1/σ3 – axial strain':
        'σ1/σ3 – deformación axial',
    'Axial strain':
        'Deformación axial',
    'σ1/σ3':
        'σ1/σ3',
    'Material':
        'Material',
    'Analysis':
        'Análisis',
    'Initial isotropic stress σ0 (compression positive)':
        'Tensión inicial isótropa σ0 (compresión positiva)',
    'Level':
        'Nivel',
    'The element of the specimen 1 × 1: two triangles, one quadrilateral, or 2 × 2 eight-node ones.':
        'El elemento de la probeta de 1 × 1: dos triángulos, un cuadrilátero o 2 × 2 de ocho nudos.',
    'Element of the specimen':
        'Elemento de la probeta',
    'Legs (totals at the end of each leg; compression and shortening positive)':
        'Tramos (totales al final de cada tramo; compresión y acortamiento positivos)',
    'Lateral':
        'Lateral',
    'Lateral target':
        'Objetivo lateral',
    'Axial':
        'Axial',
    'Axial target':
        'Objetivo axial',
    'Steps':
        'Escalones',
    'Add Named Leg':
        'Añadir tramo con nombre',
    'Add Leg':
        'Añadir tramo',
    'Remove Leg':
        'Quitar tramo',
    'Calculate':
        'Calcular',
    'Define the legs and press Calculate.':
        'Define los tramos y pulsa Calcular.',
    '%d states calculated.':
        '%d estados calculados.',
    '%d states calculated. Point and specimen agree: largest relative difference %.3g (the bench is good below 1e-8).':
        '%d estados calculados. El punto y la probeta coinciden: mayor diferencia relativa %.3g (el banco vale por debajo de 1e-8).',
    '%d states calculated. Point and specimen DO NOT agree: largest relative difference %.3g, above 1e-8: the bench is no good for this test.':
        '%d estados calculados. El punto y la probeta NO coinciden: mayor diferencia relativa %.3g, por encima de 1e-8: el banco no vale para este ensayo.',
    'Calculate first.':
        'Calcula antes.',
    'Specimen':
        'Probeta',
    'Export the Test':
        'Exportar el ensayo',
    'CSV table (*.csv)':
        'Tabla CSV (*.csv)',
    # Hardening Soil (spec 026, parte B)
    "A Hardening Soil material cannot vary with depth, be undrained, "
    "consolidate or be reduced in a strength reduction: Properties > Define "
    "Materials (take it out of the reduction), another law, or Analysis > "
    "Strength Reduction.":
        "Un material de Hardening Soil no puede variar con la profundidad, ser no drenado, "
        "consolidar ni reducirse en una reducción de resistencia: Propiedades > Definir "
        "materiales (sacarlo de la reducción), otra ley, o Análisis > Reducción de resistencia.",
    'Plastic shear strain gamma_p (Hardening Soil)':
        'Deformación plástica de corte γᵖ (Hardening Soil)',
    'Preconsolidation pressure p_p (Hardening Soil)':
        'Presión de preconsolidación p_p (Hardening Soil)',
    'Mobilised friction phi_m (Hardening Soil)':
        'Rozamiento movilizado φm (Hardening Soil)',
    'p_p compression positive; φm in degrees':
        'p_p con la compresión positiva; φm en grados',
    # Hardening Soil (spec 026, parte C)
    'Hardening Soil (Schanz; Benz)':
        'Hardening Soil (Schanz; Benz)',
    'Calibrated from E50, Eoed and K0nc':
        'Calibrados con E50, Eoed y K0nc',
    'Given: Ei, α, Ks/Kc':
        'Dados: Ei, α, Ks/Kc',
    '(1 − sin φ)':
        '(1 − sin φ)',
    '(p_ref/100)':
        '(p_ref/100)',
    'Triaxial secant stiffness E50 at p_ref':
        'Rigidez secante triaxial E50 en p_ref',
    'Oedometer tangent stiffness Eoed at p_ref':
        'Rigidez tangente edométrica Eoed en p_ref',
    'Unloading-reloading stiffness Eur at p_ref':
        'Rigidez de descarga y recarga Eur en p_ref',
    'Power of the stress dependency m':
        'Exponente de la dependencia de la tensión m',
    'Reference pressure p_ref':
        'Presión de referencia p_ref',
    'K0 of normal consolidation K0nc':
        'K0 de consolidación normal K0nc',
    'Least σ3 + c cot φ of the stiffness':
        'Menor σ3 + c cot φ de la rigidez',
    'Internal parameters':
        'Parámetros internos',
    'Initial stiffness Ei at p_ref':
        'Rigidez inicial Ei en p_ref',
    'Steepness of the cap α':
        'Pendiente del casquete α',
    'Bulk stiffness ratio Ks/Kc':
        'Razón de rigideces volumétricas Ks/Kc',
    'Calibrate Now':
        'Calibrar ahora',
    'Give every parameter of the material first.':
        'Da antes todos los parámetros del material.',
    'The internal parameters cannot be calibrated: %s':
        'Los parámetros internos no se pueden calibrar: %s',
    'Ei = %s %s, α = %.4g, Ks/Kc = %.4g':
        'Ei = %s %s, α = %.4g, Ks/Kc = %.4g',
    'Hardening Soil has its own stiffness, Eur at p_ref: below; it does not vary with depth (spec 026, D15).':
        'Hardening Soil tiene su propia rigidez, Eur en p_ref: abajo; no varía con la profundidad (spec 026, D15).',
    'Hardening Soil is not reduced: leave it unmarked; the calculation refuses the strength reduction of it marked (spec 026, D15).':
        'Hardening Soil no se reduce: déjalo sin marcar; el cálculo rechaza la reducción de resistencia con él marcado (spec 026, D15).',
    "Schanz (1998) and Benz (2007); its case of validation, 068: a cone of hyperbolic yield loci (the drained triaxial of Kondner, E50 its secant at qf/2), the Mohr-Coulomb failure of c and φ with Rowe's dilatancy (not below 0), an elliptic cap hardened by the plastic volumetric strain, the tension cut-off, and Ei, Eur ∝ ((σ3 + c cot φ)/(p_ref + c cot φ))^m. The internal parameters Ei, α and Ks/Kc are calibrated so that the law gives E50 in a drained triaxial at σ3 = p_ref and Eoed and K0nc in the oedometer at σ1 = p_ref (a calculation of some seconds, once per material), or given. At each point the cone and the cap start through its initial stress, the cap times the OCR. It is integrated by the reference in Python, also with the Rust engine: slower.":
        'Schanz (1998) y Benz (2007); su caso de validación, el 068: un cono de superficies de fluencia hiperbólicas (el triaxial drenado de Kondner, E50 su secante en qf/2), la rotura de Mohr-Coulomb de c y φ con la dilatancia de Rowe (no por debajo de 0), un casquete elíptico que endurece con la deformación volumétrica plástica, el corte a tracción, y Ei, Eur ∝ ((σ3 + c cot φ)/(p_ref + c cot φ))^m. Los parámetros internos Ei, α y Ks/Kc se calibran para que la ley dé E50 en un triaxial drenado con σ3 = p_ref y Eoed y K0nc en el edómetro con σ1 = p_ref (un cálculo de algunos segundos, una vez por material), o se dan. En cada punto el cono y el casquete empiezan por su tensión inicial, el casquete por el OCR. Lo integra la referencia en Python, también con el motor de Rust: más lento.',
    # El análisis probabilístico (spec 027, parte A)
    "The thermal analysis needs, in every material of the domain, its conductivity (and in a "
    "transient its heat capacity), the initial temperature of a transient that starts from it, "
    "and the time of every stage of a transient; a thermal condition goes on a stretch or at a "
    "vertex of the model, with a value in every stage: Thermal > Thermal Settings, Thermal > "
    "Thermal Properties, Thermal > Thermal Conditions.":
        "El análisis térmico necesita, en cada material del dominio, su conductividad (y en un "
        "transitorio su capacidad calorífica), la temperatura inicial de un transitorio que "
        "parte de ella y el tiempo de cada fase de un transitorio; una condición térmica va en "
        "un tramo o en un vértice del modelo, con un valor en cada fase: Térmico > Ajustes "
        "térmicos, Térmico > Propiedades térmicas, Térmico > Condiciones térmicas.",
    "The probabilistic analysis needs random variables of parameters the model "
    "uses, each with the scatter its method reads (a standard deviation, or the "
    "relative limits), and correlations within one object: Statistics > Random "
    "Variables, or Statistics > Probabilistic Settings.":
        "El análisis probabilístico necesita variables aleatorias de parámetros que el modelo "
        "usa, cada una con la dispersión que su método lee (una desviación típica, o los "
        "límites relativos), y correlaciones dentro de un mismo objeto: Estadística > "
        "Variables aleatorias, o Estadística > Ajustes del análisis probabilístico.",
    # El análisis probabilístico en la ventana (spec 027, parte C)
    '    sample %d: %s':
        '    muestra %d: %s',
    '%d of %d computed: %d complete, %d with a stage that did not converge, %d that the program does not take':
        '%d de %d calculadas: %d completas, %d con una fase que no convergió, %d que el programa no admite',
    '%s of the probabilistic analysis: %s, %d samples':
        '%s del análisis probabilístico: %s, %d muestras',
    'A parameter is added with a standard deviation of a tenth of its mean and its limits at three deviations (the three-sigma rule): change them to your data.':
        'Un parámetro se añade con una desviación típica de la décima parte de su media y sus límites a tres desviaciones (la regla de las tres sigmas): cámbialos por tus datos.',
    'Calculations after the base: %d (%d random variables).':
        'Cálculos después del base: %d (%d variables aleatorias).',
    'Defaults of the program: %s, %d samples, seed %d, %d points.':
        'Valores por defecto del programa: %s, %d muestras, semilla %d, %d puntos.',
    'Do the probabilistic analysis when computing':
        'Hacer el análisis probabilístico al calcular',
    'Every parameter the model uses has its variable, or the model uses none yet.':
        'Cada parámetro que usa el modelo tiene ya su variable, o el modelo aún no usa ninguno.',
    'Factor of safety':
        'Factor de seguridad',
    'Field stress, stratum %s':
        'Tensión de campo, estrato %s',
    'Histogram of the factors':
        'Histograma de los factores',
    'Joint property %s':
        'Propiedad de junta %s',
    'Largest displacement of the last stage (%s)':
        'Mayor desplazamiento de la última fase (%s)',
    'Material %s':
        'Material %s',
    'More than %d calculations: each takes about the time of the calculation with the means, divided among the processes of Analysis > Calculation Settings.':
        'Más de %d cálculos: cada uno tarda más o menos lo que el cálculo con las medias, repartidos entre los procesos de Análisis > Ajustes del cálculo.',
    'Only Monte Carlo and the Latin hypercube draw samples.':
        'Solo Monte Carlo y el hipercubo latino sacan muestras.',
    'Only Monte Carlo and the Latin hypercube use the generator.':
        'Solo Monte Carlo y el hipercubo latino usan el generador.',
    'Only the sensitivity sweeps the variables.':
        'Solo la sensibilidad barre las variables.',
    'Parameter:':
        'Parámetro:',
    'Points per variable (sensitivity)':
        'Puntos por variable (sensibilidad)',
    'Probabilistic Settings':
        'Ajustes del análisis probabilístico',
    'Probabilistic Settings...':
        'Ajustes del análisis probabilístico...',
    'Random Variables...':
        'Variables aleatorias...',
    'Probabilistic Summary':
        'Resumen probabilístico',
    'Probabilistic analysis: %d calculations after the base.':
        'Análisis probabilístico: %d cálculos después del base.',
    'Probabilistic analysis: %d of %d samples...':
        'Análisis probabilístico: %d de %d muestras...',
    'Probabilistic analysis: %s':
        'Análisis probabilístico: %s',
    'Probabilistic analysis: done (Interpret > Statistics).':
        'Análisis probabilístico: hecho (Interpretar > Estadística).',
    'Probability of yielding of each element [dimensionless]':
        'Probabilidad de plastificación de cada elemento [adimensional]',
    'Random Variables':
        'Variables aleatorias',
    'Reliability index β':
        'Índice de fiabilidad β',
    'Sample %d':
        'Muestra %d',
    'Samples (Monte Carlo, Latin hypercube)':
        'Muestras (Monte Carlo, hipercubo latino)',
    'Samples that failed so far: %d.':
        'Muestras que han fallado hasta ahora: %d.',
    'Seed of the generator':
        'Semilla del generador',
    'Sensitivity Plot':
        'Gráfico de sensibilidad',
    'Sensitivity Plot...':
        'Gráfico de sensibilidad...',
    'Summary...':
        'Resumen...',
    'Statistic:':
        'Estadístico:',
    'The base took %.1f s: about %.0f s in one process.':
        'El base tardó %.1f s: unos %.0f s en un proceso.',
    "The mean of every random variable is the model's value (Properties, Loading > Field Stress): it is not edited here. The relative minimum and maximum are distances below and above the mean. The point estimates read the standard deviation only; the sensitivity sweeps from the minimum to the maximum.":
        'La media de cada variable aleatoria es el valor del modelo (Propiedades, Carga > Tensión de campo): aquí no se edita. El mínimo y el máximo relativos son distancias por debajo y por encima de la media. Las estimas puntuales solo leen la desviación típica; la sensibilidad barre del mínimo al máximo.',
    'The model has no random variable yet: Statistics > Random Variables.':
        'El modelo aún no tiene variables aleatorias: Estadística > Variables aleatorias.',
    'The probabilistic analysis calculates the model again with its random variables (Statistics > Random Variables) and gives the mean and the standard deviation of every quantity and, with a strength reduction, the probability of failure. The calculation with the means is the one of always.':
        'El análisis probabilístico calcula otra vez el modelo con sus variables aleatorias (Estadística > Variables aleatorias) y da la media y la desviación típica de cada magnitud y, con una reducción de resistencia, la probabilidad de rotura. El cálculo con las medias es el de siempre.',
    'There is no random variable.':
        'No hay ninguna variable aleatoria.',
    'These results have no probabilistic analysis: Statistics > Probabilistic Settings and Statistics > Random Variables, then Compute.':
        'Estos resultados no tienen análisis probabilístico: Estadística > Ajustes del análisis probabilístico y Estadística > Variables aleatorias, y luego Calcular.',
    'These results have no probabilistic analysis: Statistics > Probabilistic Settings, then Compute.':
        'Estos resultados no tienen análisis probabilístico: Estadística > Ajustes del análisis probabilístico, y luego Calcular.',
    'These results have no sensitivity: Statistics > Probabilistic Settings, method Sensitivity, then Compute.':
        'Estos resultados no tienen sensibilidad: Estadística > Ajustes del análisis probabilístico, método Sensibilidad, y luego Calcular.',
    'This probabilistic analysis has no statistics of the fields (a sensitivity, or samples missing): Statistics > Summary.':
        'Este análisis probabilístico no tiene estadísticos de los campos (una sensibilidad, o faltan muestras): Estadística > Resumen.',
    'Threshold of the factor of safety (F < u):':
        'Umbral del factor de seguridad (F < u):',
    "Value of the variable (the model's units)":
        'Valor de la variable (en las unidades del modelo)',
    'mean %s, standard deviation %s (%d samples with a factor)':
        'media %s, desviación típica %s (%d muestras con factor)',
    'Point estimates (Rosenblueth)':
        'Estimas puntuales (Rosenblueth)',
    'Monte Carlo':
        'Monte Carlo',
    'Latin hypercube':
        'Hipercubo latino',
    'Sensitivity':
        'Sensibilidad',
    'Two points per variable, mean - sigma and mean + sigma: 2^n calculations. It reads the standard deviation only, and takes independent variables.':
        'Dos puntos por variable, media - sigma y media + sigma: 2^n cálculos. Solo lee la desviación típica, y toma variables independientes.',
    'Samples drawn from each distribution, truncated by the relative limits; the seed makes them the same every time.':
        'Muestras sacadas de cada distribución, truncadas por los límites relativos; la semilla las hace las mismas cada vez.',
    "As Monte Carlo, each variable's range in equal strata, one sample in each: smoother with fewer samples.":
        'Como Monte Carlo, con el rango de cada variable en estratos iguales y una muestra en cada uno: más suave con menos muestras.',
    'Every variable alone from its minimum to its maximum, the others at their means: the curve of the factor and of the largest displacement.':
        'Cada variable sola, de su mínimo a su máximo, las demás en su media: la curva del factor y la del mayor desplazamiento.',
    'Normal':
        'Normal',
    'Triangular':
        'Triangular',
    'Beta':
        'Beta',
    'Exponential':
        'Exponencial',
    'Lognormal':
        'Lognormal',
    'Gamma':
        'Gamma',
    "Mean (the model's)":
        'Media (la del modelo)',
    'Distribution':
        'Distribución',
    'Standard deviation':
        'Desviación típica',
    'Relative minimum':
        'Mínimo relativo',
    'Relative maximum':
        'Máximo relativo',
    'Correlated with':
        'Correlacionada con',
    'Correlation':
        'Correlación',
    'Base (the calculation with the means)':
        'Base (el cálculo con las medias)',
    'Mean':
        'Media',
    'Coefficient of variation':
        'Coeficiente de variación',
    'Probability of yielding':
        'Probabilidad de plastificación',
    'point estimates':
        'estimas puntuales',
    'sensitivity':
        'sensibilidad',
    'complete':
        'completa',
    'a stage did not converge':
        'una fase no convergió',
    'a value the program does not take':
        'un valor que el programa no admite',
    'Probability of failure (normal)':
        'Probabilidad de rotura (normal)',
    'Probability of failure (fraction)':
        'Probabilidad de rotura (fracción)',
    'Unit weight γ':
        'Peso específico γ',
    'K (in plane)':
        'K (en el plano)',
    'Kz (out of plane)':
        'Kz (fuera del plano)',
    'σ1 (major, in plane)':
        'σ1 (mayor, en el plano)',
    'σ3 (minor, in plane)':
        'σ3 (menor, en el plano)',
    'σz (out of plane)':
        'σz (fuera del plano)',
    'Angle of σ1 from x':
        'Ángulo de σ1 desde x',
    'Residual friction angle φr':
        'Ángulo de rozamiento residual φr',
    'Uniaxial compressive strength σci':
        'Resistencia a compresión simple σci',
    'GSI':
        'GSI',
    'Disturbance D':
        'Alteración D',
    'F < %s':
        'F < %s',
    # La ampliación del análisis probabilístico (spec 027, parte G)
    'Ask a line first: Query > Line...':
        'Pide antes una línea: Consulta > Línea...',
    'Bolt Statistics':
        'Estadística de bulones',
    'Bolt Statistics...':
        'Estadística de bulones...',
    'Liner Statistics':
        'Estadística de revestimientos',
    'Liner Statistics...':
        'Estadística de revestimientos...',
    'Curve of Error':
        'Curva de error',
    'Curve of Error of the Last Line...':
        'Curva de error de la última línea...',
    'Export the Samples...':
        'Exportar las muestras...',
    'Export the Curve of Error of the Last Line...':
        'Exportar la curva de error de la última línea...',
    'Fix the Legend to μ ± 3σ':
        'Fijar la leyenda a μ ± 3σ',
    'Distance along the line (%s)':
        'Distancia a lo largo de la línea (%s)',
    'Each sample takes about what the results of a calculation take on disk; compute once to know how much.':
        'Cada muestra ocupa en disco más o menos lo que los resultados de un cálculo; calcula una vez para saber cuánto.',
    'Keep every sample (its results, to open it in Interpret)':
        'Guardar cada muestra (sus resultados, para abrirla en Interpretar)',
    'Largest N (mean ± σ)':
        'Mayor N (media ± σ)',
    'Legend fixed to μ ± 3σ':
        'Leyenda fijada a μ ± 3σ',
    'Length at the limit, % (mean ± σ)':
        'Longitud en el límite, % (media ± σ)',
    'M end (mean ± σ)':
        'M al final (media ± σ)',
    'M start (mean ± σ)':
        'M al principio (media ± σ)',
    'N end (mean ± σ)':
        'N al final (media ± σ)',
    'N start (mean ± σ)':
        'N al principio (media ± σ)',
    'Mean + σ':
        'Media + σ',
    'Mean − σ':
        'Media − σ',
    'mean':
        'media',
    'mean + σ':
        'media + σ',
    'mean − σ':
        'media − σ',
    'No sample kept: Statistics > Probabilistic Settings, «Keep every sample», then Compute.':
        'Ninguna muestra guardada: Estadística > Ajustes del análisis probabilístico, «Guardar cada muestra», y luego Calcular.',
    'Nothing of it is installed in this stage.':
        'No hay nada de ello instalado en esta fase.',
    'Sample %d of the probabilistic analysis (kept)':
        'Muestra %d del análisis probabilístico (guardada)',
    'Sample:':
        'Muestra:',
    'The results (the means)':
        'Los resultados (las medias)',
    'The samples would take about %s MB on disk (%d of the results, %s MB each).':
        'Las muestras ocuparían unos %s MB en disco (%d como los resultados, %s MB cada una).',
    'k = %s: the mean plus k standard deviations':
        'k = %s: la media más k desviaciones típicas',
    'k is of the statistic «μ + kσ».':
        'k es del estadístico «μ + kσ».',
    'μ + kσ':
        'μ + kσ',
    # the dynamic stages (spec 028)
    "Horizontal velocity": "Velocidad horizontal",
    "Vertical velocity": "Velocidad vertical",
    "Total velocity": "Velocidad total",
    "Radial velocity": "Velocidad radial",
    "Axial velocity": "Velocidad axial",
    "Horizontal acceleration": "Aceleración horizontal",
    "Vertical acceleration": "Aceleración vertical",
    "Total acceleration": "Aceleración total",
    "Radial acceleration": "Aceleración radial",
    "Axial acceleration": "Aceleración axial",
    "Largest horizontal displacement": "Mayor desplazamiento horizontal",
    "Largest vertical displacement": "Mayor desplazamiento vertical",
    "Largest radial displacement": "Mayor desplazamiento radial",
    "Largest axial displacement": "Mayor desplazamiento axial",
    "Largest horizontal velocity": "Mayor velocidad horizontal",
    "Largest vertical velocity": "Mayor velocidad vertical",
    "Largest radial velocity": "Mayor velocidad radial",
    "Largest axial velocity": "Mayor velocidad axial",
    "Largest horizontal acceleration": "Mayor aceleración horizontal",
    "Largest vertical acceleration": "Mayor aceleración vertical",
    "Largest radial acceleration": "Mayor aceleración radial",
    "Largest axial acceleration": "Mayor aceleración axial",
    "along +x and +y, m/s": "según +x y +y, m/s",
    "along +x and +y, m/s2": "según +x y +y, m/s2",
    "without sign": "sin signo",
    "without sign, m/s": "sin signo, m/s",
    "without sign, m/s2": "sin signo, m/s2",
    "The dynamic stages go last, each with the time of its end, and need the step of time (Dynamic > Dynamic Settings); a dynamic load follows a function of time that exists, and the boundaries that absorb go on the outside of the ground. They do not go with consolidation, undrained materials, a transient flow or an infinite boundary.":
        "Las fases dinámicas van al final, cada una con el tiempo de su final, y necesitan el paso de tiempo (Dinámico > Ajustes dinámicos); una carga dinámica sigue una función del tiempo que existe, y los contornos que absorben van por fuera del terreno. No van con consolidación, materiales no drenados, un flujo transitorio ni un contorno infinito.",
    # the dialogs of the dynamic analysis and its interpretation (spec 028, T13, T14)
    '%d columns of free field': '%d columnas de campo libre',
    '%d supports let go: their reactions stay as forces':
        '%d apoyos liberados: sus reacciones quedan como fuerzas',
    '%s: from %s to %s s, %d steps of %s s': '%s: de %s a %s s, %d pasos de %s s',
    '(elastic, while the ground yields)': '(elásticas, aunque el terreno plastifique)',
    'A dynamic stage solves the motion with its inertia and its damping, step by step in time (Analysis > Stages). What is set here changes the result and goes with it.':
        'Una fase dinámica resuelve el movimiento con su inercia y su amortiguamiento, paso a paso en el tiempo (Análisis > Fases). Lo que se fija aquí cambia el resultado y va con él.',
    'A medium of its own behind it (unmarked: ground like the one beside it)':
        'Un medio propio detrás (sin marcar: terreno como el de al lado)',
    'Amplitude': 'Amplitud',
    'At a vertex (the start)': 'En un vértice (el inicial)',
    'By its coefficients': 'Por sus coeficientes',
    'By the ratio at two frequencies': 'Por la razón en dos frecuencias',
    'Channel': 'Canal',
    'Components': 'Componentes',
    'Cycles (0: without end)': 'Ciclos (0: sin fin)',
    'Damping of Rayleigh, C = αM + βK': 'Amortiguamiento de Rayleigh, C = αM + βK',
    'Damping ratio': 'Razón de amortiguamiento',
    'Damping ratio (%)': 'Razón de amortiguamiento (%)',
    'Damping ratio of the spectrum': 'Razón de amortiguamiento del espectro',
    'Delay': 'Retardo',
    'Delete the Row Chosen': 'Borrar la fila elegida',
    'Dynamic Settings': 'Ajustes dinámicos',
    'Dynamic boundary %s': 'Contorno dinámico %s',
    'Dynamic load %s': 'Carga dinámica %s',
    'End of the line': 'Final de la línea',
    'Every step of a dynamic stage keeps, at these points, the displacement, the velocity, the acceleration, the stresses and the strains; at a point on a liner, its N, V and M too. They are given before computing.':
        'Cada paso de una fase dinámica guarda, en estos puntos, el desplazamiento, la velocidad, la aceleración, las tensiones y las deformaciones; en un punto sobre un revestimiento, también su N, V y M. Se dan antes de calcular.',
    'Frequencies': 'Frecuencias',
    'Frequency': 'Frecuencia',
    'Frequency (Hz)': 'Frecuencia (Hz)',
    'Frequency 1': 'Frecuencia 1',
    'Frequency 2': 'Frecuencia 2',
    'From vertex': 'Desde el vértice',
    'Function of time': 'Función del tiempo',
    'Given by the two frequencies.': 'Lo dan las dos frecuencias.',
    'Gravity that turns weight into mass': 'Gravedad que convierte el peso en masa',
    'Harmonic': 'Armónica',
    'Histories and Spectrum': 'Historias y espectro',
    'Histories written to %s': 'Historias escritas en %s',
    'History': 'Historia',
    'History Points': 'Puntos de control',
    'History point': 'Punto de control',
    'History point %s': 'Punto de control %s',
    'How the Dynamic Stages Were Solved': 'Cómo se resolvieron las fases dinámicas',
    'Import Record': 'Importar registro',
    'Import Record...': 'Importar registro...',
    'Initial velocity x': 'Velocidad inicial x',
    'Initial velocity y': 'Velocidad inicial y',
    'Largest total acceleration': 'Mayor aceleración total',
    'Longest period of the spectrum': 'Periodo más largo del espectro',
    'Lumped mass (the consistent one when unmarked)':
        'Masa concentrada (la consistente sin marcar)',
    'Mass and start': 'Masa y arranque',
    'Mass in x (%)': 'Masa en x (%)',
    'Mass in y (%)': 'Masa en y (%)',
    'Natural Frequencies': 'Frecuencias naturales',
    "Newmark's β": 'β de Newmark',
    "Newmark's γ": 'γ de Newmark',
    'No stage is dynamic yet: Analysis > Stages.':
        'Aún no hay ninguna fase dinámica: Análisis > Fases.',
    'Normal (a traction, into the ground)': 'Normal (una tracción, hacia el terreno)',
    'Period (s)': 'Periodo (s)',
    'Phase': 'Fase',
    'Plot': 'Gráfico',
    'Plot the History': 'Dibujar la historia',
    'Plot the Response Spectrum': 'Dibujar el espectro de respuesta',
    'Point %d': 'Punto %d',
    'Point (or the start of a line)': 'Punto (o el inicio de una línea)',
    'Points (1: only the first; 2 to 10: a line)':
        'Puntos (1: solo el primero; de 2 a 10: una línea)',
    'Pseudo-acceleration': 'Pseudoaceleración',
    'Response Spectrum (damping %s %%)': 'Espectro de respuesta (amortiguamiento %s %%)',
    'Step of time': 'Paso de tiempo',
    'Table of times and values': 'Tabla de tiempos y valores',
    'Text (*.txt *.csv *.dat *.acc *.at2);;Any file (*)':
        'Texto (*.txt *.csv *.dat *.acc *.at2);;Cualquier archivo (*)',
    'The coefficients are given.': 'Se dan los coeficientes.',
    'The error of the steps is the largest of (β − 1/6) Δt² |Δa| over the largest displacement: it shrinks with the step (Zienkiewicz and Taylor 2000).':
        'El error de los pasos es el mayor de (β − 1/6) Δt² |Δa| entre el mayor desplazamiento: baja con el paso (Zienkiewicz y Taylor 2000).',
    'The function is the motion of an outcrop (unmarked: the wave that goes up, half of it)':
        'La función es el movimiento de un afloramiento (sin marcar: la onda que sube, su mitad)',
    'The highest frequency of the harmonic functions, %s Hz: %s elements in its shortest shear wave and %s steps in its period.':
        'La mayor frecuencia de las funciones armónicas, %s Hz: %s elementos en su onda de corte más corta y %s pasos en su periodo.',
    'The load that follows a function multiplies it by its components. After the last point of a table, a force and a displacement keep their value; a velocity and an acceleration are nought.':
        'La carga que sigue una función la multiplica por sus componentes. Tras el último punto de una tabla, una fuerza y un desplazamiento conservan su valor; una velocidad y una aceleración son nulas.',
    'The spectrum is of an acceleration.': 'El espectro es de una aceleración.',
    'There is no default: it decides how well the waves and the vibrations are followed. A step that does not converge is halved.':
        'No tiene valor por defecto: decide lo bien que se siguen las ondas y las vibraciones. Un paso que no converge se divide por dos.',
    'These results have no dynamic stage.': 'Estos resultados no tienen ninguna fase dinámica.',
    'These results have no dynamic stage: Analysis > Stages in the model, then Compute.':
        'Estos resultados no tienen ninguna fase dinámica: Análisis > Fases en el modelo, y calcular.',
    'These results have no history points: Dynamic > History Points in the model, then Compute.':
        'Estos resultados no tienen puntos de control: Dinámico > Puntos de control en el modelo, y calcular.',
    'Time': 'Tiempo',
    'Time Function': 'Función del tiempo',
    'Time Functions': 'Funciones del tiempo',
    'To vertex': 'Hasta el vértice',
    'Velocity of the P waves': 'Velocidad de las ondas P',
    'Velocity of the S waves': 'Velocidad de las ondas S',
    'With the elastic stiffness, the supports of the stage and the mass of the dynamic settings; an absorbing boundary counts as a free one. They help to choose the two frequencies of the damping.':
        'Con la rigidez elástica, los apoyos de la fase y la masa de los ajustes dinámicos; un contorno absorbente cuenta como libre. Ayudan a elegir las dos frecuencias del amortiguamiento.',
    'Writes the defaults of the program in the dialog, but the step of time; Apply puts them in the model.':
        'Escribe en el diálogo los valores por defecto del programa, salvo el paso de tiempo; Aplicar los pone en el modelo.',
    'boundary %s from (%s, %s) to (%s, %s)': 'contorno %s de (%s, %s) a (%s, %s)',
    'its outcrop': 'su afloramiento',
    'the wave that goes up': 'la onda que sube',
    'vertex (%s, %s)': 'vértice (%s, %s)',
    'x': 'x',
    'y': 'y',
    'α': 'α',
    'β': 'β',
    'α = %s 1/s and β = %s s: the ratio below it between the two frequencies and above it outside.':
        'α = %s 1/s y β = %s s: la razón por debajo entre las dos frecuencias y por encima fuera de ellas.',
    'γ = 1/2 and β = 1/4 (the mean acceleration) take nothing from any frequency; γ over 1/2 damps the high ones. Stable with 2β ≥ γ ≥ 1/2.':
        'γ = 1/2 y β = 1/4 (la aceleración media) no quitan nada a ninguna frecuencia; γ por encima de 1/2 amortigua las altas. Estable con 2β ≥ γ ≥ 1/2.',
    'Absorbing': 'Absorbente',
    'Dampers': 'Amortiguadores',
    'Dynamic Boundaries': 'Contornos dinámicos',
    'Dynamic Loads': 'Cargas dinámicas',
    'Free field': 'Campo libre',
    'Function': 'Función',
    'Mass': 'Masa',
    'Medium behind it': 'Medio detrás',
    'Spring, damper and mass at a vertex': 'Muelle, amortiguador y masa en un vértice',
    'Springs': 'Muelles',
    'Tied laterals': 'Laterales atados',
    'Wave given by': 'Onda dada por',
    "A force goes at a vertex; a traction and a wave, on a stretch of a boundary.":
        "Una fuerza va en un vértice; una tracción y una onda, en un tramo de un contorno.",
    "The largest of the stage, without sign": "El mayor de la fase, sin signo",
    "At the nodes: the largest of every step of the stage": "En los nudos: el mayor de todos los pasos de la fase",
    # the heat (spec 029, T8, T9)
    'Thermal Settings': 'Ajustes térmicos',
    'Thermal analysis: the heat of every stage is solved with the calculation':
        'Análisis térmico: el calor de cada fase se resuelve con el cálculo',
    'Transient': 'Transitorio',
    'A uniform temperature': 'Una temperatura uniforme',
    'The steady state of the first stage': 'El estacionario de la primera fase',
    'Initial temperature (°C; no default)': 'Temperatura inicial (°C; sin valor por defecto)',
    'θ of the scheme (1/2 to 1)': 'θ del esquema (de 1/2 a 1)',
    'Lumped capacity (at the nodes)': 'Capacidad concentrada (en los nudos)',
    'Steps of a stage': 'Pasos de una fase',
    'Growth of each step over the one before': 'Crecimiento de cada paso sobre el anterior',
    'The time of each stage is in Analysis > Stages; every material of a transient needs its heat capacity.':
        'El tiempo de cada fase está en Análisis > Fases; cada material de un '
        'transitorio necesita su capacidad calorífica.',
    'A conductivity given by a table': 'Una conductividad dada por una tabla',
    'Tolerance (°C)': 'Tolerancia (°C)',
    'Passes': 'Pasadas',
    'The defaults: θ = %g (implicit), the consistent capacity, %d equal steps, tolerance %g °C and %d passes. A boundary without a thermal condition is adiabatic. They go with the result.':
        'Los valores por defecto: θ = %g (implícito), la capacidad consistente, %d pasos '
        'iguales, tolerancia %g °C y %d pasadas. Un contorno sin condición térmica es '
        'adiabático. Van con el resultado.',
    'Thermal Properties': 'Propiedades térmicas',
    'The conduction of heat of a material. Every material in the domain of a stage needs its conductivity, which has no default; a transient needs its heat capacity too.':
        'La conducción de calor de un material. Cada material del dominio de una fase necesita '
        'su conductividad, que no tiene valor por defecto; un transitorio necesita también su '
        'capacidad calorífica.',
    'Conductivity k1 (W/m/°C)': 'Conductividad k1 (W/m/°C)',
    'Ratio k2/k1': 'Cociente k2/k1',
    'Angle of k1 from x (degrees, anticlockwise)': 'Ángulo de k1 desde x (grados, antihorario)',
    'T (°C), k1 (W/m/°C): one point per line; empty, k1 constant':
        'T (°C), k1 (W/m/°C): un punto por línea; vacío, k1 constante',
    'Conductivity with the temperature': 'Conductividad con la temperatura',
    'Heat capacity ρc (J/m³/°C)': 'Capacidad calorífica ρc (J/m³/°C)',
    'Source of heat (W/m³)': 'Fuente de calor (W/m³)',
    "Its own initial temperature (°C; empty, the model's)":
        'Su propia temperatura inicial (°C; vacío, la del modelo)',
    'No thermal property': 'Sin propiedad térmica',
    'Thermal expansion α (1/°C)': 'Dilatación térmica α (1/°C)',
    # spec 033: the water that freezes
    'Anderson and Tice, of the specific surface (Côté and Konrad 2005)':
        'Anderson y Tice, de la superficie específica (Côté y Konrad 2005)',
    # spec 041 (D9, D10): the value at the end of a segment, and the water from the flow
    "From the retention of its hydraulic property (Dall'Amico et al. 2011)":
        "De la retención de su propiedad hidráulica (Dall'Amico et al. 2011)",
    'That of the flow of the stage': 'El del flujo de la fase',
    'With that of the flow, each element takes the water content its retention gives at the '
    'pressure of the flow of the stage (of a transient flow, at its end): the material needs its '
    'retention (Hydraulic Properties), and every stage its flow.':
        'Con el del flujo, cada elemento toma el contenido de agua que da su retención a la '
        'presión del flujo de la fase (en un flujo transitorio, al final de la fase): el material '
        'necesita su retención (Propiedades hidráulicas), y cada fase, su flujo.',
    'Between the value, at the start of each segment clicked, and this one, at its end, the '
    'temperature is linear along it. Its start and its end are those of the boundary as it was '
    'drawn. Empty: the same value all along.':
        'Entre el valor, al principio de cada segmento pulsado, y este, al final, la temperatura '
        'es lineal a lo largo de él. Su principio y su final son los del contorno tal como se dibujó. '
        'Vacío: el mismo valor en todo el segmento.',
    'Value at the end of the segment (empty: the same)':
        'Valor al final del segmento (vacío: el mismo)',
    'Value at the end': 'Valor al final',
    'Of a temperature on a segment: linear along it from its value, at its start. Empty: the same '
    'value all along.':
        'De una temperatura en un segmento: lineal a lo largo de él desde su valor, al principio. '
        'Vacío: el mismo valor en todo el segmento.',
    'Quartz content q (0 to 1; in place of k_s)':
        'Contenido de cuarzo q (0 a 1; en lugar de k_s)',
    'Specific surface S_s (m²/g)':
        'Superficie específica S_s (m²/g)',
    'The water and the ice (the water that freezes)':
        'El agua y el hielo (el agua que se hiela)',
    # spec 034
    'The water that flows':
        'El agua que se mueve',
    'Advection: the flow of the water carries heat (forced convection)':
        'Advección: el flujo del agua lleva calor (convección forzada)',
    'With the Darcy velocity of the flow of each stage (Groundwater) and ρ_w c_w of the constants above; every stage of the heat needs its flow. Where the cell Péclet number passes 1 the temperatures may oscillate, and it is said. It goes with the result.':
        'Con la velocidad de Darcy del flujo de cada fase (Agua subterránea) y ρ_w c_w de las '
        'constantes de arriba; cada fase del calor necesita su flujo. Donde el número de Péclet de '
        'celda pasa de 1 las temperaturas pueden oscilar, y se dice. Va con el resultado.',
    'ρ_w, L, c_w and c_i: Tubini et al. (2021), Table E1; k_w and k_i: Côté and Konrad (2004). They go with the result.':
        'ρ_w, L, c_w y c_i: Tubini et al. (2021), tabla E1; k_w y k_i: Côté y Konrad (2004). Van con el resultado.',
    'Density of water ρ_w (kg/m³)':
        'Densidad del agua ρ_w (kg/m³)',
    'Latent heat of fusion L (J/kg)':
        'Calor latente de fusión L (J/kg)',
    'Specific heat of water c_w (J/kg/°C)':
        'Calor específico del agua c_w (J/kg/°C)',
    'Specific heat of ice c_i (J/kg/°C)':
        'Calor específico del hielo c_i (J/kg/°C)',
    'Conductivity of water k_w (W/m/°C)':
        'Conductividad del agua k_w (W/m/°C)',
    'Conductivity of ice k_i (W/m/°C)':
        'Conductividad del hielo k_i (W/m/°C)',
    'Linear between the liquidus and the solidus':
        'Lineal entre la líquidus y la sólidus',
    'Exponential (McKenzie et al. 2007)':
        'Exponencial (McKenzie et al. 2007)',
    'A table of the unfrozen fraction':
        'Una tabla de la fracción no helada',
    'The heat capacity ρc above, frozen or not':
        'La capacidad calorífica ρc de arriba, helado o no',
    'By components: solids, water and ice (TM 5-852-6)':
        'Por componentes: sólidos, agua y hielo (TM 5-852-6)',
    'The conductivity above (constant or its table)':
        'La conductividad de arriba (constante o su tabla)',
    "Johansen's law":
        'La ley de Johansen',
    "Côté and Konrad's law":
        'La ley de Côté y Konrad',
    'Coarse':
        'Grueso',
    'Fine':
        'Fino',
    'Natural soil':
        'Suelo natural',
    'Crushed rock':
        'Roca triturada',
    'Water content θ (water and ice, ≤ n)':
        'Contenido de agua θ (agua y hielo, ≤ n)',
    'Dry density ρ_d (kg/m³)':
        'Densidad seca ρ_d (kg/m³)',
    'Liquidus T_f (°C)':
        'Líquidus T_f (°C)',
    'Solidus T_s (°C)':
        'Sólidus T_s (°C)',
    'Width w (°C)':
        'Anchura w (°C)',
    'Residual unfrozen fraction':
        'Fracción residual no helada',
    'Specific heat of the solids c_s (J/kg/°C)':
        'Calor específico de los sólidos c_s (J/kg/°C)',
    'Conductivity of the particles k_s (W/m/°C)':
        'Conductividad de las partículas k_s (W/m/°C)',
    'κ unfrozen':
        'κ sin helar',
    'κ frozen':
        'κ helado',
    'χ of the dry soil (W/m/°C)':
        'χ del suelo seco (W/m/°C)',
    'η of the dry soil':
        'η del suelo seco',
    'Water that freezes':
        'Agua que se hiela',
    'Its latent heat and its unfrozen water make a front of freezing or of thawing advance; a transient with it needs θ = 1 and the lumped capacity (Thermal Settings).':
        'Su calor latente y su agua no congelada hacen avanzar un frente de congelación o de deshielo; un transitorio con ella pide θ = 1 y la capacidad concentrada (Ajustes térmicos).',
    'Curve of the unfrozen fraction':
        'Curva de la fracción no helada',
    'Unfrozen fraction with the temperature':
        'Fracción no helada con la temperatura',
    'T (°C), f (0 to 1): one point per line':
        'T (°C), f (0 a 1): un punto por línea',
    'Latent heat':
        'Calor latente',
    'Heat capacity':
        'Capacidad calorífica',
    'Conductivity':
        'Conductividad',
    "Johansen's texture":
        'Textura de Johansen',
    "Johansen's dry soil":
        'Suelo seco de Johansen',
    'Frozen is a fraction below one. The liquidus is 0 °C and the residual fraction 0 by default; they go with the result.':
        'Helado es una fracción menor que uno. La líquidus es 0 °C y la fracción residual 0 por defecto; van con el resultado.',
    'Unfrozen water content':
        'Contenido de agua no congelada',
    'Ice content':
        'Contenido de hielo',
    'Frozen fraction':
        'Fracción helada',
    'theta_u = theta f, the volumetric content of liquid water, at the centre of the element':
        'θ_u = θ f, el contenido volumétrico de agua líquida, en el centro del elemento',
    'theta_i = theta (1 - f), the ice measured as the water it comes from, at the centre of the element':
        'θ_i = θ (1 − f), el hielo medido como el agua de la que sale, en el centro del elemento',
    '1 - f, the fraction of the water that is ice, at the centre of the element':
        '1 − f, la fracción del agua que es hielo, en el centro del elemento',
    'The linear thermal expansion α. With it the temperature of every stage after the first strains the material in the stress analysis, measured from the end of the first stage; in plane strain with its component out of the plane. 0: none.':
        'La dilatación térmica lineal α. Con ella la temperatura de cada fase después de la '
        'primera deforma el material en el análisis tensional, medida desde el final de la '
        'primera fase; en deformación plana con su componente fuera del plano. 0: ninguna.',
    'The linear thermal expansion α of its beams: with the thermal analysis, every component stretches (1 + ν) α ΔT from the temperature at the end of the first stage. 0: none; a geosynthetic has none.':
        'La dilatación térmica lineal α de sus vigas: con el análisis térmico, cada componente '
        'se alarga (1 + ν) α ΔT desde la temperatura del final de la primera fase. 0: ninguna; '
        'un geosintético no tiene.',
    'Add Thermal Condition': 'Añadir condición térmica',
    'Temperature (°C)': 'Temperatura (°C)',
    'Heat flux on a segment (W/m², positive into the ground)':
        'Flujo de calor en un tramo (W/m², positivo hacia dentro)',
    'Convection on a segment (temperature of the medium, °C)':
        'Convección en un tramo (temperatura del medio, °C)',
    'Coefficient h (W/m²/°C)': 'Coeficiente h (W/m²/°C)',
    'None: constant': 'Ninguna: constante',
    'Function of time (it multiplies the value)': 'Función del tiempo (multiplica el valor)',
    'A boundary without a thermal condition is adiabatic; a vertex rules over a segment at its node. Then click the segments or the vertices [Esc: stop].':
        'Un contorno sin condición térmica es adiabático; un vértice manda sobre un tramo en su '
        'nudo. Después, pulsa los tramos o los vértices [Esc: terminar].',
    'Thermal Conditions': 'Condiciones térmicas',
    'Heat Transfer Sections': 'Secciones de transferencia de calor',
    'A heat transfer section is a polyline: the heat across it is positive to the left of the way it was drawn. Draw one with Thermal > Add Heat Transfer Section.':
        'Una sección de transferencia de calor es una polilínea: el calor que la atraviesa es '
        'positivo a la izquierda del sentido en que se dibujó. Dibuja una con Térmico > Añadir '
        'sección de transferencia de calor.',
    'transient': 'transitorio',
    'steady': 'estacionario',
    '%s, converged': '%s, convergió',
    '%s, NOT converged': '%s, NO convergió',
    '%d steps from %.6g to %.6g s (θ = %g, %s capacity), the shortest %.4g s':
        '%d pasos de %.6g a %.6g s (θ = %g, capacidad %s), el más corto %.4g s',
    'lumped': 'concentrada',
    'consistent': 'consistente',
    'temperature from %.6g to %.6g °C': 'temperatura de %.6g a %.6g °C',
    'stored %.6g; entered by the temperatures %.6g, by convection %.6g, by fluxes %.6g, by sources %.6g':
        'almacenado %.6g; entrado por las temperaturas %.6g, por convección %.6g, por flujos '
        '%.6g, por fuentes %.6g',
    'section %s: %.6g W per metre': 'sección %s: %.6g W por metro',
    'warning: %s': 'aviso: %s',
    '%s does not touch the domain of the stage': '%s no toca el dominio de la fase',
    'A boundary without a thermal condition is adiabatic.':
        'Un contorno sin condición térmica es adiabático.',
    'No stage has heat: Thermal > Thermal Settings.':
        'Ninguna fase tiene calor: Térmico > Ajustes térmicos.',
    'J per metre in a transient, W per metre in a steady state; the whole ring in axisymmetry.':
        'J por metro en un transitorio, W por metro en un estacionario; el anillo entero en '
        'axisimetría.',
    'Compute Heat Only': 'Calcular solo el calor',
    'Heat of the Stage': 'Calor de la fase',
    'There are no thermal conditions: Thermal > Add Thermal Condition.':
        'No hay condiciones térmicas: Térmico > Añadir condición térmica.',
    'There are no heat transfer sections: Thermal > Add Heat Transfer Section.':
        'No hay secciones de transferencia de calor: Térmico > Añadir sección de transferencia '
        'de calor.',
    'The heat is solved on the mesh with the thermal analysis enabled: Thermal > Thermal Settings, then Mesh > Discretize and Mesh.':
        'El calor se resuelve sobre la malla con el análisis térmico activado: Térmico > Ajustes '
        'térmicos, y después Malla > Discretizar y Mallar.',
    'A heat flux at a node goes on a vertex.': 'Un flujo de calor en un nudo va en un vértice.',
    'A heat flux or a convection goes on a segment.':
        'Un flujo de calor o una convección van en un tramo.',
    'A section is open: undo the last step.': 'Una sección es abierta: deshaz el último paso.',
    'A section needs two vertices.': 'Una sección necesita dos vértices.',
    'A section has straight sides: no arcs.': 'Una sección tiene los lados rectos: sin arcos.',
    'Heat transfer section added: it does not enter the mesh.':
        'Sección de transferencia de calor añadida: no entra en la malla.',
    'Thermal condition %d: %s': 'Condición térmica %d: %s',
    'Heat transfer section %s: the heat across it is positive to its left':
        'Sección de transferencia de calor %s: el calor que la atraviesa es positivo a su '
        'izquierda',
    'Temperature': 'Temperatura',
    'Horizontal heat flux': 'Flujo de calor horizontal',
    'Radial heat flux': 'Flujo de calor radial',
    'Vertical heat flux': 'Flujo de calor vertical',
    'Axial heat flux': 'Flujo de calor axial',
    'Heat flux': 'Flujo de calor',
    'Temperature gradient': 'Gradiente de temperatura',
    'Thermal strain': 'Deformación térmica',
    'α ΔT since the end of the first stage (or since its element entered): the mean of the points of each element':
        'α ΔT desde el final de la primera fase (o desde que entró su elemento): la media de los '
        'puntos de cada elemento',
    'The water of the stage: the unfrozen fraction at the temperature of the centre of each element':
        'El agua de la fase: la fracción no helada con la temperatura del centro de cada '
        'elemento',
    'Contents by volume; the ice as the water it comes from; the fraction from 0 to 1':
        'Contenidos en volumen; el hielo como el agua de la que sale; la fracción de 0 a 1',
    'Positive when it lengthens (a heating, α > 0)':
        'Positiva cuando alarga (un calentamiento, α > 0)',
    'The heat of the stage: the temperature with the shape functions of each element, the flux and the gradient of its centre':
        'El calor de la fase: la temperatura con las funciones de forma de cada elemento, el '
        'flujo y el gradiente de su centro',
    'This model has no thermal analysis: Thermal > Thermal Settings in the model, then Compute.':
        'Este modelo no tiene análisis térmico: Térmico > Ajustes térmicos en el modelo, y '
        'después Calcular.',
    'Temperature in °C; heat flux q = −k∇T along +x and +y':
        'Temperatura en °C; flujo de calor q = −k∇T positivo según +x y +y',
    # spec 037 (D9, D10): the selection and the editing of boundaries
    'Select All': 'Seleccionar todo',
    'Selection Filter...': 'Filtro de selección...',
    'Delete Selected': 'Borrar lo seleccionado',
    'Move Boundary...': 'Mover contorno...',
    'Copy Boundary...': 'Copiar contorno...',
    'Rotate Boundary...': 'Girar contorno...',
    'Scale Boundary...': 'Escalar contorno...',
    'Convert Boundary...': 'Convertir contorno...',
    'Edit Coordinates...': 'Editar coordenadas...',
    'Selected: %s': 'Seleccionado: %s',
    'Select a boundary first: click it, or drag a window around it.': 'Seleccione antes un contorno: pulse en él o arrastre una ventana a su alrededor.',
    'Select one boundary: Edit Coordinates edits one at a time.': 'Seleccione un solo contorno: Editar coordenadas edita uno cada vez.',
    'Copy Boundary': 'Copiar contorno',
    'Move Boundary': 'Mover contorno',
    'The boundaries selected are moved by (dx, dy)': 'Los contornos seleccionados se mueven en (dx, dy)',
    'A copy of each boundary selected, moved by (dx, dy)': 'Una copia de cada contorno seleccionado, movida en (dx, dy)',
    'dx (%s)': 'dx (%s)',
    'dy (%s)': 'dy (%s)',
    'Rotate Boundary': 'Girar contorno',
    'The angle is counter-clockwise; the pivot, by default the centre of the boundaries selected.': 'El ángulo es en sentido antihorario; el pivote, por defecto, el centro de los contornos seleccionados.',
    'Angle (°)': 'Ángulo (°)',
    'Pivot X (%s)': 'Pivote X (%s)',
    'Pivot Y (%s)': 'Pivote Y (%s)',
    'Scale Boundary': 'Escalar contorno',
    'A boundary with arcs can only be scaled by the same factor along x and y.': 'Un contorno con arcos solo se puede escalar con el mismo factor en x y en y.',
    'Factor along x': 'Factor en x',
    'Factor along y': 'Factor en y',
    'Uniform (the factor along x for both)': 'Uniforme (el factor en x para los dos)',
    'The factors must be positive.': 'Los factores deben ser positivos.',
    'Convert Boundary': 'Convertir contorno',
    'Into': 'En',
    'Edit Coordinates': 'Editar coordenadas',
    'Delete Row': 'Borrar fila',
    'Paste': 'Pegar',
    'A boundary needs two vertices or more.': 'Un contorno necesita dos vértices o más.',
    'Selection Filter': 'Filtro de selección',
    'The boundaries a click or a window of selection picks:': 'Los contornos que elige un clic o una ventana de selección:',
    'External': 'Exterior',
    'Material Boundary': 'Contorno de material',
    'Excavation': 'Excavación',
    'Stage Boundary': 'Contorno de fase',
    'Tension Crack': 'Grieta de tracción',
    # spec 037 (D15, D16): the display options, navigating and measuring
    'Zoom Window': 'Zoom ventana',
    'Pan': 'Desplazar',
    'Zoom to Limits...': 'Zoom a límites...',
    'Previous Stage': 'Fase anterior',
    'Next Stage': 'Fase siguiente',
    'Measure': 'Medir',
    'Display Options...': 'Opciones de visualización...',
    'Display Options': 'Opciones de visualización',
    'Drawn on the canvas': 'Dibujado en el lienzo',
    'Loads': 'Cargas',
    'Boundary conditions': 'Condiciones de contorno',
    'Liners and bolts': 'Revestimientos y bulones',
    'Node numbers': 'Números de nudo',
    'Element numbers': 'Números de elemento',
    'Grey scale (for printing)': 'Escala de grises (para imprimir)',
    'Size of the arrows of the loads (times)': 'Tamaño de las flechas de las cargas (veces)',
    'Decimals of the coordinates': 'Decimales de las coordenadas',
    'Defaults': 'Valores por defecto',
    'Zoom to Limits': 'Zoom a límites',
    'The rectangle to fit in the view.': 'El rectángulo que se encaja en la vista.',
    'X min (%s)': 'X mín (%s)',
    'Y min (%s)': 'Y mín (%s)',
    'X max (%s)': 'X máx (%s)',
    'Y max (%s)': 'Y máx (%s)',
    'The maximum must be greater than the minimum.': 'El máximo debe ser mayor que el mínimo.',
    'Distance %s %s; dx %s, dy %s; angle %s° from the x axis': 'Distancia %s %s; dx %s, dy %s; ángulo %s° con el eje x',
    # spec 037 (D17): the annotations
    'Add Text': 'Añadir texto',
    'Add Arrow': 'Añadir flecha',
    'Add Line': 'Añadir línea',
    'Add Dimension': 'Añadir cota',
    'Add Material Table': 'Añadir tabla de materiales',
    'Edit Annotation Text...': 'Editar el texto de la anotación...',
    'Delete Annotation': 'Borrar anotación',
    'Click where the text goes.': 'Pulse donde va el texto.',
    'Click the tail of the arrow, then its head.': 'Pulse la cola de la flecha y después su punta.',
    'Click the two ends of the line.': 'Pulse los dos extremos de la línea.',
    'Click the two points to measure.': 'Pulse los dos puntos que se acotan.',
    'Click where the table of the materials goes.': 'Pulse donde va la tabla de los materiales.',
    'Esc cancels.': 'Esc cancela.',
    'Text:': 'Texto:',
    'Click the annotation.': 'Pulse la anotación.',
    'There is no annotation there.': 'Ahí no hay ninguna anotación.',
    'Only a text annotation has a text to edit.': 'Solo una anotación de texto tiene un texto que editar.',
    'Annotations': 'Anotaciones',
    '(no materials)': '(sin materiales)',
    '%s: E = %s %s, ν = %s, γ = %s %s': '%s: E = %s %s, ν = %s, γ = %s %s',
    ', c = %s %s, φ = %s°': ', c = %s %s, φ = %s°',
    # spec 037 (D12 to D14): the deformed shape, the reference stage and the charts
    'Deformed Mesh': 'Malla deformada',
    'Contours on the Deformed Shape': 'Contornos sobre la deformada',
    'Deformation Scale...': 'Escala de deformación...',
    'Reference Stage...': 'Fase de referencia...',
    'Deformation Scale': 'Escala de deformación',
    'Reference Stage': 'Fase de referencia',
    'Automatic: the largest displacement drawn as 5 % of the model': 'Automática: el mayor desplazamiento dibujado como el 5 % del modelo',
    'Displacements drawn times': 'Desplazamientos dibujados por',
    'None: the values of the stage': 'Ninguna: los valores de la fase',
    'Less the values of': 'Menos los valores de',
    'Difference with the stage %s: this stage less that one': 'Diferencia con la fase %s: esta fase menos aquella',
    'Deformed shape: the displacements drawn %s times (%s); the largest, %s %s': 'Deformada: los desplazamientos dibujados %s veces (%s); el mayor, %s %s',
    'typed': 'escrito',
    'Save Image...': 'Guardar imagen...',
    'Copy Data': 'Copiar los datos',
    'Export Data...': 'Exportar los datos...',
    'Save Image': 'Guardar imagen',
    'Series': 'Serie',
    'Export Data': 'Exportar los datos',
    'Chart in Every Stage...': 'Gráfico en todas las fases...',
    'Query in Every Stage': 'Consulta en todas las fases',
    # spec 037 (D19): the stages, the units of time and permeability, duplicate
    'Stages...': 'Fases...',
    'Insert Before': 'Insertar antes',
    'Insert After': 'Insertar después',
    'Time (%s)': 'Tiempo (%s)',
    'Duplicate': 'Duplicar',
    'Duplicate material': 'Duplicar material',
    'seconds (s)': 'segundos (s)',
    'minutes (min)': 'minutos (min)',
    'hours (h)': 'horas (h)',
    'days (d)': 'días (d)',
    'Permeability': 'Permeabilidad',
    'The values are kept in m, kN, kPa, s and m/s: the units change what is shown and how what is typed is read, never the values.': 'Los valores se guardan en m, kN, kPa, s y m/s: las unidades cambian lo que se muestra y cómo se lee lo que se escribe, nunca los valores.',
    'Ks (%s)': 'Ks (%s)',
    # spec 035 (D25): the special thermal boundaries
    'Without heat transfer':
        'Sin transferencia de calor',
    'Static temperature: no heat is solved':
        'Temperatura estática: no se resuelve el calor',
    "Every stage takes the temperature given by its materials (their grid, their own initial temperature, or the model's), for the results and the thermal strain. Not transient, without advection and without active thermal conditions.":
        'Cada fase toma la temperatura dada por sus materiales (su rejilla, su temperatura inicial propia o la del modelo), para los resultados y la deformación térmica. Ni transitorio, ni advección, ni condiciones térmicas activas.',
    'The temperature given by a grid (Thermal > Temperature Grids): the start of a transient, or the static one, in place of its own initial temperature.':
        'La temperatura dada por una rejilla (Térmico > Rejillas de temperatura): el comienzo de un transitorio, o la estática, en lugar de su temperatura inicial propia.',
    'Its temperature from a grid':
        'Su temperatura de una rejilla',
    'Function of time of h (it multiplies h)':
        'Función del tiempo de h (multiplica h)',
    "n-factor of freezing n_f (the value is the air's)":
        'Factor n de helada n_f (el valor es el del aire)',
    'n-factor of thawing n_t':
        'Factor n de deshielo n_t',
    'It works with the air at or below (°C; no default)':
        'Trabaja con el aire a o por debajo de (°C; sin defecto)',
    'and the ground warmer than the air by (°C; no default)':
        'y el terreno más caliente que el aire en (°C; sin defecto)',
    'Climate (Thermal > Climates)':
        'Clima (Térmico > Climas)',
    'Temperature Grids':
        'Rejillas de temperatura',
    'Grid (a new name adds one)':
        'Rejilla (un nombre nuevo añade una)',
    'Choose a method':
        'Elija un método',
    'x (m), y (m), T (°C): one point per line':
        'x (m), y (m), T (°C): un punto por línea',
    'Climates':
        'Climas',
    'Climate (a new name adds one)':
        'Clima (un nombre nuevo añade uno)',
    'Stability of the air':
        'Estabilidad del aire',
    'Solar radiation':
        'Radiación solar',
    'Delete Climate':
        'Borrar clima',
    "A grid gives a material its temperature (Thermal Properties): the start of a transient, or the static one. Its method has no default; outside the hull of a TIN, or where a spline cannot be solved, the core's secondary method answers, and it is said.":
        'Una rejilla da a un material su temperatura (Propiedades térmicas): el comienzo de un transitorio, o la estática. Su método no tiene defecto; fuera de la envolvente de un TIN, o donde un spline no se resuelve, responde el método secundario del núcleo, y se dice.',
    'The grid needs a name.':
        'La rejilla necesita un nombre.',
    'The surface energy balance of Saito and Šimůnek (2009): G = (1 − α)S + ε_s ε_a σT_a⁴ − ε_s σT_s⁴ − C_a(T_s − T_a)/r_a − ρ_w L_w E, the heat into the ground. The values without a default are given; those of bare soil (d = 0, z_H = z_m = 0.001 m), the Richardson number, the FAO-56 a_s = 0.25 and b_s = 0.50 and no evaporation go with the result.':
        'El balance energético superficial de Saito y Šimůnek (2009): G = (1 − α)S + ε_s ε_a σT_a⁴ − ε_s σT_s⁴ − C_a(T_s − T_a)/r_a − ρ_w L_w E, el calor que entra en el terreno. Los valores sin defecto se dan; los de suelo desnudo (d = 0, z_H = z_m = 0.001 m), el número de Richardson, a_s = 0.25 y b_s = 0.50 del FAO-56 y la evaporación nula van con el resultado.',
    'The climate needs a name.':
        'El clima necesita un nombre.',
    '   its function of time':
        '   su función del tiempo',
    'Thermosyphon on a segment (temperature of the air, °C)':
        'Termosifón en un tramo (temperatura del aire, °C)',
    'Surface energy balance on a segment (its climate)':
        'Balance energético superficial en un tramo (su clima)',
    'Triangles (TIN)':
        'Triángulos (TIN)',
    'Linear with the elevation':
        'Lineal con la cota',
    'Air temperature (°C)':
        'Temperatura del aire (°C)',
    'Wind speed at the reference height (m/s)':
        'Velocidad del viento a la altura de referencia (m/s)',
    'Emissivity of the soil ε_s':
        'Emisividad del suelo ε_s',
    'Emissivity of the air ε_a':
        'Emisividad del aire ε_a',
    'Heat capacity of the air C_a (J/m³/°C)':
        'Capacidad calorífica del aire C_a (J/m³/°C)',
    'Reference height z_ref (m)':
        'Altura de referencia z_ref (m)',
    'Displacement d (m)':
        'Desplazamiento d (m)',
    'Roughness for the heat z_H (m)':
        'Rugosidad para el calor z_H (m)',
    'Roughness for the momentum z_m (m)':
        'Rugosidad para la cantidad de movimiento z_m (m)',
    'Solar radiation measured (W/m²)':
        'Radiación solar medida (W/m²)',
    'Latitude (degrees, north positive)':
        'Latitud (grados, norte positivo)',
    'Day of the year at t = 0':
        'Día del año en t = 0',
    'Fraction of sunshine n/N':
        'Fracción de insolación n/N',
    "Ångström's a_s":
        'a_s de Ångström',
    "Ångström's b_s":
        'b_s de Ångström',
    'Evaporation (m/s of water)':
        'Evaporación (m/s de agua)',
    'Corrected by the Richardson number':
        'Corregida por el número de Richardson',
    'Calculated by the FAO-56':
        'Calculada con el FAO-56',
    'The heat (thermal analysis)':
        'El calor (análisis térmico)',
    'Insulation':
        'Aislamiento',
    'Conductance h_j (W/m²/°C; no default)':
        'Conductancia h_j (W/m²/°C; sin defecto)',
    'None: the heat crosses as if there were no joint':
        'Ninguno: el calor cruza como si no hubiera junta',
    'Perfect: no heat crosses':
        'Perfecto: no cruza calor',
    'Through a conductance':
        'Por una conductancia',
    'per %s': 'por %s',
    '(whole ring)': '(anillo entero)',
    'The value of the material holds at the reference; below it, it grows by the rate times the depth, up to the cut-off (a minimum if the rate is negative), at every integration point. Measured from a datum, the depth is signed: above it the value falls. Leave the rate empty for a parameter that does not vary. A value of E <= 0 or of c < 0 at a point is refused, not cut. With E near 0 at the ground surface the points on it are nearly without stiffness and the mesh does not converge: give E a small value at the surface.':
        'El valor del material vale en la referencia; por debajo crece con el gradiente por la profundidad, hasta el corte (un mínimo si el gradiente es negativo), en cada punto de integración. Medida desde una cota, la profundidad tiene signo: por encima el valor baja. Deje vacío el gradiente de un parámetro que no varía. Un valor de E <= 0 o de c < 0 en un punto se rechaza, no se recorta. Con E cerca de 0 en la superficie del terreno, sus puntos casi no tienen rigidez y la malla no converge: dé a E un valor pequeño en la superficie.',
    'Rate with the depth': 'Gradiente con la profundidad',
    'One point per line: the time and the value, from t = 0.':
        'Un punto por línea: el tiempo y el valor, desde t = 0.',
    'Points (t in %s, value)': 'Puntos (t en %s, valor)',
    'Defaults of the program: γ = %g, β = %g, no damping, consistent mass, g = %s, at rest.':
        'Valores por defecto del programa: γ = %g, β = %g, sin amortiguamiento, masa consistente, g = %s, en reposo.',
    'suction (%s), k (%s): one point per line': 'succión (%s), k (%s): un punto por línea',
    "The functions are the core's; Gardner and van Genuchten read the suction as a height of water, the others as a pressure.":
        'Las funciones son las del núcleo; Gardner y van Genuchten leen la succión como altura de agua, las demás como presión.',
    "The core's defaults: tolerance %s %s, %d passes, relaxation %g, max(25, ⌈10/w⌉) switches. They go with the result.":
        'Por defecto, los del núcleo: tolerancia %s %s, %d pasadas, relajación %g, max(25, ⌈10/w⌉) cambios. Van con el resultado.',
    'in %.6g, out %.6g, imbalance %.3g %s': 'entra %.6g, sale %.6g, desequilibrio %.3g %s',
    'total head from %.6g to %.6g %s': 'altura total de %.6g a %.6g %s',
    'section %s: %.6g %s': 'sección %s: %.6g %s',
    'restraint: %s': 'restricción: %s',
    'x fixed': 'x fija',
    'y fixed': 'y fija',
    'x and y fixed': 'x e y fijas',
    'free': 'libre',
    'infinite': 'infinita',
    '%d values fall outside the table and were left out.':
        '%d valores caen fuera de la tabla y se han dejado fuera.',
    'Defaults: γw %s %s, Hu %g. Suction is cut to 0: the pore pressure is never negative here.':
        'Por defecto: γw %s %s, Hu %g. La succión se corta a 0: aquí la presión intersticial nunca es negativa.',
    'Mass: %s %s': 'Masa: %s %s',
    'N in %s and M in %s, per length out of the plane, N compression positive.':
        'N en %s y M en %s, por longitud fuera del plano, N compresión positiva.',
    'N in %s, per bolt, tension positive.': 'N en %s, por bulón, tracción positiva.',
    'Stage %s. %s. A row with no value says why: not installed, excavated. The file exported keeps %s.':
        'Fase %s. %s. Una fila sin valor dice por qué: no instalado, excavado. El archivo exportado guarda %s.',
    '(t = %s %s)': '(t = %s %s)',
    'Flow at a vertex, positive into the ground':
        'Caudal en un vértice, positivo hacia el terreno',
    'Infiltration on a segment, positive into the ground':
        'Infiltración en un segmento, positiva hacia el terreno',
    'ψb': 'ψb',
    'mv': 'mv',
    'α of the retention': 'α de la retención',
    'Tolerance on the change of the heads': 'Tolerancia en el cambio de las alturas',
    'Initial pressure head': 'Altura de presión inicial',
    'Spacing out of the plane S': 'Separación fuera del plano S',
    'Diameter D': 'Diámetro D',
    'Perimeter; empty: pi D': 'Perímetro; vacío: pi D',
    'Tip stiffness kb': 'Rigidez de la punta kb',
    'Tip area; empty: pi D^2 / 4': 'Área de la punta; vacío: pi D^2 / 4',
    'Tip resistance per pile; empty: no tip':
        'Resistencia de la punta por pilote; vacío: sin punta',
    'S': 'S',
    'D': 'D',
    'Tip resistance': 'Resistencia de la punta',
    'Force at a vertex': 'Fuerza en un vértice',
    'Traction': 'Tracción',
    'Displacement imposed': 'Desplazamiento impuesto',
    'Velocity imposed': 'Velocidad impuesta',
    'Acceleration imposed': 'Aceleración impuesta',
    'Wave coming in, by its velocity': 'Onda que entra, por su velocidad',
    'Wave coming in, by its acceleration': 'Onda que entra, por su aceleración',
    'Springs kx, ky': 'Muelles kx, ky',
    'Dampers cx, cy': 'Amortiguadores cx, cy',
    'Acceleration': 'Aceleración',
    'Area': 'Área',
    'Inertia': 'Inercia',
    'N': 'N',
    'Largest N': 'N mayor',
    'Heat flux at a vertex (W per metre, of the whole ring in axisymmetry; positive into the ground)':
        'Flujo de calor en un vértice (W por metro, del anillo entero en axisimetría; positivo hacia el terreno)',
    'N and V kN/m, M kN m/m, distances m': 'N y V en kN/m, M en kN m/m, distancias en m',
    'N kN per bolt, distances m': 'N en kN por bulón, distancias en m',
    'N kN/m (per metre out of the plane), strain -, distances m':
        'N en kN/m (por metro fuera del plano), deformación -, distancias en m',
    "N compression positive; M positive pulls the face on the right of the liner's direction; V = dM/ds; at a node between two beams N and V on the bisector":
        'N compresión positiva; M positivo tracciona la cara a la derecha del sentido del revestimiento; V = dM/ds; en un nudo entre dos vigas, N y V en la bisectriz',
    'per bolt, tension positive': 'por bulón, tracción positiva',
    'sigma_n compression positive; tau positive when the plus face (on the left) slides towards its end; d_n positive opening':
        'sigma_n compresión positiva; tau positiva cuando la cara plus (a la izquierda) desliza hacia su final; d_n positivo al abrirse',
    'N tension positive': 'N tracción positiva',
    'A geosynthetic has no bending and no components: its stiffness is J.':
        'Un geosintético no tiene flexión ni componentes: su rigidez es J.',
    'An elastic joint has no strength.': 'Una junta elástica no tiene resistencia.',
    'Give «%s» first.': 'Da antes «%s».',
    'In a transversely isotropic material it follows from the others.':
        'En un material transversalmente isótropo se deduce de los demás.',
    'Line %d, %s: %s': 'Línea %d, %s: %s',
    'Line %d: it has %d values, and a point has %d (%s).':
        'Línea %d: tiene %d valores, y un punto tiene %d (%s).',
    'No climate is chosen: give one in Thermal > Climates.':
        'No hay ningún clima elegido: créalo en Térmico > Climas.',
    'Only a geosynthetic takes it: choose it in Beam.':
        'Solo lo usa un geosintético: elígelo en Viga.',
    'Only for 8-noded quadrilaterals.': 'Solo para cuadriláteros de 8 nudos.',
    'Only the insulation by a conductance takes it.':
        'Solo lo usa el aislamiento por una conductancia.',
    'Only with a table of κ, φ, c.': 'Solo con una tabla de κ, φ, c.',
    'Only with the bulk modulus B.': 'Solo con el módulo volumétrico B.',
    'Only with the function: %s.': 'Solo con la función: %s.',
    'Only with the internal parameters calibrated from E50, Eoed and K0nc.':
        'Solo con los parámetros internos calibrados con E50, Eoed y K0nc.',
    'Only with the internal parameters given.': 'Solo con los parámetros internos dados.',
    'Only with the overconsolidation ratio OCR.': 'Solo con la razón de sobreconsolidación OCR.',
    'Only with the preconsolidation pressure pc.': 'Solo con la presión de preconsolidación pc.',
    'Only with the shear modulus G constant.': 'Solo con el módulo de corte G constante.',
    "Only with the source's law: the table gives it.":
        'Solo con la ley de la fuente: la tabla lo da.',
    'Only with the table of the user.': 'Solo con la tabla del usuario.',
    'Only with the water: %s.': 'Solo con el agua: %s.',
    'Quadrilaterals only with the mapped mesh: the element is now %s.':
        'Los cuadriláteros, solo con la malla mapeada: el elemento es ahora %s.',
    'Row %s, column «%s»: %s': 'Fila %s, columna «%s»: %s',
    'The changes are not applied.': 'Los cambios no están aplicados.',
    'The changes of %s are not applied.': 'Los cambios de %s no están aplicados.',
    'The material has no thermal property: unmark it to give one.':
        'El material no tiene propiedad térmica: desmárcalo para darle una.',
    'The table of the user gives the permeability, Ks included.':
        'La tabla del usuario da la permeabilidad, Ks incluida.',
    'With the function of van Genuchten, its α and n above are also those of the retention.':
        'Con la función de van Genuchten, su α y su n de arriba son también los de la retención.',
    'a number is needed': 'hace falta un número',
    'value': 'valor',
    '«%s» is not a number': '«%s» no es un número',
    '«%s» is not a whole number': '«%s» no es un número entero',
    '«%s»: the decimal mark is a point': '«%s»: el separador decimal es el punto',
    'The time is the end of the stage, in the unit of the project (Analysis > Project Settings), from the start: for a transient flow, the heat, a consolidation or a dynamic stage. The times grow strictly; only the first may be 0. A consolidation or a dynamic stage lasts from the end of the one before to its own; the static stages go before the dynamic ones. The initial excess is added to the pore pressure of the coupled ground at the start of a consolidation.':
        'El tiempo es el final de la fase, en la unidad del proyecto (Análisis > Ajustes del proyecto), desde el comienzo: para un flujo transitorio, el calor, una consolidación o una fase dinámica. Los tiempos crecen siempre; solo el primero puede ser 0. Una consolidación o una fase dinámica dura desde el final de la anterior hasta el suyo; las fases estáticas van antes de las dinámicas. El exceso inicial se suma a la presión intersticial del terreno acoplado al comienzo de una consolidación.',
    'Time step Δt of the dynamic stages (s)': 'Paso de tiempo Δt de las fases dinámicas (s)',
    'No stage is dynamic.': 'Ninguna fase es dinámica.',
    'The only stage cannot be deleted.': 'La única fase no se puede borrar.',
    'Stage %d': 'Fase %d',
    'A pile is drawn with Boundaries > Add Pile.':
        'Un pilote se dibuja con Contornos > Añadir pilote.',
    'The force at the head of each pile in each stage (%s, a total):':
        'La fuerza en la cabeza de cada pilote en cada fase (%s, un total):',
    'Preparing the calculation: translating the model...':
        'Preparando el cálculo: traduciendo el modelo...',
    'Step %d (automatic steps)': 'Escalón %d (escalones automáticos)',
    "load %.4g to %.4g of the stage's": 'carga de %.4g a %.4g de la de la fase',
    'time %.5g to %.5g of %.5g %s': 'tiempo de %.5g a %.5g de %.5g %s',
    '%s, %s; iteration %d of %d; residual %.3e; cuts: %d':
        '%s, %s; iteración %d de %d; residuo %.3e; cortes: %d',
    'The hydraulic property of a material is not well given: Groundwater > Hydraulic Property (Flow).':
        'La propiedad hidráulica de un material no está bien dada: Agua > Propiedad hidráulica (flujo).',
    'No stage has flow: no material takes its pore pressure from it. Choose Finite-element flow as the pore pressure of a material (Groundwater > Hydraulic Properties, or Water in Properties > Define Materials).':
        'Ninguna fase tiene flujo: ningún material toma de él su presión intersticial. Elija Flujo por elementos finitos como presión intersticial de un material (Agua > Propiedades hidráulicas, o Agua en Propiedades > Definir materiales).',
    'The flow needs the hydraulic property of the material, given before it is calculated: Groundwater > Hydraulic Property (Flow).':
        'El flujo necesita la propiedad hidráulica del material, dada antes de calcularlo: Agua > Propiedad hidráulica (flujo).',
    'Pore pressure: %s': 'Presión intersticial: %s',
    'Hydraulic property: %s': 'Propiedad hidráulica: %s',
    'Hydraulic property: not given; the flow needs it':
        'Propiedad hidráulica: sin dar; el flujo la necesita',
    'Suction in the effective stress: %s': 'Succión en la tensión efectiva: %s',
    'Flow of the Stage': 'Flujo de la fase',
    'The flow of the stage shown. Its fields: Flow > Total Head, and the group Flow of the list of quantities.':
        'El flujo de la fase que se muestra. Sus campos: Flujo > Altura total, y el grupo Flujo de la lista de magnitudes.',
    'The flow of every stage, without the stresses. Nothing is written: to see its fields, Analysis > Compute, and then Flow > Total Head in Interpret.':
        'El flujo de cada fase, sin las tensiones. No se escribe nada: para ver sus campos, Análisis > Calcular y después Flujo > Altura total en Interpretar.',
    'Total Head': 'Altura total',
    'For the points of a query: start one in Query.':
        'Para los puntos de una consulta: empiece una en Consulta.',
    'This model has no flow: Water > Flow Settings, then Compute.':
        'Este modelo no tiene flujo: Agua > Ajustes del flujo y después Calcular.',
    'Also drawn: %s': 'También se dibuja: %s',
    'Stresses': 'Tensiones',
    'Effective stresses and water': 'Tensiones efectivas y agua',
    'Displacements': 'Desplazamientos',
    'Dynamic stages': 'Fases dinámicas',
    'Strains': 'Deformaciones',
    'State of the material': 'Estado del material',
    '%s, since %s': '%s, desde %s',
    'Chart of the Surface...': 'Gráfica de la superficie...',
    'Excavation:': 'Excavación:',
    'Stage:': 'Fase:',
    'Increments repeated by the brittle drop': 'Incrementos repetidos por la caída frágil',
    'Per metre out of the plane. V_s is the net settlement of the whole ground surface along x; the area lost, the displacement of the walls into the hole. They are the same in a ground that does not change its volume, with base and sides that do not move along their normal; their difference is the volume the ground gains.':
        'Por metro fuera del plano. V_s es el asiento neto de toda la superficie del terreno a lo largo de x; el área perdida, el desplazamiento de las paredes hacia el hueco. Son iguales en un terreno que no cambia de volumen, con una base y unos lados que no se mueven según su normal; su diferencia es el volumen que gana el terreno.',
    'Probability of being open': 'Probabilidad de estar abierta',
    'Probability of slipping': 'Probabilidad de deslizar',
    'Settlement of the Surface': 'Asiento de la superficie',
    'Stresses in %s (sigma_n compression positive), jumps in %s (d_n opening positive).':
        'Tensiones en %s (σn, compresión positiva), saltos en %s (δn, apertura positiva).',
    'The model has no excavation boundary.': 'El modelo no tiene ningún contorno de excavación.',
    'Vertical displacement of the surface (%s)': 'Desplazamiento vertical de la superficie (%s)',
    'Volume Loss': 'Pérdida de volumen',
    'Water pressure (%s)': 'Presión del agua (%s)',
    'XFEM joints: with the results of another model the deformed shape does not open them (each cut element is drawn whole)':
        'Juntas XFEM: con los resultados de otro modelo, la deformada no las abre (cada elemento cortado se dibuja entero)',
    'd_n (mean ± σ)': 'δn (media ± σ)',
    'd_s (mean ± σ)': 'δs (media ± σ)',
    'sigma_n (mean ± σ)': 'σn (media ± σ)',
    'tau (mean ± σ)': 'τ (media ± σ)',
    'Settlement volume V_s:': 'Volumen de asiento V_s:',
    'Area the excavation loses:': 'Área que pierde la excavación:',
    'Area of the excavation A_0:': 'Área de la excavación A_0:',
    'Volume loss V_s / A_0:': 'Pérdida de volumen V_s / A_0:',
    'Largest settlement of the surface:': 'Mayor asiento de la superficie:',
    'Joint Statistics': 'Estadística de las juntas',
    'Joint Statistics...': 'Estadística de las juntas...',
    'Normal Stress to a Line...': 'Tensión normal a una línea...',
    'Shear Stress along a Line...': 'Tensión tangencial a lo largo de una línea...',
    'Volume Loss...': 'Pérdida de volumen...',
    'Save as PDF...': 'Guardar como PDF...',
    'Normal stress on the line': 'Tensión normal a la línea',
    'Shear stress on the line': 'Tensión tangencial en la línea',
    'Pressure of the water inside': 'Presión del agua dentro',
    'pressure': 'presión',
    'no heat in this stage': 'sin calor en esta fase',
    'the flow of the stage': 'el flujo de la fase',
    'the heat of the stage': 'el calor de la fase',
    'sigma_n, tau and the pressure of the water kPa, d_n, d_s and distances m':
        'σn, τ y la presión del agua en kPa; δn, δs y las distancias en m',
    'A new function: write it and press Apply.': 'Una función nueva: escríbela y pulsa Aplicar.',
    'Delete the conditions selected': 'Borrar las condiciones seleccionadas',
    '%d to delete on OK; Cancel keeps them.': '%d por borrar al aceptar; Cancelar las conserva.',
    'Measured': 'Medida',
    'Named test': 'Ensayo con nombre',
    'No bolts: Support > Add Bolt.': 'No hay bulones: Soporte > Añadir bulón.',
    'No liners: Support > Add Liner.': 'No hay revestimientos: Soporte > Añadir revestimiento.',
    "(the criterion's own)":
        '(la del propio criterio)',
    'With no tensile strength given, the criterion allows σt = s σci/mb = %s.':
        'Sin dar la resistencia a tracción, el criterio permite σt = s σci/mb = %s.',
    'The intact rock, by Hoek and Martin (2014): σci/(8.62 + 0.7 mi) = %s.':
        'La roca intacta, según Hoek y Martin (2014): σci/(8.62 + 0.7 mi) = %s.',
    'Shear modulus G proportional to pc':
        'Módulo de corte G proporcional a pc',
    'Ratio G/pc':
        'Cociente G/pc',
    'Only with G proportional to pc.':
        'Solo con G proporcional a pc.',
    'Drop of φ for ten times the confinement Δφ':
        'Bajada de φ al multiplicar por diez el confinamiento, Δφ',
    'With a drop Δφ, φ is the one at σ3 = pa and falls with the confining pressure, φ = φ0 − Δφ log10(σ3/pa) (Duncan et al. 1980): only with c = 0, and for the pressures of the tests it was measured at.':
        'Con una bajada Δφ, φ es el de σ3 = pa y baja con la presión de confinamiento, φ = φ0 − Δφ log10(σ3/pa) (Duncan et al. 1980): solo con c = 0, y para las presiones de los ensayos en que se midió.',
    'Distance to the ground surface':
        'Distancia a la superficie del terreno',
    'Table of values by elevation':
        'Tabla de valores por cota',
    '%s by elevation':
        '%s por cota',
    'Linear between the rows and, outside them, the value of the end row. The value of the material in the other window is then not used.':
        'Lineal entre las filas y, fuera de ellas, el valor de la fila extrema. El valor del material de la otra ventana no se usa entonces.',
    'This reference does not read it.':
        'Esta referencia no lo lee.',
}
