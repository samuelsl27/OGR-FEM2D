# 073 — La onda de corte en una columna: reflejada y absorbida

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-DYN-10` |
| Fuente científica | La onda plana de corte, Jaeger, Cook y Zimmerman (2007), ec. (11.55), pág. 333; su reflexión, ec. (11.19), pág. 326 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico lineal; una fase dinámica; dos variantes de la cabeza |
| Modelo | columna de 2 × 20 m; T6, una malla estructurada de 4 × 40 cuadrados partidos en dos |

> **Escrito antes de medir el programa** (spec 028, T0b, 2026-12-15). Las tolerancias salen del error
> que pone esta malla y este paso en un prototipo de una dimensión que no usa el programa
> (`spec/completed/028-dinamico/comprobaciones/ondas_1d.txt`), con margen, y no se mueven por ninguna
> medida.

## Datos

E = **20 000 kPa**, ν = 0.25, γ = 20 kN/m³, g = 9.81. La ficha copia E = 20 000 **MPa** y anota que así
la densidad saldría imposible: con kPa y γ = 20, c_T = √(G/ρ) = **62.6418 m/s**, el 62.64 del manual.
El movimiento vertical, impedido en todo el contorno. La base se mueve **0.01 m en horizontal de golpe** en t = 0.

- **A**, la cabeza fija;
- **B**, la cabeza, un contorno absorbente.

## Valor esperado y de dónde sale

A media altura (10 m): u = 0 hasta que llega el frente, a **L/(2c_T) = 0.159638 s**; 0.01 m hasta
que vuelve el reflejado (3 veces ese tiempo), y entonces 0 en A (el extremo fijo lo devuelve
cambiado de signo) y 0.01 en B (no vuelve nada). Después, en A, otra vez 0.01 desde 5 veces.

## Tolerancia y por qué

Paso de 10⁻³ s hasta 1.1 s. El desplazamiento salta en el frente y la malla oscila detrás: se
comparan **la llegada** (el primer paso por U/2) y **el nivel medio entre dos frentes**, sin el cuarto
de cada lado. El prototipo con 40 elementos cuadráticos da la llegada a 0.12 % y los niveles a 0.13 %
de U con β = ¼. Se fijan **1 % en la llegada y 1 % de U en los niveles**. Las oscilaciones no se comparan.

## Seguimiento

- [x] Medido (spec 028, T15, 2026-12-15, v0.0.128): **cumple**. Los modelos, en
  `modelo_a.ogrfem2d` y `modelo_b.ogrfem2d` (320 T6). La llegada, 0.159854 s (a 0.14 %, en las dos);
  los niveles, A: 0.99963, −0.00080 y 1.00067 de U; B: 0.99973, 0.99990 y 0.99993 de U (a 0.08 % y
  0.03 % de U). Lo mide `tests/test_cases_070_074_v0128.py`.
