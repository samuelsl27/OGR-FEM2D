# 036 — Pilote cargado en cabeza en un suelo sin cohesión: fuste y punta

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-31` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Coulomb en el fuste con σn = K γ z (la integral de la ley); la punta, la resistencia dada: `spec/completed/016-interfaz-estructural-y-contornos-infinitos/comprobaciones/fuste_coulomb.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; suelo elástico con peso; pilote con interfaz y punta (spec 016, D7); carga en cabeza por fases |

## Qué comprueba

El pilote como interfaz estructural (D7): el fuste escalado por perímetro/(2S), la punta sin
tracción con su tope, la carga por pilote dividida por S.

## Geometría, materiales, contorno y fases

- Pilote de 7 m y 1 m de diámetro, cabeza en la superficie, a S = 15 m fuera del plano; E = 80 000
  MPa, ν = 0.3, sección circular maciza por pilote.
- Suelo elástico, E = 2812.5 MPa, ν = 0.40625, γ = 0.02 MN/m³, con K0 = 1 (σh = σv). La ficha lo da
  Mohr-Coulomb (φ = 10°, c = 0): la solución no supone su rotura, y el suelo elástico aísla la del
  fuste.
- Fuste: kn = 28 125, ks = 2812.5 MPa/m, φ = 10°, c = 0. Punta: Qb = 0.222 MN, kb = 28 125 MPa/m,
  Ab = π/4 m².
- Fase 1, el terreno con su peso; las siguientes, la carga en cabeza (totales por pilote).
- Dos variantes: solo fuste y fuste y punta.

## Valor esperado y de dónde sale

Qs = πD tan φ K γ L²/2 = 0.2714 MN por pilote; Qs + Qb = 0.4934 MN (0.01810 y 0.03290 MN/m).

## Tolerancias, escritas antes de medir

- **Solo fuste, 3 %**: σn entra exacta y Newton-Cotes integra la recta exacta; lo que queda es el
  cambio de σn mientras el pilote se hunde, sin estimar (la referencia, +3.3 %).
- **Fuste y punta, 2 %**: la punta es exacta; el 3 % del fuste pesa 0.271 de 0.493.

La carga última se acota por carga: la fase con (1 − tol) Q converge y la de (1 + tol) Q no.

## Malla y resultado

Por fijar con su estudio en la T18 (regla 9).
