# OGR FEM2D v0.0.107

**Spec 025, parte B (T5 a T7): la roca diaclasada y las juntas ubicuas en el modelo, el archivo 21,
los resultados y el banco.**

## Lo nuevo

- **El material** (D20): `Material.families`, de 0 a 3 `JointFamily` (la inclinación de la traza,
  en grados desde x, antihoraria, y el id de una propiedad de junta de la 015); con alguna, el
  material es una roca diaclasada cuya matriz es su ley (elástica, Mohr-Coulomb o Hoek-Brown).
  `Material.plastic` lo es también con una matriz elástica y familias. La regla `jointed_rock`: la
  propiedad existe y tiene resistencia, como mucho 3, inclinación finita, la ley de la matriz, ni
  axisimetría, ni variación con la profundidad, ni no drenado, ni consolidación. Una propiedad de
  junta que usa una familia no se borra.
- **El postproceso de juntas ubicuas** (D8, D21): `Model.ubiquitous` (`Ubiquitous`: hasta 3
  familias y «juntas y roca»), con su regla `ubiquitous`; se guarda con el modelo y **no entra en
  la huella**: cambiarlo no deja los resultados viejos.
- **El archivo 21** (lee la 20): `families` en cada material y `ubiquitous` en el archivo; en la
  huella, las familias solo si un material tiene, con su propiedad por su lugar.
- **La traducción**: `translate.engine_law(mat, model)` da `JointedRock` con la ley de siempre
  como matriz y las familias (en radianes, la ley de su propiedad, `md.joint_law`).
- **El informe y el «decidiendo»** (regla 12): las familias de cada material (inclinación,
  propiedad, criterio), que kn y ks no actúan (D4), el escalón (Box 16.3, el conjunto activo puede
  no ser único) y, de las propiedades de las familias que ninguna junta usa, su φmáx y su casilla
  del SSR. Tras calcular, por material y familia, los puntos que deslizan y los abiertos en el
  último escalón. El informe escribe ya palabras entre los números de un valor (`report/info._n`).
- **Las operaciones**: `material_set` con `families`; **`ubiquitous_set`** (una edición nueva,
  `model/edit.set_ubiquitous`); `laboratory_run` con `shear` (el cortante libre, D17) y la columna
  `gamma`.
- **Los resultados** (D13, D19): el archivo de resultados guarda las familias de cada roca
  diaclasada junto a la tabla de materiales (el atributo `families`, también en las pruebas del
  SSR) y `laws()` rehace la ley entera; **seis magnitudes** de un tipo nuevo (`jointed_rock`):
  γᵖ y εᵖ_n de cada familia, del estado (NaN donde no hay), solo con una roca diaclasada; **el
  factor de resistencia** de una roca diaclasada, el menor del de su matriz y el de cada familia
  (con sus marcas; «tracción» si una familia está abierta); **el postproceso**
  (`results/ubiquitous.py`): el factor de cada plano (la resistencia de su propiedad en su σn
  entre |τ|; «tracción» más allá de su corte; sin valor donde ningún plano tiene cortante), el
  menor de las familias y, con «juntas y roca», el menor con el factor de resistencia; la
  magnitud `ubiquitous_factor`, que la vista toma del modelo abierto.

## Lo encontrado

- **Un túnel en roca diaclasada con planos débiles no converge** (el de `_models.tunnel` a 800 kPa
  con planos de c = 20–100 kPa, sin sostenimiento): las cuñas deslizan, el Newton global diverge y
  la fase acaba en un punto cuyo incremento ya no tiene conjunto válido («no set of mechanisms»).
  Con planos de c = 200 kPa y φ = 35°, converge con 30 puntos deslizando. No es un fallo de la ley
  (su tangente es la derivada a 1e-11 en los puntos del cálculo): es el colapso dicho por la ley
  del punto donde el iterado se va.
- **La búsqueda del conjunto activo necesitó dos defensas más** (al calcular el modelo): la
  primera aproximación de un conjunto de varios mecanismos con los multiplicadores de los ya
  resueltos en el escalón (la esquina de un plano desde su corte solo), y, donde la tangente de la
  matriz es singular (en su vértice o en una arista), el paso con su jacobiano elástico, que saca
  la prueba de esa región; si aún no acaba, mínimos cuadrados con λ ≥ 0. Los incrementos del
  cálculo que fallaban se resuelven; los de un iterado que diverge, no (arriba).
- **Un factor infinito no se dibuja**: el postproceso en un punto sin cortante en ningún plano no
  tiene valor como magnitud.

## Comprobado

- `tests/test_jointed_rock_model_v0107.py` (13): el archivo (ida y vuelta bit a bit; la 20 sin
  familias; la 20 con ellas, rechazada); la huella (el postproceso fuera, las familias dentro, la
  propiedad por su lugar); las reglas de las familias y de lo que una roca diaclasada no puede
  tener, y las del postproceso; una propiedad en uso no se borra; la ley del motor; calcula, y las
  familias mueven el desplazamiento (regla 7 por el programa); el «decidiendo» y el informe;
  `material_set` y `ubiquitous_set`; el factor de un plano calculado a mano en una tensión
  uniforme, el de la roca diaclasada (el menor), «tracción», infinito sin cortante, «juntas y
  roca», el residual de una familia marcada; el archivo de resultados con las familias, las
  magnitudes iguales al estado, NaN fuera, el postproceso por la operación igual al de cada punto
  y los resultados válidos tras cambiarlo; el banco del modelo con el cortante libre (punto y
  probeta a 1e-8). Y los censos: las reglas nuevas en `tests/test_model_input_v009.py`, la edición
  nueva en `tests/test_api_model_v0013.py`, la versión 21 en los tests que la nombran y
  `tests/_format.without_21`.
