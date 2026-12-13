# OGR FEM2D v0.0.103

**Spec 024, parte B (T4 a T6): el endurecimiento y ablandamiento en el modelo, el archivo 20, los
resultados y el banco.**

## Lo nuevo

- **El material** (D3, D4, D18): la ley `strain_hardening` con E y ν del material, `sh_psi` (el ψ
  límite), `sh_hardening` (`source`, con `sh_phi`, `sh_c` (la cohesión intacta), `sh_ef` y
  `sh_ec`; o `table`, con `sh_table`, filas κ, φ, c) y `sh_dilatancy` (`rowe` o
  `no_contraction`); los dos últimos con su valor por defecto, dicho con el resultado. Las reglas:
  lo que la otra ley de endurecimiento toma no hace nada (regla 7); una tabla que no sea filas de
  tres números; los rangos del motor con sus palabras; la regla `strain_hardening` del modelo
  (variación con la profundidad, no drenado, consolidación, SSR). El contorno infinito, admitido
  (toma la E y la ν del material, D14).
- **El archivo 20** (lee la 19): la ley y sus campos, la tabla como lista de filas, solo en la 20.
- **La traducción, el informe y el «decidiendo»**: la ley en radianes; la ley de la fuente o la
  tabla, el ψ límite con su φcv, el escalón implícito de primer orden y la integración en Python.
  Tras calcular, por material, los puntos que ablandan en el último escalón (con el aviso de la
  dependencia de la malla) y los que empezaron con κ₀ > 0 (D8, D9).
- **La operación** `material_set` con los campos de la ley y la tabla (la tabla quita φ, c, εᶠ y
  εᶜ; la ley de la fuente quita la tabla) y el catálogo.
- **Los resultados** (D17): un tipo de magnitud nuevo, `strain_hardening`, con κ, el rozamiento
  movilizado φ*, la cohesión movilizada (la de Mohr-Coulomb, c*/cos φ*) y la dilatancia movilizada
  ψ* (Rowe, con el φcv del material), del estado de cada punto (NaN en los de otra ley y en los que
  no empezaron); solo con una ley de este tipo. El factor de resistencia, con la superficie última
  (de Borst 1986, pág. 48: c* = 0 con ablandamiento, el φ límite; con tabla, la última fila).

## Lo encontrado

- **Un túnel con ablandamiento rápido de la cohesión** (εᶜ = 1 %) no converge en el modelo de
  prueba (`_models.tunnel` a 300 kPa) ni partiendo los escalones: el ablandamiento localiza (D9).
  Con εᶜ = 5 % sí. No es un fallo de la ley (el punto y la probeta convergen siempre que hay
  solución): es el aviso de la fuente sobre el ablandamiento como propiedad del material.
- **El banco del modelo no necesitó nada**: traduce el material y la ley fija su estado inicial.

## Comprobado

- `tests/test_strain_hardening_model_v0103.py` (14): el archivo (las dos leyes, ida y vuelta bit a
  bit; la 19 la rechaza; una tabla mal formada); las reglas (lo que no hace nada, los rangos, la
  regla `strain_hardening`); la ley del motor de cada forma; calcula, y εᶠ mueve el desplazamiento
  (regla 7 por el programa); el «decidiendo» y el informe; `material_set` con las dos leyes y la
  tabla; el factor de resistencia con la superficie última; las magnitudes del estado iguales al
  estado guardado, NaN fuera, solo con la ley; el banco del modelo con las dos formas, punto y
  probeta a 1e-8. Y los censos: la regla nueva en `tests/test_model_input_v009.py`, la versión 20
  del archivo en los tests que la nombran.
