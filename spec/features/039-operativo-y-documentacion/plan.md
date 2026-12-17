# Plan — Spec 039, operativo y documentación

> **Borrador del 2026-12-17**, con las decisiones D1–D17 de `spec.md` como propuestas. Se rehace al abrirla si la
> propietaria cambia alguna. El qué y el porqué, en la spec; aquí, el cómo.

## Enfoque

Cuatro partes pequeñas, cada una con su commit:
- **A**, los tests que comparan con el reloj (RF-1 a RF-3);
- **B**, la CI, el benchmark y el entorno (RF-4, RF-5);
- **C**, la documentación y las fichas (RF-8);
- **D**, el aviso de E0 ≈ 0 (RF-6, RF-7).

Solo D toca el programa. A y B tocan tests, `poc/` y la CI; C, documentos y la ayuda.

## Archivos que se tocan

| Parte | Archivo | Qué cambia | RF |
|---|---|---|---|
| A | `tests/test_gui_interpret_v0015.py` | el umbral del primer dibujo, 1.5 s, con su porqué | RF-2 |
| A | `tests/test_api_analysis_v0013.py` | `SERIAL_LANE = True`, con su comentario | RF-1 |
| A | `tests/test_gui_ssr_progress_v0028.py` | `SERIAL_LANE = True`, con su comentario | RF-1 |
| A | `tests/test_gui_bridge_v0015.py` | `TestBusy`: un modelo que no acaba solo, esperar a `running`, cancelar al final | RF-3 |
| B | `poc/benchmark.py` | los hilos al cargar NumPy, en el registro y el veredicto | RF-4 |
| B | `tests/test_benchmark_v001.py` | el test del motivo nuevo, con dientes | RF-4 |
| B | `poc/freeze/build.py` | la lista de exclusiones de `build()` | RF-5 |
| B | `.github/workflows/platform.yml` | el paso que lista las carpetas más grandes de los congelados | RF-5 |
| C | `spec/completed/010-…`, `017-…`, `031-…`, `032-…/spec.md` | los criterios, con su evidencia | — |
| C | `ogr_fem2d/gui/help/topic_data.py`, `gui/i18n/es_help_topics.py` | la línea de E0 en el tema elástico | RF-8 |
| C | `docs/motor/reduccion.md` | los estudios con guiones: la memoria de la LU y el pool desde la entrada estándar | — |
| C | `spec/features/039-…/comprobaciones/estado_fichas.md` | la tabla de las fichas, para su OK | — |
| C | fuera del repositorio: `Casos_por_problema/00_INDICE.md` y las fichas | el estado, con su OK | — |
| D | `ogr_fem2d/model/variations.py` | el E mínimo por material y su punto | RF-6, RF-7 |
| D | `ogr_fem2d/model/translate.py` (`deciding_values`), `model/report_messages.py` | la línea del E mínimo | RF-6 |
| D | la función de reglas de la 038 (REP-04), `api/ops/project.py` | el aviso, que no bloquea | RF-7 |
| D | `gui/` (la ventana del cálculo) y `gui/i18n/` | el aviso antes de calcular, con su traducción | RF-7 |

## Formulación

Solo hay una cuenta, la del aviso de D14, y **no tiene fuente**: se mide.

    r = E_min / (α · h)

- E_min es el menor E de los puntos de integración del material, el mismo valor que hoy usa `point_values`.
- α es la tasa por metro de esa variación (`Variation.rate`).
- h es el tamaño del elemento de ese punto: la raíz de su área.
- Si r < r₀, se avisa. **r₀ lo fija T1**.

Con α ≤ 0 (E que no crece hacia abajo) no se calcula r. Basta con el mínimo de RF-6, y E ≤ 0 ya es un error.

Los datos que motivan la medida son los del caso 052 (020, D18): con E0 → 0 la capa da un término en ln(1/E0)
(`gibson.py`), y una malla solo ve hasta su primer punto de integración.

## Decisiones de diseño

- **`SERIAL_LANE` por archivo** (D3, D4): el runner del núcleo no lo admite por test, y no se le pide. Partir un
  archivo es la alternativa si el tramo en serie pesa demasiado.
- **D5 sin ganchos de prueba en el programa**: el test se arregla con un modelo más lento y una cancelación, sin
  añadir al trabajador una espera solo para tests.
- **D8 sin dependencias**: los hilos se leen del entorno en el momento en que importa (antes de NumPy). Un BLAS que
  no lea esas variables no lo veríamos, pero la cuota de CPU ya lo caza.
- **D14, el aviso en la función de reglas de la 038**: así la validación y el cálculo dicen lo mismo, que es lo que
  pide REP-04. Si esa función no tiene todavía nivel de aviso, se le añade aquí, sin cambiar sus rechazos.

## Estrategia de pruebas

- A: la suite entera con `--jobs 8` **dos veces seguidas** sin fallos de reloj, y una en serie.
- B: el test del benchmark (motivo nuevo con NumPy cargado; ninguno como guion). El congelado, en la CI.
- C: los tests de la ayuda que ya hay (cada tema traducido, cada caso nombrado existe).
- D:
  - la línea del E mínimo con el caso 052, con el valor que da la ley en el punto;
  - el aviso con 0.0001 kPa y sin él con 29.9 kPa (regla 7);
  - que la validación y el arranque den el mismo aviso;
  - que el aviso no impida calcular.

## Riesgos

- **El umbral de D14 puede no separar bien** los modelos que oscilan de los que no. Si T1 no da una frontera clara,
  se para y se propone solo la línea del mínimo (la alternativa de D14).
- **El tramo en serie más largo** puede llevar `--jobs 8` por encima de lo medido (14 min). Se mide y se dice.
- **D10 en la CI**: excluir algo que `casos.py` importe rompe el congelado de la prueba de concepto. La autoprueba
  del congelado lo caza en la propia CI.
- **D6**: si la CI sigue en rojo por otra cosa, la entrada no se cierra aquí; se reporta.
- **D13**: el estado de 62 fichas es un juicio. Si el registro de la versión no tiene un caso (el banco sin correr,
  032-07), la ficha queda EN CURSO y se dice.
