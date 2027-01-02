# Tareas — Spec 041, agua, consolidación y térmico

> **Reescritas el 2027-01-01** con la revisión de `spec.md` y el plan.

Al terminar cada parte: este archivo y su changelog, al día; la suite entera en verde
(`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`); el commit en `main`, sin push hasta que
la propietaria lo pida. Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [x] T0. D1–D19 y las dudas, decididas en la sesión por el encargo de completar la spec; para la revisión de la
  propietaria.
- [x] T1. Leer y medir (`comprobaciones/embalse.py`, `comprobaciones/exceso.py`): lo encontrado, en la revisión.

## El modelo y el archivo (v0.0.209)

- [x] T2. Los campos nuevos en `model.py` con sus reglas; el archivo 36; la huella; las ediciones y la API.

## Parte A — v0.0.209: el agua en el modelo

- [x] T3. El embalse exacto en el motor y en `_ponded` (D2). Tests: la resultante ½ γw d² y su punto en un lado recto
  y en uno curvo, axisimétrico y cortado por XFEM; el 022 sin cambios. *La identidad «sumergido = seco con γ′» con el nivel
  cortando lados se cambió por las resultantes sobre el modelo entero: miden lo mismo sin el resto del campo.*
- [x] T4. Los dos modos del agua de la grieta (D3). Tests: igual que «bajo una cota», bit a bit; inclinado, punto a
  punto; la negativa. El diálogo.
- [x] T5. La apertura de un `.ogr` de Slip2D con esos modos.
- [x] T6. Comprobar REP-29 (D4). Docs, changelog, suite y commit.

## Parte B — v0.0.210: la consolidación

- [x] T7. mv de la elasticidad (D5). Tests: Ss frente a la fórmula; las negativas; la regla 7.
- [x] T8. El caso 099 (CON-07) contra Terzaghi, con la tolerancia escrita antes de medir; y la identidad con el
  acoplado.
- [x] T9. U por fase (D7) en resultados, interpretación, informe y API. Test con el 048 frente a Terzaghi.
- [x] T10. S ∂pₛ/∂t (D8). Tests: bit a bit con S = 0; las dos identidades de T1.
- [x] T11. El exceso inicial (D6), del modelo a la ventana. Test: igual que tras el instante.
- [x] T12. Docs, changelog, suite y commit.

## Parte C — v0.0.211: el térmico

- [x] T13. La temperatura con dos valores (D9). Tests: el campo lineal exacto y la regla 7.
- [x] T14. El θ por elemento en el motor (D10), sin mover los bits de hoy.
- [x] T15. La curva desde la retención. Tests: las ecs. 17 y 19 punto a punto; la pendiente; la energía.
- [x] T16. θ «del flujo». Tests: saturado, igual que θ = θs dado; el agua conservada; la negativa sin flujo.
- [x] T17. Los diálogos; docs, changelog, suite y commit.

## Parte E — v0.0.212: las entradas de la reproducción y el cierre

- [x] T18. I-60 (D17). Test: el 043 sin retención, igual; la negativa si se desatura.
- [x] T19. 018-08 (D18). Test: hidrostático, se queda quieto; un nivel que no cubre se niega.
- [x] T20. EJ-THM-01 con los 47 tubos como huecos (D19): comparación. Medido con `comprobaciones/tubos.py` (abajo).
- [x] T21. `pendientes.md`, los criterios de finalización, el plan de desarrollo, el de cierre; la carpeta a
  `spec/completed/`; la suite y el commit.

Las cuatro partes van en un solo commit, con una sola suite (precedente: v0.0.206 a v0.0.208).

## T20, lo medido

Espesor con T ≤ −2 °C, en metros, a los 30, 80 y 130 días. El lateral (y = 1 m) pasa a mitad entre dos tubos separados
1.19 m; la clave (x = 0.05), por un tubo.

| Montaje | Clave | Lateral |
|---|---|---|
| Programa de referencia (calculado) | 0.83 / 2.03 / 3.06 | 0.59 / 1.52 / 2.59 |
| Cortina continua (la reproducción) | 0.96 / 2.37 / 3.38 | 1.40 / 2.36 / 3.42 |
| 47 tubos, T3, 3095 nudos, 25 pasos | 1.11 / 2.37 / 3.41 | 0 / 1.77 / 2.88 |
| 47 tubos, T3, 3095 nudos, 50 pasos | 1.12 / 2.37 / 3.41 | 0 / 1.77 / 2.89 |
| 47 tubos, T3, 7767 nudos, 25 pasos | 1.12 / 2.32 / 3.30 | 0 / 1.54 / 2.64 |
| 47 tubos, T3, 8855 nudos, 25 pasos | 1.06 / 2.32 / 3.23 | 0 / 1.59 / 2.63 |
| 47 tubos, T3, 7767 nudos, 50 pasos | 1.12 / 2.33 / 3.30 | 0 / 1.54 / 2.64 |
| 47 tubos, T6, 12225 nudos, 25 pasos | 0.94 / 2.22 / 3.26 | 0 / 1.48 / 2.56 |

- **El exceso del lateral era de la cortina continua**: con los tubos, a los 80 y 130 días queda a unos centímetros del
  programa de referencia.
- A los 30 días la cortina no ha cerrado entre esos dos tubos; en el tubo (y = 0.4) hay 0.60 m.
- En la clave los tubos están a 0.6 m y cambian poco: sigue un 5–15 % por encima.
- El paso de tiempo no mueve el número; la malla, todavía unos centímetros. Yan et al. (2019) no se ha conseguido.
