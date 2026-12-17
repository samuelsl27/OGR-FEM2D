# 038 — Flujo confinado bajo la base de una presa

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-GW-03` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Solución exacta por transformación conforme (sn de Jacobi, DLMF §22.18(ii); la integral elíptica de primera especie, DLMF 19.2.4 y 22.15.11): `spec/completed/017-flujo-estacionario/comprobaciones/presa_confinada.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo estacionario saturado y confinado; una fase |

## Qué comprueba

Que el flujo del núcleo, llevado a la malla de este programa (spec 017, D1, D5), resuelve la ecuación
de Laplace con condiciones mixtas: altura total impuesta en dos tramos de la superficie y el resto del
contorno impermeable por no tener condición.

## Geometría, material, condiciones y fase

- Estrato de 40 × 10 m, con A = (0, 0) en la esquina superior izquierda; B = (8, 0) y C = (20, 0),
  los pies de la presa (la presa no se modela: solo su base impermeable).
- Suelo homogéneo e isótropo, k = 1e-5 m/s (no la da la ficha: no cambia h, solo el caudal).
- Altura total 5 m en A–B y 0 m en C–D; la base de la presa, los lados y el fondo sin condición
  (impermeables).

## Valor esperado y de dónde sale

La altura total en la horizontal 1-1 (y = −4 m) y en la vertical 2-2 (x = 20 m), y el caudal,
Q/k = H K′(κ)/(2K(κ)) = 2.3439 m, de la solución conforme, en `esperado.json`. La solución se
comprueba con unas diferencias finitas de 1/16 m (0.116 % de H, el error de la rejilla en B y C).
h(20, −10) = 1.3049 m; las curvas de Rushton y Redshaw (1979) que cita la ficha se leen en una figura
(≈ 1.29 m) y van al lado, sin criterio.

## Tolerancias, escritas antes de medir

- **Altura, 0.5 % de H** (2.5 cm) en las dos líneas, que pasan lejos de B y C, los dos puntos donde
  cambia la condición y el gradiente es infinito.
- **Caudal, 1 %** en una sección vertical (la velocidad es constante por triángulo).

## Malla y resultado

**T6 graduada**: cota 2 m en el estrato y una ventana de 0.5 m sobre la base de la presa (x de 4 a
24 m, y de −6 a 0), 6434 nudos; la primera de la familia (2, 0.5), (1, 0.25), (0.5, 0.125), que
converge con h, no con h², por los dos puntos singulares (`comprobaciones/estudio_038.txt`).

**Medido** (2026-12-08): la altura en la 1-1 al **0.13 %** de H y en la 2-2 al **0.25 %**; el caudal
por la vertical x = 14 m a **+0.56 %**. Dentro de las tolerancias (0.5 % y 1 %). Al lado, el
programa de referencia (P08) da 1.288 m en la base de la 2-2; la solución conforme, 1.3049 m.
