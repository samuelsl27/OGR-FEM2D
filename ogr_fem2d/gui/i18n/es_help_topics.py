# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the pages of the calculations in the help (spec 032, D8;
``gui/help/topic_data.py``)."""

ES = {
    'Elastic materials, elements and mesh':
        'Materiales elásticos, elementos y malla',
    'Linear elastic materials, isotropic or anisotropic (transversely isotropic or orthotropic, at an angle of their own), with E growing with depth if wanted: below a datum, below the top of its layer, with the distance to the ground surface or by a table of elevations. The elements are triangles of three or six nodes and quadrilaterals of four or eight, in plane strain or axisymmetry.':
        'Materiales elásticos lineales, isótropos o anisótropos (transversalmente isótropos u ortótropos, con un ángulo propio), con E creciente con la profundidad si se quiere. Los elementos son triángulos de tres o seis nudos y cuadriláteros de cuatro u ocho, en deformación plana o en axisimetría.',
    'Stresses and strains are recovered at the nodes material by material (superconvergent patch recovery); displacements are the finite-element field.':
        'Las tensiones y las deformaciones se recuperan en los nudos material a material (recuperación superconvergente por parches); los desplazamientos son el campo de los elementos finitos.',
    'The element: triangles of six nodes, on a graded mesh with a quality bound of √2.':
        'El elemento: triángulos de seis nudos, en una malla gradual con un límite de calidad de √2.',
    'Where no condition says otherwise, the external boundary of a new model has its sides fixed in x, its base in x and y, and its surface free; with a constant field, which has no surface of the ground, it is fixed all round (External Default). It is drawn. A model saved before v0.0.213 keeps its own.':
        'Donde ninguna condición dice otra cosa, el contorno exterior de un modelo nuevo tiene los laterales fijos en x, la base en x e y, y la superficie libre; con un campo constante, que no tiene superficie del terreno, está fijo todo alrededor (Por defecto del externo). Se dibuja. Un modelo guardado antes de la v0.0.213 conserva el suyo.',
    'Plane strain, unless Project Settings says axisymmetry.':
        'Deformación plana, salvo que Ajustes del proyecto diga axisimetría.',
    'With E growing from almost nothing at the surface, the settlement depends on the mesh and the stresses may oscillate: where E changes more than ten times within one element, the program warns, and does not stop. The smallest E that is used goes with the result. Give the surface an E of its own, or refine the mesh there.':
        'Con una E que crece desde casi nada en la superficie, el asiento depende de la malla y las tensiones pueden oscilar: donde E cambia más de diez veces dentro de un elemento, el programa avisa, y no se detiene. La menor E que se usa va con el resultado. Dé a la superficie una E propia, o afine ahí la malla.',
    'Plastic laws: Mohr-Coulomb, Drucker-Prager and Hoek-Brown':
        'Leyes plásticas: Mohr-Coulomb, Drucker-Prager y Hoek-Brown',
    'Mohr-Coulomb with a tension cut-off and a brittle drop to residual values, Drucker-Prager matched to Mohr-Coulomb, and the generalized Hoek-Brown (by mb, s and a, or by GSI, mi and D), with a tension cut-off of its own if one is given. For an intact rock, Hoek and Martin (2014) fit it as σci/(8.62 + 0.7 mi); above mi = 25 it hardly matters. Each point returns to its surface implicitly, with its consistent tangent; the corners of the surfaces are treated as such.':
        'Mohr-Coulomb con límite de tracción y caída frágil a valores residuales, Drucker-Prager ajustado a Mohr-Coulomb y Hoek-Brown generalizado (por mb, s y a, o por GSI, mi y D), con su propio límite de tracción si se da uno. Para una roca intacta, Hoek y Martin (2014) lo ajustan como σci/(8.62 + 0.7 mi); con mi mayor que 25 apenas importa. Cada punto vuelve a su superficie de forma implícita, con su tangente consistente; las esquinas de las superficies se tratan como tales.',
    'Below the associated flow a stage that does not converge is solved again by a regularized path, with a viscous term relaxed with the load held; the result says which stages took it.':
        'Por debajo del flujo asociado, una fase que no converge se resuelve otra vez por un camino regularizado, con un término viscoso que se relaja con la carga mantenida; el resultado dice qué fases lo tomaron.',
    'The dilatancy ψ = 0; below the associated flow the result can depend on the steps and the mesh, and says so.':
        'La dilatancia ψ = 0; por debajo del flujo asociado el resultado puede depender de los escalones y de la malla, y lo dice.',
    'No tension cut-off unless one is given: Hoek-Brown then allows s σci/mb, more than an intact rock has if mi is below 25; Drucker-Prager matched to Mohr-Coulomb in plane strain.':
        'Sin límite de tracción salvo que se dé uno: Hoek-Brown permite entonces s σci/mb, más de lo que tiene una roca intacta si mi es menor de 25; Drucker-Prager ajustado a Mohr-Coulomb en deformación plana.',
    'The solution of a stage: tolerance 10⁻⁷, 50 iterations, 20 equal steps, 4 cuts, the line search and the regularized path on (Calculation Settings).':
        'La resolución de una fase: tolerancia 10⁻⁷, 50 iteraciones, 20 escalones iguales, 4 cortes, la búsqueda lineal y el camino regularizado activos (Ajustes del cálculo).',
    'Stages, excavation and loads':
        'Fases, excavación y cargas',
    'A model is solved stage by stage. In each stage a region can be excavated or filled, a support installed, a load applied or a displacement imposed; loads and imposed displacements are given in totals, and the program works out what changes from one stage to the next. The force of an excavation can be released by fractions (Excavation Relaxation).':
        'Un modelo se resuelve fase a fase. En cada fase se puede excavar o rellenar una región, instalar un sostenimiento, aplicar una carga o imponer un desplazamiento; las cargas y los desplazamientos impuestos se dan en totales, y el programa calcula lo que cambia de una fase a la siguiente. La fuerza de una excavación se puede liberar por fracciones (Relajación de la excavación).',
    'Each material starts with the field stress (its initial loading); an excavation releases all its force in its stage unless the relaxation says otherwise.':
        'Cada material empieza con la tensión de campo (su carga inicial); una excavación libera toda su fuerza en su fase salvo que la relajación diga otra cosa.',
    'The strength reduction (SSR)':
        'La reducción de resistencia (SSR)',
    'The factor of safety by strength reduction: the largest factor F with which the strengths c / F, tan φ / F and tan ψ / F still carry the stage. Each trial solves the stage again from the end of the stage before; a trial that does not converge is a failure. The search areas limit the elements that are reduced.':
        'El factor de seguridad por reducción de resistencia: el mayor factor F con el que las resistencias c / F, tan φ / F y tan ψ / F todavía sostienen la fase. Cada tanteo resuelve otra vez la fase desde el final de la anterior; un tanteo que no converge es una rotura. Las áreas de búsqueda limitan los elementos que se reducen.',
    'With the strength reduction come the seismic coefficients, the tension cracks with their water, the variation of the undrained strength with depth and the power curve of strength.':
        'Con la reducción de resistencia vienen los coeficientes sísmicos, las grietas de tracción con su agua, la variación de la resistencia sin drenaje con la profundidad y la curva potencial de resistencia.',
    'The search: up from 1 by steps of 0.5, then halving down to a tolerance of 0.01; the stage, the last one.':
        'La búsqueda: hacia arriba desde 1 en pasos de 0.5, y después partiendo por la mitad hasta una tolerancia de 0.01; la fase, la última.',
    'Every plastic material and every joint property is reduced unless its box says otherwise; an elastic material never is, and Hoek-Brown cannot be.':
        'Todo material plástico y toda propiedad de junta se reducen salvo que su casilla diga otra cosa; un material elástico nunca, y Hoek-Brown no puede.',
    'The trials use the calculation settings of the model; they change the factor.':
        'Los tanteos usan los ajustes del cálculo del modelo; cambian el factor.',
    'Water: pore pressures and seepage':
        'Agua: presiones intersticiales y filtración',
    'The pore pressure of each material comes from a water table or piezometric line, Ru, a constant, a grid, or the finite-element flow. The flow is steady or transient, saturated or unsaturated, in plane or in axisymmetry, with heads, pressures, fluxes, infiltration and seepage faces as conditions; the discharge is measured across sections.':
        'La presión intersticial de cada material sale de un nivel freático o línea piezométrica, Ru, una constante, una rejilla o el flujo por elementos finitos. El flujo es estacionario o transitorio, saturado o no saturado, en el plano o en axisimetría, con alturas, presiones, caudales, infiltración y caras de rezume como condiciones; el caudal se mide a través de secciones.',
    'Above the water the suction enters the effective stress through χ (Bishop), when the material says so.':
        'Por encima del agua la succión entra en la tensión efectiva a través de χ (Bishop), cuando el material lo dice.',
    'The unit weight of the water, 9.81 kN/m³; Hu = 1 for a material that gives none.':
        'El peso específico del agua, 9,81 kN/m³; Hu = 1 para un material que no da ninguno.',
    'The flow: tolerance 10⁻⁴, 200 iterations, relaxation 0.5, steady; a seepage face only where it is ticked.':
        'El flujo: tolerancia 10⁻⁴, 200 iteraciones, relajación 0,5, estacionario; cara de rezume solo donde se marca.',
    'The unsaturated law has no default: each material says its own.':
        'La ley no saturada no tiene valor por defecto: cada material dice la suya.',
    'Undrained behaviour and consolidation':
        'Comportamiento no drenado y consolidación',
    'A stage that is an instant builds up an excess pore pressure in the undrained materials with their volumetric strain; a consolidation stage couples the deformation of every material with a hydraulic property to the flow of its water through time.':
        'Una fase que es un instante genera un exceso de presión intersticial en los materiales no drenados con su deformación volumétrica; una fase de consolidación acopla la deformación de todo material con propiedad hidráulica con el flujo de su agua en el tiempo.',
    'The water is incompressible (1/M = 0) unless its bulk modulus is given; the times are those of Analysis > Stages.':
        'El agua es incompresible (1/M = 0) salvo que se dé su módulo; los tiempos son los de Análisis > Fases.',
    'Supports: liners, bolts, interfaces, piles and infinite boundaries':
        'Sostenimientos: revestimientos, bulones, interfaces, pilotes y contornos infinitos',
    'Liners are beams on the boundaries, elastic or plastic, with hinges; geosynthetics carry only tension. Bolts are end-anchored, fully bonded, with a shear interface, or tiebacks, and their bars cross the elements. A structural interface is a liner with its contact with the ground; a pile has its shaft and its tip. Infinite boundaries take the far field without a far model.':
        'Los revestimientos son vigas sobre los contornos, elásticas o plásticas, con rótulas; los geosintéticos solo trabajan a tracción. Los bulones van anclados en el extremo, adheridos en toda su longitud, con interfaz a cortante o como tirantes, y sus barras cruzan los elementos. Una interfaz estructural es un revestimiento con su contacto con el terreno; un pilote tiene su fuste y su punta. Los contornos infinitos toman el campo lejano sin un modelo lejano.',
    'A support is installed in the stage shown when it is drawn; a geosynthetic has no stiffness in compression.':
        'Un sostenimiento se instala en la fase mostrada cuando se dibuja; un geosintético no tiene rigidez a compresión.',
    'Joints, conforming or XFEM':
        'Juntas, conformes o XFEM',
    'A joint is an element of zero thickness between two faces: elastic, Mohr-Coulomb with tension and residual values, or Barton-Bandis. It follows the mesh (conforming) or cuts the elements (XFEM: a copy of each node whose support it splits, and the cut elements integrated by parts). Networks of parallel joints are generated over a region.':
        'Una junta es un elemento de espesor nulo entre dos caras: elástica, Mohr-Coulomb con tracción y valores residuales, o Barton-Bandis. Sigue la malla (conforme) o corta los elementos (XFEM: una copia de cada nudo cuyo soporte parte, y los elementos cortados integrados por partes). Las redes de juntas paralelas se generan sobre una región.',
    'A new joint property: kn = 10⁸ kPa/m, ks = 10⁷ kPa/m, φ = 35°, ψ = 0, no cohesion and no tension; Barton-Bandis with JRC 9, JCS 90 MPa and φr 28°.':
        'Una propiedad de junta nueva: kn = 10⁸ kPa/m, ks = 10⁷ kPa/m, φ = 35°, ψ = 0, sin cohesión ni tracción; Barton-Bandis con JRC 9, JCS 90 MPa y φr 28°.',
    'An open joint holds nothing, neither compression nor tension nor shear, and remembers its gap; when its faces touch again it has its whole strength back, cohesion included.':
        'Una junta abierta no lleva nada, ni compresión, ni tracción ni corte, y recuerda su hueco; cuando sus caras se vuelven a tocar tiene otra vez toda su resistencia, incluida la cohesión.',
    'With water in the stage a joint carries the pressure of the ground on its two sides (their mean where it differs) and works in effective stresses; beside ground coupled to its water it is impermeable and holds the mean excess of its two sides. XFEM joints work with the water, the flow, the consolidation, the dynamic analysis, the thermal strains and the infinite elements they do not reach: the cut elements keep the pressure, the weight and the mass of their parts.':
        'Con agua en la fase una junta lleva la presión del terreno a sus dos lados (su media donde difiere) y trabaja en tensiones efectivas; junto a terreno acoplado a su agua es impermeable y lleva la media del exceso de sus dos lados. Las juntas XFEM funcionan con el agua, el flujo, la consolidación, el análisis dinámico, las deformaciones térmicas y los elementos infinitos que no alcanzan: los elementos cortados conservan la presión, el peso y la masa de sus partes.',
    'The pressure inside a joint is that of the ground, always: there is no dry joint; its σn is effective.':
        'La presión dentro de una junta es siempre la del terreno: no hay junta seca; su σn es efectiva.',
    'A joint is conforming unless it says XFEM; an XFEM joint ends at the last side it crosses, goes through a corner of the mesh nearer than 3·10⁻⁴ of an element, and says its represented length.':
        'Una junta es conforme salvo que diga XFEM; una junta XFEM acaba en el último lado que cruza, pasa por una esquina de la malla que tenga a menos de 3·10⁻⁴ del elemento y dice su longitud representada.',
    'Advanced laws and the laboratory bench':
        'Leyes avanzadas y el banco de laboratorio',
    'Duncan-Chang (hyperbolic), modified Cam-Clay, the hardening-softening Mohr-Coulomb, the jointed rock (a matrix with up to three families of smeared planes), Hardening Soil and the anisotropic elasticity. In Duncan-Chang, φ may fall with the confining pressure; in Cam-Clay, G is constant, follows from ν, or grows with the yield surface. Analysis > Laboratory Test runs a test of homogeneous state on a point or a specimen, to see a law before using it.':
        'Duncan-Chang (hiperbólica), Cam-Clay modificado, el Mohr-Coulomb con endurecimiento y ablandamiento, la roca diaclasada (una matriz con hasta tres familias de planos difuminados), Hardening Soil y la elasticidad anisótropa. En Duncan-Chang, φ puede bajar con la presión de confinamiento; en Cam-Clay, G es constante, sale de ν o crece con la superficie de fluencia. Análisis > Ensayo de laboratorio hace un ensayo de estado homogéneo en un punto o en una probeta, para ver una ley antes de usarla.',
    'Duncan-Chang: the atmospheric pressure pa = 101.325 kPa. Cam-Clay: N at p′ = p_ref = 1 kPa. Hardening Soil: p_ref = 100 kPa. Each is written with its material.':
        'Duncan-Chang: la presión atmosférica pa = 101,325 kPa. Cam-Clay: N en p′ = p_ref = 1 kPa. Hardening Soil: p_ref = 100 kPa. Cada uno se escribe con su material.',
    'Where a law softens, the result depends on the mesh; Yielded Points marks those points.':
        'Donde una ley ablanda, el resultado depende de la malla; Puntos plastificados marca esos puntos.',
    'The probabilistic analysis':
        'El análisis probabilístico',
    'Random variables of materials, joints and the field stress, with their distributions and correlations, solved by point estimates, Monte Carlo, the Latin hypercube or a sensitivity sweep. Each sample is a copy of the model; the results are the mean, the standard deviation and the probability of yielding at every point, and, with the SSR, the factor of each sample and the probability of failure.':
        'Variables aleatorias de materiales, juntas y tensión de campo, con sus distribuciones y correlaciones, resueltas por estimas puntuales, Monte Carlo, hipercubo latino o un barrido de sensibilidad. Cada muestra es una copia del modelo; los resultados son la media, la desviación típica y la probabilidad de plastificación en cada punto y, con el SSR, el factor de cada muestra y la probabilidad de rotura.',
    'The Latin hypercube with 100 samples and seed 1: the same seed gives the same samples, whatever the number of processes.':
        'El hipercubo latino con 100 muestras y semilla 1: la misma semilla da las mismas muestras, con cualquier número de procesos.',
    'The dynamic analysis':
        'El análisis dinámico',
    "Stages solved through time by Newmark's method, with Rayleigh damping, consistent or lumped mass, dynamic loads scaled by functions of time, and absorbent, flexible-base, free-field or tied boundaries. The histories at the history points, their spectrum and the natural frequencies are results.":
        'Fases resueltas en el tiempo por el método de Newmark, con amortiguamiento de Rayleigh, masa consistente o concentrada, cargas dinámicas escaladas por funciones del tiempo y contornos absorbentes, de base flexible, de campo libre o atados. Las historias en los puntos de control, su espectro y las frecuencias naturales son resultados.',
    "Newmark's β = 0.25 and γ = 0.5 (the average acceleration, unconditionally stable); no damping; consistent mass; g = 9.81 m/s².":
        'β = 0,25 y γ = 0,5 de Newmark (la aceleración media, incondicionalmente estable); sin amortiguamiento; masa consistente; g = 9,81 m/s².',
    'Heat: conduction and thermal strain':
        'Calor: conducción y deformación térmica',
    'The temperature by conduction, steady or transient (the θ method), with an isotropic, anisotropic or tabulated conductivity, sources, temperatures, fluxes and convection by stage. Its change enters the stresses as a thermal strain, of the solids and of the beams.':
        'La temperatura por conducción, estacionaria o transitoria (el método θ), con conductividad isótropa, anisótropa o en tabla, fuentes, temperaturas, flujos y convección por fase. Su cambio entra en las tensiones como una deformación térmica, de los sólidos y de las vigas.',
    'θ = 1 (backward Euler) with a consistent capacity; the reference temperature of the thermal strain is that of the first stage.':
        'θ = 1 (Euler implícito) con capacidad consistente; la temperatura de referencia de la deformación térmica es la de la primera fase.',
    'Heat: the water that freezes':
        'Calor: el agua que se hiela',
    'The water that freezes: its unfrozen fraction (linear, exponential or a table), its latent heat in the enthalpy, solved by NCZ so that the energy is conserved whatever the step, the heat capacity by components, and the conductivity of Johansen or of Côté and Konrad, frozen and unfrozen.':
        'El agua que se hiela: su fracción no helada (lineal, exponencial o en tabla), su calor latente en la entalpía, resuelta por NCZ para que la energía se conserve sea cual sea el paso, la capacidad calorífica por componentes y la conductividad de Johansen o de Côté y Konrad, helada y sin helar.',
    'The liquidus at 0 °C and no residual fraction; the latent heat on; the constants of the water and of the ice of Tubini et al. (2021) and Côté and Konrad (2004); a transient with water needs θ = 1 and the lumped capacity.':
        'La líquidus a 0 °C y sin fracción residual; el calor latente activado; las constantes del agua y del hielo de Tubini et al. (2021) y de Côté y Konrad (2004); un transitorio con agua pide θ = 1 y la capacidad concentrada.',
    'Heat: the water that carries it':
        'Calor: el agua que lo lleva',
    'The heat the water carries: the Darcy velocity of the flow of every stage in the equation of the heat (forced convection), steady or transient, with water that freezes or without it; the heat it brings in the balance, and the cell Péclet number said where it passes 1.':
        'El calor que lleva el agua: la velocidad de Darcy del flujo de cada fase en la ecuación del calor (convección forzada), estacionario o transitorio, con agua que se hiela o sin ella; el calor que trae, en el balance, y el número de Péclet de celda, dicho donde pasa de 1.',
    'Off; ρ_w and c_w of the constants of the water; Galerkin without stabilization; with a transient flow, the velocity at the end of the stage.':
        'Desactivada; ρ_w y c_w de las constantes del agua; Galerkin sin estabilización; con un flujo transitorio, la velocidad del final de la fase.',
    'Heat: the special boundaries':
        'Calor: los contornos especiales',
    'A joint that insulates (perfect or through a conductance), a temperature given by a grid (the start of a transient, or the static temperature without heat transfer), the n-factors of a temperature, a convection whose h changes with the time, a thermosyphon that works by its rule, and the surface energy balance of a climate (the radiation, the sensible heat with the stability of the air and the evaporation).':
        'Una junta que aísla (perfecta o por una conductancia), una temperatura dada por una rejilla (el comienzo de un transitorio, o la temperatura estática sin transferencia de calor), los factores n de una temperatura, una convección cuyo h cambia con el tiempo, un termosifón que trabaja por su regla y el balance energético superficial de un clima (la radiación, el calor sensible con la estabilidad del aire y la evaporación).',
    'A joint does not insulate; the n-factors 1; bare soil (d = 0, z_H = z_m = 0.001 m), the Richardson number, the FAO-56 a_s = 0.25 and b_s = 0.50 and no evaporation; no default for the conductance, the rule of a thermosyphon, the emissivities, C_a, z_ref nor the method of a grid.':
        'Una junta no aísla; los factores n, 1; suelo desnudo (d = 0, z_H = z_m = 0.001 m), el número de Richardson, a_s = 0.25 y b_s = 0.50 del FAO-56 y sin evaporación; sin defecto la conductancia, la regla de un termosifón, las emisividades, C_a, z_ref ni el método de una rejilla.',
}
