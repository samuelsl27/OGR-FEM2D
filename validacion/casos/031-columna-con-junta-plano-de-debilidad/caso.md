# 031 — Columna de roca con una junta: el plano de debilidad (Jaeger)

| Campo | Valor |
|---|---|
| Fichas de trabajo | `VER-STR-06` y `VER-STR-27` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Jaeger (1960), en Jaeger, Cook y Zimmerman (2007), §3.5, ec. (3.28); comprobada con Hoek y Brown (1980), ec. (57): `spec/completed/015-juntas/comprobaciones/plano_debilidad.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca Mohr-Coulomb (STR-06) o elástica (STR-27); junta Mohr-Coulomb; desplazamiento impuesto |

## Qué comprueba

La resistencia de una columna atravesada por una junta: si la junta desliza, el bloque de encima
se mueve como un sólido sobre ella y la carga de colapso es la de la (3.28) **cualquiera que sea el
reparto de tracciones** (la resultante de una junta en su límite en todos sus puntos es la de una
tracción uniforme); si no desliza (buzamiento por debajo de φ de la junta, o resistencia mayor que
la de la roca), rige la roca, 2c cos φ/(1 − sin φ) en compresión simple.

## Geometría, materiales, contorno y fases

- Columna de 5 m de ancho y 10 m de alto (STR-06; STR-27 da la proporción 2:1 y la misma se usa).
  Una junta recta que la cruza de lado a lado por su centro, con el buzamiento de cada variante,
  **extremos abiertos** (llegan a los lados libres).
- **STR-06**: roca E = 170.27 MPa, ν = 0.216216, c = 2 kPa, φ = 40°, ψ = 0 (Mohr-Coulomb con T6: el
  T3 de la ficha está rechazado, spec 002, D6); junta kn = ks = 1000 MPa/m, c = 1 kPa, φ = 30°, ψ = 0,
  σt = 0. σ3 = 0.
- **STR-27**: roca elástica E = 100 GPa, ν = 0.3; junta kn = ks = 100 GPa/m, φ = 30°, ψ = 0, con
  c = 11.135 MPa (σ3 = 35 MPa) o 0.2749 MPa (σ3 = 70 MPa).
- La base, con v = 0 y un punto con u = 0; arriba, **desplazamiento vertical impuesto** con u libre;
  los lados, libres (STR-06) o con la presión σ3 (STR-27, con el campo inicial σ3 en las tres
  direcciones).
- Las fases: **STR-06, por carga** (hallazgo de la T19, abajo): la presión arriba en fases de 0.5,
  0.9, 1 − tol y 1 + tol veces σ1, que converge hasta 1 − tol y falla antes de 1 + tol, como acota la
  ficha. **STR-27, por desplazamiento**: el de arriba crece hasta tres veces el de la rotura estimada
  y la meseta es la de las dos últimas fases.

## Valor esperado y de dónde sale

La meseta de la reacción de arriba dividida por el ancho, σ1:

| Variante | Junta | σ1 (kPa en STR-06, MPa en STR-27) |
|---|---|---|
| str06_30 | 30° desde la vertical | 3.464102 (junta) |
| str06_40 | 40° desde la vertical | 3.939231 (junta) |
| str06_45 | 45° desde la vertical | 4.732051 (junta) |
| str06_50 | 50° desde la vertical | 6.510381 (junta) |
| str06_60 | 60° desde la vertical | 8.578028 (roca) |
| str06_90 | 90° desde la vertical | 8.578028 (roca) |
| str27_35_45 | buzamiento 45°, σ3 = 35 | 183.3132 |
| str27_35_60 | buzamiento 60°, σ3 = 35 | 143.5728 |
| str27_70_45 | buzamiento 45°, σ3 = 70 | 262.5444 |
| str27_70_60 | buzamiento 60°, σ3 = 70 | 210.9523 |

## Tolerancias, escritas antes de medir

- **0.5 %** donde rige la junta y en la junta horizontal (la roca en un campo uniforme): la carga de
  colapso es exacta para cualquier reparto; queda la tolerancia del solver y que el último escalón
  esté en la meseta.
- **1 %** en la de 60° desde la vertical, donde rige la roca con la junta elástica inclinada: la
  junta (E/(kn L) = 1.7 % en STR-06) reparte la tensión de forma no uniforme antes de que plastifique
  toda la roca, y el flujo no asociado (ψ = 0) no garantiza los teoremas del límite.

## Malla y resultado

Mallador general, T6, **h = 0.5 m**; estudio con h = 1, 0.5 y 0.25 m.

- **STR-06, por carga**: las seis variantes convergen en (1 − tol) σ1 y fallan antes de (1 + tol) σ1
  con las tres mallas; el factor alcanzado al fallar da 1.000 σ1.
- **STR-27, por desplazamiento**: la meseta, exacta (menos de 5·10⁻⁵) con h = 1 y 0.5 m.
- **Hallazgo** (regla 6): con desplazamiento impuesto, como se escribió el caso, STR-06 no es
  robusto: con h = 1 m falla la de 60°, y con h = 0.5 m, 45°, 50°, 60° y 90°, por la vuelta al
  vértice con ψ = 0 (de Souza Neto et al. 2008, p. 300) en la iteración 0 de un escalón (el
  desplazamiento impuesto entra en los nudos de arriba solos y tracciona puntos de los elementos que
  tocan la cara); con tracción nula en la roca, tampoco. Donde converge, la meseta es exacta.
  **Decisión de la propietaria del 2026-12-08**: STR-06 por carga, como la ficha, con las mismas
  tolerancias.
- De paso salieron dos fallos: una carga repartida sobre un tramo al que llega el extremo de una
  junta (la copia del nudo no tenía sitio en el tramo: `KeyError`), corregido en `model/loads.py`, y
  el camino regularizado de la spec 011 con la variante de referencia (CHANGELOG_v0.0.57).
