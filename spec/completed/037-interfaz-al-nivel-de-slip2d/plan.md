# Plan — Spec 037, la interfaz al nivel de OGR Slip2D

> **Escrito el 2026-12-15** con D1–D20 de `spec.md`. Las piezas de Slip2D se leen y no se tocan; lo
> genérico que se escriba aquí se propone a OGR-GUI (D18).

## Parte A — v0.0.150: el fallo y lo aprobado en la 006

- **El enganche (D1)**, en `gui/main_window.py`: las señales `snap_toggled`, `ortho_toggled`,
  `osnap_toggled` de `OgrStatusBar` cambian `tools.snap.settings`; `grid_toggled` llama a la misma
  función que Ver > Rejilla, y esta pone el interruptor (un solo estado). F8 y F3, `QShortcut` que
  pulsan el interruptor de la barra (como Slip2D, «un solo sitio guarda el estado»). Tests: con cada
  interruptor, el punto que devuelve `tools.snapped` cambia (ortogonal: un punto a 3° de la horizontal
  sale horizontal; enganche a objetos: un punto a 5 px de un vértice sale en el vértice).
- **Exportar y copiar (D2)**: `export_image(path, width)` y `copy_image()` en las dos ventanas (la
  pregunta de la ruta y del ancho, en `act_export_image`, aparte para que los tests no abran diálogos).
  Modelo: la escena entera (`itemsBoundingRect`) sobre una `QImage` blanca. Interpretación: la escena y
  la leyenda a su derecha. Menús: Archivo > Exportar imagen…, Edición > Copiar imagen; en la
  interpretación, Resultados > Exportar imagen… y Copiar imagen.
- **Contextuales (D3)**: `ToolController.clicked` con el botón derecho llama a
  `window.canvas_context(x, y)`, que elige el objeto (vértice, segmento, región, nada; o el dibujo en
  curso) y abre `canvas_menu(...)`, un `QMenu` construido por una función que los tests llaman sin
  `exec`. Cada entrada **reutiliza la acción del menú** y la aplica al objeto ya elegido: las que abren
  un diálogo y después esperan un clic (cargas, desplazamiento impuesto, borrar condición o carga)
  dejan `tools.action` y el menú la aplica al segmento o vértice con `window.place`; las de edición
  (insertar o borrar vértice, borrar contorno, mover vértice) ponen el modo y llaman a `_edit_at` con
  el punto.
- **Contextual de la consulta (D4)**: la interpretación guarda sus consultas dibujadas; el botón
  derecho cerca de una abre su menú (ver, borrar, copiar datos); Consulta > Consultas… las lista.
- **Barra de herramientas (D5)** y **regla (D7)**: `_build_toolbar` con los grupos de la spec (solo
  acciones con icono); Ver > Barra de herramientas y Ver > Regla, acciones con su casilla. La regla se
  dibuja en `ModelView.drawForeground`, en coordenadas de la vista, con los pasos de la rejilla.
- **La ayuda (032)**: cada acción nueva, su descripción en `help/entries.py` y su español; el censo de
  la parte B de la 032 lo exige. `inventory.py`, su motivo (son de la ventana).

## Parte B — v0.0.151: atajos y varias ventanas

La tabla de atajos (D6), tras la decisión de la propietaria, con su test; Archivo > Nueva ventana y la
lista de Ventana (D8), una sesión por ventana; el puente con el agente sigue a la ventana que lo
activó.

## Parte C — v0.0.152: selección y edición

El modo Seleccionar (D9) en `canvas/controller.py`, con la selección en la ventana y su resaltado en
`canvas/marks.py`; las operaciones nuevas de transformación (girar, escalar, copiar) en
`api/ops/model.py` sobre las de `ogr_core.geometry`; la tabla de coordenadas de un contorno existente;
arrastrar vértices (D11).

## Parte D — v0.0.153: vista, medida y anotaciones

El diálogo de opciones (D15) sobre un `DisplayOptions` de la ventana, guardado en las preferencias;
zoom ventana, pan, límites y Re Pág/Av Pág (D16); medir; las anotaciones (D17) en el modelo (versión
nueva del archivo) y en la interpretación.

## Parte E — v0.0.154: interpretación

La malla deformada (D12) desde los desplazamientos nodales de la fase, con su identidad; la ventana de
gráficos (D13) sobre la de `ogr_ui.xy_chart` con `NavigationToolbar2QT`, exportar y varias fases; la
fase de referencia (D14), restando campos en la capa de resultados, sin tocar el `.h5`.

## Parte F — v0.0.155: ajustes y cierre

La tabla de fases, las unidades mostradas de tiempo y permeabilidad, duplicar material (D19); la
propuesta a OGR-GUI (D18); el cierre.
