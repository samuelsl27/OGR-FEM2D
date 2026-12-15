# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The Spanish of the tutorials in the help (spec 032, D10; ``ogr_fem2d/tutorials.py``)."""

ES = {
    'A circular tunnel in elastic rock':
        'Un túnel circular en roca elástica',
    "A circular tunnel of 2 m radius excavated in an elastic rock under a field stress of 10 MPa vertical and 5 MPa horizontal. Kirsch's solution gives the hoop stress on its wall.":
        'Un túnel circular de 2 m de radio excavado en una roca elástica bajo una tensión de campo de 10 MPa vertical y 5 MPa horizontal. La solución de Kirsch da la tensión tangencial en su pared.',
    'A new model: plane strain, stresses in kPa.':
        'Un modelo nuevo: deformación plana, tensiones en kPa.',
    'The square from (-40, -40) to (40, 40) m: twenty diameters, so that the boundary hardly touches the stresses near the tunnel.':
        'El cuadrado de (-40, -40) a (40, 40) m: veinte diámetros, para que el contorno apenas toque las tensiones cerca del túnel.',
    'The tunnel: centre (0, 0), radius 2 m.':
        'El túnel: centro (0, 0), radio 2 m.',
    'The rock: elastic, E = 5 GPa (5 000 000 kPa), ν = 0.25, no weight, starting from the field stress.':
        'La roca: elástica, E = 5 GPa (5 000 000 kPa), ν = 0,25, sin peso, partiendo de la tensión de campo.',
    'The rock in the two regions, outside the tunnel and inside it: a region has its material before it is excavated.':
        'La roca en las dos regiones, fuera del túnel y dentro de él: una región tiene su material antes de excavarse.',
    'The inside of the tunnel, excavated in stage 1.':
        'El interior del túnel, excavado en la fase 1.',
    'Constant: σ1 = 10 MPa at 90° (vertical), σ3 = 5 MPa, σz = 3.75 MPa.':
        'Constante: σ1 = 10 MPa a 90° (vertical), σ3 = 5 MPa, σz = 3,75 MPa.',
    'A graded mesh of triangles of six nodes, with 64 nodes on the tunnel.':
        'Una malla gradual de triángulos de seis nudos, con 64 nudos en el túnel.',
    'Mesh it.':
        'Mallarlo.',
    'Save it (the calculation needs the model saved).':
        'Guardarlo (el cálculo necesita el modelo guardado).',
    'Calculate it.':
        'Calcularlo.',
    "In the interpretation, a query on the tunnel's boundary: σyy at (2, 0) (the sidewall) and σxx at (0, 2) (the crown) are the hoop stress σθ there.":
        'En la interpretación, una consulta sobre el contorno del túnel: σyy en (2, 0) (el hastial) y σxx en (0, 2) (la clave) son allí la tensión tangencial σθ.',
    'Kirsch: σθ = 3σv − σh = 25 MPa in the sidewalls and 3σh − σv = 5 MPa in the crown. The program comes within a few per cent: the mesh is coarse and the box is finite.':
        'Kirsch: σθ = 3σv − σh = 25 MPa en los hastiales y 3σh − σv = 5 MPa en la clave. El programa queda a pocas unidades por ciento: la malla es gruesa y la caja, finita.',
    'The factor of safety of a slope':
        'El factor de seguridad de un talud',
    'A slope of 10 m at 2:1 in a soil with c′ = 10 kPa and φ′ = 20°, the first example of Griffiths and Lane (1999). The strength reduction finds its factor of safety, which the charts of Bishop and Morgenstern (1960) give as 1.380.':
        'Un talud de 10 m a 2:1 en un suelo con c′ = 10 kPa y φ′ = 20°, el primer ejemplo de Griffiths y Lane (1999). La reducción de resistencia encuentra su factor de seguridad, que los ábacos de Bishop y Morgenstern (1960) dan como 1,380.',
    'A new model: plane strain, kPa.':
        'Un modelo nuevo: deformación plana, kPa.',
    'The slope: (0, 0), (32, 0), (12, 10), (0, 10) m: the toe at x = 32, the crest at x = 12, 12 m of crown.':
        'El talud: (0, 0), (32, 0), (12, 10), (0, 10) m: el pie en x = 32, la cabeza en x = 12, 12 m de coronación.',
    'The soil: Mohr-Coulomb, c = 10 kPa, φ = 20°, ψ = 20° (associated), γ = 20 kN/m³, E = 100 MPa, ν = 0.3, loaded by its own weight from nothing.':
        'El suelo: Mohr-Coulomb, c = 10 kPa, φ = 20°, ψ = 20° (asociado), γ = 20 kN/m³, E = 100 MPa, ν = 0,3, cargado por su propio peso desde cero.',
    'The soil in the region.':
        'El suelo en la región.',
    'The left side, restrained in x only (rollers); the base stays fixed.':
        'El lado izquierdo, restringido solo en x (rodillos); la base queda fija.',
    'The slope and the crown, free.':
        'El talud y la coronación, libres.',
    'The strength reduction on, in the last stage, with its search by default.':
        'La reducción de resistencia activa, en la última fase, con su búsqueda por defecto.',
    'A uniform mesh of triangles of six nodes, 1 m in size.':
        'Una malla uniforme de triángulos de seis nudos, de 1 m de tamaño.',
    'Save it.':
        'Guardarlo.',
    'Calculate it: the stage first, then the trials of the strength reduction.':
        'Calcularlo: primero la fase y después los tanteos de la reducción de resistencia.',
    'The factor against the largest displacement of each trial; the critical trial shows its mechanism with View > Displacement Vectors.':
        'El factor frente al mayor desplazamiento de cada tanteo; el tanteo crítico muestra su mecanismo con Ver > Vectores de desplazamiento.',
    'The program gives a factor a little above 1.380: a coarse mesh of displacements is stiffer than the slope (the validation case 019, with 0.5 m, comes within 1 %).':
        'El programa da un factor algo por encima de 1,380: una malla gruesa de desplazamientos es más rígida que el talud (el caso de validación 019, con 0,5 m, queda a menos del 1 %).',
    'Seepage to a well in a confined aquifer':
        'La filtración hacia un pozo en un acuífero confinado',
    "A well of 0.15 m radius pumps 0.125 m³/s from a confined aquifer 5 m thick, with k = 0.002 m/s and a head of 16 m at 40 m. Thiem's solution (1906) gives the head around it.":
        'Un pozo de 0,15 m de radio bombea 0,125 m³/s de un acuífero confinado de 5 m de espesor, con k = 0,002 m/s y una altura de 16 m a 40 m. La solución de Thiem (1906) da la altura a su alrededor.',
    'A new model.':
        'Un modelo nuevo.',
    'Axisymmetry: x is the radius and the axis of the well is x = 0.':
        'Axisimetría: x es el radio y el eje del pozo es x = 0.',
    'The aquifer: from the wall of the well, r = 0.15 m, to r = 40 m, 5 m thick.':
        'El acuífero: de la pared del pozo, r = 0,15 m, a r = 40 m, de 5 m de espesor.',
    'The aquifer: elastic, E = 10 MPa, ν = 0.3, γ = 20 kN/m³ (the flow does not use them, the stresses do).':
        'El acuífero: elástico, E = 10 MPa, ν = 0,3, γ = 20 kN/m³ (el flujo no los usa; las tensiones sí).',
    'The aquifer in the region.':
        'El acuífero en la región.',
    'Its permeability, k = 0.002 m/s, isotropic.':
        'Su permeabilidad, k = 0,002 m/s, isótropa.',
    'Its pore pressure comes from the finite-element flow.':
        'Su presión intersticial sale del flujo por elementos finitos.',
    'On the wall of the well, an infiltration of −Q / (2π rw b) = −0.026526 m/s (the water leaves; no seepage face); on r = 40 m, a total head of 16 m. The roof and the floor, without condition, are impermeable.':
        'En la pared del pozo, una infiltración de −Q / (2π rw b) = −0,026526 m/s (el agua sale; sin cara de rezume); en r = 40 m, una altura total de 16 m. El techo y el muro, sin condición, son impermeables.',
    'A graded mesh of triangles of six nodes, at most 2 m, with a window of 0.1 m from the well to r = 2 m, where the head bends most.':
        'Una malla gradual de triángulos de seis nudos, de 2 m como mucho, con una ventana de 0,1 m del pozo a r = 2 m, donde la altura más se curva.',
    'Calculate it: the flow, then the stresses.':
        'Calcularlo: el flujo y después las tensiones.',
    'In the interpretation, a line at mid-height: the head is the pore pressure over γw plus the height, h = u / γw + y.':
        'En la interpretación, una línea a media altura: la altura es la presión intersticial entre γw más la cota, h = u / γw + y.',
    'Thiem: h(r) = H − Q / (2π k b) ln(re / r): 4.887 m on the wall, 8.661 m at 1 m and 13.242 m at 10 m.':
        'Thiem: h(r) = H − Q / (2π k b) ln(re / r): 4,887 m en la pared, 8,661 m a 1 m y 13,242 m a 10 m.',
    'Interpretation':
        'Interpretación',
    'the model of these steps, meshed; only Compute is left.':
        'el modelo de estos pasos, mallado; solo falta Calcular.',
    'The steps':
        'Los pasos',
    'What it should give':
        'Lo que debe dar',
    'Three models of our own, each built step by step from the menus, with the closed form it is checked against. A test builds and calculates each one in every version, so that the steps never fall behind the program.':
        'Tres modelos propios, cada uno construido paso a paso desde los menús, con la solución cerrada con la que se comprueba. Un test construye y calcula cada uno en cada versión, para que los pasos nunca se queden atrás del programa.',
}
