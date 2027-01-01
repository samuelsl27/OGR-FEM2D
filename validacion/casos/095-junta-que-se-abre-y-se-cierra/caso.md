# 095 — Una junta que se abre, se mueve abierta y se cierra

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna (spec 053, D14: ningún caso abría una junta) |
| Fuente científica | El hueco: Cerfontaine y otros (2015), §3.1, ecs. 2, 5 y 6 (no hay presión ni corte mientras las caras no se tocan). La resistencia con las caras juntas: Coulomb, y Barton y Choubey (1977), ec. (2). En forma cerrada a lo largo del ciclo: `spec/completed/053-junta-que-se-abre/comprobaciones/ciclo_a_mano.py` |
| Tipo de referencia | identidad (la ley contra su fuente en un ensayo uniforme, como el 032) |
| Tipo de análisis | deformación plana; bloques elásticos; junta Mohr-Coulomb o Barton-Bandis; doce fases |

> **Escrito antes de medir el programa** (spec 053, T2, 2026-12-31).

## Qué comprueba

Que una junta abierta no lleva compresión, tracción ni corte; que la compresión vuelve cuando las caras se tocan y no
antes; que al cerrarse el corte empieza en cero y la resistencia es otra vez la de antes, incluida σ_t; y que la residual,
una vez alcanzada, sigue. Todo pasa de una fase a la siguiente, así que comprueba también que el hueco se guarda.

**Que la cohesión y σ_t vuelvan al cerrarse no lo da ninguna fuente leída**: es una decisión del programa (spec 053, D5).

## Geometría, materiales, contorno y fases

- Los dos bloques de 1 × 1 m del 032, con la junta entre ellos: E = 50 GPa, ν = 0.01; k_n = k_s = 10 GPa/m.
- Abajo, u = 0 en todos los nudos y v = 0 en la base. Arriba, **u_x impuesto en todos los nudos** y **u_z en la cara de
  arriba**: la junta y los dos bloques son tres muelles en serie, y el deslizamiento es u_x.
- Cuatro juntas: **mc**, c = 10 kPa, φ = 30°, σ_t = 0; **mc_traccion**, con σ_t = 5 kPa; **mc_residual**, con c_r = 5 kPa,
  φ_r = 20°, σ_t,r = 0; **barton_bandis**, JRC = 10, JCS = 100 MPa, φ_r = 30°. Todas con ψ = 0.
- Doce fases, con los desplazamientos totales de la tabla.

## Valor esperado y de dónde sale

`ciclo_a_mano.py`. Compresión y corte en kPa; desplazamientos y hueco en mm. La compresión y el hueco son los mismos en
todas, menos en la fase 11 de `mc_traccion`.

| Fase | u_x | u_z | Qué pasa | Compresión | Corte, mc | Corte, mc_residual | Corte, barton_bandis | Hueco |
|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 1 | 0 | -0.3 | se comprime | 2143.0 | 0.0 | 0.0 | 0.0 | 0 |
| 2 | 0.1 | -0.3 | corte | 2143.0 | 1000.0 | 1000.0 | 1000.0 | 0 |
| 3 | 0.25 | -0.3 | más corte | 2143.0 | 1247.3 | 785.0 | 2273.3 | 0 |
| 4 | 0.25 | 0.1 | se abre | 0.0 | 0.0 | 0.0 | 0.0 | 0.1 |
| 5 | 0.5 | 0.1 | se mueve abierta | 0.0 | 0.0 | 0.0 | 0.0 | 0.1 |
| 6 | 0.5 | -0.1 | se cierra | 714.3 | 0.0 | 0.0 | 0.0 | 0 |
| 7 | 0.5 | -0.3 | se comprime | 2143.0 | 0.0 | 0.0 | 0.0 | 0 |
| 8 | 0.55 | -0.3 | corte | 2143.0 | 500.0 | 500.0 | 500.0 | 0 |
| 9 | 0.7 | -0.3 | más corte | 2143.0 | 1247.3 | 785.0 | 2000.0 | 0 |
| 10 | 0.7 | -0.6 | se comprime | 4286.0 | 1247.3 | 785.0 | 2000.0 | 0 |
| 11 | 0.7 | 0.0005 | tira hacia arriba | 0.0 | 0.0 | 0.0 | 0.0 | 0.0005 |
| 12 | 0.7 | -0.3 | se comprime | 2143.0 | 0.0 | 0.0 | 0.0 | 0 |

En `mc_traccion`, la fase 11 **no abre la junta**: tira 3.572 kPa, menos que σ_t, con un corte de 7.938 kPa, que
sigue en la 12. Las demás fases son las de `mc`.

## Tolerancias, escritas antes de medir

**10⁻⁵ de la mayor compresión del ciclo** (4286.0 kPa) en σ_n y τ, y del mayor desplazamiento (0.7 mm) en el salto y el
hueco: la del 032 y por lo mismo. El retorno es exacto y el campo es uniforme.

## Malla

La del 032: `tests/_jointed.blocks`, T6, 2 × 2 por bloque.

## Seguimiento

- [x] Medido (spec 053, T9, 2026-12-31, v0.0.196): **cumple**. Las cuatro juntas, las doce fases, todos los pares y las
  dos variantes del motor: el mayor error es de 1.0·10⁻¹⁰ en las tensiones y 6.8·10⁻¹⁰ en el salto y el hueco. Con la
  ley de la v0.0.192, el error en la tensión llega a 0.17 (de la mayor compresión del ciclo).
  Lo mide `tests/test_cases_095_098_v0196.py`.
