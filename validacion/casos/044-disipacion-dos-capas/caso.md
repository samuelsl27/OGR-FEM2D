# 044 — Disipación en un suelo de dos capas

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-GW-18` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Desarrollo en autofunciones deducido aquí (Pyrah 1996, la de la ficha, no se ha conseguido), comprobado contra volúmenes finitos en `spec/completed/018-flujo-no-saturado-y-transitorio/comprobaciones/disipacion.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo transitorio saturado en dos materiales; altura de presión inicial impuesta; tres configuraciones |

## Qué comprueba

El transitorio con dos materiales de distinto k y mv y el mismo cv (spec 018, D2, D4, D5): la
continuidad del caudal en la interfaz y el almacenamiento de cada capa. **El riesgo conocido**: el
núcleo da a un nudo entre dos materiales las propiedades de uno solo
(`spec/completed/018-flujo-no-saturado-y-transitorio/pedido_ogr_core_018.md`); este caso lo mide.

## Geometría, material, condiciones y fases

- Columna de 1 m de alto y 0.25 m de ancho; las dos capas de 0.5 m.
- A: k = 1, mv = 1; B: k = 10, mv = 10; γw = 1 (cv = 1 en las dos). Las unidades del modelo con esos
  números (el caso de la ficha es adimensional).
- Altura de presión inicial 1000 en todo el flujo; presión nula arriba; la base impermeable.
- Caso 1, A; caso 2, A sobre B; caso 3, B sobre A.
- Una fase por tiempo: 0.0005, 0.005, 0.025, 0.05, 0.1, 0.25, 0.5 y 1.

## Valor esperado y de dónde sale

El exceso sobre el estado final (hidrostático, 1 − y) con las autofunciones de dos capas
(tan(λh1) tan(λh2) = k1/k2) y los coeficientes del campo inicial 1000 − (1 − y) con el peso γw mv.
En la base a t = 1: 0.108, 0.710 y 0.004 (la ficha lee 0.1, 0.7 y ~0 en sus figuras).

## Tolerancias, escritas antes de medir

- **1 %** de u0, como el 043.

## Malla, paso y resultado

**T3 graduada: h = 0.025 m, y 0.0125 m en los 0.15 m de arriba; 50 pasos por fase** (1638 nudos).
La malla uniforme de 0.025 m quedaba en 1.1 % en t = 0.0005 (la capa límite bajo la cara drenada,
√(cv t) = 0.022 m); la graduada la resuelve (`estudios_042_046.txt`).

**Medido** (2026-12-09): **0.22 %** (A), **0.20 %** (A sobre B) y **0.40 %** (B sobre A) de u0.
Con OGR Core 0.2.26 (2026-12-11, v0.0.73): 0.22, 0.20 y **0.34 %**.

**El hallazgo del núcleo, medido** (`comprobaciones/nodeprops_044.txt`): con `_node_props`
sustituido en un solo proceso por el almacenamiento medio por área del nudo, el caso 3 con h = 0.05
uniforme pasa de 0.96 % a 0.35 %, y el caso 2 al final de 0.21 % a 0.03 %. Baja con la malla (es una
fila de nudos): con la del caso cumple. **Corregido en OGR Core 0.2.26** (el almacenamiento de cada nudo,
por elemento), fijado desde la v0.0.73: el núcleo da ahora la columna de la media por área.
