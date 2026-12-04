# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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
    "valid": "válidos",
    "stale": "obsoletos",
    "incomplete": "incompletos",
    "cancelled": "cancelados",
    "missing": "no hay",
    "damaged": "dañados",
    "not opened": "sin abrir",
    "none": "ninguno",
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
    "Drucker-Prager: c {c}, phi {phi} deg, psi {psi} deg, match {fit}":
        "Drucker-Prager: c {c}, phi {phi}°, psi {psi}°, ajuste {fit}",
    "Hoek-Brown: sigma_ci {sigma_ci}, m_b {mb}, s {s}, a {a} and m_g {mg}":
        "Hoek-Brown: sigma_ci {sigma_ci}, m_b {mb}, s {s}, a {a} y m_g {mg}",
    "Hoek-Brown: sigma_ci {sigma_ci}, GSI {gsi}, m_i {mi}, D {d} and m_g {mg}":
        "Hoek-Brown: sigma_ci {sigma_ci}, GSI {gsi}, m_i {mi}, D {d} y m_g {mg}",
    "m_b {mb}, s {s} and a {a}": "m_b {mb}, s {s} y a {a}",
    "a GSI of {gsi}": "un GSI de {gsi}",
    "Region at {point}": "Región en {point}",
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
    "below the associated flow: the result can depend on the steps and on the mesh (spec 007, RF-8; spec 008, RF-13)":
        "por debajo del flujo asociado: el resultado puede depender de los escalones y de la "
        "malla (spec 007, RF-8; spec 008, RF-13)",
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
}
