# OGR FEM2D v0.0.89

**Spec 022, parte B (T4 a T6): el material anisótropo en el modelo, el archivo 17, la traducción,
el informe, la operación y las magnitudes en ejes del material.**

## Lo nuevo

- **La ley `anisotropic` del material** (`model/model.py`): `aniso_kind` (`transverse` u
  `orthotropic`), `e1`, `e2`, `e3`, `nu12`, `nu13`, `nu23`, `g12` (kPa) y `aniso_angle` (grados, 0
  hasta que se dé, dicho con el resultado). `ELASTIC_LAWS = (elastic, anisotropic)`:
  `Material.plastic` es «no es elástica»; `Material.complete` dice si tiene la rigidez que el cálculo
  necesita (E y ν, o las constantes de su tipo), y la usan la lista de materiales, `project_get` y
  `project_validate`.
- **Las reglas**: E y ν no hacen nada con la ley anisótropa (regla 7); la transversalmente isótropa
  sin E3 ni ν23 (se deducen, D4); la admisibilidad del motor (D7) con sus frases; un tipo o un ángulo
  anisótropo en otra ley no hace nada; **la regla `anisotropic` del modelo** (D8): una variación con
  la profundidad, un material no drenado, una consolidación y un contorno infinito con un material
  anisótropo, con su frase en la lista de problemas y su traducción.
- **El archivo 17** (`formato.md`): sin claves nuevas; la ley `anisotropic` y sus parámetros solo en
  un archivo de la 17. Los tests que comprobaban la versión 16, a la 17.
- **La traducción**: `md.anisotropic_law`, la ley del motor en radianes (la transversalmente isótropa
  con E3 = E1 y ν23 = ν12 E2/E1); una constante que falta es `material_incomplete`; un modelo de
  materiales elásticos, isótropos o anisótropos, un escalón por fase.
- **Lo que va con el resultado** (regla 12): las siete constantes (las deducidas, escritas), el
  ángulo y su defecto, la fuente (Jaeger, Cook y Zimmerman 2007, §5.10) y que la integra la
  referencia en Python también con Rust; la línea de la ley en el informe, para los dos tipos.
- **`material_set`** toma la ley y sus parámetros: al ponerla quita E y ν; al dejarla, el tipo y el
  ángulo vuelven a su defecto; un tipo desconocido se rechaza por su nombre. El catálogo, al día.
- **Las magnitudes en ejes del material** (D10): `sigma_11`, `sigma_22`, `tau_12`, `eps_11`,
  `eps_22`, `gamma_12`, que necesitan la ley de cada punto (`NEEDS_LAW`): su ángulo gira el tensor
  con las funciones de `anisotropic.py` (el giro, en un único sitio). Solo se ofrecen (ventana de
  resultados, resumen e informe) con un material anisótropo: con uno isótropo serían las globales.

## Los tests

`tests/test_anisotropic_model_v0089.py` (12): el archivo con los dos tipos, bit a bit, y la ley
rechazada en un archivo de la 16; las reglas, una a una; la traducción (las dos leyes del motor, la
constante que falta, un escalón, **el ángulo mueve el desplazamiento a través del programa**); lo
que va con el resultado y el informe; la operación; las magnitudes en ejes del material (iguales a
las globales con una ley isótropa; giradas con un ángulo, contra la ec. 2.30 escrita aparte; sin
leyes, el error). `test_gui_interpret_v0015`: la lista de magnitudes sin las del material en un
modelo isótropo.
Mutaciones, 6 de 6 (la regla de E y ν, la transversalmente isótropa sin deducir ν23, la versión del
archivo, el giro de las deformaciones, E sin quitar al poner la ley, ν23 en lo que va con el
resultado).
