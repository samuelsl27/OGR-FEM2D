# OGR FEM2D v0.0.81

**Spec 020, parte D (T11 a T14): los casos 052 a 056 y el cierre.** Las mallas, fijadas por sus
estudios (`spec/completed/020-complementos-ssr/comprobaciones/estudios_052_056.txt`); las
tolerancias, las escritas antes de medir (T0b).

## Los casos

| Caso | Referencia | Malla | Medido | Tolerancia |
|---|---|---|---|---|
| **052**, STR-25 | La serie de la capa de Gibson (`gibson.py`) | T6, 0.1 m bajo la carga, 0.5 lejos (1675) | el asiento de x = 0 a 0.8 m a −0.056 % como mucho | 1 % |
| **053**, SLP-101 | Loukidis et al. (2003): F = 1.000 con kc | H/10 (6503 T6) | a [1.0039, 1.0059]; b [1.0039, 1.0059]; con H/20, a [0.998, 1.000] | 3 % |
| **054**, SLP-46 | Duncan y Wright (2005): 0.75, 0.90, 1.03, 1.13 | H/10 (5541 T6), sin búsqueda lineal | 0.789, 0.934, 1.057, 1.145: **a, +5.2 %** (hallazgo) | 5 % |
| **055**, SLP-34/100 y 31/94 | Baker (2003): 1.48, 1.35, 0.97, 1.50 | H/20 (5675 T6) | 1.488, 1.383, 0.967, 1.541; cocientes 1.076 (−1.8 %) y 0.627 (−3.0 %) | 5 % y 3 % |
| **056**, SLP-70 | ACADS 1(b), árbitro 1.65 (comparación) | h = 0.5 (11285 T6) | **1.5625 (−5.3 %)** (hallazgo); seca 1.645; sin franja 1.674 | 5 % |

052 corre en la suite (2 s); 053 a 056, en el banco (`validacion/banco.py`, con los cocientes de
055 y la monotonía de 054).

## Lo encontrado

- **El Newton de la curva potencial no aceptaba un residuo en su redondeo.** Junto al vértice el
  residuo de F se queda en ~10⁻¹² (las tensiones llevan λ E), por encima del 10⁻¹³ pedido, y el
  retorno se negaba: en el SSR del caso 055 las pruebas fallaban por el retorno y la búsqueda leía
  un colapso en 0.713 (con la malla gruesa, 1.436). Corregido: se acepta un residuo que ningún paso
  baja ya si está por debajo de 10⁻¹⁰ de las tensiones (como el Hoek-Brown); con ello, 1.502 y
  1.488. Test nuevo en `test_ssr_complements_engine_v0078`.
- **Con el E0 de STR-25 (10⁻⁴ kPa) la malla no converge** (113 a 124 mm, frente a los 54.96 de la
  serie): la regla de los puntos en el centro de los lados pone puntos sobre la superficie, donde
  E = 10⁻⁴. El caso 052 usa E0 = 29.9 kPa (decidido en T0b por la serie).
- **054 — la búsqueda lineal hace fallar pruebas por debajo del colapso.** Con ella, c y d se
  quedaban en 1.014 con H/10 y a y d en 0.19 con H/20 («6 búsquedas agotadas»; la búsqueda del
  factor no es monótona: 1.016 falla y 1.05 a 1.12 convergen). Sin ella, F crece con cz y b, c y d
  cumplen; a queda a +5.2 %. Con H/20 y sin búsqueda lineal, d baja a 0.936: sin resolver. Para la
  propietaria; el sospechoso, el terraplén de c = 0 (spec 011).
- **056 — el agua de la grieta como presión en toda la franja es más severa que el empuje del
  equilibrio límite**: la franja llena del enunciado da −5.3 % frente al árbitro; la seca, 1.645
  (−0.3 %), solo un 1.7 % por debajo de sin franja (1.674). Para la propietaria.
- **Memoria**: con varios estudios a la vez, la LU de `faer` de 25 787 T6 se queda sin memoria
  (053 b con H/20); el caso usa H/10.
- **Procesos parados**: un estudio lanzado desde la entrada estándar no puede usar el pool de
  procesos en Windows (el módulo principal no se reimporta); los estudios van en un script.

## Los tests

`tests/test_cases_052_056_v0081.py`: 052 medido en la suite; los archivos de 053 a 056 son sus
modelos; el banco los corre; lo medido, dentro de la tolerancia (054 y 056 dicen su hallazgo).
