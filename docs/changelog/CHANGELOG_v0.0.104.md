# OGR FEM2D v0.0.104

**Spec 024, parte C (T7): el endurecimiento y ablandamiento en la ventana.**

## Lo nuevo

- **Materiales** (Propiedades > Definir materiales): el tipo «Endurecimiento y ablandamiento
  (Vermeer y de Borst)» con su página: la ley de endurecimiento (la de la fuente, con φ límite, c
  intacta, εᶠ y εᶜ, «sin ablandamiento» si no se da; o una tabla de κ, φ, c con «Añadir fila» y
  «Quitar fila»), el ψ límite y la dilatancia (la de Rowe, o sin contracción), con la nota de la
  fuente, de la dependencia de la malla donde ablanda y de la integración en Python. E y ν, los de
  su elasticidad; la variación con la profundidad y la reducción de resistencia, deshabilitadas y
  dicho por qué. Una celda de la tabla que no es un número se dice con su fila y no se envía.
- **La interpretación**: las cuatro magnitudes del estado (κ, φ*, c, ψ*) solo con un material de
  esta ley, con su convenio («ángulos en grados; κ la deformación plástica efectiva»); Puntos
  plastificados marca en naranja los que ablandan (D9).
- **La ayuda**: un párrafo de la ley.

## Comprobado

- `tests/test_gui_strain_hardening_v0104.py` (5): la página (E y ν habilitados, la variación y el
  SSR no, y por qué; la ley de la fuente y la tabla con sus filas visibles; lo que se envía y lo que
  el modelo guarda; la celda mal escrita; añadir y quitar filas; volver a mostrarla sin cambios);
  el material sin parámetros marcado en la lista; el color de los que ablandan; las palabras en
  español. La lista de magnitudes de `tests/test_gui_interpret_v0015.py`, con el tipo nuevo.
- La lista por componente de `spec/constitution/guia-de-interfaz.md`: los textos por `tr()` con su
  traducción, la acción en el menú de siempre (Propiedades > Definir materiales), los campos con
  sus unidades, lo deshabilitado con su porqué, la nota corta de la fuente.
