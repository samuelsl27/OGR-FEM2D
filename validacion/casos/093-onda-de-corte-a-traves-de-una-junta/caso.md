# 093 — La onda de corte a través de una junta: la que pasa por un resorte y la que limita el deslizamiento

| Campo | Valor |
|---|---|
| Fichas de trabajo | `VER-DYN-10` (la columna, caso 073) y `VER-XFM-15` (la junta horizontal que desliza; una comparación sin datos completos) |
| Fuente científica | La onda plana de corte y su impedancia, Jaeger, Cook y Zimmerman (2007), ecs. (11.9), (11.22) y (11.25); la junta de rigidez finita y la que desliza, deducidas con ellas: `spec/completed/036-xfem-agua-y-dinamico/comprobaciones/onda_por_junta.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico lineal; una fase dinámica; junta horizontal **conforme y XFEM** |

> **Escrito antes de medir el programa** (spec 036, T1b, 2026-12-16). La tolerancia sale del error de un
> prototipo de una dimensión que no usa el programa, con la malla y el paso del caso (`onda_por_junta.txt`),
> por tres, y no se mueve por ninguna medida.

## Qué comprueba

Las juntas en un análisis dinámico (028-01) y la masa de los elementos que corta una junta XFEM (spec
036, D6): la onda de corte que sube por la columna llega a la junta, y lo que pasa a la parte de arriba
es, con la cabeza absorbente, lo que se mide en la cabeza.

## Datos

La columna del 073 con el doble de alto: **2 × 40 m**, E = 20 000 kPa, ν = 0.25, γ = 20 kN/m³, g = 9.81:
c_T = **62.6418 m/s**, Z = ρ c_T = **127.7102 kPa·s/m**. El movimiento vertical, impedido en todo el
contorno; **la cabeza, un contorno absorbente**; **la base, con una velocidad horizontal en rampa**,
de 0 a v₀ = **0.1 m/s** en t_r = 0.05 s y constante después. **La junta horizontal en y = 20.25 m**, de
lado a lado (en medio de una fila de elementos), sin peso ni tensión inicial:

- **a**, elástica, k_s = k_n = **1277.1017 kPa/m** (τ_c = Z/2k_s = 0.05 s);
- **b**, Mohr-Coulomb, φ = 0, **c = 5 kPa** (c/Z = 0.0392 m/s < v₀), σ_t = c, k_s = k_n = 10⁶ kPa/m;
- **c**, la misma con **c = 50 kPa** (no desliza).

Cada una con la junta **conforme** y **XFEM**.

## Valor esperado y de dónde sale

La velocidad horizontal de la cabeza, `onda_por_junta.py`: v_cabeza(t) = v_t(t − H/c_T), con (a)
τ_c dv_t/dt + v_t = v_i, la respuesta a la rampa en forma cerrada; (b) **v_t = min(v_i, c/Z)**; (c) v_t
= v_i. Se compara en **[H/c_T + 0.1, H/c_T + 0.5] = [0.7386, 1.1386] s**: sin el frente y antes de que
el reflejo de la junta vuelva de la base (1.2851 s).

## Tolerancia y por qué

El prototipo de una dimensión (cuadráticos de 0.5 m, Newmark β = ¼, Δt = 10⁻³ s) da, en la ventana,
1.3·10⁻⁴ v₀ (a), 2.4·10⁻³ v₀ (b) y 1.3·10⁻³ v₀ (c); con la mitad de malla y de paso, cuatro a cinco veces
menos. Se fija **1 % de v₀** en todas (algo más de tres veces el mayor).

## Malla y paso

T6, una malla estructurada de **4 × 80 cuadrados partidos en dos** (la del 073 con el doble de filas):
la conforme la sigue (una fila de nudos en y = 20.25 m); la XFEM corta la fila de 20 a 20.5 m. **Δt =
10⁻³ s** hasta 1.15 s.

## Seguimiento

- [x] Medido (spec 036, T12, 2026-12-16, v0.0.172): **cumple**. El mayor |v_cabeza − forma cerrada| en la
  ventana, sobre v₀: **a**, 1.36·10⁻⁴ (conforme) y 1.28·10⁻⁴ (XFEM); **b**, 2.59·10⁻³ y 2.56·10⁻³; **c**,
  1.40·10⁻³ y 1.44·10⁻³: lo que daba el prototipo (1.3·10⁻⁴, 2.4·10⁻³ y 1.3·10⁻³), dentro del 1 %. La
  junta que desliza deja pasar 0.0392 m/s de los 0.1. Lo mide `tests/test_cases_092_094_v0172.py`.
