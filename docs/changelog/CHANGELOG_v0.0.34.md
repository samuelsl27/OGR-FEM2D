# OGR FEM2D v0.0.34

**Spec 010, parte D: los casos 022 y 023, las medidas sin criterio y el cierre.** En `main`. El
programa no cambia: lo nuevo es la validación, el banco y sus tests.

## T14: el caso 022, el talud sumergido (SLP-35)

Duncan, Wright y Brandon (2014), fig. 6.28 y tabla 6.4: Spencer 1.60, con 30 y con 60 ft de agua
sobre la coronación. Tolerancia del 3 % en el intervalo entero, escrita antes de medir.

- **El estudio de malla** (A: H/5, H/10 y H/20; B intercalada). Todas las mallas cumplen y paran
  por `found`, y F baja al refinar en las dos familias. **La del caso, A con h = 0.4572 m (9700
  T6), da [1.59375, 1.5957]**, con errores de −0.39 % y −0.27 %. La B más cercana se separa de ella
  un 0.25 %.
- **Las dos alturas de agua dan el mismo intervalo en las cinco mallas**, prueba a prueba. Es la
  identidad 3 de D16, con un valor publicado.
- **El dominio**: con el cimiento de 30 ft, el mismo intervalo. Se queda el de la ficha.
- **La sensibilidad**: con 200 iteraciones y con 8 particiones, el mismo intervalo.
- **OGR Slip2D** 0.1.547, en el mismo modelo, con búsqueda circular y una copia limpia de su HEAD:
  Spencer da 1.5989 (a) y 1.5970 (b), y Bishop 1.6022 en las dos. Se anota, sin criterio.

## T15: el caso 023, Arai y Tagyo ej. 3 (SLP-12)

El modelo del caso 005 de Slip2D: el talud del 021 con su nivel freático. Comparación con Bishop
1.138, tolerancia del 5.5 %.

- **El estudio de malla**: todas cumplen y paran por `found`, y F baja al refinar. **La del caso, A
  con h = 1 m (8417 T6), da [1.11914, 1.12109]**, con errores de −1.66 % y −1.49 %. La B de 1.4 m da
  el mismo intervalo.
- **La sensibilidad**: con 200 iteraciones y con 8 particiones, el mismo intervalo.
- **OGR Slip2D** 0.1.547, con su caso 005: Bishop 1.1200 y Spencer 1.1191. El SSR queda a −0.08 %.
- **El cociente con el 021**, su pareja seca: F_023 / F_021 = 0.7958. El publicado es 0.7843, y el de
  Slip2D (Bishop), 0.7930.
- **El embalse por redondeo**, vigilado en el plan: el nivel va por la cara de (18, 15) a (30, 23),
  y en ninguna de las cinco mallas sale un lado con embalse.

## El banco

- `run_ssr_case` corre los dos casos (`RUNNERS`).
- `variant_identity_checks` es nueva: en el 022, las dos variantes tienen que dar el mismo
  intervalo. Si no, falla y lo dice (regla 6).
- `noted` dice el F de Slip2D de cada variante, y en el 023 el cociente con el 021, sin juzgarlos.
- `tests/_cases_model.py`: `model_wet_slope` construye los dos casos, y `slope` es el talud genérico
  de `model_slope`, que usan también las medidas sin criterio.
- Los casos salen de `PENDING`.

## T16: las medidas sin criterio

`spec/completed/010-presiones-hidrostaticas/comprobaciones/` (`estudio_agua.py`,
`medidas_sin_criterio.py`, `estudios_2026-12-06/`).

- **La curva F–L/H del ej. 5 de Griffiths y Lane (1999)**: el talud del caso 019, con su malla, y un
  nivel horizontal a L bajo la coronación, con el agua embalsada. γ/γw = 20/9.81 = 2.04 (G&L no lo
  dan).

  | L/H | 0 | 0.2 | 0.4 | 0.5 | 0.6 | 0.8 | 1 |
  |---|---|---|---|---|---|---|---|
  | F (el mayor que converge) | 1.840 | 1.588 | 1.412 | 1.357 | 1.324 | 1.322 | 1.391 |

  Tiene la forma de la fig. 14 de G&L: el mínimo, entre L/H = 0.6 y 0.8. Con L/H = 0, 1.84, frente
  a 1.85 de Morgenstern (1963), que no es una referencia porque no se sabe con qué γ/γw.
  **Con L/H = 1 el nivel está en la base, y el resultado es el del caso 019 prueba a prueba**: las
  mismas pruebas, las mismas iteraciones y el mismo intervalo (identidad 4).
