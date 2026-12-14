# OGR FEM2D v0.0.108

**Spec 025, parte C (T8): la roca diaclasada y las juntas ubicuas en la ventana.**

## Lo nuevo

- **Materiales**: el grupo «Planos de debilidad (roca diaclasada)», una tabla de hasta 3 familias
  (la inclinación en las unidades del modelo y la propiedad de junta, entre las que tienen
  resistencia) con añadir y quitar, y su nota (kn y ks no actúan; solo con una ley elástica,
  Mohr-Coulomb o Hoek-Brown, en deformación plana; integrada en Python). Deshabilitado con otra
  ley, y dice por qué. Con una matriz elástica y familias, la casilla del SSR se puede marcar (sus
  planos tienen resistencia, D9).
- **La interpretación**: *Juntas → Juntas ubicuas…* (regla 3), su diálogo (hasta 3 familias,
  «Solo juntas» o «Juntas y roca»), que escribe `ubiquitous_set` (un paso de deshacer; los
  resultados siguen válidos) y muestra la magnitud «Juntas ubicuas (factor)», que la lista ofrece
  solo cuando hay familias; las seis magnitudes de la roca diaclasada, solo con una; **los puntos
  donde una familia desliza o se abre, un rombo verde** en «Puntos plastificados».
- **El banco**: la casilla «Cortante libre (τ = 0; deformación plana, lateral en tensión)», solo en
  deformación plana.
- La traducción española de todo lo nuevo.

## Comprobado

- `tests/test_gui_jointed_rock_v0108.py` (5): las familias en Materiales (solo las propiedades con
  resistencia, una inclinación que no es un número dicha y no enviada, como mucho tres, quitar,
  deshabilitado con Drucker-Prager, el SSR con matriz elástica); las juntas ubicuas desde el menú,
  escritas en el modelo, mostradas, los resultados válidos y deshechas en un paso; el color de los
  planos y el tipo de sus magnitudes; el cortante libre del banco; las palabras en español.
