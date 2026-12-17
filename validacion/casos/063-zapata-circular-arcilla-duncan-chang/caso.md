# 063 — Zapata circular en arcilla con Duncan-Chang (Duncan y Chang 1970, fig. 19)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-15`: es, sin decirlo, la zapata de la fig. 19 de la fuente (la ficha la atribuye a Tomlinson, 2001) |
| Fuente científica | Duncan y Chang (1970), págs. 1649–1650, figs. 4 y 19: la zapata, sus parámetros, su malla, sus incrementos y **su curva calculada**; la comprobación elástica de su ec. (16) con Ip = 0.69 y la carga de hundimiento de su ec. (17), qult = 6.2 c |
| Tipo de referencia | publicada (el resultado numérico de la fuente, leído de su figura; y su comprobación elástica) |
| Tipo de análisis | axisimetría; tensión total (la fuente: los parámetros de un ensayo sin drenaje, φ = 0, pág. 1636); Duncan-Chang con ν constante; carga creciente por escalones |

## Qué comprueba

Duncan-Chang en un problema de contorno: la rigidez que cae con el nivel de tensión, el módulo de
rotura cuando la arcilla agota su resistencia y, a cargas pequeñas, el asiento elástico.

## Geometría, material, contorno y fases

- Zapata de 8 ft de diámetro (a = 4 ft = 1.219 m) y 1 ft de canto, de hormigón, **sobre** la
  superficie de una capa de arcilla de 40 ft (12.19 m); el contorno radial a 26 ft del borde (r = 30
  ft = 9.144 m) con rodillos (solo se mueve en vertical) y la base fija (pág. 1649).
- Arcilla: K = 47, n = 0, Rf = 0.9, c = 0.5 t/ft² (47.88 kPa; la tonelada corta), φ = 0, γ = 110
  lb/ft³ (17.28 kN/m³), ν = 0.48 (fig. 19); pa = 1 atm = 101.325 kPa (con K = 47 da Ei = 4762 kPa
  = 49.7 t/ft²: los «50 t/ft²» de la fuente). **E_f = 10 lb/ft² (0.479 kPa)**: el de la zapata en
  arena de la misma fuente (pág. 1648); para la arcilla no lo dice.
- **Lo que la fuente no da y aquí se fija**: el hormigón, elástico con E = 2·10⁷ kPa y ν = 0.2, sin
  peso; la zapata, pegada a la arcilla; la tensión inicial, la de la gravedad con K0 = ν/(1 − ν) =
  0.923 (la de una carga de gravedad elástica con ν = 0.48; con n = 0 y φ = 0, K0 solo entra por el
  desviador inicial, D23).
- La presión, uniforme sobre la cara de arriba de la zapata, en incrementos de 0.25 t/ft² (pág.
  1649) hasta 3.5 t/ft², un escalón por incremento; la variante con cuatro escalones por incremento
  dice cuánto mueve el esquema (D25).
- El asiento: el desplazamiento vertical del centro de la base de la zapata.

## Valor esperado y de dónde sale

**Los puntos de la fig. 19** (asiento en ft frente a la presión media en t/ft²), leídos el
2026-12-13 antes de ejecutar el programa: el centro de cada círculo negro, hallado en el escaneo
como el máximo local de un filtro de disco, con los ejes calibrados por los lados del recuadro (las
presiones leídas salen a 0.01 t/ft² de 0.5, 1.0, …, 3.5). Los de 0.5 y 1.0 t/ft² tocan el lado de
arriba del recuadro y su centro no es fiable: no se comparan.

| q (t/ft²) | 1.5 | 2.0 | 2.5 | 3.0 | 3.5 |
|---|---|---|---|---|---|
| asiento (ft) | 0.158 | 0.258 | 0.424 | 0.836 | 3.49 |

- **Tolerancia: 20 % hasta 2.5 t/ft² y 30 % a 3.0**, escritas antes de medir. No es la de la
  lectura (±0.01 ft) sino la del problema: la fuente no da el hormigón, la tensión inicial ni su
  elemento (125 cuadriláteros), y cerca del hundimiento el asiento depende de E_f y de la malla
  (la propia fuente lo dice de la zapata en arena, pág. 1648).
- **A 3.5 t/ft²**, por encima de qult = 6.2 c = 3.1 t/ft², la fuente da un asiento «very large»: se
  comprueba que el asiento a 3.5 es al menos el doble que a 3.0.
- **La comprobación elástica de la fuente** (ec. 16): a una presión pequeña (0.05 t/ft², S < 0.05)
  el asiento es ρ = q B (1 − ν²) Ip / Ei con Ip = 0.69 (zapata rígida circular sobre una capa
  incompresible de cinco veces su ancho), 0.0850 ft por t/ft²: **10 %** (el Ip es de una capa
  infinita en planta e incompresible).

## Malla

Por su estudio (regla 9), en `esperado.json`: la de la fuente tenía 125 elementos y 149 nudos.

## Medido: un hallazgo (2026-12-13, spec 022, T18)

Con el escalón del cálculo de la fuente (D33, v0.0.96; el Newton sobre la actualización exacta no
convergía, CHANGELOG_v0.0.95) y la familia de `tests/_footings_022.py`, r = 1 a 4, uno y cuatro
escalones por incremento (`spec/completed/022-…/comprobaciones/estudio_063_064.txt`):

| q (t/ft²) | 1.5 | 2.0 | 2.5 | 3.0 |
|---|---|---|---|---|
| fuente (m) | 0.0482 | 0.0786 | 0.1292 | 0.2548 |
| r = 3, un escalón | 0.0709 | 0.1682 | 0.3207 | 0.583 |
| r = 4, un escalón | 0.0719 | 0.1610 | 0.5279 | 5.79 |

- **La malla no cumple el criterio**: a 1.5 t/ft² sí (+1.4 % de r = 3 a 4, y los escalones lo mueven
  un 1.4 %), a 2.0 t/ft² −4.3 %, y a 2.5 y 3.0 el asiento salta con la malla y con los escalones
  (la rotura con E_f y ν constante).
- **Convergido, el asiento es mayor que el de la fuente**: +49 % a 1.5 t/ft² y el doble a 2.0
  (tolerancia 20 %). El tramo elástico cumple: a 0.25 t/ft², 2.67·10⁻⁴ m/kPa frente a los 2.72·10⁻⁴
  de la ec. (16) (−1.8 %).
- **Sin malla fijada** (`"malla": null`) y en la lista de pendientes de la suite con su motivo: un
  hallazgo, para la propietaria. La tolerancia no cambia.
