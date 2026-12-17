# OGR FEM2D v0.0.113

**Spec 026, parte D (T9, T10): el caso 068 y el cierre.** Lo que queda para el OK de la
propietaria: D1–D26, los hallazgos y «Los RF, uno a uno» de `spec.md`.

## El caso 068 — ensayos de Hardening Soil en un punto

**Cumple** (`validacion/casos/068-ensayos-hardening-soil/`,
`spec/completed/026-…/comprobaciones/estudio_068.txt`), con la tolerancia por la teoría (10⁻⁹ en el
punto, 10⁻⁸ en la probeta):

| Variante | Referencia | Punto | Probeta |
|---|---|---|---|
| A1, triaxial drenado, arena densa de Benz, ψ = 0 | la hipérbola (Benz 7.14) y la meseta q_f | 2.2·10⁻¹² | T6 2.3·10⁻¹², Q8 2.3·10⁻¹² |
| A2, con cohesión | ídem | 2.2·10⁻¹³ | — |
| A3, descarga y recarga | Δε1 = Δq/E_ur y la hipérbola | 9.8·10⁻¹⁵ | T6 1.8·10⁻¹⁴ |
| B, biaxial en deformación plana | γᵖ/2 + (1 − ν²) q/E_ur y la meseta | 1.1·10⁻¹² | T6 y Q8 3.2·10⁻¹² |
| C, Rowe (ψ = 16°) | el esquema de la fuente en forma cerrada | 2.1·10⁻¹² | T6 2.2·10⁻¹² |
| D1, isótropa con m = 0 | Δp/K_c | 3.8·10⁻¹⁶ | T6 1.4·10⁻¹⁵ |
| D2, isótropa, arena suelta (m = 0.75) | el esquema de la fuente en forma cerrada | 2.2·10⁻¹³ | T6 2.2·10⁻¹³ |
| E, triaxial normalmente consolidado | la identidad del punto y la probeta | — | T6 y Q8 3.8·10⁻¹¹ |

Al medir se corrigió la definición de A2 (con 0.1 de deformación no llegaba a la rotura y su meseta
no se comprobaba: 0.15 en 150 escalones), sin tocar la tolerancia. C converge al límite con el
orden uno (50 escalones, 0.36 % de ε1 por debajo de la integral; 400, 0.05 %): el esquema, no un
error del programa.

## Las comparaciones (sin tolerancia, D18)

- **F, los internos de Benz** (ap. D; `comprobaciones/internos_benz.txt`): con los internos que publica, la ley y los ensayos de
  la calibración dan sus datos **a menos del 0.5 % en las tres arenas sin cohesión** (E_50, E_oed y
  K_0^nc de D.1 densa y suelta y D.3 arena), del 1–5 % en los rellenos, y **del 7 al 35 % en las
  arcillas, los Keuper y la caliza** (con cohesión, o E_oed muy por debajo de E_50); y nuestra
  calibración desde sus datos da sus internos a menos del 0.4 % en la arena densa (α y K_s/K_c a
  0.5 %), 2.5 % en la suelta, 8 % en las arcillas, **75 % en E_i de los Keuper** y **ninguno en la
  caliza** («the data do not determine the internal parameters»: E_ur/E_50 ≈ 3 con c cot φ = 286
  kPa). Sus tablas son de su modelo de pequeñas deformaciones (sus títulos), que endurece distinto
  (su ec. 7.33): las diferencias no se pueden repartir entre eso y la calibración sin su código
- **G, Hostun** (`VER-CNS-01` D4 y D5, `comprobaciones/hostun.txt`), con la Tabla 4.1 de Schanz
  (1998), R_f = 0.9, K_0^nc = 1 − sin φ y los internos calibrados: σ1/σ3 a 1–5 % por debajo de los
  puntos calculados de sus Figs. 4.18 y 4.20 leídos en la página (la meseta es la de Mohr-Coulomb,
  3.537 y 4.815); la dilatancia de la densa, −0.050 y −0.054 frente a −0.048 y −0.054 a ε1 = 0.12;
  **la contracción de la suelta, 0.95 % frente a unos 0.15 % de la figura**: la elástica sola ya
  da 0.36 %, de modo que la diferencia está en el casquete (los internos de Schanz no se publican).

## El cierre

- «Los RF, uno a uno» en `spec.md`; el plan de desarrollo; las fichas `VER-CNS-01` y `EJ-EXC-01`
  con su «Seguimiento»; la tabla de fuentes de `Referencias/Bibliografia/00_LEEME.md` (la carpeta
  `10_Suelos_endurecimiento/`).
- `tests/test_case_068_v0113.py`: cada variante en cada nivel, con la tolerancia del caso.
