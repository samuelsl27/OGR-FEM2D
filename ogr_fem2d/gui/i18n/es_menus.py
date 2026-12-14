# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The Spanish of the menus, the actions and the main window."""

ES = {
    # the menus, in their order (RF-13)
    "File": "Archivo",
    "Edit": "Edición",
    "View": "Vista",
    "Analysis": "Análisis",
    "Boundaries": "Contornos",
    "Mesh": "Malla",
    "Yielded Points": "Puntos plastificados",
    "Loading": "Cargas",
    "Displacements": "Desplazamientos",
    "Support": "Soporte",
    "Groundwater": "Agua",
    "Statistics": "Estadística",
    "Properties": "Propiedades",
    "Tools": "Herramientas",
    "Window": "Ventana",
    "Help": "Ayuda",
    # File, Edit, Window, Help
    "New": "Nuevo",
    "Open...": "Abrir...",
    "Open": "Abrir",
    "Save": "Guardar",
    "Save As...": "Guardar como...",
    "Save As": "Guardar como",
    "Preferences...": "Preferencias...",
    "Exit": "Salir",
    "Undo": "Deshacer",
    "Redo": "Rehacer",
    "Model": "Modelo",
    "Zoom All": "Ver todo",
    "Zoom In": "Acercar",
    "Zoom Out": "Alejar",
    "Grid": "Rejilla",
    "About OGR FEM2D...": "Acerca de OGR FEM2D...",
    "About OGR FEM2D": "Acerca de OGR FEM2D",
    # the menus of later phases (D4)
    "Bolts": "Bulones",
    "Bolts come in spec 014.": "Los bulones llegan con la spec 014.",
    "Liner Properties...": "Propiedades de revestimiento...",
    "Add Liner": "Añadir revestimiento",
    "Liners...": "Revestimientos...",
    "Delete Liner": "Borrar revestimiento",
    "Liner Hinge": "Rótula del revestimiento",
    "Liner Forces...": "Esfuerzos de los revestimientos...",
    "Liners": "Revestimientos",
    "Water table and pore pressures": "Nivel freático y presiones intersticiales",
    "Pore pressures come in phase 2 (spec 010).":
        "Las presiones intersticiales llegan en la fase 2 (spec 010).",
    "Probabilistic analysis": "Análisis probabilístico",
    "The probabilistic analysis comes in phase 6 (spec 027).":
        "El análisis probabilístico llega en la fase 6 (spec 027).",
    "Drawing tools and annotations": "Herramientas de dibujo y anotaciones",
    "Annotations and measuring tools come in a later spec.":
        "Las anotaciones y las herramientas de medida llegan en una spec posterior.",
    # the state of the window
    "Untitled": "Sin título",
    "Plane strain": "Deformación plana",
    "Axisymmetric": "Axisimetría",
    "There is no model: File > New.": "No hay modelo: Archivo > Nuevo.",
    "Nothing to undo.": "Nada que deshacer.",
    "Nothing to redo.": "Nada que rehacer.",
    "No model: File > New, or File > Open.": "Sin modelo: Archivo > Nuevo, o Archivo > Abrir.",
    "Draw the external boundary: Boundaries > Add External.":
        "Dibuja el contorno externo: Contornos > Añadir externo.",
    "Unsaved changes": "Cambios sin guardar",
    "The model has changes that are not saved.": "El modelo tiene cambios sin guardar.",
    "Discard changes": "Descartar cambios",
    "Converted: see the report of what came and what did not.":
        "Convertido: mira el informe de lo que se ha traído y lo que no.",
    "The language changes the next time OGR FEM2D starts.":
        "El idioma cambia la próxima vez que se abra OGR FEM2D.",
    "2-D geotechnical analysis by finite elements, part of the OpenGeoRock Suite.":
        "Análisis geotécnico 2D por elementos finitos, parte de OpenGeoRock Suite.",
    "Licence: AGPL-3.0-or-later.": "Licencia: AGPL-3.0-or-later.",
    "Icons: Font Awesome Free (CC BY 4.0, SIL OFL 1.1), through qtawesome (MIT).":
        "Iconos: Font Awesome Free (CC BY 4.0, SIL OFL 1.1), a través de qtawesome (MIT).",
    # the names of the undo steps (api/messages.py, fem.step.*)
    "Project settings": "Ajustes del proyecto",
    "Add boundary": "Añadir contorno",
    "Material": "Material",
    "Delete material": "Borrar material",
    "Ubiquitous joints": "Juntas ubicuas",
    "Assign material": "Asignar material",
    "Excavate": "Excavar",
    "Add stage": "Añadir fase",
    "Excavation relaxation": "Relajación de la excavación",
    "Delete stage": "Borrar fase",
    "Rename stage": "Renombrar fase",
    "Time of a stage": "Tiempo de una fase",
    "Consolidation of a stage": "Consolidación de una fase",
    "Seismic coefficients of a stage": "Coeficientes sísmicos de una fase",
    "Water of a tension crack": "Agua de una grieta de tracción",
    "Drainage of a material": "Drenaje de un material",
    "Field stress": "Tensión de campo",
    "Condition": "Condición",
    "Delete condition": "Borrar condición",
    "Condition in a stage": "Condición en una fase",
    "Liner property": "Propiedad de revestimiento",
    "Delete liner property": "Borrar propiedad de revestimiento",
    "Add liner": "Añadir revestimiento",
    "Liner": "Revestimiento",
    "Delete liner": "Borrar revestimiento",
    "Default condition of the external boundary": "Condición por defecto del contorno externo",
    "Load": "Carga",
    "Delete load": "Borrar carga",
    "Load in a stage": "Carga en una fase",
    "Mesh settings": "Ajustes de la malla",
    "Remove mesh": "Quitar la malla",
    "Calculation settings": "Ajustes del cálculo",
    "Strength reduction": "Reducción de resistencia",
    "Strength reduction area": "Área de la reducción de resistencia",
    "Delete strength reduction area": "Borrar área de la reducción de resistencia",
    "Random variable": "Variable aleatoria",
    "Delete random variable": "Borrar variable aleatoria",
    "Water surface": "Superficie de agua",
    "Delete water surface": "Borrar superficie de agua",
    "Water of a material": "Agua de un material",
    "Water of a material in a stage": "Agua de un material en una fase",
    "Water settings": "Ajustes del agua",
    "Grid of pressures": "Rejilla de presiones",
    "Delete grid of pressures": "Borrar rejilla de presiones",
    "Hydraulic property of a material": "Propiedad hidráulica de un material",
    "Flow condition": "Condición del flujo",
    "Delete flow condition": "Borrar condición del flujo",
    "Flow condition in a stage": "Condición del flujo en una fase",
    "Flow settings": "Ajustes del flujo",
    "Discharge section": "Sección de descarga",
    "Delete discharge section": "Borrar sección de descarga",
    # the trials of the strength reduction in the interpretation (spec 009, T18)
    "Displacement Vectors": "Vectores de desplazamiento",
    "Trial:": "Prueba:",
    "Stages": "Fases",
    "Trial %d: F = %.6g": "Prueba %d: F = %.6g",
    "(critical)": "(crítica)",
    "(by the regularized path)": "(por el camino regularizado)",
    "These results have no strength reduction with fields: Analysis > Strength Reduction, then "
    "Compute.":
        "Estos resultados no tienen una reducción de resistencia con campos: Análisis > Reducción "
        "de resistencia, y después Calcular.",
    "Trial %d of the strength reduction: F = %.6g, stage %s":
        "Prueba %d de la reducción de resistencia: F = %.6g, fase %s",
    "Displacement from the start of the stage": "Desplazamiento desde el principio de la fase",
    "Vectors: the largest, %s %s, drawn %s times its size":
        "Vectores: el mayor, %s %s, dibujado %s veces su tamaño",
    # the curve of the strength reduction (spec 009, T19)
    "Strength Reduction Curve...": "Curva de la reducción de resistencia...",
    "Strength Reduction Curve": "Curva de la reducción de resistencia",
    "These results have no strength reduction: Analysis > Strength Reduction, then Compute.":
        "Estos resultados no tienen reducción de resistencia: Análisis > Reducción de "
        "resistencia, y después Calcular.",
    "Converged": "Convergidas",
    "Not converged: F = %.6g": "No convergió: F = %.6g",
    "Critical: F = %.6g": "Crítica: F = %.6g",
    "Largest displacement during the trial (%s)": "Mayor desplazamiento durante la prueba (%s)",
    "Factor of safety F": "Factor de seguridad F",
    # the bolts (spec 014)
    "Bolt Properties...": "Propiedades de bulón...",
    "Add Bolt": "Añadir bulón",
    "Add Bolt Pattern...": "Añadir patrón de bulones...",
    "Bolts...": "Bulones...",
    "Ungroup Bolt Pattern": "Desagrupar patrón de bulones",
    "Delete Bolt": "Borrar bulón",
    "Bolt Forces...": "Fuerzas de los bulones...",
    "Add bolt": "Añadir bulón",
    "Add bolt pattern": "Añadir patrón de bulones",
    "Bolt": "Bulón",
    "Bolt property": "Propiedad de bulón",
    "Delete bolt": "Borrar bulón",
    "Delete bolt property": "Borrar propiedad de bulón",
    "Ungroup bolts": "Desagrupar bulones",
    "Joint property": "Propiedad de junta",
    "Delete joint property": "Borrar propiedad de junta",
    "Add joint": "Añadir junta",
    "Joint": "Junta",
    "Delete joint": "Borrar junta",
    "Add joint network": "Añadir red de juntas",
    "Joint network": "Red de juntas",
    "Delete joint network": "Borrar red de juntas",
    "Ungroup joints": "Desagrupar juntas",
    "Add structural interface": "Añadir interfaz estructural",
    "Structural interface": "Interfaz estructural",
    "Delete structural interface": "Borrar interfaz estructural",
    "Add pile": "Añadir pilote",
    "Pile": "Pilote",
    "Delete pile": "Borrar pilote",
    "Pole of the infinite boundary": "Polo del contorno infinito",
    'Add Joint': 'Añadir junta',
    'Joint Properties...': 'Propiedades de junta...',
    'Joints...': 'Juntas...',
    'Joint Networks...': 'Redes de juntas...',
    'Delete Joint': 'Borrar junta',
    'Joint Values...': 'Valores de las juntas...',
    'Joints Slipping or Open': 'Juntas que deslizan o abiertas',
    'Ubiquitous Joints...': 'Juntas ubicuas...',
    # the flow (spec 017, T10-T12)
    'Hydraulic Property (Flow)...':
        'Propiedad hidráulica (flujo)...',
    'Add Flow Condition...':
        'Añadir condición del flujo...',
    'Flow Conditions...':
        'Condiciones del flujo...',
    'Delete Flow Condition':
        'Borrar condición del flujo',
    'Flow Settings...':
        'Ajustes del flujo...',
    'Stage Times...':
        'Tiempos de las fases...',
    'Add Discharge Section':
        'Añadir sección de descarga',
    'Discharge Sections...':
        'Secciones de descarga...',
    'Flow Lines and Free Surface':
        'Líneas de flujo y superficie libre',
    'Flow of the Stage...':
        'Flujo de la fase...',
    'Flow':
        'Flujo',
    'Drainage and Pore Water...':
        'Drenaje y agua de los poros...',
    # spec 020 (D17)
    'Seismic Loading...':
        'Carga sísmica...',
    'Tension Crack Water...':
        'Agua de las grietas de tracción...',
    'Add Tension Crack':
        'Añadir grieta de tracción',
    'Laboratory Test...':
        'Ensayo de laboratorio...',
}
