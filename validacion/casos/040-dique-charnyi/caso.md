# 040 — El dique rectangular de Charnyi: la superficie libre

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna (sustituye a `VER-GW-04` como caso de la superficie libre, spec 017, D15) |
| Fuente científica | Charnyi (1951): Q = k(H1² − H2²)/(2L), deducido de Darcy y continuidad en `spec/features/017-flujo-estacionario/comprobaciones/pozo_y_dique.py` |
| Tipo de referencia | identidad |
| Tipo de análisis | deformación plana; flujo estacionario con superficie libre (k(ψ) de Gardner) y cara de rezume; una fase |

## Qué comprueba

La superficie libre y la cara de rezume (spec 017, D4): el caudal a través de un dique rectangular
sobre base impermeable es exactamente el de Charnyi, sea cual sea la forma de la superficie libre,
si la zona sobre ella no conduce. El solver del núcleo la deja conducir con k kr(ψ): el caudal tiene
que bajar hacia el de Charnyi al afilar kr(ψ).

## Geometría, material, condiciones y fase

- El dique del test del núcleo: L = 20 m, 12 m de alto; H1 = 10 m aguas arriba y H2 = 2 m aguas
  abajo.
- k = 1e-5 m/s; k(ψ) de Gardner con a = 1e4 y n = 5, `kr_min` = 1e-8; la familia a = 0.05, 1, 50 y
  1e4 con n = 2, 3, 4 y 5 para el sentido.
- Altura total en las caras bajo el agua; desconocida (cara de rezume) en las caras sobre el agua y
  en la coronación; la base sin condición.

## Valor esperado y de dónde sale

Q = k(H1² − H2²)/(2L) = 2.4e-5 m³/s por metro, en la vertical x = L/2.

## Tolerancias, escritas antes de medir

- **5 %** con la función más afilada: la cota que el núcleo midió en su test con esa función.
- **El sentido**: el caudal baja hacia el de Charnyi al afilar la función.

## Malla y resultado

Por fijar con su estudio en la T13 (regla 9).
