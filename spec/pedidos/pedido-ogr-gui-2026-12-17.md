<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena -->

# Pedido de OGR FEM2D a OGR-GUI (2026-12-17)

> **Borrador para la propietaria; no se ha enviado.** Lo lleva ella a la sesión de OGR-GUI, o se le pide a esa
> sesión con su OK (`AGENTS.md`: lo genérico con Qt se cambia solo en OGR-GUI, y aquí no se copia). Sale del plan de
> cierre de lo pendiente (`spec/plan-de-cierre.md`, §3).

1. **La propuesta de la spec 037** (037-02): `spec/completed/037-interfaz-al-nivel-de-slip2d/propuesta-ogr-gui.md`.
   Recoge lo que FEM2D hizo para ponerse al nivel de la interfaz de Slip2D y que serviría a todos los programas: la
   ventana de gráficos, exportar y copiar la imagen, la regla, el filtro y los diálogos de editar contornos, las
   opciones de visualización, la navegación y la medida, y las anotaciones dibujadas. El código está en FEM2D, con sus
   tests (`gui/charts.py`, `figures.py`, `display.py`, `navigation.py`, `canvas/annotations.py` y
   `dialogs/boundary_edit.py`). Si OGR-GUI lo adopta, FEM2D lo toma de allí y quita su copia.
2. **El ángulo del enganche ortogonal** (006-06): el control `ortho_snap_angle_deg` del diálogo de enganche no hace
   nada. Por eso FEM2D no pone el diálogo en un menú (su regla 7: ningún ajuste puede no hacer nada). Las palancas del
   enganche de la barra de estado tampoco estaban conectadas; FEM2D las conectó en su spec 037.
