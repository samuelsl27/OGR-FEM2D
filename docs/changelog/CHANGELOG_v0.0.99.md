# OGR FEM2D v0.0.99

**Spec 023, parte B (T4 a T6): Cam-Clay en el modelo, el archivo 19, los resultados y el banco.**

## Lo nuevo

- **El material** (D2, D3, D7): la ley `cam_clay` con `cc_m`, `cc_lambda`, `cc_kappa`, `cc_n`,
  `cc_pref` (kPa, 1 hasta que se dé, dicho con el resultado), `cc_shear` (`g` con `cc_g`, o `nu`
  con el ν del material), `cc_initial` (`ocr` con `cc_ocr`, o `pc` con `cc_pc`). Las reglas: E sin
  uso, ν con G constante, G con ν constante, el OCR con pc y pc con el OCR, cada uno dicho (regla
  7); los rangos del motor con sus palabras; la regla `cam_clay` del modelo (variación con la
  profundidad, no drenado, consolidación, contorno infinito, SSR).
- **El archivo 19** (lee la 18): la ley y sus campos, solo en la 19.
- **La traducción, el informe y el «decidiendo»**: la ley en kPa; los parámetros, N con p_ref y
  su defecto, el corte, la superficie inicial (con la definición del OCR) y la integración en
  Python. Tras calcular, por material, los puntos que plastifican del lado seco en el último
  escalón (con el aviso de la dependencia de la malla) y los de superficie agrandada (D7, D12).
- **La operación** `material_set` con los campos de la ley (la ley quita E; G constante quita ν; ν
  constante quita G; cada superficie inicial quita el valor de la otra) y el catálogo.
- **Los resultados** (D17): un tipo de magnitud nuevo, `cam_clay`, con la presión de
  preconsolidación, el volumen específico, el OCR = pc/p′, 2p′/pc (lado húmedo por encima de 1, seco
  por debajo) y εv^p, del estado de cada punto (NaN en los de otra ley), en los nudos por la misma
  recuperación; solo con una ley de Cam-Clay. El factor de resistencia, M p′/q.

## Lo encontrado

- **El banco del modelo no necesitó nada**: traduce el material y la ley fija su estado inicial
  desde σ0.

## Comprobado

- `tests/test_cam_clay_model_v0099.py` (14): el archivo con las dos formas y la 18 que lo rechaza;
  las reglas; la traducción y lo incompleto; un túnel en Cam-Clay calculado, donde p_ref mueve el
  desplazamiento; lo que va con el resultado; el informe; la operación; el factor de resistencia;
  las magnitudes del estado iguales al estado guardado, NaN fuera de la ley, y el informe de lo
  agrandado; el banco del modelo (el punto y la probeta iguales a 1e-8). Los censos de las reglas
  (`test_engine_input_v002`, `test_model_input_v009`, `gui/problems.py`).
