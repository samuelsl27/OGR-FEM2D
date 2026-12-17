# 028 — Bulón adherido arrancado: la tensión de la adherencia (Farmer)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-20` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | La ecuación de la barra con interfaz lineal (la del caso 027) con la roca rígida, en forma cerrada: `spec/completed/014-bulones/comprobaciones/barra_interfaz.py`. La ley exponencial de Farmer (1975) que da la ficha, τ/σ0 = 0.1 exp(−0.2 x/a), es la misma ecuación con sus números redondeados: se compara |
| Tipo de referencia | analítica (Farmer, comparación) |
| Tipo de análisis | deformación plana; roca elástica; bulón con interfaz elástica; una fuerza de arranque |

## Qué comprueba

La interfaz elástica cuando la fuerza se transmite en pocos centímetros: con k = 13 882 MN/m/m,
ω = √(k/EA) = 24.61 m⁻¹ (1/ω = 4 cm), y q(0) = Fω = 2.461 MN/m, el −2.462 MN/m de la figura de la
ficha (con el signo de D3, un arranque da τ < 0 en la cabeza). Farmer da 0.2/a = 23.26 m⁻¹ y
τ(0) = 0.1σ0 = 43.0 MPa, frente a 45.5 MPa de la solución cerrada sobre la superficie del bulón.

## Geometría, contorno y fase

- Bloque de x = −0.2 a 0.2 m e y = 0 a 0.6 m, E = 75 000 MPa, ν = 0.25; el borde superior fijo.
- Bulón vertical de (0, 0.6) a (0, 0.1) (la longitud se lee en la figura de la ficha), con interfaz
  elástica y sin placa: EA = 98 600 MPa × 232.5 mm², k = 13 882 MN/m/m (la rigidez de la lechada de
  la tabla de la ficha: un dato), separación 1 m; radio 8.6 mm para pasar q a τ.
- Una fase con 0.1 MN de arranque en la cabeza.

## Tolerancias, escritas antes de medir

- **q**: 2 % de q(0) en cada punto. **La cabeza**: 2 %.
- La roca cede, con la solución de una fuerza en el plano en deformación plana, del orden de
  F(3 − 4ν)/(8πG(1 − ν)) ln(0.4/0.04) = 8·10⁻⁷ m, menos de un 1 % de la cabeza (1.77·10⁻⁴ m).
- Farmer: comparación, sin tolerancia.

## Malla y resultado

Rejilla de T6 con las filas más finas hacia la superficie: 8 × 24 (1.15), 8 × 36 (1.1), 16 × 48 (1.08) y
16 × 72 (1.05) dan q y la cabeza a 0.078, 0.104, 0.148 y 0.151 % (la cesión de la roca, que crece al
resolver mejor la cabeza hasta asentarse). **El caso, 16 × 48**. q = −τ se lee lineal entre los
puntos de Gauss de la interfaz (decidido antes de medir). Farmer queda un 5.5 % por debajo en la
cabeza: sus números redondeados.
