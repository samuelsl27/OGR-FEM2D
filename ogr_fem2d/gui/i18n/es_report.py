# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the report and of what decides the result (spec 006, T33;
``model/report_messages.py``)."""

ES = {
    # words
    "yes": "sí",
    "no": "no",
    "closed": "cerrado",
    "open": "abierto",
    "points": "puntos",
    "nodes": "nudos",
    "solved": "resuelta",
    "not solved (it changes nothing)": "no resuelta (no cambia nada)",
    "plane_strain": "deformación plana",
    "axisymmetric": "axisimetría",
    "external": "externo",
    "excavation": "excavación",
    "material": "material",
    "stage": "fase",
    "outer": "exterior",
    "inner": "interior",
    "graded": "graduada",
    "uniform": "uniforme",
    "mapped": "mapeada",
    "sides fixed in x, base fixed in x and y, the rest free":
        "laterales fijos en x, base fija en x e y, el resto libre",
    "fixed in x and y all round: the field stress is constant, with no surface of the ground":
        "fijo en x e y todo alrededor: la tensión de campo es constante, sin superficie del terreno",
    "joint": "junta",
    "Joints": "Juntas",
    "Joint property {property}": "Propiedad de junta {property}",
    "{criterion}: kn {kn}, ks {ks} kPa/m; {strength}; reduced by the SSR {ssr}":
        "{criterion}: kn {kn}, ks {ks} kPa/m; {strength}; la reduce el SSR: {ssr}",
    "{joint}": "{joint}",
    "{property}, {vertices} vertices, ends {ends}; installed in {stages}, slipping in {slips}":
        "{property}, {vertices} vértices, extremos {ends}; instalada en {stages}, desliza en "
        "{slips}",
    "{stage}: {joint}": "{stage}: {joint}",
    "{joint}, XFEM": "{joint}, XFEM",
    "represented {represented} of {drawn} m; {cut} elements cut, {copies} nodes with copies; taken through {through} corners of the mesh nearer than {near} of an element; slivers joined {merged} (tau {tau}); Newton-Cotes at the ends of each stretch":
        "representada {represented} de {drawn} m; {cut} elementos cortados, {copies} nudos con "
        "copias; pasa por {through} esquinas de la malla a menos de {near} del elemento; astillas "
        "unidas {merged} (tau {tau}); Newton-Cotes en los extremos de cada tramo",
    "max sigma_n {sigma_n} (compression positive), max |tau| {tau}; {slipping} pairs slipping and {open} open of {points}":
        "σn máx. {sigma_n} (compresión positiva), |τ| máx. {tau}; {slipping} pares deslizando y "
        "{open} abiertos de {points}",
    "joints: integration": "juntas: integración",
    "Newton-Cotes, at the nodes": "Newton-Cotes, en los nudos",
    "every pair of nodes is a point of the law, with no oscillation of the traction along a stiff joint (Schellekens and de Borst 1993; spec 015, D2)":
        "cada par de nudos es un punto de la ley, sin oscilaciones de la tracción a lo largo de "
        "una junta rígida (Schellekens y de Borst 1993; spec 015, D2)",
    "joints: open in tension": "juntas: abiertas a tracción",
    "no traction, no shear and no stiffness; it remembers its gap, and when its faces touch again it has its whole strength, cohesion included":
        "sin tracción, sin corte y sin rigidez; recuerda su hueco y, cuando sus caras se vuelven a "
        "tocar, tiene toda su resistencia, incluida la cohesión",
    "it opens at the tension cut-off of Lourenço (1996); open, the contact with a gap of Cerfontaine et al. (2015), Eqs. 2, 5 and 6; with no factor of stiffness (spec 053)":
        "se abre en el corte a tracción de Lourenço (1996); abierta, el contacto con hueco de "
        "Cerfontaine y otros (2015), ecs. 2, 5 y 6; sin factor de rigidez (spec 053)",
    "infinite boundary: its sides and its pole":
        "contorno infinito: sus lados y su polo",
    "mapped elements with a 1/r decay (Zienkiewicz and Taylor 2000, §9.13), elastic; they hold what a fixed boundary would (spec 016, D1-D3)":
        "elementos mapeados con decaimiento 1/r (Zienkiewicz y Taylor 2000, §9.13), elásticos; sostienen lo que un contorno fijo (spec 016, D1-D3)",
    "structural interfaces: the state their joints enter with":
        "interfaces estructurales: el estado con que entran sus juntas",
    "with the traction of the ground; none where the liner faces an excavation (spec 016, D9)":
        "con la tracción del terreno; ninguna donde el revestimiento da a una excavación (spec 016, D9)",
    "{pile}: spacing S (m), perimeter (m), shaft factor perimeter / (2 S)":
        "{pile}: separación S (m), perímetro (m), factor del fuste perímetro / (2 S)",
    "the engine works per metre out of the plane: the section, the tip and the head force are divided by S, the shaft scaled (spec 016, D7)":
        "el motor trabaja por metro fuera del plano: la sección, la punta y la carga en cabeza se dividen por S, el fuste se escala (spec 016, D7)",
    "liner property {property}: geosynthetic J (kN/m), strength (kN/m)":
        "propiedad de revestimiento {property}: geosintético J (kN/m), resistencia (kN/m)",
    "no bending, tension only; J has no default: it moves the result (spec 016, D5; P22)":
        "sin flexión, solo a tracción; J no tiene valor por defecto: mueve el resultado (spec 016, D5; P22)",
    "joints: the state they enter with": "juntas: el estado con que entran",
    "in equilibrium with the ground (no initial jump)":
        "en equilibrio con el terreno (sin salto inicial)",
    "the traction is the mean of sigma . n of the elements of its two faces (spec 015, D5)":
        "la tracción es la media de σ·n de los elementos de sus dos caras (spec 015, D5)",
    "joints: the water inside them": "juntas: el agua dentro de ellas",
    "the pressure of the ground on their two sides (their mean where it differs); their tractions are effective":
        "la presión del terreno a sus dos lados (su media donde difiere); sus tracciones son efectivas",
    "one pressure, continuous across the joint, int B^T (t - p n) (de Borst 2017, Sec. 3.1, Eq. 48; spec 036, D2)":
        "una sola presión, continua a través de la junta, ∫Bᵀ(t − p n) (de Borst 2017, §3.1, ec. 48; spec 036, D2)",
    "joints beside ground coupled to its water": "juntas junto a terreno acoplado a su agua",
    "impermeable; they hold the mean excess of their two sides and their tractions are effective":
        "impermeables; llevan la media del exceso de sus dos lados y sus tracciones son efectivas",
    "t = t_d - p n (de Borst 2017, Eq. 31 and p. 13; spec 042, D26, and v0.0.218)":
        "t = t_d − p n (de Borst 2017, ec. 31 y pág. 13; spec 042, D26, y v0.0.218)",
    "joint property {property}: kn and ks (kPa/m)":
        "propiedad de junta {property}: kn y ks (kPa/m)",
    "{where}: spring, kx {kx}, ky {ky} (per metre); installed: {active}":
        "{where}: muelle, kx {kx}, ky {ky} (por metro); instalado: {active}",
    "the springs": "los muelles",
    "with no force when they are installed": "sin fuerza cuando se instalan",
    "their force is that of the displacement since then, and it is let go when they are taken out "
    "(spec 042, D14)":
        "su fuerza es la del desplazamiento desde entonces, y se libera al quitarlos (spec 042, D14)",
    "joint property {property}: largest closure (m)":
        "propiedad de junta {property}: cierre máximo (m)",
    "kn is the stiffness with no stress and grows as the joint closes (Bandis et al. 1983)":
        "kn es la rigidez sin tensión y crece al cerrarse la junta (Bandis et al. 1983)",
    "the defaults are those of the program of reference (spec 015, D9)":
        "los valores por defecto son los del programa de referencia (spec 015, D9)",
    "joint property {property}: phi_max (deg)": "propiedad de junta {property}: φmáx (°)",
    "arctan(tau / sigma_n) at most, as suggested by Barton and Choubey (1977) (spec 015, D6)":
        "arctan(τ/σn) como mucho, como proponen Barton y Choubey (1977) (spec 015, D6)",
    "joint property {property}: reduced by the SSR":
        "propiedad de junta {property}: la reduce el SSR",
    "marked by default, as the materials; the program of reference does not reduce the joints by default (spec 015, D11)":
        "marcada por defecto, como los materiales; el programa de referencia no reduce las "
        "juntas por defecto (spec 015, D11)",
    "{joint}: ends (first, last)": "{joint}: extremos (primero, último)",
    "closed: its two faces are one node there; open: they part (spec 015, D3)":
        "cerrado: sus dos caras son un nudo allí; abierto: se separan (spec 015, D3)",
    "a closed end on the external boundary holds the two faces together there, and carries load "
    "past the joint (spec 042, D5)":
        "un extremo cerrado en el contorno externo une allí las dos caras, y por él pasa carga sin "
        "cargar la junta (spec 042, D5)",
    "valid": "válidos",
    "stale": "obsoletos",
    "incomplete": "incompletos",
    "cancelled": "cancelados",
    "missing": "no hay",
    "damaged": "dañados",
    "not opened": "sin abrir",
    "none": "ninguno",
    "search": "búsqueda",
    "exclusion": "exclusión",
    # the sections
    "Project summary": "Resumen del proyecto",
    "Field stress": "Tensión de campo",
    "Boundaries": "Contornos",
    "Materials and assignments": "Materiales y asignaciones",
    "Conditions and loads": "Condiciones y cargas",
    "What decides the result (rule 12)": "Lo que decide el resultado (regla 12)",
    # the summary and the analysis
    "Title": "Título",
    "Author": "Autor",
    "Date": "Fecha",
    "Notes": "Notas",
    "Units shown": "Unidades mostradas",
    "Units kept": "Unidades guardadas",
    "m, kN, kPa, kN/m3 (the values do not change with the units shown)":
        "m, kN, kPa, kN/m3 (los valores no cambian con las unidades mostradas)",
    "Stages": "Fases",
    "Stage {n}": "Fase {n}",
    # the field stress
    "constant (compression positive)": "constante (compresión positiva)",
    "gravitational, the real ground surface: the column of each point, K and Kz of each material "
    "on the effective stress (spec 010, D6)":
        "gravitatorio, la superficie real del terreno: la columna de cada punto, K y Kz de cada "
        "material sobre la tensión efectiva (spec 010, D6)",
    "K {k}, Kz {kz}": "K {k}; Kz {kz}",
    "gravitational, horizontal strata (compression positive)":
        "gravitatoria, estratos horizontales (compresión positiva)",
    "Angle of sigma_1 from x": "Ángulo de sigma_1 desde x",
    "{value} deg": "{value}°",
    "Surface": "Superficie",
    "Stratum {n}": "Estrato {n}",
    "down to {bottom}, unit weight {gamma}, K {k}, Kz {kz}":
        "hasta {bottom}, peso específico {gamma}, K {k}, Kz {kz}",
    # the boundaries
    "{kind}, {closed}, {vertices} vertices, {arcs} arcs":
        "{kind}, {closed}, {vertices} vértices, {arcs} arcos",
    "{kind}, {closed}, {vertices} vertices, {arcs} arcs, divisions {divisions}":
        "{kind}, {closed}, {vertices} vértices, {arcs} arcos, divisiones {divisions}",
    "{boundary}: vertices": "{boundary}: vértices",
    # the materials
    "Materials": "Materiales",
    "E {E}, nu {nu}, unit weight {gamma}, initial loading {loading}":
        "E {E}, nu {nu}, peso específico {gamma}, carga inicial {loading}",
    "{material}: law": "{material}: ley",
    "{material}: residual values": "{material}: valores residuales",
    "Mohr-Coulomb: c {c}, phi {phi} deg, psi {psi} deg, tension cut-off {tension}":
        "Mohr-Coulomb: c {c}, phi {phi}°, psi {psi}°, límite de tracción {tension}",
    "c {c}, phi {phi} deg, tension cut-off {tension}":
        "c {c}, phi {phi}°, límite de tracción {tension}",
    "anisotropic elastic, transversely isotropic (plane of isotropy 1-3): E1 {e1}, E2 {e2}, "
    "nu12 {nu12}, nu13 {nu13}, G12 {g12}, angle of axis 1 from x {angle} deg":
        "elástico anisótropo, transversalmente isótropo (plano de isotropía 1-3): E1 {e1}, "
        "E2 {e2}, ν12 {nu12}, ν13 {nu13}, G12 {g12}, ángulo del eje 1 desde x {angle}°",
    "anisotropic elastic, orthotropic: E1 {e1}, E2 {e2}, E3 {e3}, nu12 {nu12}, nu13 {nu13}, "
    "nu23 {nu23}, G12 {g12}, angle of axis 1 from x {angle} deg":
        "elástico anisótropo, ortótropo: E1 {e1}, E2 {e2}, E3 {e3}, ν12 {nu12}, ν13 {nu13}, "
        "ν23 {nu23}, G12 {g12}, ángulo del eje 1 desde x {angle}°",
    "power curve: tau = a (sigma_n + d)^b with a {a}, b {b}, d {d}, dilatancy ratio {r}":
        "curva potencial: τ = a (σn + d)^b con a {a}, b {b}, d {d}, razón de dilatancia {r}",
    "Drucker-Prager: c {c}, phi {phi} deg, psi {psi} deg, match {fit}":
        "Drucker-Prager: c {c}, phi {phi}°, psi {psi}°, ajuste {fit}",
    "Hoek-Brown: sigma_ci {sigma_ci}, m_b {mb}, s {s}, a {a} and m_g {mg}, "
    "tension cut-off {tension}":
        "Hoek-Brown: sigma_ci {sigma_ci}, m_b {mb}, s {s}, a {a} y m_g {mg}, "
        "límite de tracción {tension}",
    "Hoek-Brown: sigma_ci {sigma_ci}, GSI {gsi}, m_i {mi}, D {d} and m_g {mg}, "
    "tension cut-off {tension}":
        "Hoek-Brown: sigma_ci {sigma_ci}, GSI {gsi}, m_i {mi}, D {d} y m_g {mg}, "
        "límite de tracción {tension}",
    "m_b {mb}, s {s} and a {a}": "m_b {mb}, s {s} y a {a}",
    "a GSI of {gsi}": "un GSI de {gsi}",
    "Region at {point}": "Región en {point}",
    "Region at {point}: material by stage": "Región en {point}: material por fase",
    "Region at {point}: excavation force released":
        "Región en {point}: fuerza de excavación liberada",
    "{stages}": "{stages}",
    "{material}; excavated: {stages}": "{material}; excavada: {stages}",
    "{stage}: {value}": "{stage}: {value}",
    # the conditions and the loads
    "Default of the external boundary": "Por defecto del contorno externo",
    "Condition {n}": "Condición {n}",
    "Condition {n} ({name})": "Condición {n} ({name})",
    "Load {n}": "Carga {n}",
    "Load {n} ({name})": "Carga {n} ({name})",
    "vertex {point}": "vértice {point}",
    "all of {boundary}": "todo {boundary}",
    "{boundary} from {start} to {end}": "{boundary} de {start} a {end}",
    "{where}: imposed ux {ux}, uy {uy}; factors: {factors}":
        "{where}: impuesto ux {ux}, uy {uy}; factores: {factors}",
    "{where}: {kind}; active: {active}": "{where}: {kind}; activa: {active}",
    "{where}: distributed {orientation}, from {start} to {end}; factors: {factors}":
        "{where}: repartida {orientation}, de {start} a {end}; factores: {factors}",
    "{where}: distributed {orientation}, from {start} to {end}, angle {angle} deg; "
    "factors: {factors}":
        "{where}: repartida {orientation}, de {start} a {end}, ángulo {angle}°; "
        "factores: {factors}",
    "{where}: point {orientation}, {force} (per metre out of plane); factors: {factors}":
        "{where}: puntual {orientation}, {force} (por metro fuera del plano); factores: "
        "{factors}",
    "{where}: point {orientation}, {force} (per metre out of plane), angle {angle} deg; "
    "factors: {factors}":
        "{where}: puntual {orientation}, {force} (por metro fuera del plano), ángulo {angle}°; "
        "factores: {factors}",
    # the mesh
    "none: Mesh > Mesh": "ninguna: Malla > Mallar",
    "State": "Estado",
    "of another geometry or other settings: mesh again before calculating":
        "de otra geometría o de otros ajustes: vuelve a mallar antes de calcular",
    "Kind": "Tipo",
    "Nodes per element": "Nudos por elemento",
    "Integration": "Integración",
    "Gauss 2 x 2": "Gauss 2 × 2",
    "Gauss 2 x 2, reduced": "Gauss 2 × 2, reducida",
    "Gauss 3 x 3, complete": "Gauss 3 × 3, completa",
    "Divisions of each segment (mapped mesh)": "Divisiones de cada segmento (malla mapeada)",
    "Size (mapped mesh)": "Tamaño (malla mapeada)",
    "Nodes": "Nudos",
    "Elements": "Elementos",
    "Bound B": "Cota B",
    "{b}, guarantees angles above {angle} deg": "{b}, garantiza ángulos mayores de {angle}°",
    "Smallest angle": "Ángulo menor",
    "Largest angle": "Ángulo mayor",
    "Nodes on the excavations (or on the external, without any)":
        "Nudos en las excavaciones (o en el externo, si no hay)",
    "Added on {segment}": "Añadidos en {segment}",
    "Arcs": "Arcos",
    "Nodes on the axis": "Nudos en el eje",
    "{n}: u_r = 0 there, set by the engine (spec 002, D1 bis)":
        "{n}: allí u_r = 0, lo pone el motor (spec 002, D1 bis)",
    "Warning": "Aviso",
    # what decides the result
    "{value} ({why})": "{value} ({why})",
    # the results
    "{state}": "{state}",
    "{state}: {message}": "{state}: {message}",
    "Written by": "Escritos por",
    "Engine": "Motor",
    "Kept as": "Guardados en",
    "Stage {stage}": "Fase {stage}",
    "Stage {stage} ({name})": "Fase {stage} ({name})",
    "{solved}; greatest displacement {u} at node {node}":
        "{solved}; mayor desplazamiento {u} en el nudo {node}",
    "{stage}: {quantity} at the {at}": "{stage}: {quantity} en los {at}",
    "max {max} at {max_at}, min {min} at {min_at}":
        "máx. {max} en {max_at}, mín. {min} en {min_at}",
    "{stage}: reactions": "{stage}: reacciones",
    "({rx}, {ry}) per metre out of plane": "({rx}, {ry}) por metro fuera del plano",
    "{stage}: reactions on {boundary}": "{stage}: reacciones en {boundary}",
    "{stage}: yielded points": "{stage}: puntos plastificados",
    "{yielded} of {total} ({shear} by shear, {tension} by tension); at their residual strength, "
    "yielding or not: {residual}":
        "{yielded} de {total} ({shear} por corte, {tension} por tracción); en su resistencia "
        "residual, plastifiquen o no: {residual}",
    "{stage}: strength factor at the points": "{stage}: factor de resistencia en los puntos",
    "least {least} at {at}; with no number (in tension or hydrostatic): {none}":
        "el menor, {least} en {at}; sin número (en tracción o hidrostáticos): {none}",
    "no results: calculate the model": "no hay resultados: calcula el modelo",
    "the model changed after the calculation": "el modelo cambió después del cálculo",
    # what decides the result: what, and why
    "units": "unidades",
    "m, kN, kPa, kN/m3": "m, kN, kPa, kN/m3",
    "the model stores and the engine receives kPa (D5); {units} is only what is shown":
        "el modelo guarda y el motor recibe kPa (D5); {units} es solo lo que se muestra",
    "analysis": "análisis",
    "plane strain or axisymmetry": "deformación plana o axisimetría",
    "default_restraint": "restricción por defecto",
    "the external boundary where no condition says otherwise (D16)":
        "el contorno externo donde ninguna condición dice otra cosa (D16)",
    "{condition}: the component not imposed": "{condition}: la componente no impuesta",
    "u{component} stays fixed": "u{component} sigue fija",
    "the default of the external boundary holds it: what is not imposed is not freed (spec 042, "
    "D4)":
        "la fija la restricción por defecto del externo: lo que no se impone no se libera (spec "
        "042, D4)",
    "material {material}: initial_loading": "material {material}: carga inicial",
    "material {material}: law": "material {material}: ley",
    "after {source}": "según {source}",
    "material {material}: tension cut-off": "material {material}: límite de tracción",
    "none: the Mohr-Coulomb of de Souza Neto et al. (2008) and of OGR Slip2D (spec 008, D4)":
        "ninguno: el Mohr-Coulomb de de Souza Neto et al. (2008) y de OGR Slip2D (spec 008, D4)",
    "Clausen (2007), Eq. (5.25), sigma_1 <= sigma_t (spec 008, D3)":
        "Clausen (2007), ec. (5.25), sigma_1 <= sigma_t (spec 008, D3)",
    "material {material}: residual values": "material {material}: valores residuales",
    "the brittle drop when a point reaches its peak surface, by shear or by tension: with it the result depends on the mesh (spec 008, D5 and D5 bis)":
        "la caída frágil cuando un punto llega a su superficie de pico, por corte o por tracción: "
        "con ella el resultado depende de la malla (spec 008, D5 y D5 bis)",
    "material {material}: dilatancy": "material {material}: dilatancia",
    "below the associated flow: the result can depend on the steps and on the mesh, and a stage may not converge; one that does not is solved again by the regularized path (spec 007, RF-8; spec 008, RF-13; spec 011)":
        "por debajo del flujo asociado: el resultado puede depender de los escalones y de la "
        "malla, y una fase puede no converger; la que no converge se resuelve otra vez por el "
        "camino regularizado (spec 007, RF-8; spec 008, RF-13; spec 011)",
    "below the associated flow: the result can depend on the steps and on the mesh, and a stage may not converge; Hoek-Brown has no regularized path (spec 008, RF-13; spec 011, D15)":
        "por debajo del flujo asociado: el resultado puede depender de los escalones y de la "
        "malla, y una fase puede no converger; Hoek-Brown no tiene camino regularizado (spec 008, "
        "RF-13; spec 011, D15)",
    "associated flow": "flujo asociado",
    "material {material}: Drucker-Prager match": "material {material}: ajuste de Drucker-Prager",
    "de Souza Neto et al. (2008), Eqs. (6.122)-(6.124): eta = {eta}, xi = {xi}, eta_bar = {eta_bar} (spec 008, D7)":
        "de Souza Neto et al. (2008), ecs. (6.122)-(6.124): eta = {eta}, xi = {xi}, "
        "eta_bar = {eta_bar} (spec 008, D7)",
    "material {material}: Hoek-Brown m_b, s, a": "material {material}: m_b, s, a de Hoek-Brown",
    "from GSI, m_i and D by Hoek, Carranza-Torres and Corkum (2002), Eqs. (3)-(5)":
        "de GSI, m_i y D por Hoek, Carranza-Torres y Corkum (2002), ecs. (3)-(5)",
    "given": "dados",
    "what its elements start with (D11)": "con lo que empiezan sus elementos (D11)",
    "mesh: kind": "malla: tipo",
    "mesh: nodes_per_element": "malla: nudos por elemento",
    "mesh: integration of the 8-noded quadrilaterals":
        "malla: integración de los cuadriláteros de 8 nudos",
    "the rule of their stiffness and of their law: the reduced one has a mode "
    "without energy when an element is alone (spec 021, D3; spec 038, D15)":
        "la regla de su rigidez y de su ley: la reducida tiene un modo sin energía "
        "cuando un elemento está solo (spec 021, D3; spec 038, D15)",
    "mesh: quality_bound": "malla: cota de calidad",
    "mesh: boundary_nodes": "malla: nudos del contorno",
    "mesh: max_size": "malla: tamaño máximo",
    "mesh: size": "malla: tamaño",
    "mesh: elements": "malla: elementos",
    "mesh: windows": "malla: ventanas",
    "spec 003": "spec 003",
    "B; with sqrt 2 no angle below 20.7 degrees (Shewchuk 2002a)":
        "B; con raíz de 2 ningún ángulo menor de 20,7 grados (Shewchuk 2002a)",
    "graded mesh (spec 003, D5)": "malla graduada (spec 003, D5)",
    "graded mesh": "malla graduada",
    "uniform mesh": "malla uniforme",
    "size bounds (spec 003, D9)": "límites de tamaño (spec 003, D9)",
    "{stage}: solution": "{stage}: resolución",
    "increments: {increments}; cut: {cuts}; most iterations in one increment: "
    "{iterations}; tolerance: {tolerance}":
        "incrementos: {increments}; partidos: {cuts}; máximo de iteraciones en un incremento: "
        "{iterations}; tolerancia: {tolerance}",
    "increments: {increments}; cut: {cuts}; most iterations in one increment: "
    "{iterations}; tolerance: {tolerance}; converged at the rounding floor and not "
    "within the tolerance: {floor}":
        "incrementos: {increments}; partidos: {cuts}; máximo de iteraciones en un incremento: "
        "{iterations}; tolerancia: {tolerance}; convergidos por el suelo de redondeo y no por "
        "la tolerancia: {floor}",
    "steps: {steps}; cuts: {cuts}; tolerance: {tolerance} (the version that wrote these "
    "results did not keep the increments)":
        "escalones: {steps}; particiones: {cuts}; tolerancia: {tolerance} (la versión que "
        "escribió estos resultados no guardaba los incrementos)",
    "{stage}: not converged": "{stage}: no convergida",
    "load factor reached: {reached}; smallest increment tried: {smallest}; increments "
    "converged: {increments}; cut: {cuts}":
        "factor de carga alcanzado: {reached}; menor incremento probado: {smallest}; "
        "incrementos convergidos: {increments}; partidos: {cuts}",
    "solver: steps": "resolución: escalones",
    "one: the model is elastic, and in elasticity the steps do not move the number "
    "(spec 007, T7)":
        "uno: el modelo es elástico, y en elasticidad los escalones no mueven el número "
        "(spec 007, T7)",
    "solver: tolerance": "resolución: tolerancia",
    "solver: max_iterations": "resolución: iteraciones máximas",
    "solver: max_cuts": "resolución: cortes máximos",
    "the program's default (spec 007, T7 study)":
        "el defecto del programa (spec 007, estudio de la T7)",
    "set by the user": "dado por el usuario",
    "solver: steps mode": "resolución: modo de los escalones",
    "solver: line search": "resolución: búsqueda lineal",
    "{said}; why: {cause}": "{said}; motivo: {cause}",
    "{said}; at ({x}, {y})": "{said}; en ({x}, {y})",
    "the iterations allowed were used up": "se agotaron las iteraciones permitidas",
    "a point could not be updated": "un punto no se pudo actualizar",
    "the tangent stiffness was singular": "la rigidez tangente era singular",
    "the line search failed": "falló la búsqueda lineal",
    "the regularized path did not converge": "el camino regularizado no convergió",
    "The factor and the iterations allowed": "El factor y las iteraciones permitidas",
    "the trial that closes the interval, F = {factor}, used up the {cap} iterations allowed "
    "per increment: the factor may be limited by them and not by the failure":
        "la prueba que cierra el intervalo, F = {factor}, agotó las {cap} iteraciones "
        "permitidas por incremento: el factor puede estar limitado por ellas y no por la rotura",
    "A failure at one element": "Una rotura en un solo elemento",
    "every trial that does not converge stops at the same element, {element}, at ({x}, {y}): "
    "the factor may be that of a local failure and not of a mechanism":
        "todas las pruebas que no convergen se paran en el mismo elemento, el {element}, en "
        "({x}, {y}): el factor puede ser el de una rotura local y no el de un mecanismo",
    "The materials change in this stage": "Los materiales cambian en esta fase",
    "{elements} elements have another material than in the stage before, where the trials "
    "start: the factor measures that change too":
        "{elements} elementos tienen otro material que en la fase anterior, de la que parten "
        "las pruebas: el factor mide también ese cambio",
    "The surface of the ground is fixed": "La superficie del terreno está fija",
    "from {start} to {end}, held in {held}: the ground cannot move there, and the factor is that "
    "of a ground so held, not of a free surface":
        "de {start} a {end}, fija en {held}: el terreno no puede moverse ahí, y el factor es el de "
        "un terreno sujeto, no el de una superficie libre",
    "{said}; by the regularized path": "{said}; por el camino regularizado",
    "{said}; nor by the regularized path": "{said}; tampoco por el camino regularizado",
    "Trials by the regularized path": "Pruebas por el camino regularizado",
    "{n} of {trials} (spec 011: a trial that does not converge with psi < phi is tried again "
    "by it)":
        "{n} de {trials} (spec 011: una prueba que no converge con psi < phi se intenta otra "
        "vez por él)",
    "{stage}: apex without dilatancy": "{stage}: vértice sin dilatancia",
    "{points} points in tension at the Mohr-Coulomb apex with psi = 0: they expand although their dilatancy is zero":
        "{points} puntos en tracción en el vértice de Mohr-Coulomb con psi = 0: aumentan de "
        "volumen aunque su dilatancia es cero",
    "{stage}: regularized path": "{stage}: camino regularizado",
    "by the regularized path (spec 011): the normal path stopped at {normal} of the stage; kappa {kappa}, viscous term {viscosities}; {load} iterations of the viscous loading and {relaxations} relaxations with the load held; overstress before the projection {overstress}, residual of the closing {closing}":
        "por el camino regularizado (spec 011): el camino normal se paró en {normal} de la "
        "fase; kappa {kappa}, término viscoso {viscosities}; {load} iteraciones de la carga "
        "viscosa y {relaxations} relajaciones con la carga quieta; sobretensión antes de "
        "proyectar {overstress}, residuo del cierre {closing}",
    "by the regularized path, forced (spec 011): kappa {kappa}, viscous term {viscosities}; {load} iterations of the viscous loading and {relaxations} relaxations with the load held; overstress before the projection {overstress}, residual of the closing {closing}":
        "por el camino regularizado, forzado (spec 011): kappa {kappa}, término viscoso "
        "{viscosities}; {load} iteraciones de la carga viscosa y {relaxations} relajaciones "
        "con la carga quieta; sobretensión antes de proyectar {overstress}, residuo del cierre "
        "{closing}",
    "{stage}: the regularized path": "{stage}: el camino regularizado",
    "solver: regularized path (psi < phi)": "resolución: camino regularizado (psi < phi)",
    "a stage with a material of psi < phi that does not converge is solved again with a viscous term in the return of that material (Hageman et al. 2021; Duretz et al. 2019), relaxed with the load held (Griffiths and Lane 1999) and closed with the laws without it (spec 011)":
        "una fase con un material de psi < phi que no converge se resuelve otra vez con un "
        "término viscoso en el retorno de ese material (Hageman et al. 2021; Duretz et al. 2019), "
        "se relaja con la carga quieta (Griffiths y Lane 1999) y se cierra con las leyes sin él "
        "(spec 011)",
    "solver: regularized path, kappa": "resolución: camino regularizado, kappa",
    "the program's default, from the study of spec 011 (G3): eta_bar = kappa 4 h_c, Vermeer and de Borst (1984), Eq. 8.7":
        "el defecto del programa, del estudio de la spec 011 (G3): eta_bar = kappa 4 h_c, "
        "Vermeer y de Borst (1984), ec. 8.7",
    "solver: regularized path, relaxations allowed":
        "resolución: camino regularizado, relajaciones permitidas",
    "the program's default: the iteration ceiling of Griffiths and Lane (1999), p. 391 (spec 011, G3)":
        "el defecto del programa: el tope de iteraciones de Griffiths y Lane (1999), pág. 391 "
        "(spec 011, G3)",
    "Crisfield (1991), 9.2, with the values of his examples: tolerance {tolerance}, "
    "amplification {amplification}, step length from {smallest} to {largest}, {searches} "
    "searches":
        "Crisfield (1991), 9.2, con los valores de sus ejemplos: tolerancia {tolerance}, "
        "amplificación {amplification}, longitud de paso de {smallest} a {largest}, {searches} "
        "búsquedas",
    "point loads": "cargas puntuales",
    "the force of the whole ring": "la fuerza de todo el anillo",
    "the engine's convention in axisymmetry (spec 002, D2)":
        "el convenio del motor en axisimetría (spec 002, D2)",
    # the strength reduction (spec 009, T13: the report)
    "Strength reduction (SSR)": "Reducción de resistencia (SSR)",
    "not calculated: calculate the model": "sin calcular: calcula el modelo",
    "Stage of the SSR": "Fase del SSR",
    "Critical factor": "Factor crítico",
    "F = {factor}, in [{lower}, {upper}]": "F = {factor}, en [{lower}, {upper}]",
    "none: no trial converged": "ninguno: no convergió ninguna prueba",
    "Why the search stopped": "Por qué paró la búsqueda",
    "found: the largest factor that converges, the interval within the tolerance":
        "encontrado: el mayor factor que converge, con el intervalo dentro de la tolerancia",
    "every trial converged up to the largest factor: F is a lower bound":
        "todas las pruebas convergieron hasta el factor máximo: F es una cota inferior",
    "no trial converged down to the smallest factor: there is no factor":
        "ninguna prueba convergió hasta el factor mínimo: no hay factor",
    "the trials allowed were used up: F is the interval reached":
        "se agotaron las pruebas permitidas: F es el intervalo alcanzado",
    "stopped before the end: there is no factor": "parado antes del final: no hay factor",
    "Trials": "Pruebas",
    "{trials} in the table; {computed} computed in {batches} batches, in {workers} processes":
        "{trials} en la tabla; {computed} calculadas en {batches} tandas, en {workers} procesos",
    "Elements": "Elementos",
    "with their strength reduced, those of the joints included: {reduced}; elastic in the "
    "trials (areas): {elastic}":
        "con la resistencia reducida, contando los de las juntas: {reduced}; elásticos en las pruebas "
        "(áreas): {elastic}",
    "Trial {trial}: F = {factor}": "Prueba {trial}: F = {factor}",
    "converged; greatest displacement during the trial {u}; iterations {iterations}":
        "convergió; mayor desplazamiento durante la prueba {u}; iteraciones {iterations}",
    "converged without solving anything (the stage changes nothing)":
        "convergió sin resolver nada (la fase no cambia nada)",
    "not converged: load factor reached {reached}; smallest increment tried {smallest}; "
    "iterations {iterations}":
        "no convergió: factor de carga alcanzado {reached}; menor incremento probado "
        "{smallest}; iteraciones {iterations}",
    # the strength reduction (spec 009, T9)
    "the default of the core": "el defecto del núcleo",
    "water: unit weight of the water": "agua: peso específico del agua",
    "water: Hu of a material that gives none": "agua: Hu de un material que no da la suya",
    "water: automatic Hu for every material": "agua: Hu automática para todos los materiales",
    "cos^2 of the slope of the surface: seepage parallel to it (Duncan, Wright and Brandon 2014, "
    "Eq. 7.15)":
        "cos² de la pendiente de la superficie: filtración paralela a ella (Duncan, Wright y "
        "Brandon 2014, ec. 7.15)",
    "water: suction": "agua: succión",
    "cut to 0": "cortada a 0",
    "u >= 0 without the unsaturated effective stress (spec 010, D10)":
        "u ≥ 0 sin la tensión efectiva no saturada (spec 010, D10)",
    "water: grid of pressures ({kind}, {points} points)":
        "agua: rejilla de presiones ({kind}, {points} puntos)",
    "the interpolator of the core: tps reproduces a plane, idw is the inverse distance (spec 010, "
    "D9)":
        "el interpolador del núcleo: tps reproduce un plano, idw es el inverso de la distancia "
        "(spec 010, D9)",
    "material {material}: pore pressure": "material {material}: presión intersticial",
    "the method of the core, with the meaning of OGR Slip2D (spec 010, D3)":
        "el método del núcleo, con el significado de OGR Slip2D (spec 010, D3)",
    "material {material}: water surface by stage": "material {material}: superficie de agua por fase",
    "named by the model, none by default (spec 010, D11)":
        "la que nombra el modelo, ninguna por defecto (spec 010, D11)",
    "material {material}: Hu": "material {material}: la Hu",
    "automatic": "automática",
    "u = gamma_w Hu h, h the vertical distance to the surface":
        "u = γw Hu h, h la distancia vertical a la superficie",
    "material {material}: saturated unit weight": "material {material}: peso específico saturado",
    "regions that enter a stage": "regiones que entran en una fase",
    "unstressed; the displacement of their new nodes, after their placement":
        "sin tensión; el desplazamiento de sus nudos nuevos, desde su colocación",
    "a stress in a new element would be a load with no cause (Zienkiewicz and Taylor "
    "2000, Eq. 2.13b; spec 012, D2)":
        "una tensión en un elemento nuevo sería una carga sin causa (Zienkiewicz y Taylor "
        "2000, ec. 2.13b; spec 012, D2)",
    "region at {point}: material by stage": "región en {point}: material por fase",
    "on a change, the stresses stay, the state variables go back to nought and the "
    "points are returned to the new surface (spec 012, D3)":
        "al cambiar, la tensión se queda, las variables internas vuelven a cero y los puntos "
        "se devuelven a la superficie nueva (spec 012, D3)",
    "region at {point}: excavation force released by stage":
        "región en {point}: fuerza de excavación liberada por fase",
    "the rest is held on its boundary: the wall pressure brought down from the initial "
    "one (Alcoverro 2009; spec 012, D1)":
        "el resto queda retenido en su contorno: la presión de la pared baja desde la "
        "inicial (Alcoverro 2009; spec 012, D1)",
    "below the water table of the stage, only if the material asks (spec 010, D5)":
        "bajo el nivel freático de la fase, solo si el material lo pide (spec 010, D5)",
    "SSR: stage": "SSR: fase",
    "Flow": "Flujo",
    "Flow condition {condition}": "Condición del flujo {condition}",
    "{kind} on {where}; values {values}; stages {stages}; seepage face {face}":
        "{kind} en {where}; valores {values}; fases {stages}; cara de rezume {face}",
    "{stage}: flow": "{stage}: flujo",
    "converged {converged} in {iterations} passes (solved in stage {solved_in}); in "
    "{inflow}, out {outflow}, imbalance {imbalance} m3/s per metre; {face} nodes of the "
    "seepage face held at P = 0; {cut} points with suction cut; conditions ignored: "
    "{ignored}; total heads over the ground where no water table ponds: {ponding}":
        "converge {converged} en {iterations} pasadas (resuelto en la fase {solved_in}); entra "
        "{inflow}, sale {outflow}, desequilibrio {imbalance} m³/s por metro; {face} nudos de la "
        "cara de rezume sujetos a P = 0; {cut} puntos con la succión cortada; condiciones "
        "ignoradas: {ignored}; alturas totales sobre el terreno donde ningún nivel freático "
        "embalsa: {ponding}",
    "{stage}: the flow says": "{stage}: el flujo dice",
    "{stage}: the transient": "{stage}: el transitorio",
    "time {time} s ({span} s in the stage), {steps} time steps of {dt} s; water stored "
    "{stored} m3 per metre, {change} in the stage":
        "tiempo {time} s ({span} s en la fase), {steps} pasos de {dt} s; agua almacenada "
        "{stored} m³ por metro, {change} en la fase",
    "{stage}: points whose suction a chi takes": "{stage}: puntos cuya succión toma un χ",
    "{stage}: flux across the section {section} (m3/s per metre, positive to its left)":
        "{stage}: caudal por la sección {section} (m³/s por metro, positivo a su izquierda)",
    "flow: tolerance on the change of the heads (m)":
        "flujo: tolerancia en el cambio de las alturas (m)",
    "flow: passes of the Picard loop": "flujo: pasadas del bucle de Picard",
    "flow: relaxation of the Picard loop": "flujo: relajación del bucle de Picard",
    "flow: switches of a node of a seepage face":
        "flujo: conmutaciones de un nudo de una cara de rezume",
    "the core's, max(25, ceil(10/w))": "el del núcleo, máx(25, ⌈10/w⌉)",
    "flow: a boundary without a flow condition": "flujo: un contorno sin condición del flujo",
    "impermeable": "impermeable",
    "no flow across it (spec 017, D5)": "sin flujo a través de él (spec 017, D5)",
    "flow: flows and discharges in axisymmetry": "flujo: caudales en axisimetría",
    "of the whole ring": "del anillo entero",
    "the convention of the point loads (spec 002, D2); the core's are per radian, times "
    "2 pi (spec 017, D2)":
        "el convenio de las cargas puntuales (spec 002, D2); los del núcleo son por radián, por "
        "2π (spec 017, D2)",
    "flow condition {condition}: seepage face on its flux":
        "condición del flujo {condition}: cara de rezume sobre su caudal",
    "marked, the head of its nodes may not rise above their elevation, and the flux is "
    "lost where it would; unmarked by default (spec 017, D3)":
        "marcada, la altura de sus nudos no puede pasar de su cota, y el caudal se pierde "
        "donde pasaría; desmarcada por defecto (spec 017, D3)",
    "material {material}: Ks (m/s), K2/K1, angle of K1":
        "material {material}: Ks (m/s), K2/K1, ángulo de K1",
    "given by the user, no default (spec 017, D8)":
        "dada por el usuario, sin valor por defecto (spec 017, D8)",
    "material {material}: permeability function k(psi)":
        "material {material}: función de permeabilidad k(ψ)",
    "the core's default: above the free surface the soil conducts with Ks "
    "(spec 017, D4)":
        "la del núcleo por defecto: sobre la superficie libre el suelo conduce con Ks "
        "(spec 017, D4)",
    "the core's function, with the floor kr_min = {kr_min}":
        "la función del núcleo, con el suelo kr_min = {kr_min}",
    "flow: transient": "flujo: transitorio",
    "each stage evolves over its time from the head at the end of the stage before, "
    "backward Euler (the core's; spec 018, D2)":
        "cada fase evoluciona en su tiempo desde la altura al final de la anterior, Euler "
        "implícito (el del núcleo; spec 018, D2)",
    "each stage, the steady flow of its conditions (spec 017, D7)":
        "cada fase, el flujo estacionario de sus condiciones (spec 017, D7)",
    "flow: the field the transient starts from": "flujo: el campo del que parte el transitorio",
    "the steady flow of the conditions of the first stage":
        "el flujo estacionario de las condiciones de la primera fase",
    "a pressure head of {head} m in the whole flow":
        "una altura de presión de {head} m en todo el flujo",
    "the core's by default (spec 018, D5)": "el del núcleo por defecto (spec 018, D5)",
    'Consolidation':
        'Consolidación',
    '{stage}: consolidation and time (s)':
        '{stage}: consolidación y tiempo (s)',
    '{consolidation}; time {time}':
        '{consolidation}; tiempo {time}',
    '{stage}: the coupling':
        '{stage}: el acoplamiento',
    'lasted {duration} s, theta {theta}, {coupled} elements coupled, largest excess {excess}':
        'duró {duration} s, θ {theta}, {coupled} elementos acoplados, mayor exceso {excess}',
    "seismic: kh, kv of each stage": "sismo: kh, kv de cada fase",
    "x to the right and y up; gamma (kh, kv - 1) on the weight of the ground, not on the "
    "loads, the ponded water or the supports (spec 020, D5, D6)":
        "x a la derecha e y arriba; γ (kh, kv − 1) sobre el peso del terreno, no sobre las "
        "cargas, el agua embalsada ni los soportes (spec 020, D5, D6)",
    "tension crack {crack}: its water": "grieta de tracción {crack}: su agua",
    "above it, no tension (sigma_t = 0 of Mohr-Coulomb, d = 0 of the power curve) and the "
    "water of the crack as a pore pressure, the larger with any other (spec 020, D2, D3); "
    "dry by default":
        "por encima, sin tracción (σt = 0 de Mohr-Coulomb, d = 0 de la curva potencial) y el "
        "agua de la grieta como presión intersticial, la mayor con cualquier otra (spec 020, "
        "D2, D3); seca por defecto",
    "material {material}: {parameter} with depth": "material {material}: {parameter} con la profundidad",
    "reference, datum, rate per metre, cut-off: the material's value at the reference, "
    "evaluated at every integration point (spec 020, D12, D13)":
        "referencia, cota, gradiente por metro, corte: el valor del material en la referencia, "
        "evaluado en cada punto de integración (spec 020, D12, D13)",
    "material {material}: the least E at an integration point, and its x, y":
        "material {material}: la menor E en un punto de integración, y sus x, y",
    "E varies with depth; no element is softer than this in the calculation (spec 039, D14)":
        "E varía con la profundidad; ningún elemento es más blando que esto en el cálculo "
        "(spec 039, D14)",
    "WARNING: within one element E goes from {low} to {high} (the least at ({x}, {y})), more "
    "than ten times: the mesh may not resolve it, the settlement may depend on the mesh and "
    "the stresses may oscillate (spec 039, D14)":
        "AVISO: dentro de un elemento E va de {low} a {high} (la menor en ({x}, {y})), más de "
        "diez veces: la malla puede no resolverlo, el asiento puede depender de la malla y las "
        "tensiones pueden oscilar (spec 039, D14)",
    "material {material}: the power curve a, b, d": "material {material}: la curva potencial a, b, d",
    "tau = a (sigma_n + d)^b as Mohr's envelope; integrated by the reference in Python, "
    "also when the engine is Rust (spec 020, D8, D10)":
        "τ = a (σn + d)^b como envolvente de Mohr; la integra la referencia en Python, también "
        "con el motor de Rust (spec 020, D8, D10)",
    "material {material}: the anisotropic constants E1, E2, E3, nu12, nu13, nu23, G12":
        "material {material}: las constantes anisótropas E1, E2, E3, ν12, ν13, ν23, G12",
    "nu_ij = -eps_j/eps_i under sigma_i (Jaeger, Cook and Zimmerman 2007, 5.10); axis 3 out "
    "of the plane, eps_z = 0 in plane strain; integrated by the reference in Python, also "
    "when the engine is Rust (spec 022, D3, D6, D9)":
        "νij = −εj/εi bajo σi (Jaeger, Cook y Zimmerman 2007, 5.10); el eje 3 fuera del plano, "
        "εz = 0 en deformación plana; la integra la referencia en Python, también con el motor "
        "de Rust (spec 022, D3, D6, D9)",
    "material {material}: angle of axis 1 from x": "material {material}: ángulo del eje 1 desde x",
    "Duncan-Chang: K {k}, Kur {kur}, n {n}, Rf {rf}, c {c}, phi {phi} deg, pa {pa}, "
    "modulus past failure {ef}, {poisson}":
        "Duncan-Chang: K {k}, Kur {kur}, n {n}, Rf {rf}, c {c}, phi {phi}°, pa {pa}, "
        "módulo tras la rotura {ef}, {poisson}",
    "nu {nu} constant": "ν {nu} constante",
    "bulk modulus Kb {kb}, m {m}": "módulo volumétrico Kb {kb}, m {m}",
    "material {material}: Duncan-Chang K, Kur, n, Rf, E_f":
        "material {material}: los parámetros de Duncan-Chang K, Kur, n, Rf, E_f",
    "Et = (1 - Rf S)^2 K pa (sigma_3/pa)^n in primary loading, Eur = Kur pa (sigma_3/pa)^n "
    "below the largest deviator so far (the initial stress counts); E_f past the strength "
    "and with sigma_3 <= 0 (Duncan and Chang 1970; spec 022, D23, D26, D27); integrated by "
    "the reference in Python, also when the engine is Rust":
        "Et = (1 − Rf S)² K pa (σ3/pa)^n en carga primaria, Eur = Kur pa (σ3/pa)^n por debajo "
        "del mayor desviador hasta entonces (la tensión inicial cuenta); E_f tras la rotura y "
        "con σ3 ≤ 0 (Duncan y Chang 1970; spec 022, D23, D26, D27); la integra la referencia en "
        "Python, también con el motor de Rust",
    "material {material}: reference pressure pa": "material {material}: presión de referencia pa",
    "the atmospheric pressure in the units of the stresses; 1 atm = 101.325 kPa by default "
    "(Duncan et al. 1980, p. 8; spec 022, D28)":
        "la presión atmosférica en las unidades de las tensiones; 1 atm = 101.325 kPa por "
        "defecto (Duncan et al. 1980, pág. 8; spec 022, D28)",
    "material {material}: Poisson's ratio of Duncan-Chang":
        "material {material}: coeficiente de Poisson de Duncan-Chang",
    "constant (Duncan and Chang 1970, p. 1642)": "constante (Duncan y Chang 1970, pág. 1642)",
    "the bulk modulus B = Kb pa (sigma_3/pa)^m within E/3 and 17 E (Duncan et al. 1980, "
    "Eq. 10 and p. 18)":
        "el módulo volumétrico B = Kb pa (σ3/pa)^m entre E/3 y 17 E (Duncan et al. 1980, "
        "ec. 10 y pág. 18)",
    "material {material}: modulus within a step": "material {material}: módulo dentro del escalón",
    "the average stresses of the step, extrapolated": "las tensiones medias del escalón, extrapoladas",
    "linear within each step, with the modulus of the average sigma_1 and sigma_3 of the "
    "step estimated by extrapolating the change of stress of the point's previous step "
    "(Duncan and Chang 1970, pp. 1642 and 1646): no iterations, every step in equilibrium; "
    "the result depends on the number of steps of each stage (spec 022, D33)":
        "lineal en cada escalón, con el módulo de σ1 y σ3 medios del escalón estimados "
        "extrapolando el cambio de tensión del escalón anterior del punto (Duncan y Chang 1970, "
        "págs. 1642 y 1646): sin iteraciones, cada escalón en equilibrio; el resultado depende "
        "del número de escalones de cada fase (spec 022, D33)",
    # the hardening-softening law (spec 024)
    'hardening-softening (Vermeer and de Borst 1984): E {e}, nu {nu}, limit phi {phi} deg, limit psi {psi} deg, intact c {c}, eps_f {ef}, {softening}, {dilatancy}':
        'endurecimiento y ablandamiento (Vermeer y de Borst 1984): E {e}, ν {nu}, φ límite {phi}°, ψ límite {psi}°, c intacta {c}, εᶠ {ef}, {softening}, {dilatancy}',
    'hardening-softening (Vermeer and de Borst 1984): E {e}, nu {nu}, table of (kappa, phi, c) {table}, limit psi {psi} deg, {dilatancy}':
        'endurecimiento y ablandamiento (Vermeer y de Borst 1984): E {e}, ν {nu}, tabla de (κ, φ, c) {table}, ψ límite {psi}°, {dilatancy}',
    'c softening with eps_c {ec}':
        'c que ablanda con εᶜ {ec}',
    'c constant':
        'c constante',
    "Rowe's dilatancy, phi_cv {cv} deg":
        'dilatancia de Rowe, φcv {cv}°',
    "Rowe's dilatancy with no contraction, phi_cv {cv} deg":
        'dilatancia de Rowe sin contracción, φcv {cv}°',
    '{stage}: hardening-softening, material {material}':
        '{stage}: endurecimiento y ablandamiento, el material {material}',
    '{softening} of {total} points softening in the last step (the result depends on the mesh); {enlarged} whose hardening started above 0 to take their initial stress (spec 024, D8, D9)':
        '{softening} de {total} puntos ablandando en el último escalón (el resultado depende de la malla); {enlarged} cuyo endurecimiento empezó por encima de 0 para admitir su tensión inicial (spec 024, D8, D9)',
    "material {material}: the source's hardening law, limit phi, intact c, eps_f, eps_c":
        'material {material}: la ley de endurecimiento de la fuente, φ límite, c intacta, εᶠ, εᶜ',
    'sin phi* = 2 sqrt(kappa eps_f)/(kappa + eps_f) sin phi up to eps_f and c* = c exp(-(kappa/eps_c)^2), kappa the effective plastic strain (Vermeer and de Borst 1984, Eqs. 6.3, 6.8, 7.2; spec 024, D2, D3)':
        'sen φ* = 2 √(κ εᶠ)/(κ + εᶠ) sen φ hasta εᶠ y c* = c exp(−(κ/εᶜ)²), con κ la deformación plástica efectiva (Vermeer y de Borst 1984, ecs. 6.3, 6.8, 7.2; spec 024, D2, D3)',
    'sin phi* = 2 sqrt(kappa eps_f)/(kappa + eps_f) sin phi up to eps_f, kappa the effective plastic strain; with no eps_c the cohesion is constant (Vermeer and de Borst 1984, Eqs. 6.3, 6.8; spec 024, D3)':
        'sen φ* = 2 √(κ εᶠ)/(κ + εᶠ) sen φ hasta εᶠ, con κ la deformación plástica efectiva; sin εᶜ la cohesión es constante (Vermeer y de Borst 1984, ecs. 6.3, 6.8; spec 024, D3)',
    'material {material}: the table of (kappa, phi, c)':
        'material {material}: la tabla de (κ, φ, c)',
    "phi and c linear in kappa between rows and those of the last row beyond it; c is Mohr-Coulomb's, c* = c cos phi (spec 024, D3)":
        'φ y c lineales en κ entre filas, y los de la última fila después de ella; c es la de Mohr-Coulomb, c* = c cos φ (spec 024, D3)',
    'material {material}: limit psi and phi_cv':
        'material {material}: ψ límite y φcv',
    "Rowe's mobilised dilatancy, sin psi* = (sin phi* - sin phi_cv)/(1 - sin phi* sin phi_cv), with phi_cv from the limit values: it contracts while phi* < phi_cv (Vermeer and de Borst 1984, Eqs. 7.9-7.10; spec 024, D4)":
        'la dilatancia movilizada de Rowe, sen ψ* = (sen φ* − sen φcv)/(1 − sen φ* sen φcv), con φcv de los valores límite: contrae mientras φ* < φcv (Vermeer y de Borst 1984, ecs. 7.9–7.10; spec 024, D4)',
    "Rowe's mobilised dilatancy with no contraction: psi* = 0 while phi* < phi_cv (Vermeer and de Borst 1984, p. 43; spec 024, D4)":
        'la dilatancia movilizada de Rowe sin contracción: ψ* = 0 mientras φ* < φcv (Vermeer y de Borst 1984, pág. 43; spec 024, D4)',
    'material {material}: the step of the hardening-softening law':
        'material {material}: el escalón de la ley de endurecimiento y ablandamiento',
    'implicit, the flow and the hardening at the end of the step':
        'implícito, el flujo y el endurecimiento al final del escalón',
    "Mohr-Coulomb's return of spec 008 with the mobilised values and the hardening parameter solved at the end of the step, of first order: the result depends on the size of the steps (spec 024, D7); integrated by the reference in Python, also when the engine is Rust":
        'el retorno de Mohr-Coulomb de la spec 008 con los valores movilizados y el parámetro de endurecimiento resuelto al final del escalón, de primer orden: el resultado depende del tamaño de los escalones (spec 024, D7); la integra la referencia en Python, también con el motor de Rust',
    # the jointed rock (spec 025)
    '{material}: family {k} of planes of weakness': '{material}: familia {k} de planos de debilidad',
    'planes at {inclination} deg from x (anticlockwise), joint property {property}':
        'planos a {inclination}° desde x (antihorario), propiedad de junta {property}',
    '{stage}: jointed rock, material {material}, family {k}':
        '{stage}: roca diaclasada, material {material}, familia {k}',
    '{slipping} of {total} points slipping and {open} open in the last step (spec 025, D19)':
        '{slipping} de {total} puntos deslizando y {open} abiertos en el último escalón (spec 025, D19)',
    'material {material}: families of planes of weakness (inclination in deg, joint property, criterion)':
        'material {material}: familias de planos de debilidad (inclinación en grados, propiedad de junta, criterio)',
    'a jointed rock: its law is the matrix, and every family slips or opens by the strength of its joint property (Jaeger, Cook and Zimmerman 2007, §4.9; spec 025, D6, D7)':
        'una roca diaclasada: su ley es la de la matriz, y cada familia desliza o se abre con la resistencia de su propiedad de junta (Jaeger, Cook y Zimmerman 2007, §4.9; spec 025, D6, D7)',
    'material {material}: the stiffness of the planes':
        'material {material}: la rigidez de los planos',
    'none: kn and ks of the property do not act':
        'ninguna: kn y ks de la propiedad no actúan',
    'the planes have strength only, as the model of the catalogue (spec 025, D4)':
        'los planos solo tienen resistencia, como el modelo del catálogo (spec 025, D4)',
    'material {material}: the step of the jointed rock':
        'material {material}: el escalón de la roca diaclasada',
    'implicit, every mechanism at once, the first valid active set':
        'implícito, todos los mecanismos a la vez, el primer conjunto activo válido',
    "backward Euler with Koiter's rule and the search of the active set of de Souza Neto et al. (2008, Box 16.3), the matrix's own return inside; with a non-associated flow the set may not be unique and its order is a decision (spec 025, D5); integrated by the reference in Python, also when the engine is Rust":
        'Euler implícito con la regla de Koiter y la búsqueda del conjunto activo de de Souza Neto et al. (2008, Box 16.3), con el retorno propio de la matriz dentro; con flujo no asociado el conjunto puede no ser único y su orden es una decisión (spec 025, D5); la integra la referencia en Python, también con el motor de Rust',
    # modified Cam-Clay (spec 023)
    "{stage}: Cam-Clay, material {material}": "{stage}: Cam-Clay, el material {material}",
    "{dry} of {total} points yielding on the dry side in the last step (it softens: the "
    "result depends on the mesh); {enlarged} whose initial surface was enlarged to their "
    "stress (spec 023, D7, D12)":
        "{dry} de {total} puntos plastificando del lado seco en el último escalón (ablanda: el "
        "resultado depende de la malla); {enlarged} cuya superficie inicial se agrandó hasta su "
        "tensión (spec 023, D7, D12)",
    "modified Cam-Clay: M {m}, lambda {lam}, kappa {kappa}, N {n} at p' = {pref}, {shear}, "
    "{initial}":
        "Cam-Clay modificado: M {m}, λ {lam}, κ {kappa}, N {n} a p′ = {pref}, {shear}, {initial}",
    "G {g} constant": "G {g} constante",
    "initial OCR = p_c/p' {ocr}": "OCR inicial = pc/p′ {ocr}",
    "initial preconsolidation pressure {pc}": "presión de preconsolidación inicial {pc}",
    "material {material}: Cam-Clay M, lambda, kappa, N":
        "material {material}: los parámetros de Cam-Clay M, λ, κ, N",
    "f = q^2/M^2 + p'(p' - p_c), associated; v + lambda ln p' = N on the virgin line, K = v "
    "p'/kappa; the implicit return with the elastic law and the hardening integrated "
    "exactly in each step, v constant within it (Potts and Zdravkovic 1999; spec 023, D2, "
    "D9); integrated by the reference in Python, also when the engine is Rust":
        "f = q²/M² + p′(p′ − pc), asociada; v + λ ln p′ = N en la línea virgen, K = v p′/κ; el "
        "retorno implícito con la ley elástica y el endurecimiento integrados exactos en cada "
        "escalón, con v constante en él (Potts y Zdravković 1999; spec 023, D2, D9); la integra "
        "la referencia en Python, también con el motor de Rust",
    "material {material}: pressure of N": "material {material}: presión de N",
    "N is the specific volume of the virgin line at p' = p_ref; 1 kPa by default, the "
    "unit pressure of the source (spec 023, D3)":
        "N es el volumen específico de la línea virgen a p′ = p_ref; 1 kPa por defecto, la "
        "presión unidad de la fuente (spec 023, D3)",
    "material {material}: the shear of Cam-Clay": "material {material}: el corte de Cam-Clay",
    "G constant": "G constante",
    "Poisson's ratio constant, G = 3(1 - 2nu)/(2(1 + nu)) K (Potts and Zdravkovic 1999, "
    "Eq. 7.51)":
        "coeficiente de Poisson constante, G = 3(1 − 2ν)/(2(1 + ν)) K (Potts y Zdravković 1999, "
        "ec. 7.51)",
    "material {material}: the initial surface of Cam-Clay":
        "material {material}: la superficie inicial de Cam-Clay",
    "OCR = p_c/p' at each point, from its stress at the start; enlarged to the stress, and "
    "said, where the stress lies outside (spec 023, D7)":
        "OCR = pc/p′ en cada punto, desde su tensión al empezar; agrandada hasta la tensión, y "
        "dicho, donde la tensión queda fuera (spec 023, D7)",
    "the preconsolidation pressure p_c; enlarged to the stress, and said, where the stress "
    "lies outside (spec 023, D7)":
        "la presión de preconsolidación pc; agrandada hasta la tensión, y dicho, donde la "
        "tensión queda fuera (spec 023, D7)",
    "degrees, anticlockwise; 0 by default: axis 1 along x (spec 022, D5)":
        "grados, antihorario; 0 por defecto: el eje 1 a lo largo de x (spec 022, D5)",
    "material {material}: dilatancy ratio of the power curve":
        "material {material}: razón de dilatancia de la curva potencial",
    "psi = r phi of the tangent; 0 by default (no dilatancy), 1 associated (spec 020, D9)":
        "ψ = r φ de la tangente; 0 por defecto (sin dilatancia), 1 asociada (spec 020, D9)",
    'consolidation: theta of the scheme in time':
        'consolidación: θ del esquema en el tiempo',
    '1, backward Euler, by default; 1/2 to 1 is stable (Zienkiewicz and Taylor 2000, Eq. 19.89; spec 019, D4)':
        '1, Euler implícito, por defecto; de 1/2 a 1 es estable (Zienkiewicz y Taylor 2000, ec. 19.89; spec 019, D4)',
    'consolidation: how long each stage lasts (s)':
        'consolidación: cuánto dura cada fase (s)',
    'a consolidation from the time of the stage before to its own; any other stage, an instant; the loads linear in time along a stage (spec 019, D5)':
        'una consolidación desde el tiempo de la fase anterior hasta el suyo; cualquier otra fase, un instante; las cargas lineales en el tiempo dentro de la fase (spec 019, D5)',
    'consolidation: steps of time of a stage':
        'consolidación: pasos de tiempo de una fase',
    'the steps of the solver settings, even with every material elastic (spec 019, D4)':
        'los escalones de los ajustes del cálculo, aunque todos los materiales sean elásticos (spec 019, D4)',
    'consolidation: where the excess drains':
        'consolidación: dónde drena el exceso',
    'the conditions of the flow of a head or of a seepage face; the rest of the boundary, impermeable':
        'las condiciones del flujo de altura o de cara de rezume; el resto del contorno, impermeable',
    'spec 019, D8: a node that starts draining loses its excess in the first step':
        'spec 019, D8: un nudo que empieza a drenar pierde su exceso en el primer paso',
    'consolidation: the solution of a coupled stage':
        'consolidación: la solución de una fase acoplada',
    'no line search and no regularized path':
        'sin búsqueda lineal ni camino regularizado',
    'the rows of the water are linear and the whole correction meets them (spec 019, D12)':
        'las filas del agua son lineales y la corrección entera las cumple (spec 019, D12)',
    'material {material}: drainage in an instant':
        'material {material}: drenaje en un instante',
    'drained by default; undrained, its excess builds up with no time (spec 019, D6)':
        'drenado por defecto; no drenado, su exceso crece sin tiempo (spec 019, D6)',
    'material {material}: the water of the coupling, n and Kw (kPa)':
        'material {material}: el agua del acoplamiento, n y Kw (kPa)',
    'incompressible water (the default)':
        'agua incompresible (el valor por defecto)',
    '1/M = n/Kw, the grains incompressible (alpha = 1; spec 019, D7)':
        '1/M = n/Kw, los granos incompresibles (α = 1; spec 019, D7)',
    'material {material}: permeability of the consolidation, Ks (m/s), K2/K1, angle':
        'material {material}: permeabilidad de la consolidación, Ks (m/s), K2/K1, ángulo',
    'none: not porous, not coupled in a consolidation':
        'ninguna: no es poroso, no se acopla en una consolidación',
    'that of its hydraulic property, saturated (spec 019, D10)':
        'la de su propiedad hidráulica, saturada (spec 019, D10)',
    "flow: time steps of a stage": "flujo: pasos de tiempo de una fase",
    "the core's automatic number (4 to 200)": "el número automático del núcleo (de 4 a 200)",
    "flow: Picard passes of a time step": "flujo: pasadas de Picard de un paso de tiempo",
    "flow: the time of each stage (s)": "flujo: el tiempo de cada fase (s)",
    "the end of the stage from the start of the transient (spec 018, D2)":
        "el final de la fase desde el comienzo del transitorio (spec 018, D2)",
    "material {material}: retention of van Genuchten, theta_s, theta_r, alpha (1/m), n":
        "material {material}: retención de van Genuchten, θs, θr, α (1/m), n",
    "given by the user, no default; m = 1 - 1/n unless given (van Genuchten 1980; spec 018, D3)":
        "dada por el usuario, sin valor por defecto; m = 1 − 1/n si no se da (van Genuchten "
        "1980; spec 018, D3)",
    "material {material}: mv (1/kPa)": "material {material}: mv (1/kPa)",
    "from its elasticity, 1/E_oed + n/K_w, E_oed = E (1 - nu)/((1 + nu)(1 - 2 nu)); "
    "Ss = gamma_w mv (spec 041, D5)":
        "de su elasticidad, 1/Eoed + n/Kw, Eoed = E (1 − ν)/((1 + ν)(1 − 2ν)); Ss = γw mv "
        "(spec 041, D5)",
    "not given": "no dada",
    "the material stays saturated and stores by its mv alone; a stage that leaves suction in it "
    "is refused (spec 041, D17)":
        "el material sigue saturado y solo almacena por su mv; una fase que deja succión en él se "
        "rechaza (spec 041, D17)",
    "the head of the water table {surface}, hydrostatic under and over it":
        "la altura del nivel freático {surface}, hidrostática por debajo y por encima de él",
    "consolidation: the excess added at the start of each stage (kPa)":
        "consolidación: el exceso añadido al comienzo de cada fase (kPa)",
    "given by the user; it goes on every coupled element, over the excess of the stage before, "
    "and what it leaves out of balance goes in with the loads (spec 041, D6)":
        "dado por el usuario; va en cada elemento acoplado, sobre el exceso de la fase anterior, y "
        "lo que deja sin equilibrar entra con las cargas (spec 041, D6)",
    "{stage}: degree of consolidation U, by the dissipation of the excess":
        "{stage}: grado de consolidación U, por la disipación del exceso",
    "{degree}, from the start of stage {since}": "{degree}, desde el comienzo de la fase {since}",
    "none: stage {since} starts without excess": "ninguno: la fase {since} empieza sin exceso",
    "given by the user, no default; Ss = gamma_w mv (spec 018, D4)":
        "dado por el usuario, sin valor por defecto; Ss = γw mv (spec 018, D4)",
    "material {material}: chi of the effective stress":
        "material {material}: χ de la tensión efectiva",
    "none: the suction of the flow is cut, u = max(p, 0) (spec 017, D6)":
        "ninguno: la succión del flujo se corta, u = máx(p, 0) (spec 017, D6)",
    "Bishop's sigma' = sigma - chi u: the analysis takes chi p where p < 0 (spec 018, D8, D9)":
        "la σ′ = σ − χu de Bishop: el análisis toma χp donde p < 0 (spec 018, D8, D9)",
    "the last, {stage}": "la última, {stage}",
    "every trial solves it again from the end of the stage before (spec 009, D4)":
        "cada prueba la resuelve otra vez desde el final de la fase anterior (spec 009, D4)",
    "SSR: search mode": "SSR: modo de búsqueda",
    "Probabilistic analysis": "Análisis probabilístico",
    "not calculated": "sin calcular",
    "Method": "Método",
    "Samples": "Muestras",
    "{computed} of {planned} computed: {complete} complete, {incomplete} with a stage "
    "that did not converge, {invalid} that the program does not take; in {workers} "
    "processes":
        "{computed} de {planned} calculadas: {complete} completas, {incomplete} con una fase "
        "que no convergió, {invalid} que el programa no admite; en {workers} procesos",
    "stopped before its end": "parado antes de terminar",
    "Sample {sample}": "Muestra {sample}",
    "Factor of the strength reduction": "Factor de la reducción de resistencia",
    "no factor to combine": "ningún factor que combinar",
    "mean {mean}, standard deviation {std} ({n} samples with a factor)":
        "media {mean}, desviación típica {std} ({n} muestras con factor)",
    "Probability of failure (F < 1), normal": "Probabilidad de rotura (F < 1), normal",
    "Probability of failure (F < 1), fraction": "Probabilidad de rotura (F < 1), fracción",
    "{pf} %, by the {method}": "{pf} %, por la {method}",
    "normal distribution of the mean and the standard deviation of the factors":
        "distribución normal de la media y la desviación típica de los factores",
    "fraction of the samples below the threshold": "fracción de las muestras bajo el umbral",
    "Probabilistic: method": "Probabilístico: método",
    "point estimates: Rosenblueth's two points, 2^n calculations (Rosenblueth 1975); Monte Carlo and "
    "the Latin hypercube: the core's sampling (spec 027, D1, D2)":
        "estimas puntuales: los dos puntos de Rosenblueth, 2^n cálculos (Rosenblueth 1975); Monte Carlo y el "
        "hipercubo latino: el muestreo del núcleo (spec 027, D1, D2)",
    "Probabilistic: samples": "Probabilístico: muestras",
    "Probabilistic: seed of the generator": "Probabilístico: semilla del generador",
    "Probabilistic: points of the sensitivity": "Probabilístico: puntos de la sensibilidad",
    "the program's default (spec 027, D11, D13, D14)":
        "el defecto del programa (spec 027, D11, D13, D14)",
    "Probabilistic: standard deviation of an output":
        "Probabilístico: desviación típica de una salida",
    "of the population, with weights 1/2^n (Rosenblueth 1975, Eq. 1)":
        "la de la población, con pesos 1/2^n (Rosenblueth 1975, ec. 1)",
    "of the sample, with n - 1": "la muestral, con n - 1",
    "the definition of spec 027, D8": "la definición de la spec 027, D8",
    "Probabilistic: {variable}": "Probabilístico: {variable}",
    "mean {mean} (the model's), {distribution}, sigma {std}, from -{low} to +{high}":
        "media {mean} (la del modelo), {distribution}, sigma {std}, de -{low} a +{high}",
    "mean {mean} (the model's), sigma {std}: mean - sigma and mean + sigma":
        "media {mean} (la del modelo), sigma {std}: media - sigma y media + sigma",
    "from {low} to {high} (the mean {mean}, the model's), the others at their means":
        "de {low} a {high} (la media {mean}, la del modelo), las demás en su media",
    "the point estimates read the mean and sigma only; Monte Carlo and the Latin "
    "hypercube truncate by the relative limits (spec 027, D4, D9)":
        "las estimas puntuales solo leen la media y sigma; Monte Carlo y el hipercubo latino "
        "truncan por los límites relativos (spec 027, D4, D9)",
    "Probabilistic: correlation of {variable}": "Probabilístico: correlación de {variable}",
    "{rho} with {other}, by ranks": "{rho} con {other}, por rangos",
    "{rho} with {other}, by Rosenblueth's weights (1975, Fig. 1)":
        "{rho} con {other}, por los pesos de Rosenblueth (1975, Fig. 1)",
    "the core's reordering by ranks keeps each marginal (spec 027, D9)":
        "la reordenación por rangos del núcleo conserva cada marginal (spec 027, D9)",
    "SSR: first factor": "SSR: primer factor",
    "SSR: step": "SSR: paso",
    "SSR: tolerance of the factor": "SSR: tolerancia del factor",
    "SSR: last factor of the sweep": "SSR: último factor del barrido",
    "SSR: smallest factor": "SSR: factor mínimo",
    "SSR: largest factor": "SSR: factor máximo",
    "SSR: most trials": "SSR: pruebas máximas",
    "the program's default (spec 009, D1 and D2)": "el defecto del programa (spec 009, D1 y D2)",
    "SSR: failure of a trial": "SSR: rotura de una prueba",
    "the stage does not converge with the calculation settings":
        "la fase no converge con los ajustes del cálculo",
    "the criterion of spec 007 (de Souza Neto et al. 2008, 7.5.3; Griffiths and Lane 1999, "
    "p. 391): spec 009, D3":
        "el criterio de la spec 007 (de Souza Neto et al. 2008, 7.5.3; Griffiths y Lane 1999, "
        "pág. 391): spec 009, D3",
    "SSR: what is reduced": "SSR: qué se reduce",
    "c / F, tan(phi) / F, tan(psi) / F; sigma_t / max(F, 1); the residual values by the same F; "
    "Drucker-Prager matched again":
        "c / F, tan(phi) / F, tan(psi) / F; sigma_t / max(F, 1); los valores residuales por el "
        "mismo F; Drucker-Prager ajustado otra vez",
    "Griffiths and Lane (1999), Eqs. 4-5; Sysala et al. (2021), Eq. 2.1; the tension cut-off and "
    "the residual values, no source (spec 009, D5, D6, D8, D10)":
        "Griffiths y Lane (1999), ecs. 4-5; Sysala et al. (2021), ec. 2.1; el corte a tracción y "
        "los valores residuales, sin fuente (spec 009, D5, D6, D8, D10)",
    "material {material}: reduced in the SSR": "material {material}: reducido en el SSR",
    "its mark (spec 009, D11)": "su marca (spec 009, D11)",
    "elastic: it has no strength to reduce (spec 009, D11)":
        "elástico: no tiene resistencia que reducir (spec 009, D11)",
    "material {material}: SSR with psi < phi": "material {material}: SSR con psi < phi",
    "the factor may not be unique and depends on the mesh; a trial that does not converge is tried again by the regularized path, which does not converge above the associated factor (spec 009, D7; spec 011)":
        "el factor puede no ser único y depende de la malla; una prueba que no converge se "
        "intenta otra vez por el camino regularizado, que no converge por encima del factor "
        "asociado (spec 009, D7; spec 011)",
    "material {material}: SSR with residual values": "material {material}: SSR con valores residuales",
    "reduced by the same F, with no source read; the factor depends on the mesh and on the path "
    "(spec 009, D10)":
        "reducidos por el mismo F, sin fuente leída; el factor depende de la malla y del camino "
        "(spec 009, D10)",
    "SSR: elements elastic in the trials ({areas} areas of {kind})":
        "SSR: elementos elásticos en las pruebas ({areas} áreas de {kind})",
    "with areas of search, the elements wholly outside every one; with areas of exclusion, those "
    "wholly inside one: the factor is that of the zone, with the rest elastic (spec 009, D12)":
        "con áreas de búsqueda, los elementos enteros fuera de todas; con áreas de exclusión, los "
        "enteros dentro de alguna: el factor es el de esa zona, con el resto elástico "
        "(spec 009, D12)",
    # the liners (spec 013)
    "liner property {property}: the beam": "propiedad de revestimiento {property}: la viga",
    "Euler-Bernoulli by default; the program of reference takes Timoshenko by default "
    "(spec 013, D1)":
        "Euler-Bernoulli por defecto; el programa de referencia toma Timoshenko por defecto "
        "(spec 013, D1)",
    "liner property {property}: layers of its plastic components":
        "propiedad de revestimiento {property}: capas de sus componentes plásticos",
    "the elastic EI of n layers is 1 - 1/n^2 of that of the section (spec 013, D6)":
        "el EI elástico de n capas es 1 - 1/n^2 del de la sección (spec 013, D6)",
    "liner property {property}: modulus of its components":
        "propiedad de revestimiento {property}: módulo de sus componentes",
    "E / (1 - nu^2), per metre": "E / (1 - nu^2), por metro",
    "the support in plane strain (Schwartz and Einstein 1980; spec 013, D5)":
        "el sostenimiento en deformación plana (Schwartz y Einstein 1980; spec 013, D5)",
    "Liners": "Revestimientos",
    "Liner property {property}": "Propiedad de revestimiento {property}",
    "{formulation}, {layers} layers: {components}": "{formulation}, {layers} capas: {components}",
    "E {E}, nu {nu}, {size}, strengths {strengths}, unit weight {gamma}":
        "E {E}, nu {nu}, {size}, resistencias {strengths}, peso específico {gamma}",
    "Liner {liner}": "Revestimiento {liner}",
    "{property} on {boundary}, installed in {stages}; hinges {hinges}; ends held {ends}":
        "{property} sobre {boundary}, instalado en {stages}; rótulas {hinges}; extremos "
        "empotrados {ends}",
    "N from {N_min} to {N_max} (tension positive, per metre); {slack} slack and {at_limit} at their limit, of {links}":
        "N de {N_min} a {N_max} (tracción positiva, por metro); {slack} sin tensión y {at_limit} en su tope, de {links}",
    "liner {liner}; joint plus {plus}, minus {minus}; installed from {stage}":
        "revestimiento {liner}; junta positiva {plus}, negativa {minus}; instalada desde {stage}",
    "section {section}, shaft {shaft}; S {spacing}, D {diameter}, perimeter {perimeter}; tip {tip}; installed from {stage}":
        "sección {section}, fuste {shaft}; S {spacing}, D {diameter}, perímetro {perimeter}; punta {tip}; instalado desde {stage}",
    "{stage}: {owner}": "{stage}: {owner}",
    "{interface}": "{interface}",
    "{pile}": "{pile}",
    "{stage}: liner {liner}": "{stage}: revestimiento {liner}",
    "max |N| {N}, max |V| {V}, max |M| {M}; {yielded} of {beams} beams yielded "
    "(N compression positive)":
        "|N| máx. {N}, |V| máx. {V}, |M| máx. {M}; plastificaron {yielded} de {beams} vigas "
        "(N con compresión positiva)",
    # the bolts (spec 014)
    "bolt property {property}: spacing out of the plane (m)":
        "propiedad de bulón {property}: separación fuera del plano (m)",
    "the engine works per metre: the stiffness, the forces and the interface are divided "
    "by it, and the results multiplied (spec 014, D6)":
        "el motor trabaja por metro: la rigidez, las fuerzas y la interfaz se dividen por ella, y "
        "los resultados se multiplican (spec 014, D6)",
    "bolt property {property}: in compression": "propiedad de bulón {property}: a compresión",
    "elastic, with no limit": "elástico, sin límite",
    "the capacity is in tension only (spec 014, D4)":
        "la capacidad es solo a tracción (spec 014, D4)",
    "bolt property {property}: the pretension": "propiedad de bulón {property}: el pretensado",
    "a constant force in its stage of installation":
        "una fuerza constante en su fase de instalación",
    "with stiffness from its installation": "con rigidez desde su instalación",
    "the constant force is the default of the program of reference (spec 014, D5)":
        "la fuerza constante es el defecto del programa de referencia (spec 014, D5)",
    "bolt property {property}: plate on the head": "propiedad de bulón {property}: placa en la cabeza",
    "with a plate the head moves with the rock; without one it may slip (spec 014, D2)":
        "con placa la cabeza se mueve con la roca; sin ella puede deslizar (spec 014, D2)",
    "Bolts": "Bulones",
    "Bolt property {property}": "Propiedad de bulón {property}",
    "{kind}: E {E}, area {area}, capacity {capacity}, residual {residual}, spacing "
    "{spacing}, interface {interface}, pretension {pretension}":
        "{kind}: E {E}, área {area}, capacidad {capacity}, residual {residual}, separación "
        "{spacing}, interfaz {interface}, pretensado {pretension}",
    "Bolt {bolt}": "Bulón {bolt}",
    "{property} from {head} to {tail}, installed in {stages}":
        "{property} de {head} a {tail}, instalado en {stages}",
    "{stage}: bolt {bolt}": "{stage}: bulón {bolt}",
    "max N {N} (tension positive); {limit} of {bars} bars at their limit; {slipping} of "
    "{points} points of its interface slipping":
        "N máx. {N} (tracción positiva); {limit} de {bars} barras en su límite; deslizan {slipping} "
        "de {points} puntos de su interfaz",
    # Hardening Soil (spec 026)
    "Hardening Soil (Schanz 1998; Benz 2007; case 068): E_ur^ref {eur}, nu_ur {nu}, m {m} "
    "at p_ref {pref}, c {c}, phi {phi} deg, psi {psi} deg, R_f {rf}, tension cut-off "
    "{tension}, OCR {ocr}, s_min {smin}, {internal}":
        "Hardening Soil (Schanz 1998; Benz 2007; caso 068): E_ur^ref {eur}, ν_ur {nu}, m {m} "
        "en p_ref {pref}, c {c}, φ {phi}°, ψ {psi}°, R_f {rf}, corte a tracción {tension}, OCR "
        "{ocr}, s_min {smin}, {internal}",
    "internal parameters calibrated from E_50^ref {e50}, E_oed^ref {eoed} and K_0^nc {k0}":
        "parámetros internos calibrados con E_50^ref {e50}, E_oed^ref {eoed} y K_0^nc {k0}",
    "internal parameters given: E_i^ref {ei}, alpha {alpha}, K_s/K_c {kskc}":
        "parámetros internos dados: E_i^ref {ei}, α {alpha}, K_s/K_c {kskc}",
    "{stage}: Hardening Soil, material {material}":
        "{stage}: Hardening Soil, el material {material}",
    "of {total} points in the last step, {cone} hardening on the cone, {failure} on the "
    "failure, {cap} on the cap and {tension} on the tension cut-off (spec 026, D12)":
        "de {total} puntos en el último escalón, {cone} endurecen en el cono, {failure} en la "
        "rotura, {cap} en el casquete y {tension} en el corte a tracción (spec 026, D12)",
    "material {material}: the internal parameters of Hardening Soil, E_i^ref, alpha, K_s/K_c":
        "material {material}: los parámetros internos de Hardening Soil, E_i^ref, α, K_s/K_c",
    "calibrated so that the law gives E_50^ref = {e50} (the secant at q_f/2 of a drained "
    "triaxial at sigma_3 = p_ref), E_oed^ref = {eoed} and K_0^nc = {k0} (the tangent of the "
    "oedometer from the K_0^nc state with sigma_1 = p_ref), as Benz (2007, p. 81) describes; "
    "the procedure is ours (spec 026, D7)":
        "calibrados para que la ley dé E_50^ref = {e50} (la secante en q_f/2 de un triaxial "
        "drenado con σ3 = p_ref), E_oed^ref = {eoed} y K_0^nc = {k0} (la tangente del edómetro "
        "desde el estado K_0^nc con σ1 = p_ref), como describe Benz (2007, pág. 81); el "
        "procedimiento es nuestro (spec 026, D7)",
    "given by the user (spec 026, D7)": "dados por el usuario (spec 026, D7)",
    "material {material}: K_0^nc of the calibration":
        "material {material}: K_0^nc de la calibración",
    "1 - sin phi by default (Schanz 1998, Eq. 4.69)":
        "1 − sin φ por defecto (Schanz 1998, ec. 4.69)",
    "given by the user (spec 026, D20)": "dado por el usuario (spec 026, D20)",
    "material {material}: reference pressure p_ref":
        "material {material}: presión de referencia p_ref",
    "the stiffnesses are at sigma_3 + c cot phi = p_ref + c cot phi; 100 kPa by default "
    "(Schanz 1998, Eq. 4.33)":
        "las rigideces son las de σ3 + c cot φ = p_ref + c cot φ; 100 kPa por defecto (Schanz "
        "1998, ec. 4.33)",
    "material {material}: failure ratio R_f = q_f/q_a":
        "material {material}: razón de rotura R_f = q_f/q_a",
    "0.9 by default (Schanz 1998, p. 83: often R_f = 0.9)":
        "0.9 por defecto (Schanz 1998, pág. 83: a menudo R_f = 0.9)",
    "material {material}: least sigma_3 + c cot phi of the stiffness":
        "material {material}: el menor σ3 + c cot φ de la rigidez",
    "below it, the stiffness does not fall further; p_ref/100 by default, with no source "
    "(spec 026, D9)":
        "por debajo, la rigidez no baja más; p_ref/100 por defecto, sin fuente (spec 026, D9)",
    "material {material}: the initial state of Hardening Soil, OCR":
        "material {material}: el estado inicial de Hardening Soil, OCR",
    "at each point from its stress at the start: gamma_p of the cone through it and p_p = "
    "OCR times the cap through it; outside the failure or the cut-off, an error (our "
    "definition, spec 026, D8)":
        "en cada punto desde su tensión al empezar: γᵖ, el del cono por ella, y p_p = OCR por el "
        "casquete por ella; fuera de la rotura o del corte, un error (definición nuestra, spec "
        "026, D8)",
    "material {material}: tension cut-off of Hardening Soil":
        "material {material}: corte a tracción de Hardening Soil",
    "sigma_i <= sigma_t, not above c cot phi (Benz 2007, Eq. 7.87); 0 by default":
        "σi ≤ σt, no por encima de c cot φ (Benz 2007, ec. 7.87); 0 por defecto",
    "material {material}: the step of Hardening Soil":
        "material {material}: el escalón de Hardening Soil",
    "implicit, the flow and the hardening at the end, the elasticity of the start":
        "implícito, el flujo y el endurecimiento al final, la elasticidad del principio",
    "backward Euler in principal stresses with the cone, the failure, the cap and the "
    "cut-off and their corners (Benz 2007, 7.4; Schanz 1998, 4.2.7), of first order: the "
    "result depends on the size of the steps (spec 026, D5); integrated by the reference "
    "in Python, also when the engine is Rust":
        "Euler implícito en tensiones principales con el cono, la rotura, el casquete y el corte "
        "y sus esquinas (Benz 2007, 7.4; Schanz 1998, 4.2.7), de primer orden: el resultado "
        "depende del tamaño de los escalones (spec 026, D5); integrado por la referencia en "
        "Python, también con el motor de Rust",
    # the dynamic stages (spec 028)
    "dynamic stages: the steps of each and how long one is (s)":
        "fases dinámicas: los pasos de cada una y cuánto dura uno (s)",
    "the fewest, all alike, none longer than the step of the settings; one that does not converge is halved (spec 028, D7)":
        "los menos posibles, todos iguales, ninguno más largo que el paso de los ajustes; uno que no converge se parte en dos (spec 028, D7)",
    "dynamic stages: gamma and beta of Newmark": "fases dinámicas: γ y β de Newmark",
    "1/2 and 1/4 (the mean acceleration) take nothing from any frequency; gamma over 1/2 damps the high ones; stable with 2 beta >= gamma >= 1/2 (Zienkiewicz and Taylor 2000, Eq. 18.52; spec 028, D3)":
        "1/2 y 1/4 (la aceleración media) no quitan nada a ninguna frecuencia; γ mayor que 1/2 amortigua las altas; estable con 2β ≥ γ ≥ 1/2 (Zienkiewicz y Taylor 2000, ec. 18.52; spec 028, D3)",
    "dynamic stages: alpha (1/s) and beta (s) of Rayleigh":
        "fases dinámicas: α (1/s) y β (s) de Rayleigh",
    "C = alpha M + beta K, K the elastic stiffness of the ground and the liners at the start of the stage (spec 028, D8)":
        "C = αM + βK, con K la rigidez elástica del terreno y los revestimientos al principio de la fase (spec 028, D8)",
    "of a damping ratio of {ratio} at {f1} Hz and at {f2} Hz; below it between them and above it outside; K the elastic stiffness of the ground and the liners at the start of the stage (spec 028, D8)":
        "de una razón de amortiguamiento de {ratio} a {f1} Hz y a {f2} Hz; por debajo de ella entre las dos y por encima fuera; K, la rigidez elástica del terreno y los revestimientos al principio de la fase (spec 028, D8)",
    "dynamic stages: the mass": "fases dinámicas: la masa",
    "consistent": "consistente",
    "lumped": "concentrada",
    "of the unit weight of each stage, whether or not the weight acts; the bolts and the joints have none (spec 028, D6)":
        "del peso específico de cada fase, actúe o no el peso; los bulones y las juntas no tienen (spec 028, D6)",
    "dynamic stages: the gravity that turns weight into mass (m/s2)":
        "fases dinámicas: la gravedad que pasa el peso a masa (m/s2)",
    "the mass of a unit weight is that weight over it (spec 028, D6)":
        "la masa de un peso específico es ese peso entre ella (spec 028, D6)",
    "dynamic stages: the velocity everything starts with (m/s)":
        "fases dinámicas: la velocidad con que empieza todo (m/s)",
    "what the first one changes acts at once, and a support it lets go leaves its reaction as a force (spec 028, D11)":
        "lo que cambia la primera actúa de golpe, y un apoyo que suelta deja su reacción como fuerza (spec 028, D11)",
    "dynamic stages: a table of time after its last point":
        "fases dinámicas: una tabla del tiempo después de su último punto",
    "a force and a displacement keep their last value; a velocity and an acceleration are nought":
        "una fuerza y un desplazamiento se quedan en su último valor; una velocidad y una aceleración valen cero",
    "spec 028, D9": "spec 028, D9",
    "{load}: the wave that comes in": "{load}: la onda que entra",
    "the motion of an outcrop of the medium": "el movimiento de un afloramiento del medio",
    "the wave that goes up, half of that of an outcrop":
        "la onda que sube, la mitad de la de un afloramiento",
    "the free surface of an outcrop doubles the wave (Jaeger, Cook and Zimmerman 2007, p. 326; spec 028, D14)":
        "la superficie libre de un afloramiento dobla la onda (Jaeger, Cook y Zimmerman 2007, pág. 326; spec 028, D14)",
    "dynamic stages: the column of the free field": "fases dinámicas: la columna del campo libre",
    "elastic": "elástica",
    "heat: steady or transient": "calor: estacionario o transitorio",
    "Heat": "Calor",
    "The thermal analysis": "El análisis térmico",
    "The thermal expansion of {owner}": "La dilatación térmica de {owner}",
    "{alpha} 1/C, from the temperature at the end of the first stage (spec 030)":
        "{alpha} 1/°C, desde la temperatura del final de la primera fase (spec 030)",
    "{stage}: the thermal strain": "{stage}: la deformación térmica",
    # spec 034
    "heat: the heat the water carries (rho_w kg/m3, c_w J/kg/C)":
        "calor: el calor que lleva el agua (ρ_w kg/m³, c_w J/kg·°C)",
    "C dT/dt + rho_w c_w q . grad T = div(k grad T) + Q (McKenzie, Voss and Siegel 2007, Eq. 14 without dispersion), q the Darcy velocity of the flow of the stage (of a transient flow, the one at its end), Galerkin without stabilization: where the cell Peclet number rho_w c_w |q| h / (2 k) passes 1 the temperatures may oscillate, and it is said (spec 034, D3-D9)":
        "C ∂T/∂t + ρ_w c_w q·∇T = ∇·(k∇T) + Q (McKenzie, Voss y Siegel 2007, ec. 14 sin "
        "dispersión), q la velocidad de Darcy del flujo de la fase (de un flujo transitorio, la de "
        "su final), Galerkin sin estabilización: donde el número de Péclet de celda "
        "ρ_w c_w |q| h / (2 k) pasa de 1 las temperaturas pueden oscilar, y se dice (spec 034, "
        "D3–D9)",
    "{stage}: the heat the water carries": "{stage}: el calor que lleva el agua",
    "{advection} entered with the water (J per metre, or W in a steady state); the largest cell Peclet number {peclet}":
        "{advection} entra con el agua (J por metro, o W en un estacionario); el mayor número de "
        "Péclet de celda, {peclet}",
    # spec 035
    "heat: the static temperature": "calor: la temperatura estática",
    "no heat is solved: every stage takes the temperature given by its materials (their grid, their own, the model's; spec 035, D10)":
        "no se resuelve el calor: cada fase toma la temperatura dada por sus materiales (su "
        "rejilla, la suya, la del modelo; spec 035, D10)",
    "heat: the temperature of material {material} (grid, method, points)":
        "calor: la temperatura del material {material} (rejilla, método, puntos)",
    "read by the core's ScatteredField; outside a TIN, or where a spline cannot be solved, its secondary method answers (spec 035, D7, D8)":
        "leída con ScatteredField del núcleo; fuera de un TIN, o donde un spline no se resuelve, "
        "responde su método secundario (spec 035, D7, D8)",
    "heat: the joint property {property} (insulation, conductance W/m2/C)":
        "calor: la propiedad de junta {property} (aislamiento, conductancia W/m²·°C)",
    "the copies of the nodes of its joints stay apart in the heat; with a conductance they exchange q = h_j (T- - T+) (Zienkiewicz and Taylor 2000, Eq. 7.7b; spec 035, D3-D6)":
        "las copias de los nudos de sus juntas quedan separadas en el calor; con una "
        "conductancia intercambian q = h_j (T⁻ − T⁺) (Zienkiewicz y Taylor 2000, ec. 7.7b; spec "
        "035, D3–D6)",
    "heat: the n-factors of thermal condition {condition} (freezing, thawing)":
        "calor: los factores n de la condición térmica {condition} (helada, deshielo)",
    "TM 5-852-6, Section 2-4: the ground takes n_t T_a above 0 C and n_f T_a below; a ratio of seasonal indices, kept season by season, not day by day (spec 035, D9)":
        "TM 5-852-6, §2-4: el terreno toma n_t T_a sobre 0 °C y n_f T_a bajo 0 °C; una razón de "
        "índices estacionales, que se conserva estación a estación, no día a día (spec 035, D9)",
    "heat: the thermosyphon {condition} (h W/m2/C, maximum C, difference C, function of h)":
        "calor: el termosifón {condition} (h W/m²·°C, máxima °C, diferencia °C, función de h)",
    "it works in a step when, at its start, the air is at its maximum or colder and the ground is warmer than the air by its difference or more (spec 035, D13)":
        "trabaja en un paso si, al principio del paso, el aire está a su máxima o más frío y el "
        "terreno está más caliente que el aire en su diferencia o más (spec 035, D13)",
    "heat: the climate {climate} (its values with a default)":
        "calor: el clima {climate} (sus valores con defecto)",
    "Saito and Šimůnek (2009): bare soil d = 0 and zH = zm = 0.001 m (Oke 1978), the stability by the Richardson number; the FAO-56 as = 0.25 and bs = 0.50; no evaporation (spec 035, D17-D19)":
        "Saito y Šimůnek (2009): suelo desnudo d = 0 y z_H = z_m = 0.001 m (Oke 1978), la "
        "estabilidad por el número de Richardson; el FAO-56 a_s = 0.25 y b_s = 0.50; sin "
        "evaporación (spec 035, D17–D19)",
    "{stage}: the surface energy balance": "{stage}: el balance energético superficial",
    "{surface} entered by the surface balance (J per metre, or W in a steady state)":
        "{surface} entra por el balance superficial (J por metro, o W en un estacionario)",
    "{stage}: thermosyphon {condition}": "{stage}: termosifón {condition}",
    "worked in {working} of {steps} steps; {heat} entered by it (J per metre; negative: taken out)":
        "trabajó en {working} de {steps} pasos; {heat} entra por él (J por metro; negativo: "
        "sale)",
    # spec 033
    "heat: the phase change": "calor: el cambio de fase",
    "in enthalpy, by NCZ": "en entalpía, por NCZ",
    "h = C_T (T - T_ref) + rho_w L theta f, T_ref = 0 C, by implicit Euler with the capacity lumped and NCZ (Tubini, Gruber and Rigon 2021): the energy is conserved whatever the step, and a transient needs theta = 1 and the lumped capacity (spec 033, D3-D5, D14)":
        "h = C_T (T − T_ref) + ρ_w L θ f, T_ref = 0 °C, por Euler implícito con la capacidad "
        "concentrada y NCZ (Tubini, Gruber y Rigon 2021): la energía se conserva sea cual sea el "
        "paso, y un transitorio pide θ = 1 y la capacidad concentrada (spec 033, D3–D5, D14)",
    "heat: the constants of the water and of the ice (rho_w kg/m3, L J/kg, c_w and c_i J/kg/C, k_w and k_i W/m/C)":
        "calor: las constantes del agua y del hielo (ρ_w kg/m³, L J/kg, c_w y c_i J/kg·°C, k_w y "
        "k_i W/m·°C)",
    "rho_w, L, c_w and c_i: Tubini et al. (2021), Table E1; k_w and k_i: Côté and Konrad (2004), Eq. 4 (spec 033, D13)":
        "ρ_w, L, c_w y c_i: Tubini et al. (2021), tabla E1; k_w y k_i: Côté y Konrad (2004), "
        "ec. 4 (spec 033, D13)",
    "heat: the water that freezes in material {material}":
        "calor: el agua que se hiela del material {material}",
    "the curve of its unfrozen fraction and its parameters, the latent heat, the capacity and the law of its conductivity; frozen is f < 1 (spec 033, D6-D10)":
        "la curva de su fracción no helada y sus parámetros, el calor latente, la capacidad y la "
        "ley de su conductividad; helado es f < 1 (spec 033, D6–D10)",
    "{stage}: the latent heat": "{stage}: el calor latente",
    "{latent} of the heat stored is latent (J per metre; negative where the water froze)":
        "{latent} del calor almacenado es latente (J por metro; negativo donde el agua se heló)",
    "from {low} to {high} since the end of the first stage":
        "de {low} a {high} desde el final de la primera fase",
    "{stage}: the heat": "{stage}: el calor",
    "temperature from {low} to {high} C, converged {converged}, {steps} steps; stored {stored}, entered by the temperatures {fixed}, by convection {convection}, by fluxes {flux}, by sources {source} (J per metre, or W in a steady state)":
        "temperatura de {low} a {high} °C, convergió {converged}, {steps} pasos; almacenado "
        "{stored}, entrado por las temperaturas {fixed}, por convección {convection}, por flujos "
        "{flux}, por fuentes {source} (J por metro, o W en un estacionario)",
    "{stage}: a warning of the heat": "{stage}: un aviso del calor",
    "steady, each stage its own": "estacionario, cada fase el suyo",
    "transient, each stage from the one before over its time":
        "transitorio, cada fase desde la anterior a lo largo de su tiempo",
    "the heat does not move the stresses in this version (spec 029, D17)":
        "el calor no mueve las tensiones en esta versión (spec 029, D17)",
    "heat: the boundary without a thermal condition": "calor: el contorno sin condición térmica",
    "adiabatic": "adiabático",
    "no heat crosses it (spec 029, RF-4)": "no lo atraviesa calor (spec 029, RF-4)",
    "heat: the tolerance (C) and the passes of the iteration of a conductivity in a table":
        "calor: la tolerancia (°C) y las pasadas de la iteración de una conductividad en tabla",
    "Picard, K with the temperatures of the pass before (spec 029, D15)":
        "Picard, K con las temperaturas de la pasada anterior (spec 029, D15)",
    "heat: theta of the scheme in time": "calor: theta del esquema en el tiempo",
    "1, implicit, of order one; 1/2 of order two, but it rings after a sudden change; stable from 1/2 to 1 (Zienkiewicz and Taylor 2000, Eq. 18.13 and p. 501; spec 029, D11)":
        "1, implícito, de orden uno; 1/2, de orden dos, pero oscila tras un cambio brusco; "
        "estable de 1/2 a 1 (Zienkiewicz y Taylor 2000, ec. 18.13 y pág. 501; spec 029, D11)",
    "heat: the capacity": "calor: la capacidad",
    "the consistent one may overshoot below a step of rho c e^2 / (6 k theta), and it is said; the lumped one does not (spec 029, D11)":
        "la consistente puede pasarse por debajo de un paso de rho c e^2 / (6 k theta), y se "
        "dice; la concentrada no (spec 029, D11)",
    "heat: the steps of a stage and how each grows over the one before":
        "calor: los pasos de una fase y cuánto crece cada uno sobre el anterior",
    "they fix the error in time as the mesh fixes it in space (rule 9; spec 029, D11)":
        "fijan el error en el tiempo como la malla lo fija en el espacio (regla 9; spec 029, D11)",
    "heat: the temperature it starts from (C)": "calor: la temperatura de la que parte (°C)",
    "uniform, or that of each material that gives its own, or the steady state of the first stage (spec 029, D6)":
        "uniforme, o la de cada material que da la suya, o el estacionario de la primera fase "
        "(spec 029, D6)",
    "heat: the conductivity of material {material} (k2/k1 and the angle, or its table)":
        "calor: la conductividad del material {material} (k2/k1 y el ángulo, o su tabla)",
    "k1 along the angle from x, k2 across it; a table gives k1 at the temperature of every point (spec 029, D10)":
        "k1 según el ángulo desde x, k2 en la perpendicular; una tabla da k1 a la temperatura de "
        "cada punto (spec 029, D10)",
    "the heat does not depend on the stresses, and its temperatures strain the stress analysis of every stage after the first through the expansion of the materials and the liners (spec 030, D10)":
        "el calor no depende de las tensiones, y sus temperaturas deforman el análisis "
        "tensional de cada fase después de la primera con la dilatación de los materiales y los "
        "revestimientos (spec 030, D10)",
    "heat: the thermal expansion of material {material} (1/C)":
        "calor: la dilatación térmica del material {material} (1/°C)",
    "heat: the thermal expansion of liner property {property} (1/C)":
        "calor: la dilatación térmica de la propiedad de revestimiento {property} (1/°C)",
    "measured from the temperature at the end of the first stage, and an element or a beam that enters is born without it; in plane strain with its component out of the plane (a free column stretches (1 + nu) alpha dT), a beam (1 + nu) alpha dT in each component; joints, bolts, geosynthetics, infinite elements and links do not expand (spec 030, D5, D7, D9)":
        "medida desde la temperatura del final de la primera fase, y un elemento o una viga que entra nace sin ella; en deformación plana con su componente fuera del plano (una columna libre se alarga (1 + nu) alfa dT), una viga (1 + nu) alfa dT en cada componente; juntas, bulones, geosintéticos, elementos infinitos y enlaces no se dilatan (spec 030, D5, D7, D9)",
    "it stays elastic beside a plastic ground (spec 028, D15)":
        "sigue elástica junto a un terreno plástico (spec 028, D15)",
    "dynamic stages: the highest harmonic frequency (Hz), the elements in its shortest shear wave and the steps in its period":
        "fases dinámicas: la mayor frecuencia armónica (Hz), los elementos que caben en su onda de corte más corta y los pasos en su periodo",
    "by the largest side of the elements of each material; no limit is set (spec 028, D24)":
        "con el lado mayor de los elementos de cada material; no se fija ningún límite (spec 028, D24)",
    "the interval of the record is not constant: from {least} to {most} s; it is taken as it is, straight between its points":
        "el intervalo del registro no es constante: de {least} a {most} s; se toma como es, en línea recta entre sus puntos",
    "the record starts at {start} s: its times are moved to start at 0":
        "el registro empieza en {start} s: sus tiempos se mueven para que empiece en 0",
    "the record starts at {value} and not at 0: it acts at once":
        "el registro empieza en {value} y no en 0: actúa de golpe",
    "the acceleration leaves a velocity of {value} m/s at its end (its largest is {peak} m/s): the base goes on moving at its last velocity":
        "la aceleración deja una velocidad de {value} m/s al final (la mayor es de {peak} m/s): la base se sigue moviendo con su última velocidad",
    "the default of the program": "el valor por defecto del programa",
    'the surface energy balance: Picard did not converge in {passes} passes (last change {change:.3g} C, tolerance {tolerance:g} C): its temperatures are not valid (spec 035, D20)':
        'el balance de energía de la superficie: Picard no ha convergido en {passes} pasadas (último cambio {change:.3g} C, tolerancia {tolerance:g} C): sus temperaturas no valen (spec 035, D20)',
    "the advection: the cell Peclet number rho_w c_w |q| h / (2 k) passes 1 in {elements} element(s), the largest {largest:.4g} at ({x:.6g}, {y:.6g}): there Galerkin's temperatures may oscillate (spec 034, D9: deduced in one dimension with linear elements); smaller elements along the flow do not":
        'la advección: el número de Peclet de la celda, rho_w c_w |q| h / (2 k), pasa de 1 en {elements} elemento(s), el mayor {largest:.4g} en ({x:.6g}, {y:.6g}): ahí las temperaturas de Galerkin pueden oscilar (spec 034, D9: deducido en una dimensión con elementos lineales); con elementos más pequeños a lo largo del flujo no oscilan',
    'the shortest step, {step:.6g} s, is below the bound of the consistent capacity, {bound:.6g} s, of the element at ({x:.6g}, {y:.6g}) (rho c e^2 / 6 k theta, e its shortest side: an estimate of one dimension): where the temperature changes fast in such an element it may go beyond those of the data; the lumped capacity, smaller elements there, or longer steps, do not':
        'el paso más corto, {step:.6g} s, está por debajo de la cota de la capacidad consistente, {bound:.6g} s, del elemento en ({x:.6g}, {y:.6g}) (rho c e^2 / 6 k theta, con e su lado más corto: una estimación de una dimensión): donde la temperatura cambia deprisa en un elemento así puede salirse de la de los datos; con la capacidad concentrada, elementos más pequeños ahí o pasos más largos no se sale',
    'the surface energy balance: Picard did not converge at t = {time:.6g} s in {passes} passes (last change {change:.3g} C, tolerance {tolerance:g} C): the stage stops there and its temperatures are not valid':
        'el balance de energía de la superficie: Picard no ha convergido en t = {time:.6g} s en {passes} pasadas (último cambio {change:.3g} C, tolerancia {tolerance:g} C): la fase se para ahí y sus temperaturas no valen',
    'k(T): Picard did not converge at t = {time:.6g} s in {passes} passes (last change {change:.3g} C, tolerance {tolerance:g} C): the stage stops there and its temperatures are not valid':
        'k(T): Picard no ha convergido en t = {time:.6g} s en {passes} pasadas (último cambio {change:.3g} C, tolerancia {tolerance:g} C): la fase se para ahí y sus temperaturas no valen',
    'the phase change: NCZ did not converge at t = {time:.6g} s in {passes} passes (tolerance {tolerance:g} C; Tubini et al. 2021 prove its convergence for finite volumes, not for every element: spec 033, D4): the stage stops there and its temperatures are not valid':
        'el cambio de fase: NCZ no ha convergido en t = {time:.6g} s en {passes} pasadas (tolerancia {tolerance:g} C; Tubini et al. 2021 demuestran su convergencia para volúmenes finitos, no para cualquier elemento: spec 033, D4): la fase se para ahí y sus temperaturas no valen',
    'the conductivity or the surface balance: in {steps} step(s), the first at t = {time:.6g} s, Picard did not settle in {passes} passes (largest last change {change:.3g} C, tolerance {tolerance:g} C); those steps keep the conductivity of their last pass, and the energy is conserved all the same (Tubini et al. 2021, ap. C; spec 033, D4)':
        'la conductividad o el balance de la superficie: en {steps} paso(s), el primero en t = {time:.6g} s, Picard no se ha asentado en {passes} pasadas (mayor último cambio {change:.3g} C, tolerancia {tolerance:g} C); esos pasos se quedan con la conductividad de su última pasada, y la energía se conserva igualmente (Tubini et al. 2021, ap. C; spec 033, D4)',
    'the conductivity: in {steps} step(s), the first at t = {time:.6g} s, Picard did not settle in {passes} passes (largest last change {change:.3g} C, tolerance {tolerance:g} C); those steps keep the conductivity of their last pass, and the energy is conserved all the same (Tubini et al. 2021, ap. C; spec 033, D4)':
        'la conductividad: en {steps} paso(s), el primero en t = {time:.6g} s, Picard no se ha asentado en {passes} pasadas (mayor último cambio {change:.3g} C, tolerancia {tolerance:g} C); esos pasos se quedan con la conductividad de su última pasada, y la energía se conserva igualmente (Tubini et al. 2021, ap. C; spec 033, D4)',
    'the temperature fell to {coldest:.6g} C, below {lowest:.6g} C, where the apparent capacity by components may be negative (spec 033, plan): the enthalpy is not monotonic there':
        'la temperatura ha bajado a {coldest:.6g} C, por debajo de {lowest:.6g} C, donde la capacidad aparente por componentes puede ser negativa (spec 033, plan): ahí la entalpía no es monótona',
    '{stage}: increments repeated by the brittle drop':
        '{stage}: incrementos repetidos por la caída frágil',
    "none: the criterion's own, more than an intact rock has if mi is below 25 (Hoek and Martin 2014, p. 291)":
        'ninguno: el del propio criterio, mayor que el de una roca intacta si mi es menor de 25 (Hoek y Martin 2014, p. 291)',
    'sigma_1 <= sigma_t over Hoek-Brown, with associated flow (Hoek and Martin 2014, p. 291; spec 042, D31)':
        'sigma_1 <= sigma_t sobre Hoek-Brown, con flujo asociado (Hoek y Martin 2014, p. 291; spec 042, D31)',
    'sigma_1 <= sigma_t over Hoek-Brown, whose own limit is s sigma_ci / m_b = {apex} (Hoek and Martin 2014, p. 291; spec 042, D31)':
        'sigma_1 <= sigma_t sobre Hoek-Brown, cuyo propio límite es s sigma_ci / m_b = {apex} (Hoek y Martin 2014, p. 291; spec 042, D31)',
    "reference, datum, rate per metre, cut-off: the material's value at the ground surface as it is drawn, and the depth, the shortest distance to it; an excavation does not move it (spec 042, D32)":
        'referencia, cota, gradiente por metro, corte: el valor del material en la superficie del terreno tal como está dibujada, y la profundidad, la distancia más corta a ella; una excavación no la mueve (spec 042, D32)',
    "rows of elevation and value, linear between them and constant outside; the material's own value is not used (spec 042, D32)":
        'filas de cota y valor, lineal entre ellas y constante fuera; el valor propio del material no se usa (spec 042, D32)',
    'material {material}: phi_0 and its drop for ten times the confining pressure':
        'material {material}: φ0 y su bajada al multiplicar por diez la presión de confinamiento',
    'phi = phi_0 - drop log10(sigma_3/pa), for the range of pressures of the tests; out of it, only as far as the strength does not fall as sigma_3 grows (Duncan et al. 1980, Eq. 12; spec 042, D30)':
        'φ = φ0 − bajada · log10(σ3/pa), para las presiones de los ensayos; fuera de ellas, solo hasta donde la resistencia no baja al crecer σ3 (Duncan et al. 1980, ec. 12; spec 042, D30)',
    'G / p_c, G proportional to the size of the yield surface at every moment (Potts and Zdravkovic 1999, Eq. VII.18 and Table 9.3; spec 042, D29)':
        'G/pc, con G proporcional al tamaño de la superficie de fluencia en cada momento (Potts y Zdravković 1999, ec. VII.18 y tabla 9.3; spec 042, D29)',
    'G = {ratio} p_c':
        'G = {ratio} pc',
}
