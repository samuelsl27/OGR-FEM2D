# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The Spanish of the canvas and its tools (spec 006, T21 and T22)."""

ES = {
    # the Boundaries menu
    "Add Excavation": "Añadir excavación",
    "Add External": "Añadir externo",
    "Add External Around...": "Añadir externo alrededor...",
    "Add Material Boundary": "Añadir contorno de material",
    "Add Stage Boundary": "Añadir contorno de fase",
    "Add Circular Excavation": "Añadir excavación circular",
    "Arc": "Arco",
    "Enter Coordinates...": "Introducir coordenadas...",
    "Enter Coordinates": "Introducir coordenadas",
    "Finish Boundary": "Terminar el contorno",
    "Move Vertex": "Mover vértice",
    "Insert Vertex": "Insertar vértice",
    "Delete Vertex": "Borrar vértice",
    "Delete Boundary": "Borrar contorno",
    # what the tools say
    "Click or type the first vertex [Enter: finish, Esc: cancel, Backspace: undo].":
        "Haz clic o escribe el primer vértice [Intro: terminar, Esc: cancelar, Retroceso: "
        "deshacer].",
    "Next vertex [a: arc, Enter: finish, Esc: cancel].":
        "Siguiente vértice [a: arco, Intro: terminar, Esc: cancelar].",
    "Click or type a point the arc goes through.":
        "Haz clic o escribe un punto por el que pase el arco.",
    "Click or type the end of the arc.": "Haz clic o escribe el final del arco.",
    "Click or type the centre of the circle.": "Haz clic o escribe el centro del círculo.",
    "Click or type a point of the circle (or @radius<0).":
        "Haz clic o escribe un punto del círculo (o @radio<0).",
    "Click the vertex to move.": "Haz clic en el vértice que quieres mover.",
    "Click or type where the vertex goes.": "Haz clic o escribe adónde va el vértice.",
    "Click the segment where the vertex goes.": "Haz clic en el segmento donde va el vértice.",
    "Click the vertex to delete.": "Haz clic en el vértice que quieres borrar.",
    "Click the boundary to delete.": "Haz clic en el contorno que quieres borrar.",
    "Cancelled.": "Cancelado.",
    "Boundary added.": "Contorno añadido.",
    "Boundary added; vertices put where it cuts others: %d":
        "Contorno añadido; vértices puestos donde corta a otros: %d",
    "No vertex within %d pixels of the click.": "Ningún vértice a menos de %d píxeles del clic.",
    "No boundary within %d pixels of the click.":
        "Ningún contorno a menos de %d píxeles del clic.",
    "Draw a boundary first: Boundaries > Add.": "Dibuja antes un contorno: Contornos > Añadir.",
    # the table of coordinates
    "The vertices in order; an empty row is skipped.":
        "Los vértices en orden; una fila vacía no cuenta.",
    "X (%s)": "X (%s)",
    "Y (%s)": "Y (%s)",
    "Add Row": "Añadir fila",
    "Add the vertices": "Añadir los vértices",
    "Row %d: X and Y must be numbers.": "Fila %d: X e Y tienen que ser números.",
    # the errors of drawing (canvas/tools.py)
    "An arc starts at a vertex: give the first vertex before it.":
        "Un arco empieza en un vértice: da antes el primer vértice.",
    "The boundary is closed: finish it, or undo the last step.":
        "El contorno está cerrado: termínalo, o deshaz el último paso.",
    "The point an arc goes through cannot be its start.":
        "El punto por el que pasa un arco no puede ser su inicio.",
    "That point is the last vertex already.": "Ese punto ya es el último vértice.",
    "That point is a vertex of this boundary already.": "Ese punto ya es un vértice de este contorno.",
    "Nothing is drawn yet.": "Todavía no hay nada dibujado.",
    "A closed boundary needs three vertices, an open one two.":
        "Un contorno cerrado necesita tres vértices; uno abierto, dos.",
    # the areas of the strength reduction (spec 009, T16)
    "Add Search Area": "Añadir área de búsqueda",
    "Add Exclusion Area": "Añadir área de exclusión",
    "Move Area Vertex": "Mover vértice de un área",
    "Delete Area": "Borrar área",
    "An area has straight sides: no arcs.": "Un área tiene lados rectos: sin arcos.",
    "An area needs three vertices.": "Un área necesita tres vértices.",
    "A water surface is open: undo the last step.":
        "Una superficie de agua es abierta: deshaz el último paso.",
    "A water surface needs two vertices.": "Una superficie de agua necesita dos vértices.",
    "No area under the click.": "No hay ningún área bajo el clic.",
    "Click the vertex of the area to move.": "Haz clic en el vértice del área que se mueve.",
    "Area added: it does not enter the mesh.": "Área añadida: no entra en la malla.",
    "Click the area to delete.": "Haz clic en el área que se borra.",
    "No vertex of an area within %d pixels of the click.":
        "No hay ningún vértice de un área a menos de %d píxeles del clic.",
    "Area of search %s: the elements wholly outside every area are elastic in the trials":
        "Área de búsqueda %s: los elementos enteros fuera de todas las áreas son elásticos en "
        "las pruebas",
    "Area of exclusion %s: the elements wholly inside it are elastic in the trials":
        "Área de exclusión %s: los elementos enteros dentro de ella son elásticos en las pruebas",
    "The areas of a model are of one kind: delete the others first (Analysis > Delete Area).":
        "Las áreas de un modelo son de una sola clase: borra antes las otras (Análisis > Borrar "
        "área).",
    "There are no areas: Analysis > Add Search Area.":
        "No hay áreas: Análisis > Añadir área de búsqueda.",
    'Move by Points': 'Mover por puntos',
    'Copy by Points': 'Copiar por puntos',
    'Rotate by Points': 'Girar por puntos',
    'Scale by Points': 'Escalar por puntos',
    'Whole Boundary': 'Contorno entero',
    'Finished: %d added.': 'Terminado: añadidos, %d.',
    'Finished: %d deleted.': 'Terminado: borrados, %d.',
    'Finished: %d changed.': 'Terminado: cambiados, %d.',
    'Vertex %s': 'Vértice %s',
    'The whole boundary %s': 'Todo el contorno %s',
    'Segment from %s to %s of %s': 'Tramo de %s a %s de %s',
    'The point typed is on no boundary.': 'El punto escrito no está en ningún contorno.',
    'Click the boundary: it goes on the whole of it.':
        'Pinche el contorno: se coloca en todo él.',
    'Click or type the base point [Esc: cancel].':
        'Pinche o escriba el punto base [Esc: cancelar].',
    'Click or type the pivot [Esc: cancel].': 'Pinche o escriba el pivote [Esc: cancelar].',
    'A point first: x, y.': 'Primero un punto: x, y.',
    'Click or type where it goes (or @dx, dy).': 'Pinche o escriba adónde va (o @dx, dy).',
    'Click or type where the copy goes (or @dx, dy).':
        'Pinche o escriba adónde va la copia (o @dx, dy).',
    'Type the angle in degrees, counter-clockwise, or click a point: the angle is that of the line to it.':
        'Escriba el ángulo en grados, antihorario, o pinche un punto: el ángulo es el de la línea hasta él.',
    'Type the factor and press Enter.': 'Escriba el factor y pulse Intro.',
    'Type the factor, a number above 0, and press Enter.':
        'Escriba el factor, un número mayor que 0, y pulse Intro.',
    'Click or type another point.': 'Pinche o escriba otro punto.',
    'Type the angle, or click a point away from the pivot.':
        'Escriba el ángulo, o pinche un punto que no sea el pivote.',
    'Typed points are for drawing and placing: Boundaries > Add.':
        'Los puntos escritos son para dibujar y colocar: Contornos > Añadir.',
    'Boundaries transformed: %d': 'Contornos transformados: %d',
    'First choose what to put on it: a restraint, a load, a condition or a liner.':
        'Elija antes qué poner en él: una restricción, una carga, una condición o un revestimiento.',
    'The stretch is the whole boundary now.': 'El tramo es ya todo el contorno.',
    'The stretch grows to the segment clicked.': 'El tramo crece hasta el segmento pinchado.',
    'Finish': 'Terminar',
    'Comma-separated values (*.csv)': 'Valores separados por comas (*.csv)',
    'Export CSV': 'Exportar CSV',
    'Import CSV': 'Importar CSV',
    'Import CSV...': 'Importar CSV...',
    'Export CSV...': 'Exportar CSV...',
    'Undo Import': 'Deshacer la importación',
    'The file is in %s and the model is shown in %s.':
        'El archivo está en %s y el modelo se muestra en %s.',
    'Line %d of the file: it must be two numbers, x and y, with a decimal point.':
        'Línea %d del archivo: deben ser dos números, x e y, con punto decimal.',
    'The file has no points.': 'El archivo no tiene puntos.',
    'The table has no points.': 'La tabla no tiene puntos.',
    '%d points read.': 'Puntos leídos: %d.',
    'Written: %s': 'Escrito: %s',
}
