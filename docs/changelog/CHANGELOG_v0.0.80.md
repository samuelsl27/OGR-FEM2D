# OGR FEM2D v0.0.80

**Spec 020, parte C (T9, T10): la ventana.**

## Lo nuevo

- **Cargas > Carga sísmica...** (`stage_seismic`): una fila por fase con kh y kv, en los ejes del
  modelo; dice que la fuerza es γ (kh, kv − 1) sobre el peso del terreno, que las cargas, el agua
  embalsada y los soportes no llevan ninguna, que son totales por fase y que un talud que rompe
  hacia la izquierda lleva kh < 0.
- **Contornos > Añadir grieta de tracción** (`boundary_add` del tipo `tension_crack`) y **Agua de
  las grietas de tracción...** (`tension_crack_set`): una fila por grieta con su modo; solo va el
  valor que su modo lee. Desactivada sin grietas, y dice por qué.
- **Definir materiales**: la página de la curva potencial (a, b, d y la razón de dilatancia r), con
  la nota de que la integra la referencia en Python; el botón **Variación con la profundidad...**,
  con una fila por parámetro (E, c), su referencia (una cota o la cima del estrato), la cota, el
  gradiente por metro y el corte; un gradiente vacío quita la variación.
- **El lienzo**: la grieta con su trazo (discontinuo, carmesí) y la flecha del sismo de la fase
  mostrada, sobre la esquina superior derecha del modelo, a lo largo de (kh, kv).
- Los textos de las reglas `crack`, `variation` y `seismic`, y todo lo nuevo, en español.

## Lo encontrado

- Nada que cambie un número. b, d, kh y kv son símbolos iguales en español: van en la lista de las
  palabras que no se traducen.

## Los tests

`tests/test_gui_ssr_complements_v0080.py`: los menús y su español, la acción desactivada sin
grietas, los tres diálogos (lo que cambió, lo que no va, un número que no lo es), la página de la
curva y el lienzo.
