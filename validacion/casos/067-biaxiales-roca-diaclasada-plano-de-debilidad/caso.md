# 067 — Biaxiales de roca diaclasada: el plano de debilidad

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: ningún caso del índice pide la roca diaclasada (spec 025, D1) |
| Fuente científica | Jaeger, Cook y Zimmerman (2007), *Fundamentals of Rock Mechanics*, 4.ª ed., §3.5 y §4.9: las tracciones en el plano (3.21)–(3.22), el deslizamiento en un plano de debilidad (4.42) (Jaeger 1960; Hoek y Brown 1980, ec. 57), la roca intacta (4.45)–(4.46) y «the smaller of two values» (pág. 104); Barton y Choubey (1977), ec. (2); Hoek, Carranza-Torres y Corkum (2002), ec. (1) |
| Tipo de referencia | analítica (forma cerrada; Barton-Bandis, la primera raíz por bisección) |
| Tipo de análisis | estado homogéneo (el banco de ensayos, spec 022): el punto de Gauss y la probeta de T6 de una celda (Q8 en la suite para dos), **con el cortante libre** (spec 025, D17); biaxial en deformación plana, control de desplazamiento |

## Qué comprueba

La ley de roca diaclasada en un punto: que la resistencia frente a la inclinación de los planos es
la curva en «U» del plano de debilidad, la menor de la de cada familia y la de la matriz; con la
matriz de Mohr-Coulomb y de Hoek-Brown, con planos de Coulomb y de Barton-Bandis, con una familia y
con dos perpendiculares; y que el residual de un plano, marcado por el solver, deja la resistencia
residual.

## Material, ensayos y escalones

β = |α|, el ángulo entre la normal de los planos y el eje axial (σ1), con α la inclinación de su
traza desde +x (D6). Compresión positiva en este archivo; el motor usa tracción positiva.

- **A, la Fig. 4.18 de JCZ**: matriz Mohr-Coulomb con S_o = c = 1000 kPa y µ_o = tan φ = 0.7 (φ =
  34.992°), ψ = 0; planos Coulomb con S_w = 500 kPa y µ_w = 0.5 (φ = 26.565°), ψ = 0, σt = 0; E =
  10⁶ kPa, ν = 0.25. σ3 = 0 y 500 kPa (**σ3/S_w = 0 y 1**: los rótulos de la figura dicen S_o donde
  sus números son de S_w, la errata vista en la página; `spec/completed/025-roca-diaclasada/
  comprobaciones/figura_418.py`). β = 0°, 10°, …, 90°.
- **B, los datos de T07a §9.6** (el análisis de interfaz): matriz φ = 35°, c = 100 kPa; planos φ =
  30°, c = 40 kPa; E = 10⁵ kPa, ν = 0.25; compresión simple; **una familia** con β = 0°, …, 90°, y
  **dos perpendiculares** (α y α + 90°).
- **C, un plano de Barton-Bandis** (nuestro): JRC = 10, JCS = 20 MPa, φr = 25°, φmáx = 70°, ψ = 5°;
  matriz φ = 40°, c = 5 MPa; E = 10⁷ kPa; σ3 = 1000 kPa; β = 30°, …, 80°.
- **D, una matriz de Hoek-Brown** (nuestra): σci = 20 MPa, m_b = 2, s = 0.004, a = 0.51, m_g = 0;
  planos Coulomb c = 100 kPa, φ = 30°; E = 10⁷ kPa; σ3 = 500 kPa; β = 0°, …, 90°.
- **E, el residual de un plano** (solo la probeta: el banco no marca en el punto): matriz φ = 35°, c
  = 1000 kPa; plano c = 200 kPa, φ = 35° y residual c = 0, φ = 25°, σt = 0; σ3 = 500 kPa; β = 50° y
  60°.
- **Los escalones**: σ3 fijo, τ = 0 con γ libre, la deformación axial en 30 escalones iguales hasta
  tres veces la de la rotura elástica de la referencia (E, hasta seis). Sin subescalones que estudiar:
  la ley es perfectamente plástica y la meseta no depende del escalón.

## Valor esperado y de dónde sale

**La meseta de σ1** (la del último escalón): la menor de (4.42) para cada familia de Coulomb (sin
deslizamiento si β ≤ φ del plano o β = 90°), de la primera raíz de |τ| = τ_B(σn) en el plano para
Barton-Bandis, y de la matriz, (4.45) o Hoek et al. (2002); `tests/_jointed_rock_025.strength`.
Los valores, en `esperado.json` (`sigma1`, y `sigma1_residual` en E).

**Tolerancia: 10⁻⁶** relativo a la meseta, en todas las variantes. Escrita antes de medir el
programa (T0b): la ley es perfectamente plástica, su retorno deja la tensión en la superficie a
redondeo (10⁻¹² de la escala), y el ensayo es homogéneo: la probeta de una celda reproduce el campo
exacto (el parche) y no hay error de malla. Quedan las tolerancias del Newton del banco (10⁻¹² en el
punto, 10⁻¹⁰ en la probeta). En E, la meseta tras la caída frente a la residual, y ningún escalón
convergido por encima del pico. Un prototipo de la ley se corrió contra esta referencia al diseñar
el algoritmo (spec 025, plan, «Enfoque»); la tolerancia sale del razonamiento de arriba, no de esa
medida.

**Comparación** (no validación): la Fig. 4.18 de JCZ leída a ojo, mesetas 7.7 y 11.4 y mínimos 3.3
y 5.9 (σ/S_w); las ecuaciones dan 7.68 y 11.37, 3.24 y 5.85.

## Resultado

**Cumple** (medido el 2026-12-14, `spec/completed/025-roca-diaclasada/comprobaciones/estudio_067.txt`):
las 58 variantes, en el punto y en la probeta de T6 (y de Q8 donde la matriz lo admite: no con
Hoek-Brown, D16). El peor error, **9.2·10⁻¹³ en el punto** (el plano de Barton-Bandis a 30°: la
bisección de la referencia) y **2.1·10⁻¹¹ en la probeta** (Barton-Bandis a 80°: la tolerancia del
Newton de la probeta), frente a 10⁻⁶. En E, tras la caída que marca el solver, la meseta es la
resistencia residual a 7.4·10⁻¹⁶ y ningún escalón convergido queda por encima del pico. Las mesetas
con la familia gobernando y con la roca gobernando, las dos ramas de la «U» de la Fig. 4.18,
salen con el mecanismo de la referencia. En la suite (`tests/test_case_067_v0109.py`): todas en el
punto, E en la probeta y cuatro con T6 (dos también con Q8).
