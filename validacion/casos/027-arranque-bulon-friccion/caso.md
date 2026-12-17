# 027 — Arranque de un bulón de fricción (la barra con interfaz)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-12` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | La ecuación de la barra con interfaz lineal, EA u″ + k(u_r − u) = 0: el equilibrio de un tramo ds y la ley de Hooke. La ficha y el manual de teoría de la referencia la atribuyen a Farmer (1975) y a Hyett, Moosavi y Bawden (1996), que no se han podido conseguir. Resuelta aquí en forma cerrada con la roca rígida y la interfaz perfectamente plástica: `spec/completed/014-bulones/comprobaciones/barra_interfaz.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca elástica; bulón con interfaz que desliza (no lineal); tres fuerzas de arranque |

## Qué comprueba

El bulón con interfaz de la spec 014 (D2, D3): sus grados propios, la interfaz simétrica con la roca
y su ley perfectamente plástica en q_max; la fuerza de arranque en la cabeza (D9). Con 53 kN es
elástico; con 84 kN desliza una zona de 3.5 cm desde la cabeza; con 87 kN, 26 cm (la capacidad de la
interfaz es 87.5 kN).

## Geometría, contorno y fases

- Bloque de roca de x = −0.2 a 0.2 m e y = 0 a 0.6 m, E = 7500 MPa, ν = 0.25, sin peso ni tensión
  inicial; el borde superior fijo en x e y (la ficha dibuja apoyos en todo él), los demás libres.
- Bulón vertical de la superficie (0, 0.6) a (0, 0.1), con interfaz y **sin placa**: EA = 98 600 MPa
  × 181 mm², k = 11.2 MN/m/m, q_max = 0.175 MN/m, capacidad 1.3 MN, residual 0, separación 1 m.
- Tres fases, con la fuerza de arranque de 53, 84 y 87 kN en la cabeza (totales).

## Valor esperado y de dónde sale

La barra sobre roca rígida (`barra_interfaz.py`, en `esperado.json`): N en once puntos y el
desplazamiento de la cabeza, 9.954, 15.782 y 16.561 mm. La figura de la ficha se lee 9, 14.6 y
15.2 mm: es la lectura de un gráfico del otro programa, no un valor esperado.

## Tolerancias, escritas antes de medir

- **N**: 1 % de F en cada punto.
- **La cabeza**: 2 %. La roca del caso cede del orden de (F/0.4)/E × 0.5 = 1.5·10⁻⁵ m, un 0.1 % de
  la cabeza; el resto es la discretización de la zona deslizante.

## Malla y resultado

Rejilla estructurada de T6 con diagonales alternas, las líneas verticales desplazadas 13 mm de x = 0
(el bulón cruza los elementos): 4 × 12, 8 × 24 y 16 × 48 dan N a 0.015, 0.006 y 0.006 % de F y la
cabeza a +0.03 a +0.05 % (la cesión de la roca, que el refinamiento no quita). **El caso, 8 × 24**. N
se lee lineal entre los puntos medios de las barras (decidido antes de medir).
