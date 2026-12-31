# Plan — Spec 039, operativo y documentación

> Rehecho el 2026-12-31 (v0.0.196) con las decisiones D1–D17 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo.

## Enfoque

Cuatro partes en dos versiones: **v0.0.197** (A, el reloj; B, la CI y el entorno) y **v0.0.198** (C, la documentación;
D, el aviso). Solo D toca el programa.

## Archivos que se tocan

| Parte | Archivo | Qué cambia | RF |
|---|---|---|---|
| A | `tests/test_gui_ssr_progress_v0028.py` | `SERIAL_LANE = True`, con su porqué | RF-1 |
| A | `tests/test_gui_bridge_v0015.py` | `TestBusy`: un cálculo que no acaba solo, esperar a `running`, cancelar al final | RF-3 |
| B | `poc/benchmark.py`, `tests/test_benchmark_v001.py` | los hilos al cargar NumPy: registro, veredicto, `.txt` | RF-4 |
| B | `poc/freeze/build.py`, `tests/` | las exclusiones de `build()` y las carpetas más grandes | RF-5 |
| B | la copia de trabajo | 146 archivos de CRLF a LF (no hay diferencia que confirmar) | — |
| C | `spec/completed/010-…`, `017-…`, `031-…`, `032-…/spec.md` | los criterios, con su evidencia | — |
| C | `gui/help/topic_data.py`, `gui/i18n/es_help_topics.py` | la línea de E0 en el tema elástico | RF-8 |
| C | `docs/motor/reduccion.md` | los estudios con guiones | — |
| C | `comprobaciones/estado_fichas.md` | la tabla, para su OK | — |
| D | `model/variations.py` | `modulus_profiles(m)`: el menor E, su punto y el peor cociente `c` | RF-6, RF-7 |
| D | `model/translate.py`, `model/report_messages.py`, `gui/i18n/es_report.py` | la fila del menor E, con su porqué | RF-6 |
| D | `results/calculate.py`, `api/workspace.py` | `start_warnings`, con el mismo recuerdo que `start_problems` | RF-7 |
| D | `api/ops/project.py`, `api/ops/analysis.py`, `docs/operaciones/catalogo.md` | la clave `warnings` | RF-7 |
| D | `gui/problems.py`, `gui/main_window.py`, `gui/compute_window.py`, `gui/i18n/` | el aviso en la ventana del cálculo | RF-7 |

## Formulación (D14)

    c = min sobre los elementos de [ min E(esquinas) / max E(esquinas) ]

- E(esquina): la ley lineal del núcleo con su corte (`UndrainedDepthFromDatum.cohesion_at`), la misma de `point_values`,
  a la profundidad de esa esquina.
- Las esquinas se miran un poco hacia dentro (10⁻⁶ del camino al centroide): con `layer_top`, una esquina en el borde de
  la región no dice en cuál de las dos está.
- Se avisa con c < 0.1, medido (`umbral_e0.txt`), sin fuente publicada.
- El menor E junto al resultado es el de los puntos de integración, que es lo que usa el motor.

## Decisiones de diseño

- **La función mira el modelo, no el del motor**: `deciding_values` y la validación no pagan el flujo (que
  `to_engine_with_flow` resuelve). Solo cuesta algo si hay una variación de E.
- **Un aviso es un `Problem`** con regla propia (`young_steep`), en una lista aparte (`md.WARNINGS`): la ventana lo dice con
  la misma tabla de frases, y un test exige la frase y su traducción.
- **`c` no se guarda como número en el `.h5`** más que en el porqué de la fila: el formato no cambia.

## Pruebas

- A: `TestBusy` 20 de 20 con el equipo cargado; la suite entera dos veces seguidas con `--jobs 8`.
- B: el motivo nuevo del benchmark con dientes; importar el módulo no cambia el entorno. El congelado, construido y
  corrido en local.
- D: contra la ley a mano (E0 + α·z en la esquina y en el punto); 10⁻⁴ avisa y 29.9 no; T3, Q4 y Q8 también; `layer_top`,
  corte y tasa negativa; excavado desde el principio, no cuenta; la validación y el arranque dicen lo mismo; el aviso
  no impide calcular; el informe y el `.h5` llevan la fila. Con mutaciones.

## Riesgos

- **Excluir algo que `casos.py` importe** rompe su congelado: su autoprueba lo caza, en local y en la CI.
- **El tramo en serie más largo**: unos 15 s; se mide y se dice.
- **La cifra de Linux** llega con el push, que es de la propietaria.
- **El estado de 65 fichas es un juicio**: por eso es una propuesta.
