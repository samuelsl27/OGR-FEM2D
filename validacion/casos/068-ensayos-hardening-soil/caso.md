# 068 — Ensayos de Hardening Soil en un punto

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna para A a E: ningún caso del índice valida la ley contra su fuente (spec 026, D17); `VER-CNS-01` D4 y D5, comparación (G) |
| Fuente científica | Schanz, T. (1998), *Zur Modellierung des mechanischen Verhaltens von Reibungsmaterialien*, Mitteilung 45, IGS Stuttgart, §4.2 y §4.5: la hipérbola (4.20), el cono (4.34)–(4.36), la rotura (4.37), el potencial y Koiter (4.29), (4.39)–(4.41), el casquete (4.71)–(4.77), la integración (4.42)–(4.53); Benz, T. (2007), *Small-strain stiffness of soils and its numerical consequences*, Mitteilung 55, IGS Stuttgart, §7.2, ecs. (7.10)–(7.25) y Box 7.1 (con la errata del signo de p² de su 7.20), ap. D |
| Tipo de referencia | analítica: la forma cerrada de las ecuaciones de la fuente en cada camino, y la del esquema de la fuente donde el escalón no es exacto (C, D2) |
| Tipo de análisis | estado homogéneo (el banco de ensayos, spec 022): el punto de Gauss y la probeta de una celda (T6; Q8 2 × 2); triaxial en axisimetría y biaxial en deformación plana |

## Qué comprueba

Que la ley de Hardening Soil, en un punto, da lo que dicen sus ecuaciones: la hipérbola del
triaxial drenado hasta la rotura y la meseta de Mohr-Coulomb; la descarga y la recarga elásticas con
E_ur; el biaxial en deformación plana; la dilatancia de Rowe; la compresión isótropa en el casquete;
y que el punto y la probeta dan lo mismo con el cono, el casquete y la rotura a la vez.

## Material, ensayos y escalones

Compresión positiva en este archivo (el motor, tracción positiva); kPa y grados. Los parámetros
internos (E_i^ref, α, K_s/K_c) se dan (D7): el caso prueba la ley, no la calibración.

- **La arena densa** de Benz (2007), Tabla D.1: E_ur^ref = 90 000, ν_ur = 0.25, m = 0.55, p_ref =
  100, c = 0, φ = 42°, R_f = 0.9, E_i^ref = 65 488, α = 1.47, K_s/K_c = 1.84, s_min = 1; ψ = 0 (A, B)
  o 16° (C, E). **La arena suelta** (D2): E_ur^ref = 60 000, m = 0.75, φ = 34°, E_i^ref = 23 800, α =
  1.56, K_s/K_c = 2.01. **Con cohesión** (A2, nuestra): E_ur^ref = 30 000, ν = 0.2, m = 0.5, c = 10, φ
  = 30°, E_i^ref = 20 000.
- **A1**: triaxial, σ3 = 300, OCR = 50 (el casquete lejos), la deformación axial hasta 0.15 en 150
  escalones: la hipérbola ε1 = (q_a/E_i) q/(q_a − q) en cada escalón con q < q_f y la meseta q = q_f.
  **A2**: lo mismo con cohesión, σ3 = 100 (hasta 0.15 en 150 escalones: con 0.1 no llegaba a la rotura, corregido al medir). **A3**: q hasta 0.8 q_f (40 escalones), hasta 0.4 q_f
  (10) y hasta 0.9 q_f (20): en la descarga Δε1 = Δq/E_ur; al final, la hipérbola en 0.9 q_f.
- **B**: biaxial en deformación plana, σ3 = 300: ε1 = γ^p/2 + (1 − ν²) q/E_ur, con σz = σ3 + νq
  intermedia; la meseta.
- **C**: triaxial con Rowe (ψ = 16°), OCR = 50, q hasta 0.95 q_f en 50 escalones iguales: el esquema
  de la fuente en forma cerrada (`tests/_hardening_soil_026.rowe_steps`); su límite, la integral
  (comparación: 50 escalones dan 0.36 % menos de ε1 que la integral y 400, 0.05 %, el primer orden).
- **D1**: compresión isótropa con m = 0, p de 100 a 400 en 10 escalones, normalmente consolidada:
  ε_v = Δp/K_c exacta. **D2**: la arena suelta (m = 0.75), 30 escalones: el esquema de la fuente
  (la elasticidad del principio, el endurecimiento del final) en forma cerrada.
- **E**: triaxial normalmente consolidado (OCR = 1, ψ = 16°), σ3 = 300, la deformación axial hasta
  0.12 en 60 escalones: el cono y el casquete a la vez y luego la rotura; la identidad del punto y de
  la probeta (T6, Q8).

## Tolerancia y su porqué

**10⁻⁹ relativo** a la mayor deformación de la variante en el punto; **10⁻⁸** en la probeta.
Escrita por la teoría antes de medir el programa entero: con σ3 fijo, E_ur, E_i y q_a no cambian,
el flujo sin dilatancia es fijo y cada escalón del Euler implícito deja la tensión en el cono: la
hipérbola se cumple en cada escalón, sin error de escalón; con Rowe y en la isótropa, la referencia
es el propio esquema de la fuente en forma cerrada. Queda el Newton del punto (10⁻¹²) y el de la ley
(10⁻¹² de la escala). **Dicho** (regla 6): el prototipo de la ley se midió al diseñar el algoritmo
(la hipérbola de A1 salió a 1.4·10⁻¹¹); la tolerancia sale de la teoría, no de esa medida.

## Comparaciones (sin tolerancia)

- **F, los internos de Benz** (ap. D, tablas D.1 a D.3, diez materiales): con los internos que
  publica, la ley y la calibración (D7) dan E_50^ref, E_oed^ref y K_0^nc frente a sus datos.
- **G, Hostun** (`VER-CNS-01` D4 y D5): la Tabla 4.1 de Schanz (1998) frente a las curvas de sus
  Figs. 4.18 y 4.20 (los ensayos de Schanz y Vermeer 1996), leídas en la página.

## Seguimiento

- [x] El caso medido en el programa (T9, 2026-12-14, v0.0.113): **cumple**; el peor error, 2.3·10⁻¹²
  en el punto y en la probeta (A1), frente a 10⁻⁹ y 10⁻⁸; la identidad de E, 3.8·10⁻¹¹
  (`spec/completed/026-hardening-soil-y-suelos-blandos/comprobaciones/estudio_068.txt`). Al medir se
  corrigió A2: con 0.1 de deformación no llegaba a la rotura y la meseta no se podía comprobar (0.15
  en 150 escalones); no cambia la tolerancia.
- [x] Las comparaciones F y G (`comprobaciones/internos_benz.txt` y `hostun.txt`).
