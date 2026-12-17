# 050 — Cilindro grueso, no drenado y drenado

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-04` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Hill (1950), a través de de Souza Neto, Perić y Owen (2008), §7.5.1, ecs. (7.155)–(7.162) (con su errata: Y = 2k), y Yu (2006), pág. 478; la equivalencia del Mohr-Coulomb no drenado con ψ = 0 y un Tresca de cu = c′ cos φ′, y el colapso drenado, deducidos en `spec/completed/019-no-drenado-y-consolidacion/comprobaciones/cilindro.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | axisimetría (franja con εz = 0); Mohr-Coulomb con ψ = 0; no drenado y drenado; rampas de consolidación |

## Qué comprueba

El no drenado con plasticidad en axisimetría (D3, D6): la curva presión–desplazamiento hasta el
colapso no drenado 2 cu ln(b/a); el drenado, su tramo elástico y su colapso; y, como identidades de la
suite, que una rampa de consolidación rápida da el no drenado y una lenta el drenado.

## Geometría, material, condiciones y fases

- Franja de r = 2 a 4 m y 0.1 m de alto (la cota de la figura de la ficha), rodillos arriba y abajo
  (εz = 0); presión interior p en r = a, el exterior libre. Drenan r = a y r = b (presión nula; la
  ficha no lo dice).
- E′ = 200 kPa, ν′ = 0, c′ = 1 kPa, φ′ = 30°, ψ = 0, k = 0.01 m/s. Agua incompresible.
- **No drenado**: fases estáticas con el material no drenado y p creciente hasta el colapso. cu =
  c′ cos φ′ = 0.866025; primera plastificación 0.649519; colapso 2 cu ln 2 = 1.200566 (la
  ficha, 1.2).
- **Drenado**: fases estáticas con el material drenado; tramo elástico 2G u_a/(c′ a) =
  1.666667 p/c′; colapso 1.017408 c′ (la ficha, 1.02).

## Valor esperado y de dónde sale

La curva de Hill (p, 2G u_a/(c′ a)) en `esperado.json`; los colapsos.

## Tolerancias, escritas antes de medir

- **No drenado**: 2 % en 2G u_a/(c′ a) de la curva de Hill en cada fase convergida; la última fase
  convergida, dentro del 3 % por debajo del colapso 2 cu ln 2, y la siguiente por encima no converge.
- **Drenado**: 1 % en el tramo elástico; el colapso dentro de ±5 %.

## Malla, paso y resultado

**T6 uniformes de 0.05 m y 10 escalones por fase** (1125 nudos;
`comprobaciones/estudios_048_051.txt`).

**Medido** (2026-12-11): **no drenado**, la curva de Hill a 4.5·10⁻⁶ relativo en las 13 fases; converge
1.19 y falla 1.21 (colapso 1.2006). **Drenado**, el tramo elástico a 2.3·10⁻⁸; converge 1.01 y falla
1.04 (colapso 1.0174). **Las rampas** de la ficha: la rápida (ω = 10⁴) da el no drenado a +0.15 …
+0.84 %; la lenta (ω = 0.01), el drenado a −0.17 … −0.06 %.
