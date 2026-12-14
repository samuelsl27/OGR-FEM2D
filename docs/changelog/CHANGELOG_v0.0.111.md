# OGR FEM2D v0.0.111

**Spec 026, parte B (T5 a T7): Hardening Soil en el modelo, el archivo 22, la traducción con la
calibración, el informe, la operación y los resultados.**

## Lo nuevo

- **El material** (D20): la ley `hardening_soil` con E_50^ref, E_oed^ref y E_ur^ref (`hs_e50`,
  `hs_eoed`, `hs_eur`), m (`hs_m`), p_ref (`hs_pref`, 100 kPa por defecto), R_f (`hs_rf`, 0.9),
  K_0^nc (`hs_k0`, 1 − sin φ si no se da), el corte a tracción (`hs_tension`, 0), el OCR
  (`hs_ocr`, 1), s_min (`hs_smin`, p_ref/100 si no se da) y los parámetros internos calibrados o
  dados (`hs_internal`; `hs_ei`, `hs_alpha`, `hs_kskc`), con c, φ y ψ de la rotura y ν del
  material (ν_ur); sin E. Las reglas: lo que la otra forma de los internos toma no hace nada (regla
  7), los datos de la calibración, los rangos del motor; p_ref, R_f, el corte, el OCR o la forma de
  los internos en otra ley no hacen nada; la regla `hardening_soil` del modelo (variación con la
  profundidad, no drenado, consolidación, la reducción de un material marcado).
- **La traducción** (D7): `model.hardening_soil_law`, con los internos dados o calibrados
  (`engine/hardening_soil_calibration.calibrate`, en memoria por material y datos); una
  calibración que no converge es un `ModelError` con su frase.
- **El archivo 22**: la ley con sus parámetros, solo en un archivo de la 22; uno de la 21 se lee
  igual (`docs/modelo/formato.md`).
- **Lo que va con el resultado** (RF-2, RF-4, regla 12): la fuente y el caso (068), los internos
  (calibrados, con los datos que reproducen, o dados), K_0^nc, p_ref, R_f, s_min, el estado
  inicial, el corte y el escalón; la ley en el informe; tras calcular, por material, los puntos en
  el cono, en la rotura, en el casquete y en el corte.
- **La operación** `material_set` con los campos `hs_*`; la forma `given` limpia los datos de la
  calibración y `calibrated`, los internos.
- **Los resultados** (D19): tres magnitudes, γᵖ (`hs_gamma`), p_p (`hs_pp`) y φm (`hs_phim`, de la
  tensión efectiva, Benz 7.18), solo con una ley de Hardening Soil; el factor de resistencia, el de
  su rotura de Mohr-Coulomb con el corte no por encima de c cot φ.

## Lo encontrado

- **El túnel de prueba con c = 10 kPa** (φ = 35°, 300 kPa, sin sostenimiento) y α = 1 en 4
  escalones no converge (la búsqueda lineal se agota en el escalón 11); con 10 escalones, o con c =
  50 kPa, sí. Los tests usan c = 50 kPa; lo dicho queda como límite de robustez del cálculo con la
  ley en escalones grandes cerca de su vértice (corte a tracción en 0).
- **El cálculo es lento**: el mismo túnel, 12 a 75 s en Python (la ley integra con Newton y paso
  complejo en cada punto).

## Comprobado

- `tests/test_hardening_soil_model_v0111.py` (14): el archivo (ida y vuelta bit a bit, calibrado y
  dado; la 21 rechaza la ley y lee lo demás igual); las reglas (lo que no hace nada, los rangos con
  las palabras del motor, lo que la ley no puede tener, el SSR solo si está marcado); la ley del
  motor (dada; calibrada, que devuelve E_50, E_oed y K_0^nc a 10⁻⁶); el material incompleto;
  calcula, y E_i^ref, α y m mueven el desplazamiento (regla 7 por el programa); lo que va con el
  resultado y el informe; `material_set`; el factor de resistencia de la rotura; las magnitudes
  iguales al estado (y φm a la de la tensión), NaN fuera, ofrecidas solo con la ley; el informe
  tras calcular; el banco del modelo (punto y probeta a 10⁻⁸).
- Los censos: la regla nueva en `test_model_input_v009.py` y `test_engine_input_v002.py`, la
  versión 22 en los tests que la nombran (`tests/_format.py`), el catálogo de operaciones
  (`docs/operaciones/catalogo.md`, regenerado), el tipo de magnitud nuevo en
  `test_results_quantities_v0011.py` y `test_gui_interpret_v0015.py`; la versión 22 también en
  `test_cases_013_015_v0025.py`, `test_ssr_complements_model_v0079.py` y
  `test_validation_cases_v009.py` (las tres faltaban en la primera suite entera).
- **La calibración guarda en memoria lo que halla** (por material y datos): la suite entera lo vio
  como estado que un archivo de tests deja (regla 5). Cada test que calibra lo vacía al acabar
  (`_fresh`, en los tres archivos de la spec).
