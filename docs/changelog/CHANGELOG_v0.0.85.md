# OGR FEM2D v0.0.85

**Spec 021, parte C (T9 a T11): los cuadriláteros y la malla mapeada en el modelo, el archivo, los
resultados, las operaciones y el informe.**

## Lo nuevo

- **El modelo**: la regla `quadrilaterals` (D12) niega, con su nombre, lo que no va con Q4 o Q8:
  juntas y redes de juntas, interfaces estructurales, pilotes, un contorno infinito, bulones,
  revestimientos, el flujo y sus presiones (`fem`) y la consolidación (materiales no drenados o
  fases de consolidación); con su frase en la lista de problemas y en español. La malla guardada
  admite elementos de 4 y 8 nudos.
- **Lo que no dependía del elemento, ya no supone triángulos** (con `engine/topology.py`): el
  polígono de cada elemento para las áreas del SSR (`translate`) y para el agua (`water`), el
  centroide para el campo por estratos (`field`), la grieta (`cracks`) y el peso saturado
  (`water`), y los lados para el agua embalsada (`water`) y las cargas de lado (`loads`). Con
  triángulos, los mismos números.
- **El archivo, versión 16** (D14; `docs/modelo/formato.md`): sin claves nuevas; `mesh_settings`
  con 4 u 8 nudos y la clase `mapped`; un archivo de la 15 se lee igual.
- **Los resultados** (D11): la recuperación SPR con el polinomio del desplazamiento de cada
  elemento (Zienkiewicz y Taylor 2000, ec. 14.28): [1, x, y, xy] en el Q4 y la serendípita en el
  Q8; en los triángulos, los mismos bits (el método sigue siendo `spr-by-material/1`). El dibujo
  subdivide el cuadrado de referencia; la localización de un punto (`locate`) mira si está dentro
  con la forma de su elemento.
- **Las operaciones y el informe** (D15): `mesh_settings` con la clase `mapped` y 4 u 8 nudos;
  `mesh_generate` dice la clase y la regla («gauss 2x2 (reduced)» en el Q8); el informe, la
  integración («Gauss 2 × 2, reducida»), el tamaño y las divisiones de cada segmento de una malla
  mapeada.

## Lo encontrado

- **La localización rechazaba cualquier punto de un cuadrilátero**: miraba si alguna coordenada
  local era negativa, lo que en (ξ, η) ∈ [−1, 1]² es lo normal. Ahora con `shape.outside`, que en
  los triángulos es lo mismo.

## Los tests

`tests/test_quadrilaterals_model_v0085.py` (11): las capas cargadas de los tests de la spec 005 con
malla mapeada de Q4 y de Q8, calculadas por el programa: el dibujo cubre el modelo una vez; σyy y
σxx, que los dos elementos contienen, exactas en todos los vértices del dibujo y en un punto
consultado; la recuperación de un campo del polinomio de cada elemento, exacta en todos los nudos
de una malla distorsionada; el archivo 16 de ida y vuelta y un archivo de la 15; las negativas, cada
una con su nombre, y nada de eso con triángulos; las operaciones y el informe. Los tests de las
versiones del archivo, a la 16.
