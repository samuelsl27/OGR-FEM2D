# OGR FEM2D v0.0.43

**Spec 012, parte D: el caso 024 y el cierre** (T15, T16; D11). En `main`.

## T15: el caso 024, Salençon con relajación

`validacion/casos/024-salencon-relajacion` (escrito antes de medir en la T0b), en la suite con
`tests/test_case_024_v0043.py`: el modelo del 002 con ψ = 0 y su malla, el hueco mallado con un
abanico de T6 fuera desde la primera fase, el 80 % de su fuerza liberado en la fase 1 (6 MPa en la
pared) y el resto en la 2.

| Fase | Error máx. en ur(a) | R0 medido / Salençon | Tolerancia |
|---|---|---|---|
| 1 (pi = 6 MPa) | **+0.96 %** | 1.2117 / 1.2256 m | 2 %; un elemento |
| 2 (pi = 0) | **−1.19 %** | 1.7284 / 1.7350 m | 2 %; un elemento |

- **Cumple con la malla del 002, sin tocarla.**
- **Tiene dientes contra la otra opción de D1**: con el reparto de la tensión de campo, R0 en la
  fase 1 sería 1.58 m; el medido queda más de un elemento por debajo.
- **Liberarlo todo en una sola fase es el caso 002 bit a bit** (`==` en desplazamientos y
  tensiones): el abanico solo aporta su fuerza, que con tensión uniforme es la integral exacta del
  campo sobre la pared.
- Rust y la referencia, iguales a redondeo.

## T16: el cierre

- Los requisitos, uno a uno (en `spec.md`, «Criterios de finalización»): RF-1, RF-2 y RF-3 (lo que
  entra y el material por fase, D2 y D3), RF-5 (la relajación, D1), RF-6 (de la 004, con sus
  identidades, D6), RF-9 (las piezas, D7), RF-10 (el resumen, D8) y RF-11 (Python y Rust, D9),
  con sus tests; RF-4 fuera (D4); RF-7 y RF-8, a la 013–016 con el convenio de
  `docs/motor/fases.md` (D5), anotado en la cabecera de cada una.
- **Regla 7**: la fracción liberada y el material por fase mueven el número (v0.0.41); la regla
  `released` rechaza una fracción donde no haría nada.
- **Regla 12**: lo que entra, el material por fase y lo liberado van con el resultado (lo que
  decide, el informe y la interpretación).
- La ficha VER-STR-02, en su «Seguimiento», con la variante del caso 024 (fuera del repositorio).
- `plan_de_desarrollo.md` y la hoja de ruta, al día.

## Lo que queda dicho y sin hacer

- **El informe de un modelo con superficies de agua** sale con `TypeError` (encontrado en la
  v0.0.41, regla 6): a la espera del OK de la propietaria para corregirlo.
- La identidad de P20 (el revestimiento con la mitad de la carga) espera a la 013, que tiene el
  revestimiento.
