# 042 — Columna no saturada de Gardner: el flujo estacionario no saturado

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-GW-14` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Gardner (1958), la solución de la ficha, deducida de Darcy con k = Ks e^(−αψ) y comprobada contra la integración de su ecuación diferencial en `spec/completed/018-flujo-no-saturado-y-transitorio/comprobaciones/columna_gardner.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo estacionario no saturado con k(ψ); dos variantes (infiltración y exfiltración) |

## Qué comprueba

El flujo estacionario no saturado (spec 017, D4; spec 018, D7): la altura de presión en una columna
sobre el nivel freático con un caudal constante por arriba, con la conductividad exponencial de
Gardner como **la tabla del usuario de dos puntos** (log-lineal entre ellos: la exponencial exacta).

## Geometría, material, condiciones y fase

- Columna de L = 1 m de alto y 0.05 m de ancho (la ficha, 2 mm: el problema es 1D; la anchura no
  cambia la solución), la base en y = 0.
- Ks = 1e-7 m/s, α = 1 1/m: la tabla (0 kPa, 1e-7 m/s) y (50 kPa, 1e-7·e^(−50/9.81) m/s); γw = 9.81.
- Altura total 0 en la base (el nivel freático); infiltración q = +1e-8 m/s (variante 1) o −1e-8
  m/s (variante 2) en la cara superior; los lados sin condición.

## Valor esperado y de dónde sale

ψ(y) = −ln[q/Ks + (1 − q/Ks) e^(−αy)]/α y la altura de presión −ψ: −0.8414 m (infiltración) y
−1.1885 m (exfiltración) en la cara superior.

## Tolerancias, escritas antes de medir

- **1 %** del valor de la cara superior, en la altura de presión de los nudos del eje (y de 0 a 1 m),
  en cada variante: la solución es suave y la conductividad, constante por triángulo en la presión de
  su centro (el núcleo), converge con la malla.

## Malla y resultado

**T3 uniforme, h = 0.025 m** (321 nudos): con 0.05 m ya queda en 0.003-0.004 %, y por debajo del
0.001 % con las demás (`comprobaciones/estudios_042_046.txt`).

**Medido** (2026-12-09): el error mayor de la altura de presión del eje, **0.0005 %**
(infiltración) y **0.0009 %** (exfiltración) del valor de arriba; arriba, −0.84144 y −1.18853 m. La
tabla de dos puntos es la exponencial exacta; lo que queda es el de la conductividad constante por
triángulo en la presión de su centro.
