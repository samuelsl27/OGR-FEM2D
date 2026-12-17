# 025 — Túnel circular revestido en medio elástico (Einstein y Schwartz, sin deslizamiento)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-07` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Schwartz, C. W. y Einstein, H. H. (1980), *Improved Design of Tunnel Supports: Volume 1 — Simplified Analysis for Ground-Structure Interaction in Tunneling*, informe UMTA-MA-06-0100-80-4, MIT para el U.S. Department of Transportation: §2.2, ecs. (2.1)–(2.2), pág. 12 (C* y F*, con el sostenimiento en deformación plana); §2.4, «excavation unloading», sin deslizamiento, ecs. (2.4a)–(2.4h), págs. 24–25. Es la solución de Einstein y Schwartz (1979), que cita la ficha, de los mismos autores |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; terreno y revestimiento elásticos; una fase |

## Qué comprueba

La viga de Euler-Bernoulli de la spec 013 (D1) unida al terreno por sus nudos (D3, D4): el axil T y
el momento M de un revestimiento continuo colocado a la vez que se abre el túnel, en un campo no
hidrostático (K = 2). Y el convenio de signos (D2): **en la clave tracciona la cara exterior** (el
anillo se ovaliza: se acorta en horizontal, su curvatura baja en el hastial y sube en la clave); la
fuente no dice qué cara tracciona su M positivo, y el caso lo comprueba con las tensiones de las
fibras.

## Geometría, contorno, tensión inicial y fase

- Túnel de radio a = 2.5 m. Se modela un cuarto de corona, a ≤ r ≤ b, 0 ≤ θ ≤ 90°, con
  **b = 100 a = 250 m** y el contorno exterior fijo (como el caso 001), y un abanico de triángulos
  en el hueco, fuera en la única fase.
- Rodillos en los dos ejes; el revestimiento, sobre r = a, con el **giro impedido en θ = 0° y 90°**
  (la simetría).
- Tensión inicial σxx = 30 MPa, σyy = 15 MPa, σzz = 15 MPa (compresión), sin cortante.
- Terreno E = 6000 MPa, ν = 0.2. Revestimiento E = 20 000 MPa, ν = 0.2, espesor 0.5 m (por metro:
  A = 0.5 m², I = 0.5³/12 m⁴), elástico, Euler-Bernoulli, adherido.

## Valor esperado y de dónde sale

Con P = 15 MPa, K = 2, R = a: C* = 1.5, F* = 450, a₀* = 0.54463, b₂* = −0.69158, a₂* = −0.20658
(`spec/completed/013-revestimientos/comprobaciones/einstein_schwartz.py`). T(0°) = 14.611 MN/m,
T(90°) = 36.618 MN/m; M(0°) = −0.70309 y M(90°) = +0.70309 MN·m/m con el signo de la fuente. Son los
valores de control de la ficha. El 12 % de error en M del programa de referencia (P03) es suyo.

## Tolerancias, escritas antes de medir

- **N**: 1 % del valor de la fuente en cada nudo del revestimiento.
- **M**: 2 % de max|M| (0.703 MN·m/m) en cada nudo. M es la diferencia pequeña
  1 − 2a₂* + 2b₂* = 0.030 de términos de orden uno: hereda su error multiplicado por unas 30 veces.
- **La cara traccionada en la clave**, la exterior.

## Malla y resultado

`quarter_annulus` con T6, **32 × 16, crecimiento 1.3^½**, la primera de la familia anidada 16 × 8,
32 × 16, 64 × 32 y 128 × 64 (crecimiento 1.3^(1/2^k)) que cumple N: +1.07 %, +0.47 %, −0.42 %,
−0.41 %. En la clave tracciona la cara exterior en todas (con 32 × 16, fibra exterior −57.8 MPa e
interior −88.1 MPa).

**M, informativo** (decisión de la propietaria del 2026-12-07): −23.4 %, −15.0 %, −13.1 % y −12.6 %
de max|M| con la misma familia, lejos del 2 % escrito antes de medir. El programa de referencia dio
−12.7 % (P03) y su manual dice 12.18 %: dos cálculos independientes convergen al mismo sitio. M es la
diferencia pequeña 1 − 2a₂* + 2b₂* = 0.030 de términos de orden uno, y la relación del anillo de la
fuente, ec. (A.24b), usa la curvatura (u″ + u)/R² sin la parte de la extensión del anillo (hipótesis,
sin comprobar). El caso valida N y la cara traccionada; M queda como comparación.
