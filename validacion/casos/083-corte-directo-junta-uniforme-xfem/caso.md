# 083 — Corte directo de una junta XFEM con tensiones uniformes

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-JNT-23` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Caso de la 015 | `032-corte-directo-junta-uniforme`: el mismo ensayo con la junta entre filas de elementos |
| Fuente científica | Lourenço (1996), §4.2; Barton y Choubey (1977), ec. (2); en forma cerrada: `spec/completed/015-juntas/comprobaciones/corte_uniforme.py` |
| Tipo de referencia | identidad (la ley contra su fuente en un ensayo uniforme) |
| Tipo de análisis | deformación plana; bloques elásticos; junta Mohr-Coulomb o Barton-Bandis **XFEM**; cuatro fases |

## Qué comprueba

La ley de la junta (031, D7) en una junta XFEM: el ensayo del 032 con la junta **a media altura de una
fila de elementos**, que la corta. El salto en cada punto de la junta es el de la interpolación de las
copias de los dos lados (031, D2); con u impuesto en todo el bloque de arriba, uniforme.

## Geometría, materiales, contorno y fases

Los del 032. El bloque de arriba es todo lo que está por encima de la junta: sus nudos y **las copias
de arriba** de los nudos de los elementos cortados reciben el u impuesto; las de abajo, u = 0.

## Valor esperado y de dónde sale

El del 032, en todos los puntos de la junta.

## Tolerancias, escritas antes de medir

**10⁻⁵ relativa**, la del 032: el campo es uniforme y la ley exacta en el retorno.

## Malla y resultado

Malla estructurada de 2 × 5 (filas de 0.4 m) con la junta en y = 1 m, a media altura de la tercera fila; con T6 los
nudos intermedios de esa fila están sobre la junta. T3 y T6: las seis variantes, las cuatro fases y todos los puntos,
dentro de 1e-5.

