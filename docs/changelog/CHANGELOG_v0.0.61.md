# OGR FEM2D v0.0.61

**Spec 016, parte D: la ventana.** En `main`; no toca `rust/`.

## Lo nuevo

- **El modelo** (`gui/dialogs/interfaces.py`):
  - Propiedades > Interfaces estructurales... y Pilotes...: una fila por objeto, con lo que se
    cambia (el revestimiento y las juntas de cada cara, los extremos y la fase; la sección, el fuste,
    S, D, la punta y la carga en cabeza de la fase mostrada), escrito con `interface_edit` y
    `pile_edit`.
  - Contornos > Añadir interfaz estructural y Añadir pilote: se dibuja la línea (la cabeza del pilote
    en su primer vértice) y se pregunta qué es; `interface_add` o `pile_add`.
  - Contornos > Contorno infinito...: si el resto del exterior es infinito (`condition_default`) y su
    polo, el centroide o un punto dado (`infinite_pole_set`).
  - El diálogo de propiedades de revestimiento admite el geosintético, con J (sin valor por defecto),
    su resistencia y su residual.
- **La interpretación** (`gui/interpret/supports.py`):
  - Revestimientos > Tabla y gráficos de revestimientos..., Bulones > Tabla y gráficos de bulones...,
    Juntas > Tabla y gráficos de juntas... y Revestimientos > Geosintéticos y puntas de pilote...: la
    tabla de la fase con las filas sin valor y su motivo (sin instalar, excavado);
  - el gráfico de una magnitud frente a la distancia, x, y u otra magnitud (N frente a M), un soporte
    o todos (una serie por soporte);
  - la evolución de un punto a lo largo de las fases;
  - la exportación a CSV, los mismos números (`support_table`).
  - Ver > Diagrama de los soportes: N de los revestimientos, σn de las juntas y N de los enlaces
    dibujados sobre el modelo, normales a cada uno, el mayor una vigésima parte del modelo.
- Los textos nuevos, con su traducción; las reglas `interface`, `pile` e `infinite` dicen dónde se
  arreglan.

## Lo que se encontró

Nada nuevo en esta parte.

## Tests

- `tests/test_gui_interfaces_v0061.py` (5): los menús; el geosintético en el diálogo; dibujar una
  interfaz y un pilote; las listas y el contorno infinito; la tabla con sus motivos, las series por
  soporte, frente a x, la evolución, la exportación y el diagrama.
- `tests/test_gui_joints_v0056.py`: las juntas, en su sitio de los menús, que ya no son los
  últimos.
