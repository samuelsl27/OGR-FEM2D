# OGR FEM2D v0.0.112

**Spec 026, parte C (T8): Hardening Soil en la ventana.**

## Lo nuevo

- **Definir materiales**: el tipo «Hardening Soil (Schanz; Benz)» con su página (las rigideces en
  p_ref, m, p_ref, c, φ, ψ, R_f, K0nc, σt, OCR, s_min, la forma de los parámetros internos y
  E_i, α, K_s/K_c), la fuente y su caso en la nota (RF-2); E y la variación con la profundidad
  deshabilitados, con su porqué (su rigidez es E_ur en p_ref; D15); la casilla del SSR habilitada,
  con la nota de que el cálculo lo rechaza marcado; «Calibrar ahora» dice los internos calculados
  (RF-4), sin escribirlos; calibrado muestra E50, Eoed y K0nc y esconde E_i, α, K_s/K_c, dado al
  revés (regla 7).
- **La interpretación**: las tres magnitudes, solo con un material de la ley; en «Puntos
  plastificados», la cruz del cono en su color, la de la rotura en morado y un cuadrado verde
  azulado en el casquete (D12, D19).
- La traducción española de todo lo nuevo.

## Comprobado

- `tests/test_gui_hardening_soil_v0112.py` (5): la página, calibrado y dado, lo que se envía y lo
  que el modelo toma; la calibración a petición (la arena densa de Benz: E_i ≈ 65 250, α 1.475),
  dicha y no escrita; el material sin sus parámetros marcado en la lista y la calibración que lo
  dice; las marcas y colores de la rotura y del casquete; el español.
- Cuatro textos iguales en español (el nombre de la ley con sus autores y tres fórmulas de
  símbolos), en la lista de `tests/test_gui_window_v0014.py` (`SAME`), como decisión.
- La lista por componente de `spec/constitution/guia-de-interfaz.md`: todo texto con `tr()`, la
  acción en su menú (*Propiedades → Definir materiales*), los campos con su unidad, lo que no se
  puede usar deshabilitado con su porqué y no escondido sin aviso.
