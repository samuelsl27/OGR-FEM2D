# OGR FEM2D v0.0.100

**Spec 023, parte C (T7): Cam-Clay en la ventana.**

## Lo nuevo

- **Propiedades > Definir materiales**: la ley «Cam-Clay modificado» con M, λ, κ, N y p_ref (1 kPa
  hasta que se dé), el corte (G o ν constante, con su campo) y la superficie inicial (el OCR o la
  presión de preconsolidación, con el suyo); E y las variaciones con la profundidad deshabilitadas,
  ν solo con ν constante; el SSR deshabilitado, y por qué; la nota con la ley, su fuente y el «más
  lento» de la referencia.
- **La interpretación**: las cinco magnitudes del estado en la lista con un material de Cam-Clay;
  Ver > Puntos plastificados dibuja en azul los del lado seco.
- **La ayuda**: un párrafo con la ley y dónde está su estado.
- La traducción española de todo lo nuevo.

## Comprobado

- `tests/test_gui_cam_clay_v0100.py` (3): la página, sus filas según las formas, lo que manda
  Aplicar y lo que el modelo toma; el color del lado seco; las palabras en español. La lista por
  componente de la guía de interfaz: cada campo con su unidad y su texto en `tr()`, los combos con
  su dato, lo deshabilitado con su porqué en la etiqueta emergente, la acción en su menú de siempre.
