# OGR FEM2D v0.0.160

**Spec 033, ampliación (D25 a D29): lo que trae el original de Côté y Konrad (2005).** Pedida por la
propietaria después del cierre («Incorpóralo aquí»), cuando consiguió Côté y Konrad (2005) y Kersten
(1949). Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **El suelo helado de Côté y Konrad, completo** (D25): la porosidad helada n_f y la saturación helada
  S_rf del 9 % de aumento de volumen del agua que se hiela (ecs. 17–22), en k_sat(f) y en K_e. Johansen
  sigue con n y S_r.
- **La k de las partículas desde el cuarzo** (D26): la de Johansen, 7.7^q·2.0^(1−q) (3.0 con q ≤ 0.2), en
  las dos leyes; o la k_s dada, una de las dos.
- **La curva de Anderson y Tice** (D27), de la superficie específica (ecs. 23–24): θ_u baja al enfriar,
  f = min(1, θ_u/θ), la líquidus en 0 °C.
- **El archivo 32** (D29): `quartz` y `surface` en `freezing`; lee la 31. Los diálogos, las operaciones
  y el catálogo de operaciones, con ellos.
- **Los casos** (D28): **086 rehecho** con la forma completa (lo esperado, calculado de nuevo antes de
  medir); **087 (VER-THM-12)**, Johansen con el cuarzo de los cuatro suelos de la ficha. La página de ayuda
  del agua que se hiela, con 087.

## Lo encontrado

- **El archivo con el nombre de Johansen (1977) era otro**: Schjønning (2021), *Geoderma* 402 (abierto),
  que no da los α y β de Lu et al. Johansen (1977) sigue sin conseguirse; su ley está en Côté y Konrad
  (2005), que la citan.
- **La conductividad del cuarzo es 7.7 W/(m·°C)** (Johansen, por Côté y Konrad 2005, ec. 27: 7.69): el 8.8
  de Dai et al. (2019) no es el de Johansen. Con 7.7, los saturados de THM-12 salen 2.214, 1.842, 1.483 y
  1.353 W/(m·°C), lo que lee la ficha en su figura (2.2, 1.85, 1.5 y 1.35).
- **El 9 % mueve la k helada**: la arena de Fairbanks saturada y helada pasa de 4.129 a 4.065 W/(m·°C). La
  forma de la v0.0.159 (por Dai et al. y Boulanger-Martel et al.) no lo llevaba.
- **Côté y Konrad corrigen una errata de la traducción de Johansen** (y de Farouki) en la ley de la turba
  (su ec. 7); la turba sigue fuera.
- **Anderson y Tice, el signo**: con la ecuación de Côté y Konrad (23), el agua no congelada baja al
  enfriar; la duda de T12 se resuelve.

## Comprobado

- `tests/test_freezing_extension_v0160.py` (14): Côté y Konrad helado frente a su página, el 9 % que mueve
  el número, Johansen que no lo lleva; el cuarzo; Anderson y Tice frente a su página, su derivada, su codo
  y un transitorio que conserva la energía; las reglas, el archivo 32 y la lectura de la 31; la regla 7;
  el diálogo. Cinco mutaciones, cada una con algún test en rojo. Los dos tests de Côté y Konrad de la
  v0.0.156, pasados a la forma completa.
- `tests/test_case_087_v0160.py` y `tests/test_cases_084_086_v0159.py`: 086 a 1.4·10⁻¹² y 087 a
  2.6·10⁻¹², relativas.
- **La suite entera** (con el registro, `--jobs 6`): **2856 de 2857**; el fallo, `test_during_the_ssr`
  (el intermitente de tiempos), en verde solo (3 de 3). Las páginas de los casos: 084 a 087 «cumple».
