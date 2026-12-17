# 043 — Disipación de un exceso uniforme: Terzaghi

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-GW-17` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Terzaghi (1923), la serie de la ficha (a través de Lambe y Whitman 1979); comprobada contra volúmenes finitos en `spec/completed/018-flujo-no-saturado-y-transitorio/comprobaciones/disipacion.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo transitorio saturado; altura de presión inicial impuesta; dos casos |

## Qué comprueba

El transitorio saturado (spec 018, D2, D4, D5): el almacenamiento Ss = γw mv, el campo inicial
impuesto y las fases con su tiempo, frente a la consolidación unidimensional de Terzaghi.

## Geometría, material, condiciones y fases

- Columna de 1 m de alto y 0.25 m de ancho (la de la figura de la ficha).
- k = 1e-5 m/s, mv = 0.01 1/kPa, γw = 9.81 (cv = 1.019e-4 m²/s). La retención (no se lee: todo
  saturado), la de CON-09.
- Altura de presión inicial 100 m en todo el flujo.
- Caso 1: altura total 1 arriba (y = 1) y 0 abajo (y = 0): drenado por las dos caras, H = 0.5 m.
  Caso 2: altura total 1 arriba, la base impermeable: H = 1 m.
- Una fase por tiempo de la ficha: 100, 200, …, 1000, 1250, 1500, 1750 y 2000 s.

## Valor esperado y de dónde sale

El exceso de la altura de presión sobre la del estado final (caso 1: nula; caso 2: 1 − y, la
hidrostática), con la serie de Terzaghi de ese campo inicial: en el caso 1, u0 = 100 uniforme (la
serie de la ficha); en el caso 2, 100 − (1 − y), con los coeficientes de la serie por cuadratura.

## Tolerancias, escritas antes de medir

- **1 %** de u0 en el exceso de cada nudo del eje, en cada tiempo.

## Malla, paso y resultado

**T3 uniforme, h = 0.025 m, 50 pasos por fase** (1145 nudos), relajación 1 (el problema es
lineal: todo saturado). El peor error está siempre en 100 s, el escalón inicial que Euler implícito
suaviza: al doblar los pasos se parte en dos, y la malla pesa menos (`estudios_042_046.txt`).

**Medido** (2026-12-09): **0.28 %** (caso 1) y **0.25 %** (caso 2) de u0, en 100 s; a partir de
500 s, por debajo del 0.06 %.
