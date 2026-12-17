# 072 — Un elemento sobre muelles: el oscilador

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-DYN-08` |
| Fuente científica | La ecuación del oscilador, Zienkiewicz y Taylor (2000), ecs. (17.64)–(17.65), pág. 489; su solución con la fuerza armónica, deducida y contrastada con un integrador ajeno al programa (10⁻¹³) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico casi rígido; una fase dinámica; tres variantes de amortiguamiento |
| Modelo | un Q4 de 0.5 × 0.5 m con muelles en sus dos vértices de abajo |

> **Escrito antes de medir el programa** (spec 028, T0b, 2026-12-15). Las tolerancias salen del error
> que pone esta malla y este paso en un prototipo de una dimensión que no usa el programa
> (`spec/completed/028-dinamico/comprobaciones/ondas_1d.txt`), con margen, y no se mueven por ninguna
> medida.

## Datos

Masa: γ = 9.81 kN/m³, 0.5 × 0.5 m → **M = 0.25 t**. E = 10⁸ kPa y ν = 0 (la ficha solo dice «casi
rígido»). Muelles verticales de 100 kN/m por metro en los dos vértices de abajo: **K = 200**. El
movimiento horizontal, impedido. Fuerza vertical 10 sen(2π·10 t) kN en cada uno de esos vértices.

- **A**, sin amortiguamiento;
- **B**, amortiguadores verticales en los mismos vértices, C = 2ξ√(MK) = 1.414214 kN·s/m con ξ = 0.1,
  **la mitad en cada uno** (la ficha no dice el reparto: es lo que da su C en total);
- **C**, Rayleigh solo con la masa, α = C/M = 5.656854 s⁻¹ (el 5.657 de la ficha).

## Valor esperado y de dónde sale

M ü + C u̇ + K u = P sen ω̄t, en reposo (`oscillator`, en `tests/_dynamics_028.py`). B y C son la misma
ecuación. **La ec. 8.3 de la ficha está mal impresa** (lo anota ella misma): con ella no sale el 0.254
que publica; aquí, la deducida.

## Tolerancia y por qué

Paso de 2.5·10⁻⁴ s hasta 0.25 s. El error de Newmark con β = ¼ en la fase es (ω̄Δt)²/12 ≈ 2·10⁻⁵, y
la deformación del elemento, K/E ≈ 10⁻⁶: despreciables. Se fija **0.5 % del mayor desplazamiento** en
todos los instantes, en las tres variantes.

## Seguimiento

- [x] Medido (spec 028, T15, 2026-12-15, v0.0.128): **cumple**. Los modelos, en
  `modelo_a.ogrfem2d`, `modelo_b.ogrfem2d` y `modelo_c.ogrfem2d` (un Q4). El mayor error de la
  historia del centro, 3.9·10⁻⁵ (A), 3.5·10⁻⁵ (B) y 3.5·10⁻⁵ (C) del mayor desplazamiento; el mayor,
  0.076039 m sin amortiguamiento y 0.066929 m con él (los de B y C difieren en 9·10⁻⁹ m). Lo mide
  `tests/test_cases_070_074_v0128.py`.
