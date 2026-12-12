# OGR FEM2D v0.0.91

**Spec 022, parte D (T10): la ventana.**

## Lo nuevo

- **Propiedades > Definir materiales**: el tipo «Elástico anisótropo», con su página: el tipo
  (transversalmente isótropo u ortótropo), las constantes que pide cada uno (E3 y ν23 solo en el
  ortótropo), el ángulo del eje 1 desde x y el texto que dice qué es cada ν (νij = −εj/εi bajo σi),
  qué eje queda fuera del plano y que con el motor de Rust es más lento. E, ν y las variaciones con
  la profundidad, deshabilitadas con él (con el porqué en el aviso); la reducción de resistencia,
  también (es elástico). La lista marca el material «(constantes por dar)».
- **Análisis > Ensayo de laboratorio…**: el material, el análisis, σ0, el nivel, el elemento de la
  probeta, la tabla de tramos (cada dirección con su control y su objetivo total), los ensayos con
  nombre para añadir un tramo, Calcular (la operación `laboratory_run`), lo que dice la identidad,
  las curvas (q–εa, εv–εa, p–q y σ1/σ3–εa, con `ogr_ui.xy_chart`, una serie por nivel, en las
  unidades del modelo) y Exportar (la tabla CSV). Las curvas y Exportar esperan a un cálculo, y lo
  dicen.
- **La traducción** de todo el texto nuevo, de los dos diálogos, del menú y de las magnitudes en
  ejes del material.

## La guía de interfaz (lista por componente)

Lo conocido primero (el diálogo de materiales de siempre, una página más); lo que decide, a la
vista (el ensayo entero en una ventana); valores por defecto escritos (un tramo triaxial, σ0 = 100
kPa, T6); entradas tolerantes (la caja numérica de la suite; un rechazo dicho sin cerrar el diálogo);
reconocer, no recordar (los ensayos con nombre); un control deshabilitado dice por qué.

## Los tests

`tests/test_gui_anisotropic_v0091.py` (3): la página anisótropa (los campos de cada tipo, E, ν, las
variaciones y la reducción deshabilitados, Aplicar y el modelo, la marca de la lista); el ensayo
(el menú, el tramo inicial, un tramo con nombre, Calcular con la probeta de Q8, la identidad dicha,
las series de los dos niveles, una curva, Exportar, un rechazo que no cierra, las curvas esperando);
las palabras nuevas en español.
Mutaciones, 6 de 6 (las filas de E3 y ν23, E y ν habilitados, E enviado con la ley anisótropa, la
conversión de unidades de los tramos, las curvas sin habilitar tras calcular, el menú); dos
sobrevivieron a la primera vuelta y endurecieron el test.
