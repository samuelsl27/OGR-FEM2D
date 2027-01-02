# 099 — Consolidación unidimensional desacoplada: Terzaghi con el flujo transitorio

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-07` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Terzaghi (1923), la serie del caso 048, con sus comprobaciones en `spec/completed/019-no-drenado-y-consolidacion/comprobaciones/terzaghi.py`; el almacenamiento, de Zienkiewicz y Taylor (2000), ecs. 19.69 y 19.77 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; solo el flujo, transitorio (spec 018), con el mv de la elasticidad (spec 041, D5) |

## Qué comprueba

Que la consolidación se puede calcular sin acoplar, con el flujo transitorio, cuando el terreno solo se deforma en una
dirección y la tensión total no cambia: entonces γw·(1/Eoed + n/Kw)·∂h/∂t = k·∂²h/∂z² es exactamente la ecuación de
Terzaghi. Comprueba tres cosas de la spec 041: **el mv de la elasticidad** (D5), **el campo de partida de un nivel
freático** (D18) y **un transitorio saturado sin curva de retención** (D17).

## Geometría, material, condiciones y fases

- La columna del caso 048, de 10 m de alto, con **0.25 m de ancho** (el problema no depende de la anchura).
- E = 200 kPa, ν = 0.3, k = 0.01 m/s, γw = 9.81 kN/m³: Eoed = 269.23 kPa. El mv no se da: sale de la elasticidad.
- **Dos aguas**: incompresible (cv = 0.274445 m²/s, el del 048) y compresible, con n = 0.4 y Kw = 200 kPa. Ese Kw no es
  el del agua: está elegido para que n/Kw pese más de la mitad de 1/Eoed, y que un error en ese término se vea.
- **La partida**: la altura de un nivel freático a H + q/γw, hidrostática y con un exceso q = 1 kPa en toda la columna.
- La cara superior, a h = H (drenante); el resto, impermeable.
- Cuatro fases, hasta Tv = 1e-3, 1e-2, 1e-1 y 1.

## Valor esperado y de dónde sale

p/q en el eje, con p = γw·(h − H), y U = 1 − ∫p dz / (q H). Las dos series, en `esperado.json`. En una dimensión esta U,
la de la disipación, es también la del asiento.

## Tolerancias, escritas antes de medir

Las del caso 048, el mismo problema acoplado, y la del 043, el mismo solver:

- **1 % de q** en p a lo largo del eje, en cada Tv;
- **0.01 en U** (absoluto) en cada Tv.

## Malla, paso y resultado

**T3: 0.05 m en los dos metros superiores y 0.25 m en el resto** (742 nudos), **40 pasos por fase**.

**Medido** (2027-01-01), igual con las dos aguas, porque Tv lleva el cv de cada una:

| Malla y pasos | p, Tv = 1e-3 | 1e-2 | 0.1 | 1 | U, el mayor |
|---|---|---|---|---|---|
| **La del caso** | 0.35 % | 0.30 % | 0.27 % | 0.67 % | 0.0043 |
| 80 pasos por fase | 0.18 % | 0.16 % | 0.14 % | 0.34 % | 0.0021 |
| La mitad de la malla (2747 nudos) | 0.35 % | 0.28 % | 0.27 % | 0.67 % | 0.0043 |

El error es del paso de tiempo (Euler implícito, de primer orden): se reduce a la mitad al doblar los pasos y no cambia
con la malla. Es el mismo que da el acoplado en el 048 con los mismos pasos (0.27 % en Tv = 0.1 y 0.67 % en Tv = 1).