- **SLP-14 (Ru = 0.5)**: el talud 2:1 de 30 m de Spencer (1969), c′ = 10.8 kPa, φ′ = 40°,
  γ = 18 kN/m³, asociado, con E y ν nominales.
  - Con h = 3 m (1141 T6), [1.03711, 1.03906].
  - Con h = 1.5 m (H/20, 4609 T6), [1.01953, 1.02148].
  - Sus referencias: Spencer 1.08 y Baker 1.02, que difieren un 7 %.
  - OGR Slip2D 0.1.547, con búsqueda circular: Bishop 1.0025 y Spencer 1.0170. El SSR con H/20
    queda a +0.25 % de Spencer.
- **La sensibilidad a las iteraciones y a las particiones** (022 y 023): ninguna mueve F.

## T17: el cierre

- **Los RF, uno a uno**:

  | RF | Tests |
  |---|---|
  | RF-1, la presión con cada método | `test_water_pressure_v0032` (nivel, piezométrica con Hu, Hu automático, Ru, constante, rejilla), `test_water_import_v0032` (la misma u que Slip2D en cada punto) |
  | RF-2, la efectiva, la total y la presión | `test_water_engine_v0031`, `test_water_identities_v0031`, `test_water_results_v0032` (la conversión en un sitio) |
  | RF-3, fijas en el SSR | `test_water_identities_v0031` (`TestTheStrengthReductionWithWater`) |
  | RF-4, por fase | `test_water_model_v0032` (la superficie de cada fase), `test_water_pressure_v0032` (solo los niveles de la fase) |
  | RF-5, el embalse | `test_water_pressure_v0032` (`TestThePondedWater`), los casos 022 y 023 |
  | RF-6, el peso saturado y `TI-GRAV` | `test_water_pressure_v0032` (`TestTheSaturatedWeight`), `test_water_field_v0032` |
  | RF-7 | fuera de la spec, a la 016 (D14) |
  | RF-8, reglas 7 y 12 | `test_water_pressure_v0032` (`TestEverySettingMovesIt`, `TestWhatDecides`), `test_water_field_v0032` (`TestRule7`), `test_gui_water_v0033` |
  | RF-9, el motor no sabe de líneas | `test_water_engine_v0031` (la entrada es una p por punto) |

- **Las reglas 7 y 12**: cada ajuste del agua mueve el número y va en lo que decide el resultado:
  γw, Hu, el Hu automático, γsat y su uso, el interpolador, ru, la u constante, la superficie de
  cada fase, K y Kz. Lo nuevo de la parte C, `materials` de `water_surface_set`, tiene su test.
- **Las fichas** (fuera del repositorio): SLP-35 y SLP-12, medidas; SLP-14, medida sin criterio;
  SLP-07, sin los valores de la rejilla; SLP-104, que no coincide con la fuente; SLP-48, a la 016.
- El plan de desarrollo y la hoja de ruta: la 010 queda hecha, para que la cierre la propietaria. La
  siguiente es la robustez de la 011.

### Tests

- `test_cases_022_023_v0034.py` (11 tests):
  - la malla del caso es la más fina de A, con el criterio del estudio;
  - en el 022, las dos alturas de agua dan un intervalo, y el dominio y los ajustes no mueven F;
  - cada archivo es su modelo, con su agua, y se lee y se escribe con los mismos bytes;
  - el banco: su runner, la identidad de las variantes, Slip2D y el cociente dichos sin juzgar, y
    una malla gruesa.
- `test_bench_v0020` y `test_validation_cases_v001`: los dos casos en el banco y fuera de
  `PENDING`.
- Mutaciones (4 de 4 detectadas):
  - la identidad de las variantes siempre cierta;
  - Slip2D sin su variante;
  - el cociente al revés;
  - el banco sin la identidad.
