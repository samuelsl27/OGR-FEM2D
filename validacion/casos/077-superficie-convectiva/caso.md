# 077 — La superficie convectiva de un semiespacio

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-04` |
| Fuente científica | Jaeger, Cook y Zimmerman (2007), ec. (7.144), pág. 203, aplicada a w = T − (k/h) ∂T/∂z; la temperatura de la superficie, deducida (`spec/completed/029-termico-conduccion/plan.md`) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; solo térmico, transitorio; convección en la superficie |
| Modelo | columna de 0.1 × 10 m; Q4, cinco regiones apiladas con mallas mapeadas cada vez más finas hacia arriba |

> **Escrito antes de medir el programa** (spec 029, T0b, 2026-12-15). Las tolerancias salen de
> `spec/completed/029-termico-conduccion/comprobaciones/conduccion_1d.txt`, con margen, y no se mueven
> por ninguna medida.

## Datos

k = 0.52 W/(m·°C), ρc = 3.772·10⁶ J/(m³·°C) (α = 1.379·10⁻⁷ m²/s); la columna a **20 °C**; la base, a
20 °C; la superficie, **convección con h = 40 W/(m²·°C) hacia un medio a −15 °C**; los lados,
adiabáticos. Un día, 86 400 s, en **200 pasos que crecen un 3 %** cada uno (el primero, 7 s), θ = 1,
capacidad consistente. La malla, de arriba abajo: 0.02 m en 20, 0.08 m en 16, 0.4 m en 20, 1.5 m en
15 y 8 m en 16 divisiones (87 Q4). El peso, la porosidad y el agua de la ficha (que imitan agua) no
entran en la conducción.

## Valor esperado y de dónde sale

La temperatura de la superficie, Ti + (Tm − Ti)[1 − exp(H²αt) erfc(H(αt)^½)], H = h/k. Al cabo de un
día, **−12.6642 °C** (la ficha, −12.7). La base a 10 m no se entera: el frente penetra (4αt)^½ = 0.22 m.

## Tolerancia y por qué

El arranque es singular (la superficie cae de golpe): los primeros pasos se equivocan hasta 0.43 °C a
los 7 s. Desde los **600 s**, el prototipo da 0.061 °C como mucho, y al cabo del día 0.013 °C. Se fija
**0.25 °C en la historia desde 600 s** (0.7 % del salto de 35 °C) y **0.05 °C al cabo del día**. El
arranque no se compara.

## Seguimiento

- [x] Medido (spec 029, T10, 2026-12-15, v0.0.133): **cumple**. El modelo, en `modelo.ogrfem2d` (87 Q4). Al
  cabo del día, −12.6510 °C (la exacta, −12.6642: a 0.013 °C); desde los 600 s, 0.061 °C como mucho; en el
  arranque, 0.43 °C a los 7 s (no se compara). Los mismos números que el prototipo. El aviso de la cota de la
  capacidad consistente lo da el elemento grueso del fondo (0.1 × 0.5 m), donde la temperatura no cambia.
  Lo mide `tests/test_cases_075_077_v0133.py`.
