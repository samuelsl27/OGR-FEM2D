# Propuesta a OGR-GUI: lo genérico de la spec 037

Spec 037, D18 (decisión de la propietaria del 2026-12-15: «lo que puedas reaprovechar de Slip2D,
genial»). Lo que sigue se escribió **en OGR FEM2D, para su ventana**, sin tocar `ogr_ui`: sirve igual
a OGR Slip2D y a cualquier programa de la suite, así que se propone a la sesión de OGR-GUI para que lo
compartan. Esta nota es la propuesta; **no se ha pedido aún** a esa sesión (lo hace la propietaria o
se le pide con su OK).

Cada pieza nombra su archivo aquí, lo que hace, lo que depende de este programa y la evidencia
(sus tests).

| Pieza | Aquí | Qué hace | Lo que es de FEM2D | Evidencia |
|---|---|---|---|---|
| **Ventana de gráficos** | `ogr_fem2d/gui/charts.py` (`ChartWindow`, `show_chart`) | El gráfico de `ogr_ui.xy_chart.show_xy_chart`, con su misma firma, más la barra de navegación de matplotlib, la rejilla, guardar en PNG o SVG y copiar o exportar los datos en CSV | Nada: usa `keep_chart` y `_numbers_with_a_point` de `ogr_ui.xy_chart` | `tests/test_interpret_v0154.py::TestTheCharts` (los datos vuelven a los mismos números; PNG y SVG; la rejilla se apaga: el fallo de `grid(False, alpha=…)` de matplotlib) |
| **Exportar y copiar la imagen de la vista** | `ogr_fem2d/gui/figures.py` (`scene_image`, `export`, `copy`) | La escena de un `QGraphicsView` a PNG del ancho pedido, en blanco, y al portapapeles | Nada | `tests/test_interface_v0150.py` (parte A) |
| **La regla** | `ModelView.ruler_ticks`, `draw_rulers` en `ogr_fem2d/gui/canvas/view.py` | Las marcas redondas en las unidades mostradas, arriba y a la izquierda, en `drawForeground` | El factor de longitud (`units`) | `tests/test_interface_v0150.py` |
| **Filtro de selección y diálogos de editar contornos** | `ogr_fem2d/gui/dialogs/boundary_edit.py` | Mover o copiar (dx, dy), girar, escalar (uniforme o por ejes), convertir, editar coordenadas con Pegar, filtro por clases; adaptados de `ogr_gui/dialogs/boundary_dialogs.py` de Slip2D | Las clases de contorno (`KIND_TEXT`) | `tests/test_interface_v0150.py` (parte C) |
| **Opciones de visualización** | `ogr_fem2d/gui/display.py`, `dialogs/display_options.py` | Un `DisplayOptions` inmutable guardado en las preferencias (JSON, lo que no se reconoce se ignora) y su diálogo | Las capas (cargas, juntas, agua…) | `tests/test_view_options_v0153.py` |
| **Navegación y medida** | `ogr_fem2d/gui/navigation.py` y los modos de `ModelView` | Zoom ventana, desplazar, zoom a límites, fase anterior y siguiente, medir | `stage_tabs` y las unidades | `tests/test_view_options_v0153.py` |
| **Las anotaciones dibujadas** | `ogr_fem2d/gui/canvas/annotations.py` | Las primitivas de `ogr_core.annotations.drawing` a elementos de Qt, adaptado de `ogr_gui/canvas/annotation_items.py` de Slip2D | La tabla de materiales y la cota en las unidades mostradas | `tests/test_view_options_v0153.py` |

Lo que conviene que OGR-GUI decida al tomarlas: la ventana de gráficos puede sustituir a
`show_xy_chart` con la misma firma (los programas no cambian sus llamadas); los demás son piezas
nuevas del paquete. Lo que es de cada programa (sus capas, sus clases de contorno, sus unidades)
quedaría como parámetro.

© 2026 Samuel Sáez López — UPCT — AGPL-3.0-or-later
