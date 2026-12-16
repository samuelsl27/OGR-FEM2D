# OGR FEM2D v0.0.169

**Spec 035, parte D (T1b, T13 y T14): los casos y el cierre.**

## Lo nuevo

- **El caso 090** (la columna de dos capas con una junta que aísla), analítico: las resistencias en serie
  (Fourier y el contacto de Zienkiewicz y Taylor 2000, ec. 7.7b) con la junta de conductancia, la
  perfecta y la que no aísla, en estacionario; y el transitorio de 30 días contra la referencia de una
  dimensión convergida (`comprobaciones/caso_090_transitorio.txt`).
- **El caso 091** (la columna estacionaria con el balance energético superficial de Saito y Šimůnek 2009
  y la radiación del FAO-56, con Richardson y neutral), contra la raíz de su ecuación resuelta aparte.
- **El tema de ayuda** «Calor: los contornos especiales», con sus fuentes, sus valores por defecto y sus
  casos.
- **Las fichas** VER-THM-10, -13, -14 y EJ-THM-07, -08, con su «Seguimiento» (no se montan: datos solo en
  gráficas, la nieve o sin referencia); **el registro de pendientes**, con lo resuelto marcado (035-00 a
  035-05, 029-05, -06, -07, -12) y lo que la 035 deja fuera (035-08 a 035-13); el plan de desarrollo.

## Lo encontrado

- **El plan pedía al transitorio de 090 10⁻⁶ °C frente a un prototipo de una dimensión «con el mismo
  método»**, y la malla de T3 mapeada con la capacidad concentrada no es una de una dimensión (las masas
  de los dos nudos de una fila no son iguales). Corregido **antes de medir**: la referencia, la de una
  dimensión convergida; la tolerancia, cinco veces el error del prototipo a la discretización del caso
  (0.0256 °C). Medido: 0.0169 °C en la cara superior, 3.6 veces el del prototipo allí (la 034 vio tres
  veces con la misma malla).

## Comprobado

- `tests/test_cases_090_091_v0169.py` (4): los dos casos con sus tolerancias escritas antes, y sus
  archivos. **090**: el estacionario al redondeo (2.5·10⁻¹⁴ a 3.4·10⁻¹⁴ °C), el flujo de cada elemento a
  6·10⁻¹⁴; el transitorio a 0.0169 de 0.0256 °C. **091**: T_s = 15.23704987 °C (Richardson) y 17.92339774
  °C (neutral), a menos de 10⁻⁶ °C de la raíz, en 66 y 33 pasadas de Picard.

## Suite

La suite entera de las partes C y D juntas (`--jobs 8`, sobre la instantánea en un worktree):
**2942/2943**; el que falló es el intermitente conocido del SSR (`test_during_the_ssr`), en verde solo
(3/3). Las dos partes van en un solo commit, el del árbol que se probó.
