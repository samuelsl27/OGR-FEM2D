# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the entries of the menus in the help (spec 032, D8;
``gui/help/entries.py``)."""

ES = {
    'Starts an empty model; the one open is closed first, asking if it has changes.':
        'Empieza un modelo vacío; antes cierra el abierto, preguntando si tiene cambios.',
    'Opens a model (.ogrfem2d), with its mesh and, next to it, its results (.h5).':
        'Abre un modelo (.ogrfem2d), con su malla y, a su lado, sus resultados (.h5).',
    'Empties the list of the models opened last, kept on this computer.':
        'Vacía la lista de los últimos modelos abiertos, guardada en este equipo.',
    'Saves the model in its file; the first time, asks where.':
        'Guarda el modelo en su archivo; la primera vez, pregunta dónde.',
    'Saves the model in another file, which becomes its file.':
        'Guarda el modelo en otro archivo, que pasa a ser el suyo.',
    'Converts a model of OGR Slip2D (.ogr): the geometry, the materials and the water that have a meaning here; a report says what came and what did not.':
        'Convierte un modelo de OGR Slip2D (.ogr): la geometría, los materiales y el agua que tienen sentido aquí; un informe dice lo que llegó y lo que no.',
    'Reads the boundaries of a DXF drawing, by layer; a report says what was read.':
        'Lee los contornos de un dibujo DXF, por capa; un informe dice lo que se leyó.',
    'The language (from the next start) and the theme of the interface; they change no value.':
        'El idioma (desde el arranque siguiente) y el tema de la interfaz; no cambian ningún valor.',
    'Closes the program, asking if the model has changes.':
        'Cierra el programa, preguntando si el modelo tiene cambios.',
    "Undoes the last change of the model (an agent's too, through the bridge).":
        'Deshace el último cambio del modelo (también el de un agente, por el puente).',
    'Does again what was undone.':
        'Vuelve a hacer lo deshecho.',
    'Fits the whole model in the view.':
        'Encaja el modelo entero en la vista.',
    'Zooms in on the centre of the view.':
        'Acerca la vista sobre su centro.',
    'Zooms out from the centre of the view.':
        'Aleja la vista desde su centro.',
    'Shows or hides the grid of the drawing.':
        'Muestra u oculta la rejilla del dibujo.',
    'Shows or hides the mesh over the model.':
        'Muestra u oculta la malla sobre el modelo.',
    'The analysis (plane strain or axisymmetry), the units shown, the title, the author, the date and the notes, and a summary of the project. Every value is kept in m, kN and kPa.':
        'El análisis (deformación plana o axisimetría), las unidades mostradas, el título, el autor, la fecha y las notas, y un resumen del proyecto. Todo valor se guarda en m, kN y kPa.',
    'How each stage is solved: the tolerance, the iterations, the steps of a stage, the cuts of an increment that does not converge, the line search, the regularized path and the processors. They are written with the result.':
        'Cómo se resuelve cada fase: la tolerancia, las iteraciones, los escalones de una fase, los cortes de un incremento que no converge, la búsqueda lineal, el camino regularizado y los procesadores. Se escriben con el resultado.',
    'Turns on the strength reduction (SSR) of a stage and sets how its factor is searched.':
        'Activa la reducción de resistencia (SSR) de una fase y fija cómo se busca su factor.',
    'Draws an area where the strength reduction looks: the elements wholly outside every area stay elastic in its trials.':
        'Dibuja un área donde busca la reducción de resistencia: los elementos fuera de toda área quedan elásticos en sus tanteos.',
    'Draws an area the strength reduction leaves out: its elements stay elastic in the trials.':
        'Dibuja un área que la reducción de resistencia deja fuera: sus elementos quedan elásticos en los tanteos.',
    'Moves a vertex of an area of the strength reduction.':
        'Mueve un vértice de un área de la reducción de resistencia.',
    'Deletes the area clicked.':
        'Borra el área en la que se pulsa.',
    'Adds a stage after the one shown, which then shows.':
        'Añade una fase detrás de la mostrada, que pasa a mostrarse.',
    'Renames the stage shown.':
        'Cambia el nombre de la fase mostrada.',
    'Deletes the stage shown (Undo brings it back).':
        'Borra la fase mostrada (Deshacer la recupera).',
    'A table of every stage: what is excavated, installed, loaded and imposed in each.':
        'Una tabla de todas las fases: qué se excava, se instala, se carga y se impone en cada una.',
    'Calculates the saved model in a process of its own (it asks to save first); the window goes on.':
        'Calcula el modelo guardado en un proceso propio (pide guardarlo antes); la ventana sigue.',
    'Opens the results of the model in the interpretation window.':
        'Abre los resultados del modelo en la ventana de interpretación.',
    'Writes the model, its mesh, what decided the result and the results, as HTML or text.':
        'Escribe el modelo, su malla, lo que decidió el resultado y los resultados, en HTML o texto.',
    'Runs a laboratory test (triaxial, oedometer, shear) on a material, on one point or on a specimen, to see its law before using it in a model.':
        'Hace un ensayo de laboratorio (triaxial, edométrico, corte) sobre un material, en un punto o en una probeta, para ver su ley antes de usarla en un modelo.',
    'Draws an excavation boundary, by clicks or typed points.':
        'Dibuja un contorno de excavación, con clics o puntos escritos.',
    'Draws the external boundary of the model.':
        'Dibuja el contorno exterior del modelo.',
    'Draws a boundary between two materials.':
        'Dibuja un contorno entre dos materiales.',
    'Draws a boundary that only divides regions, to excavate or fill them by stages.':
        'Dibuja un contorno que solo divide regiones, para excavarlas o rellenarlas por fases.',
    'Draws a circular excavation by its centre and its radius, as four arcs.':
        'Dibuja una excavación circular por su centro y su radio, como cuatro arcos.',
    'While drawing, the next segment is an arc through a point.':
        'Mientras se dibuja, el segmento siguiente es un arco por un punto.',
    'While drawing, takes the vertices from a table.':
        'Mientras se dibuja, toma los vértices de una tabla.',
    'Ends the boundary being drawn (also Enter).':
        'Termina el contorno que se dibuja (también Intro).',
    'Moves a vertex of a boundary.':
        'Mueve un vértice de un contorno.',
    'Puts a vertex on a segment.':
        'Pone un vértice en un segmento.',
    'Deletes a vertex of a boundary.':
        'Borra un vértice de un contorno.',
    'Deletes the boundary clicked.':
        'Borra el contorno en el que se pulsa.',
    'Draws a joint as a polyline, of the property chosen, installed in the stage shown; it follows the mesh, or cuts the elements if it is XFEM.':
        'Dibuja una junta como polilínea, de la propiedad elegida, instalada en la fase mostrada; la malla la sigue, o corta los elementos si es XFEM.',
    'Generates families of parallel joints over a region, conforming or XFEM.':
        'Genera familias de juntas paralelas sobre una región, conformes o XFEM.',
    'Deletes the joint clicked.':
        'Borra la junta en la que se pulsa.',
    'Draws a structural interface: a liner or a geosynthetic with its contact with the ground.':
        'Dibuja una interfaz estructural: un revestimiento o un geosintético con su contacto con el terreno.',
    'Draws a pile as a polyline from its head.':
        'Dibuja un pilote como polilínea desde su cabeza.',
    'Makes segments of the external boundary infinite (mapped infinite elements), so the model does not need to be far.':
        'Hace infinitos segmentos del contorno exterior (elementos infinitos mapeados), para que el modelo no tenga que ser lejano.',
    'Draws a tension crack at the top of a slope (for the strength reduction).':
        'Dibuja una grieta de tracción en la cabeza de un talud (para la reducción de resistencia).',
    'The level of the water in the tension cracks: a pore pressure in their zone.':
        'El nivel del agua de las grietas de tracción: una presión intersticial en su zona.',
    'The mesh type, the element (triangles or quadrilaterals of linear or quadratic order), the quality, the element size and the refinement windows.':
        'El tipo de malla, el elemento (triángulos o cuadriláteros, lineales o cuadráticos), la calidad, el tamaño del elemento y las ventanas de refinamiento.',
    'Fixes the divisions of the segments clicked next (0: the mesher decides) and how they grow along each one. For a graded mesh around a tunnel: a square core and four mapped blocks around it, with the divisions growing outwards.':
        'Fija las divisiones de los segmentos que se pulsen después (0: decide el mallador) y cómo crecen a lo largo de cada uno. Para una malla graduada alrededor de un túnel: un núcleo cuadrado y cuatro bloques mapeados a su alrededor, con las divisiones que crecen hacia fuera.',
    'The external boundary as a rectangle around what is drawn, at the margins you give: they have no default, because how far it is changes the result.':
        'El contorno externo como un rectángulo alrededor de lo dibujado, con los márgenes que des: no tienen valor por defecto, porque la distancia cambia el resultado.',
    'Puts the nodes on the boundaries, without making the elements.':
        'Pone los nudos en los contornos, sin hacer los elementos.',
    'Puts the nodes on the boundaries and makes the elements. The mesh is saved with the model.':
        'Pone los nudos en los contornos y hace los elementos. La malla se guarda con el modelo.',
    'Removes the mesh.':
        'Quita la malla.',
    'The initial stresses: constant, or gravitational with depth, and the ratio of horizontal to vertical stress.':
        'Las tensiones iniciales: constantes, o gravitatorias con la profundidad, y la relación entre la horizontal y la vertical.',
    'A load distributed on the segments clicked next, by stage.':
        'Una carga repartida sobre los segmentos en los que se pulse, por fase.',
    'A point load on the vertices clicked next, by stage.':
        'Una carga puntual sobre los vértices en los que se pulse, por fase.',
    'Deletes the load clicked.':
        'Borra la carga en la que se pulsa.',
    'The factor of each load in each stage (loads are given in totals).':
        'El factor de cada carga en cada fase (las cargas se dan en totales).',
    'The fraction of the excavation force of each region released by the end of each stage; the rest is held on its wall.':
        'La fracción de la fuerza de excavación de cada región liberada al final de cada fase; el resto se sostiene en su pared.',
    'The pseudo-static coefficients kh and kv of each stage, a body force on the ground.':
        'Los coeficientes pseudoestáticos kh y kv de cada fase, una fuerza de volumen en el terreno.',
    'Restrains x on the segments or vertices clicked next.':
        'Restringe x en los segmentos o vértices en los que se pulse.',
    'Restrains y on the segments or vertices clicked next.':
        'Restringe y en los segmentos o vértices en los que se pulse.',
    'Restrains x and y on the segments or vertices clicked next.':
        'Restringe x e y en los segmentos o vértices en los que se pulse.',
    'Frees the segments or vertices clicked next.':
        'Libera los segmentos o vértices en los que se pulse.',
    'Runs the direct shear of a joint property, at a point and between two blocks, to see its law before using it.':
        'Hace el corte directo de una propiedad de junta, en un punto y entre dos bloques, para ver su ley antes de usarla.',
    'A spring to the ground at the vertices clicked next, with no force when it is installed.':
        'Un muelle al terreno en los vértices que se pulsen, sin fuerza cuando se instala.',
    'Imposes a displacement on segments or vertices, in totals for each stage.':
        'Impone un desplazamiento en segmentos o vértices, en totales por fase.',
    'What the external boundary has where no condition says otherwise; it is drawn.':
        'Lo que tiene el contorno exterior donde ninguna condición dice otra cosa; se dibuja.',
    'Deletes the condition clicked.':
        'Borra la condición en la que se pulsa.',
    'The properties of the liners: beams, elastic or plastic, or geosynthetics.':
        'Las propiedades de los revestimientos: vigas, elásticas o plásticas, o geosintéticos.',
    'A liner on the segments clicked next, of the property chosen, installed in the stage shown.':
        'Un revestimiento sobre los segmentos en los que se pulse, de la propiedad elegida, instalado en la fase mostrada.',
    'The list of the liners: their property, their stage and their hinges.':
        'La lista de los revestimientos: su propiedad, su fase y sus rótulas.',
    'Puts or takes a hinge at a node of a liner.':
        'Pone o quita una rótula en un nudo de un revestimiento.',
    'Deletes the liner clicked.':
        'Borra el revestimiento en el que se pulsa.',
    'The properties of the bolts: end-anchored, fully bonded, with a shear interface, or tieback.':
        'Las propiedades de los bulones: anclados en el extremo, adheridos en toda su longitud, con interfaz a cortante, o tirantes.',
    'A bolt by two points (head, tail), of the property chosen, installed in the stage shown.':
        'Un bulón por dos puntos (cabeza, punta), de la propiedad elegida, instalado en la fase mostrada.',
    'A row of bolts along a stretch of a boundary, with their spacing, length and angle.':
        'Una fila de bulones a lo largo de un tramo de contorno, con su separación, su longitud y su ángulo.',
    'The list of the bolts: their property, their stage and their geometry.':
        'La lista de los bulones: su propiedad, su fase y su geometría.',
    'Turns a row of bolts into separate bolts.':
        'Convierte una fila de bulones en bulones sueltos.',
    'Deletes the bolt clicked.':
        'Borra el bulón en el que se pulsa.',
    'Draws a water table.':
        'Dibuja un nivel freático.',
    'Draws a piezometric line.':
        'Dibuja una línea piezométrica.',
    'Moves a vertex of a water table or a piezometric line.':
        'Mueve un vértice de un nivel freático o de una línea piezométrica.',
    'Deletes the water surface clicked.':
        'Borra la superficie de agua en la que se pulsa.',
    'How each material takes its pore pressure: dry, a water table or piezometric line, Ru, a constant, a grid, or the finite-element flow.':
        'Cómo toma cada material su presión intersticial: seco, un nivel freático o línea piezométrica, Ru, una constante, una rejilla o el flujo por elementos finitos.',
    'The unit weight of the water and the Hu of the materials that give none.':
        'El peso específico del agua y el Hu de los materiales que no dan ninguno.',
    'A grid of points with their pore pressure or head, interpolated in the materials that use it.':
        'Una rejilla de puntos con su presión intersticial o su altura, interpolada en los materiales que la usan.',
    'The permeability of each material for the flow, saturated and unsaturated (Gardner, van Genuchten, Brooks-Corey, Fredlund-Xing or a table of your own), and its storage.':
        'La permeabilidad de cada material para el flujo, saturado y no saturado (Gardner, van Genuchten, Brooks-Corey, Fredlund-Xing o una tabla propia), y su almacenamiento.',
    'A flow condition (head, pressure, flux, infiltration, seepage face) on the segments clicked next, by stage.':
        'Una condición de flujo (altura, presión, caudal, infiltración, cara de rezume) sobre los segmentos en los que se pulse, por fase.',
    'The list of the flow conditions, by stage.':
        'La lista de las condiciones de flujo, por fase.',
    'Deletes the flow condition clicked.':
        'Borra la condición de flujo en la que se pulsa.',
    'How the flow is solved: steady or transient, its tolerance and iterations.':
        'Cómo se resuelve el flujo: estacionario o transitorio, su tolerancia y sus iteraciones.',
    'The time at the end of each stage, for the transient flow and the consolidation.':
        'El tiempo al final de cada fase, para el flujo transitorio y la consolidación.',
    'Draws a section across which the flow is measured.':
        'Dibuja una sección a través de la que se mide el caudal.',
    'The list of the discharge sections.':
        'La lista de las secciones de caudal.',
    'Calculates the flow of every stage alone, without the stresses.':
        'Calcula solo el flujo de cada fase, sin las tensiones.',
    'The coupling of each material to its pore water: undrained in a stage that is an instant, or with its permeability in a consolidation.':
        'El acoplamiento de cada material con el agua de sus poros: no drenado en una fase que es un instante, o con su permeabilidad en una consolidación.',
    'Turns on the dynamic analysis: the time integration (Newmark), the damping and the steps.':
        'Activa el análisis dinámico: la integración en el tiempo (Newmark), el amortiguamiento y los pasos.',
    'Which stages are dynamic, with their duration and time step.':
        'Qué fases son dinámicas, con su duración y su paso de tiempo.',
    'The functions of time that scale the dynamic loads (a table, a pulse, a record).':
        'Las funciones del tiempo que escalan las cargas dinámicas (una tabla, un pulso, un registro).',
    'The dynamic loads: forces, accelerations or velocities, each with its time function.':
        'Las cargas dinámicas: fuerzas, aceleraciones o velocidades, cada una con su función del tiempo.',
    'The dynamic boundaries: absorbent, flexible base, free field or tied.':
        'Los contornos dinámicos: absorbente, base flexible, campo libre o atado.',
    'The points whose histories (displacement, velocity, acceleration, stress) are kept.':
        'Los puntos cuyas historias (desplazamiento, velocidad, aceleración, tensión) se guardan.',
    'The natural frequencies and modes of the model.':
        'Las frecuencias y modos naturales del modelo.',
    'Turns on the heat: steady or transient, the θ method and the capacity.':
        'Activa el calor: estacionario o transitorio, el método θ y la capacidad.',
    'The conductivity (isotropic, anisotropic or a table of temperature) and the heat capacity of each material, and its expansion.':
        'La conductividad (isótropa, anisótropa o en tabla con la temperatura) y la capacidad calorífica de cada material, y su dilatación.',
    'A thermal condition (temperature, flux, convection, a source) on the segments clicked next, by stage.':
        'Una condición térmica (temperatura, flujo, convección, una fuente) sobre los segmentos en los que se pulse, por fase.',
    'The list of the thermal conditions, by stage.':
        'La lista de las condiciones térmicas, por fase.',
    'Deletes the thermal condition clicked.':
        'Borra la condición térmica en la que se pulsa.',
    'The functions of time of the thermal conditions.':
        'Las funciones del tiempo de las condiciones térmicas.',
    'The points whose temperature through time is kept.':
        'Los puntos cuya temperatura en el tiempo se guarda.',
    'Draws a section across which the heat is measured.':
        'Dibuja una sección a través de la que se mide el calor.',
    'The grids of temperatures (x, y, T and a method) that give a material its initial or static temperature.':
        'Las rejillas de temperatura (x, y, T y un método) que dan a un material su temperatura inicial o estática.',
    'The climates of the surface energy balance: the air, the wind, the radiation, the albedo and the evaporation.':
        'Los climas del balance energético superficial: el aire, el viento, la radiación, el albedo y la evaporación.',
    'The list of the heat transfer sections.':
        'La lista de las secciones de transferencia de calor.',
    'Calculates the heat of every stage alone, without the stresses.':
        'Calcula solo el calor de cada fase, sin las tensiones.',
    'Turns on the probabilistic analysis: point estimates, Monte Carlo, Latin hypercube or sensitivity, and the number of samples.':
        'Activa el análisis probabilístico: estimas puntuales, Monte Carlo, hipercubo latino o sensibilidad, y el número de muestras.',
    'The random variables: a property of a material or a joint, or the field stress, with its distribution and its correlations.':
        'Las variables aleatorias: una propiedad de un material o de una junta, o la tensión de campo, con su distribución y sus correlaciones.',
    'The materials: their elastic properties, their law (elastic, Mohr-Coulomb, Drucker-Prager, Hoek-Brown, Cam-Clay, hardening, jointed rock, Hardening Soil, Duncan-Chang…), their unit weight and their initial loading.':
        'Los materiales: sus propiedades elásticas, su ley (elástica, Mohr-Coulomb, Drucker-Prager, Hoek-Brown, Cam-Clay, endurecimiento, roca diaclasada, Hardening Soil, Duncan-Chang…), su peso específico y su carga inicial.',
    'Puts a material in a region by a click, or excavates or fills it, from the stage shown on or in that stage only.':
        'Pone un material en una región con un clic, o la excava o la rellena, desde la fase mostrada o solo en ella.',
    'The properties of the joints: their stiffness and their law (Mohr-Coulomb with tension and residual, Barton-Bandis), and whether the SSR reduces them.':
        'Las propiedades de las juntas: su rigidez y su ley (Mohr-Coulomb con tracción y residual, Barton-Bandis), y si el SSR las reduce.',
    'The list of the joints: their property, their stages, their ends and whether they are XFEM.':
        'La lista de las juntas: su propiedad, sus fases, sus extremos y si son XFEM.',
    'The list of the structural interfaces and their properties.':
        'La lista de las interfaces estructurales y sus propiedades.',
    'The list of the piles: their shaft and their tip.':
        'La lista de los pilotes: su fuste y su punta.',
    'Lets the MCP server of this program work on the model of this window, only on this computer and only with its key.':
        'Deja que el servidor MCP de este programa trabaje sobre el modelo de esta ventana, solo en este equipo y solo con su clave.',
    'Brings the window of the model to the front.':
        'Trae al frente la ventana del modelo.',
    'The calculation window: the queue, the stage being solved, its log and its summary.':
        'La ventana del cálculo: la cola, la fase que se resuelve, su registro y su resumen.',
    'Opens this help.':
        'Abre esta ayuda.',
    'Opens the list of the validation cases.':
        'Abre la lista de los casos de validación.',
    'Says the version installed and where the versions are published; it contacts no server.':
        'Dice la versión instalada y dónde se publican las versiones; no contacta con ningún servidor.',
    'The version of the program, of its core and of its interface pieces, its licence, the link to its source and the notices of the libraries it carries.':
        'La versión del programa, de su núcleo y de sus piezas de interfaz, su licencia, el enlace a su código fuente y los avisos de las bibliotecas que lleva.',
    'The intervals, the palette and the range of the contours.':
        'Los intervalos, la paleta y el rango de los contornos.',
    'Draws the absolute value of the quantity.':
        'Dibuja el valor absoluto de la magnitud.',
    'The range of the contours is that of the stage shown.':
        'El rango de los contornos es el de la fase mostrada.',
    'The range of the contours is that of all the stages.':
        'El rango de los contornos es el de todas las fases.',
    'A range of your own (never cutting a peak: the legend says so).':
        'Un rango propio (sin cortar nunca un pico: la leyenda lo dice).',
    'Reads the results again from their file.':
        'Vuelve a leer los resultados de su archivo.',
    'Writes the model, what decided the result and the results, as HTML or text.':
        'Escribe el modelo, lo que decidió el resultado y los resultados, en HTML o texto.',
    'The factor of the strength reduction against the largest displacement of each trial.':
        'El factor de la reducción de resistencia frente al mayor desplazamiento de cada tanteo.',
    'Closes the interpretation.':
        'Cierra la interpretación.',
    'A query along a line: table, chart and export.':
        'Una consulta a lo largo de una línea: tabla, gráfico y exportación.',
    'A query along a polyline.':
        'Una consulta a lo largo de una polilínea.',
    'A query on a boundary, or at a distance to one side of it.':
        'Una consulta sobre un contorno, o a una distancia a un lado de él.',
    'The values at every node.':
        'Los valores en todos los nudos.',
    'The values at a point through the stages.':
        'Los valores en un punto a lo largo de las fases.',
    'Clears the queries drawn.':
        'Borra las consultas dibujadas.',
    'The axial force, the shear and the moment of the liners, drawn on them.':
        'El axil, el cortante y el momento de los revestimientos, dibujados sobre ellos.',
    'The table and the charts of the liners along their length.':
        'La tabla y los gráficos de los revestimientos a lo largo de su longitud.',
    'The geosynthetics and the pile tips: their forces and their state.':
        'Los geosintéticos y las puntas de los pilotes: sus fuerzas y su estado.',
    'The axial force of the bolts, drawn on them.':
        'El axil de los bulones, dibujado sobre ellos.',
    'The table and the charts of the bolts.':
        'La tabla y los gráficos de los bulones.',
    'The normal and shear stress, the openings and the slip of the joints, drawn on them.':
        'La tensión normal y la tangencial, las aperturas y el deslizamiento de las juntas, dibujados sobre ellas.',
    'The table and the charts of the joints along their length.':
        'La tabla y los gráficos de las juntas a lo largo de su longitud.',
    'Marks the parts of the joints that slip or are open in the stage shown.':
        'Marca las partes de las juntas que deslizan o están abiertas en la fase mostrada.',
    'The ubiquitous joints: planes of weakness over the stresses already calculated, and their factor.':
        'Las juntas ubicuas: planos de debilidad sobre las tensiones ya calculadas, y su factor.',
    'What the flow of the stage said: its convergence, its balance, the seepage face and the discharge of each section.':
        'Lo que dijo el flujo de la fase: su convergencia, su balance, la cara de rezume y el caudal de cada sección.',
    'Draws the flow lines, the free surface and the seepage face of the stage.':
        'Dibuja las líneas de flujo, la superficie libre y la cara de rezume de la fase.',
    'The coupling to the pore water of every stage: how long it lasted, its largest excess and its degree of consolidation.':
        'El acoplamiento con el agua de los poros de cada fase: cuánto duró, su mayor exceso y su grado de consolidación.',
    'What the heat of the stage said: how it was solved, its range, its balance and the heat across each section.':
        'Lo que dijo el calor de la fase: cómo se resolvió, su rango, su balance y el calor a través de cada sección.',
    'Shows the calculation with the means of the random variables.':
        'Muestra el cálculo con las medias de las variables aleatorias.',
    'Shows the mean of the samples.':
        'Muestra la media de las muestras.',
    'Shows the standard deviation of the samples.':
        'Muestra la desviación típica de las muestras.',
    'Shows the coefficient of variation of the samples.':
        'Muestra el coeficiente de variación de las muestras.',
    'Shows the probability of yielding at each point.':
        'Muestra la probabilidad de plastificación en cada punto.',
    'Shows the mean plus k standard deviations.':
        'Muestra la media más k desviaciones típicas.',
    'Fixes the legend to the mean plus or minus three standard deviations.':
        'Fija la leyenda en la media más o menos tres desviaciones típicas.',
    'The summary of the probabilistic analysis, with the probability of failure for a threshold.':
        'El resumen del análisis probabilístico, con la probabilidad de rotura para un umbral.',
    'The curves of the sensitivity of a result to each variable.':
        'Las curvas de la sensibilidad de un resultado a cada variable.',
    'The error of the mean against the number of samples, on the last line asked.':
        'El error de la media frente al número de muestras, en la última línea consultada.',
    'The statistics of the forces of the liners.':
        'La estadística de los esfuerzos de los revestimientos.',
    'The statistics of the forces of the bolts.':
        'La estadística de los esfuerzos de los bulones.',
    'Exports the samples as a CSV table.':
        'Exporta las muestras como una tabla CSV.',
    'Exports the curve of error as a CSV table.':
        'Exporta la curva de error como una tabla CSV.',
    'The histories of the history points and their response spectrum.':
        'Las historias de los puntos de control y su espectro de respuesta.',
    'How the dynamic stages were solved (the values that decided them).':
        'Cómo se resolvieron las fases dinámicas (los valores que las decidieron).',
    'Exports the histories as a CSV table.':
        'Exporta las historias como una tabla CSV.',
    'Shows or hides the mesh.':
        'Muestra u oculta la malla.',
    'Marks the points that yielded: a cross for shear, a circle for tension; other colours for the residual strength, the dry side of Cam-Clay and the softening.':
        'Marca los puntos que plastificaron: una cruz por corte, un círculo por tracción; otros colores para la resistencia residual, el lado seco de Cam-Clay y el ablandamiento.',
    'Draws the displacement vectors.':
        'Dibuja los vectores de desplazamiento.',
    'Draws the diagram of the axial force of the liners, of the normal stress of the joints and of the links on the model.':
        'Dibuja el diagrama del axil de los revestimientos, de la tensión normal de las juntas y de los enlaces sobre el modelo.',
    'Opens the tutorials of this help.':
        'Abre los tutoriales de esta ayuda.',
    'Writes the whole model as a PNG image of the width asked, on white, for a report.':
        'Escribe el modelo entero como una imagen PNG del ancho pedido, sobre blanco, para un informe.',
    'Puts what the canvas shows on the clipboard, to paste it in another program.':
        'Pone en el portapapeles lo que muestra el lienzo, para pegarlo en otro programa.',
    'Shows or hides the toolbar of the frequent actions.':
        'Muestra u oculta la barra de herramientas de las acciones frecuentes.',
    'Shows or hides the rulers along the top and the left of the canvas, in the units shown.':
        'Muestra u oculta las reglas en los bordes superior e izquierdo del lienzo, en las unidades mostradas.',
    'Writes the results drawn, with their legend at the right, as a PNG image of the width asked.':
        'Escribe los resultados dibujados, con su leyenda a la derecha, como una imagen PNG del ancho pedido.',
    'Puts what the canvas shows on the clipboard.':
        'Pone en el portapapeles lo que muestra el lienzo.',
    'Deletes the query drawn that the next click picks, and closes its window; the right button on a query does it too.':
        'Borra la consulta dibujada que elija el clic siguiente y cierra su ventana; el botón derecho sobre una consulta también lo hace.',
    'Opens another window of the program, with a model of its own; several models can be open at once.':
        'Abre otra ventana del programa, con su propio modelo; puede haber varios modelos abiertos a la vez.',
    'Selects every boundary the selection filter lets be picked.':
        'Selecciona todos los contornos que el filtro de selección deja elegir.',
    'Chooses which kinds of boundary a click or a window of selection picks.':
        'Elige qué clases de contorno elige un clic o una ventana de selección.',
    'Deletes the boundaries selected (also the Delete key on the canvas); Undo brings them back.':
        'Borra los contornos seleccionados (también la tecla Supr en el lienzo); Deshacer los recupera.',
    'Moves the boundaries selected by (dx, dy), with what is at their vertices.':
        'Mueve los contornos seleccionados en (dx, dy), con lo que hay en sus vértices.',
    'Copies the boundaries selected, moved by (dx, dy); the copies are selected.':
        'Copia los contornos seleccionados, movidos en (dx, dy); quedan seleccionadas las copias.',
    'Turns the boundaries selected by an angle about a pivot (by default their centre).':
        'Gira los contornos seleccionados un ángulo alrededor de un pivote (por defecto, su centro).',
    'Scales the boundaries selected about a pivot; a boundary with arcs, by the same factor along x and y.':
        'Escala los contornos seleccionados respecto a un pivote; un contorno con arcos, con el mismo factor en x y en y.',
    'Turns the boundaries selected into another kind (external, excavation, material, stage, tension crack).':
        'Convierte los contornos seleccionados en otra clase (exterior, excavación, material, fase, grieta de tracción).',
    'The vertices of the boundary selected, in a table to edit, with Paste from a spreadsheet.':
        'Los vértices del contorno seleccionado, en una tabla que se edita, con Pegar desde una hoja de cálculo.',
    'Drag a window on the canvas: it fills the view (a click zooms in about the point).':
        'Arrastre una ventana en el lienzo: llena la vista (un clic acerca alrededor del punto).',
    'The left button moves the view until Esc or a right click (the middle button always does).':
        'El botón izquierdo mueve la vista hasta Esc o un clic derecho (el botón central siempre lo hace).',
    'Fits in the view the rectangle typed, in the units shown.':
        'Encaja en la vista el rectángulo escrito, en las unidades mostradas.',
    'Shows the stage before the one shown.':
        'Muestra la fase anterior a la mostrada.',
    'Shows the stage after the one shown.':
        'Muestra la fase siguiente a la mostrada.',
    'Two clicks: the distance between them, dx, dy and the angle from the x axis, on the status bar.':
        'Dos clics: la distancia entre ellos, dx, dy y el ángulo con el eje x, en la barra de estado.',
    'What the canvases of both windows draw (loads, conditions, supports, joints, water, field stress, numbers of the mesh), the size of the arrows of the loads, the decimals of the coordinates and the grey scale; kept on this machine.':
        'Lo que dibujan los lienzos de las dos ventanas (cargas, condiciones, sostenimiento, juntas, agua, tensión de campo, números de la malla), el tamaño de las flechas de las cargas, los decimales de las coordenadas y la escala de grises; se guarda en este equipo.',
    'Click where the text goes and type it: it is saved with the model and takes no part in the analysis.':
        'Pulse donde va el texto y escríbalo: se guarda con el modelo y no interviene en el análisis.',
    'Two clicks: an arrow from the first to the second.':
        'Dos clics: una flecha del primero al segundo.',
    'Two clicks: a line between them.':
        'Dos clics: una línea entre ellos.',
    'Two clicks: a line that says the distance between them, in the units shown.':
        'Dos clics: una línea que dice la distancia entre ellos, en las unidades mostradas.',
    'Click where the table of the properties of the materials goes; it follows the materials when they change.':
        'Pulse donde va la tabla de las propiedades de los materiales; sigue a los materiales cuando cambian.',
    'Click a text annotation to change its text.':
        'Pulse una anotación de texto para cambiar su texto.',
    'Click an annotation to delete it (also from its context menu).':
        'Pulse una anotación para borrarla (también desde su menú contextual).',
    'Draws the mesh of the stage shown at x + f u: each node moved by its displacement times the factor of the deformation scale; the copies of a node at a joint move apart.':
        'Dibuja la malla de la fase mostrada en x + f u: cada nudo movido por su desplazamiento por el factor de la escala de deformación; las copias de un nudo en una junta se separan.',
    'Draws the contours on the deformed shape, each element through its own displaced nodes.':
        'Dibuja los contornos sobre la deformada, cada elemento con sus propios nudos desplazados.',
    'The factor of the deformed shape: automatic (the largest displacement drawn as 5 % of the model) or the one typed; the legend says it.':
        'El factor de la deformada: automático (el mayor desplazamiento dibujado como el 5 % del modelo) o el escrito; la leyenda lo dice.',
    'Takes from the values of the stage shown those of another stage, before the quantity is worked out: the displacement in between, the change of stress; the legend and the queries say it.':
        'Resta a los valores de la fase mostrada los de otra fase, antes de calcular la magnitud: el desplazamiento entre las dos, el cambio de tensión; la leyenda y las consultas lo dicen.',
    'Every stage in a table: its name, its time in the unit of the project, consolidation and dynamic; insert before or after, and delete.':
        'Todas las fases en una tabla: su nombre, su tiempo en la unidad del proyecto, consolidación y dinámica; insertar antes o después, y borrar.',
    'Lists everything the model still needs before it can be calculated, with the menu where each thing is put right, and the warnings that do not stop it.':
        'Enumera todo lo que le falta al modelo para poder calcularse, con el menú donde se arregla cada cosa, y los avisos que no lo impiden.',
    'Moves the boundaries selected from a base point to another, clicked or typed.':
        'Mueve los contornos seleccionados de un punto base a otro, pinchados o escritos.',
    'Copies the boundaries selected from a base point to another, clicked or typed.':
        'Copia los contornos seleccionados de un punto base a otro, pinchados o escritos.',
    'Turns the boundaries selected about a pivot: type the angle, or click a point and the angle is that of the line to it.':
        'Gira los contornos seleccionados alrededor de un pivote: escriba el ángulo, o pinche un punto y el ángulo es el de la línea hasta él.',
    'Scales the boundaries selected about a pivot by the factor typed in the X, Y field.':
        'Escala los contornos seleccionados respecto a un pivote, con el factor escrito en el campo X, Y.',
    'While a restraint, a load, a condition or a liner is being placed: the next boundary clicked takes it on its whole length.':
        'Mientras se coloca una restricción, una carga, una condición o un revestimiento: el siguiente contorno pinchado lo recibe en toda su longitud.',
    'Draws the total head of the flow of the stage.':
        'Dibuja la altura total del flujo de la fase.',
    'The normal stress on the plane of a line picked, along it.':
        'La tensión normal al plano de una línea elegida, a lo largo de ella.',
    'The shear stress on the plane of a line picked, along it.':
        'La tensión tangencial en el plano de una línea elegida, a lo largo de ella.',
    'The settlement volume of the surface over the area of an excavation.':
        'El volumen de asiento de la superficie entre el área de una excavación.',
    'The statistics of the stresses and the jumps of the joints.':
        'La estadística de las tensiones y los saltos de las juntas.',
}
