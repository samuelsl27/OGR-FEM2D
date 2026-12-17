# Plan de implementación — Spec 020, complementos del análisis de taludes por SSR

> **Escrito el 2026-12-11** con D1–D22 de `spec.md`. Cuatro partes (D22), **todas en `main`**: no
> se toca `rust/` (la curva potencial vive solo en la referencia, D10; lo que varía por punto llega a
> Rust por la tabla de materiales por punto, D12). Si una tarea acaba necesitando Rust, se para y se
> propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.78**: el motor: el sismo en la carga de la fase; `Material.point_values` y la ley de
>   cada punto en las tres variantes, el SSR y el camino regularizado; la ley de la curva potencial
>   (`engine/reference/power_curve.py`), su reducción y la variante de Rust que la delega; las
>   reglas de la entrada; `docs/motor/`.
> - **B, v0.0.79**: el modelo (kh y kv por fase, la ley `power_curve`, las variaciones, el contorno
>   `tension_crack` y su agua), el archivo 15, la traducción (la zona y su agua, los valores por
>   punto, el sismo), la apertura de Slip2D, las operaciones, el informe.
> - **C, v0.0.80**: la ventana.
> - **D, v0.0.81**: los casos 052 a 056 y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit; los casos 052 a 056 escritos
   antes de medir, con `comprobaciones/gibson.py` (la serie de la capa) y
   `comprobaciones/curva_potencial.py` (el círculo tangente), en otro.
1. **Parte A.** Primero, que un modelo sin sismo, sin valores por punto y sin la curva dé los mismos
   bits (la suite entera). Después cada pieza con su identidad.
2. **Parte B.** Lo que el usuario define y lo que se guarda, sin Qt.
3. **Parte C.** La ventana.
4. **Parte D.** Los casos con su malla y el cierre.

## Formulación

### El sismo (D5–D7)

Convenio: x a la derecha, y arriba, tracción positiva (regla 10). La fuerza de masa de un punto de
la fase, con γ el peso específico que la fase le da (el del material o `Stage.unit_weights`):

    b = γ (kh, kv − 1)

(antes, (0, −γ)), con `loads.body_forces` / `body_forces_at` sobre los mismos puntos y pesos, en
`analysis.stage_load` y en `analysis.excavation_force` (la fase de los datos). Con kh = kv = 0, los
mismos números, bit a bit (b = (0, −γ) sin sumar nada: se calcula igual que hoy). Hoek (2023), PDF
214: la fuerza αW hacia fuera del talud; aquí con su signo en los ejes.

### Los valores por punto (D12–D14)

`engine.model.Material.point_values: tuple[tuple[str, tuple[float | None, ...]], ...]`: para cada
parámetro que varía (`young`, `cohesion`, `tension`, `residual_tension`, `d`), un valor por punto de
integración del modelo (n_points, en el orden de `initial_stresses`); `None` en un punto, el del
material. La ley del punto g de un elemento con ese material:

    law_at(material, g) = material.law.replace(**{name: values[g] for name, values in point_values
                                                   if values[g] is not None})

- `solver.Model.point_laws` (una ley por punto, o None): `solver.geometry` toma de ella las filas;
  lo demás que lee la ley de un elemento (la anchura del estado, la caída frágil) es igual en todos
  los puntos de un material (el mismo tipo de ley).
- `analysis`: la ley de cada punto con el material de la fase (`material_of`).
- `strength_reduction.trial_model`: la ley de cada punto reducida, `reduced(law_at(g), F)`, y sus
  valores de vuelta en `point_values` (exacto para cualquier regla de reducción).
- El camino regularizado: la viscosidad de la fila de cada punto.
- La consolidación con E variable: se niega (D14).
- Validación: los nombres, de la ley; la longitud, n_points; la ley de cada punto usado, válida con
  las reglas de su material (D13: E > 0, c ≥ 0, σt < c cot φ…), con el punto en el mensaje.

### La curva potencial (D8–D11)

Compresión positiva en la envolvente: τ = T(σn) = a (σn + d)^b, σn ≥ −d, a > 0, 1/2 < b ≤ 1, d ≥ 0.
Con x = σn + d > 0, T = a x^b, T′ = a b x^(b−1), T″ = a b (b − 1) x^(b−2).

**El criterio de Mohr** (JCZ §4.6, ec. 4.25): el círculo de σ1 y σ3 tangente a la envolvente. Con
tracción positiva, σ1 ≥ σ2 ≥ σ3, centro s = −(σ1 + σ3)/2 y radio R = (σ1 − σ3)/2 (compresión
positiva en el plano de Mohr):

- el punto de tangencia: s = x − d + T T′ = x − d + a² b x^(2b−1), creciente en x si b ≥ 1/2
  (ds/dx = 1 + a² b (2b − 1) x^(2b−2) > 0): una sola raíz, por Newton con horquilla;
- la distancia del centro a la envolvente: D(s) = T √(1 + T′²);
- **F = R − D(s)** para s > −d; para s ≤ −d, **F = σ1 − d** (el círculo pasa del vértice);
  continua y con gradiente continuo en s = −d (D → 0 y φi → 90° si b < 1);
- ∂F/∂σ1 = (1 + sen φi)/2, ∂F/∂σ3 = −(1 − sen φi)/2, con tan φi = T′ (D′(s) = sen φi):
  localmente, el Mohr-Coulomb de la tangente (Hoek 2023, PDF 214);
- dφi/ds = T″ / ((1 + T′²) ds/dx).

**El potencial** (D9): la dirección de Mohr-Coulomb con ψi = r φi,
b = ((1 + sen ψi)/2, 0, −(1 − sen ψi)/2) en el plano; sus derivadas por la cadena
(db/dψ · r · dφi/ds · ∂s/∂σ).

**Los retornos** (como `hoek_brown.py`, Clausen 2007 §6.3–6.4, con F y b de aquí): el plano
(σ1, σ2, σ3, Δλ), las aristas l1 (σ1 = σ2) y l2 (σ2 = σ3) con la regla de Koiter (las dos
superficies vecinas, (σ2, σ3) y (σ1, σ2)), por Newton en todas sus incógnitas; el vértice
σ = (d, d, d) cuando el corrector cae en el cono de las tres direcciones del vértice (λ ≥ 0, un
sistema 3 × 3; con r = 0 el cono no tiene volumen y el retorno al vértice se niega). La tangente
consistente, del teorema de la función implícita sobre el mismo sistema; el ensamblaje y el término
de giro, los de `hoek_brown._tangent`. **Con b = 1 es Mohr-Coulomb** con φ = arctan a, c = a d,
ψ = r φ y sin corte: la identidad de la regla 8.

**El SSR** (D11): a/F; b, d y r iguales.

**La variante de Rust** (D10): `compiled.RustVariant.prepare`, si la tabla tiene filas KIND 4,
devuelve la preparación de la referencia, y el resultado de la fase lo dice
(`StageOutcome.notes["reference_law"]`).

### La grieta (D2–D4; parte B)

- El contorno `tension_crack`: abierto, x estrictamente monótona, parte las regiones (como un
  contorno de material, `regions.py` ya parte con todo lo que no es junta).
- La zona de la fase k: los elementos activos cuyo centroide está por encima de una grieta, dentro de
  su tramo de x (por la interpolación lineal de la polilínea).
- En la zona: `tension` = 0 y `residual_tension` = 0 en Mohr-Coulomb (salvo donde c = 0: el vértice
  ya da tracción nula y la regla de la 008, σt < c cot φ, lo pide), `d` = 0 en la curva, por punto;
  otra ley, problema `crack_law`.
- El agua: yw(x) = `TensionCrackProperties.water_level_at(x, techo, fondo)`, techo = el terreno de
  la fase (`water._Mesh.ground`), fondo = la grieta en x; p = γw (yw − y)⁺; la presión del punto, la
  mayor de la suya y esta. Un modelo con agua solo en la grieta tiene agua (`water.has_water`).

### Las variaciones (D13; parte B)

`Variation(parameter, reference, datum, rate, cutoff)`: valor(z) = `cohesion_at(z)` del núcleo con
c_ref = el del material, Δ = rate, corte = cutoff. z: con `datum`, y_datum − y; con `layer_top`,
la cima de la región del punto en su vertical (la intersección de la vertical con el polígono de la
región, el tramo que contiene el punto, su extremo superior). Se evalúa en cada punto de integración
(`integration_point_coordinates`). E ≤ 0 o c < 0 en un punto: `ModelError` con el punto.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/loads.py` (`body_forces`, `body_forces_at`) | La fuerza de masa | D5 |
| `engine/interface.py` (la tabla por punto) | Las leyes por punto en Rust | D12 |
| `engine/reference/hoek_brown.py` (`_solve`, `_tangent`, el esquema de los retornos) | La curva | D8 |
| `engine/reference/reduction.py` | La reducción | D11 |
| `ogr_core.geometry.tension_crack` (`water_level_at`) | El agua de la grieta | D3 |
| `ogr_core.materials.builtin_models` (`cohesion_at`, los modelos al abrir) | La variación y la apertura | D13, D20 |
| `model/water.py` (`_Mesh.ground`, `stage_water`) | El terreno y las presiones | D3 |
| `engine/initial_stress.py` (`integration_point_coordinates`) | Los puntos | D12, D13 |

## Archivos que se tocan

**Parte A (v0.0.78)**

| Archivo | Qué | D |
|---|---|---|
| `engine/reference/power_curve.py` (nuevo) | La ley | D8, D9 |
| `engine/reference/solver.py` | `LAWS`; `Model.point_laws`; `geometry` | D10, D12 |
| `engine/reference/reduction.py` | La curva | D11 |
| `engine/interface.py`, `engine/compiled.py` | KIND 4; la delegación | D10 |
| `engine/model.py` | `Stage.seismic`; `Material.point_values`; `law_at`; reglas | D5, D12, D13 |
| `engine/analysis.py`, `engine/strength_reduction.py` | El sismo; las leyes por punto | D5–D7, D12, D14 |
| `docs/motor/entrada.md`, `docs/motor/leyes.md`, `docs/motor/reduccion.md` | Lo nuevo | — |
| `tests/test_ssr_complements_engine_v0078.py` (nuevo) | Identidades, regla 7, regla 8 | D18 |

**Parte B (v0.0.79)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py` | `Stage.kh`, `kv`; la ley `power_curve`; `Variation`; `TENSION_CRACK`; `TensionCrack`; reglas | D2–D5, D13, D16 |
| `model/cracks.py` (nuevo) | La zona y su agua | D2–D4 |
| `model/variations.py` (nuevo) | Los valores por punto | D13 |
| `model/translate.py`, `model/water.py` | Los valores por punto, el sismo, el agua de la grieta, `*_values` | D3, D5, D15 |
| `model/ogr_file.py`, `docs/modelo/formato.md`, `model/fingerprint.py`, `model/edit.py` | Versión 15; huella; ediciones | D16 |
| `model/import_slip2d.py`, `model/import_messages.py` | La apertura | D20 |
| `api/ops/*.py`, `docs/operaciones/catalogo.md` | Los argumentos nuevos | D16 |
| `report/info.py`, `model/report_messages.py` | El informe | D15 |
| `tests/test_ssr_complements_model_v0079.py` (nuevo) | Modelo, archivo, traducción, apertura | — |

**Parte C (v0.0.80)**: los diálogos del material y de las fases; el contorno de grieta y su agua; la
flecha del sismo; `gui/i18n/es_*.py`; `tests/test_gui_ssr_complements_v0080.py`.

**Parte D (v0.0.81)**: `validacion/casos/052-…` a `056-…`; `tests/_cases_020.py`;
`spec/completed/020-…/comprobaciones/`; `tests/test_cases_052_056_v0081.py`.

## Casos (D18)

| Caso | Datos | Lo que decide este programa |
|---|---|---|
| **052**, STR-25 | 7 × 4 m, carga de 10 kPa en 1 m, E = E0 + 299 z, ν = 0.495 | La referencia, la serie de la capa (`gibson.py`); el lado izquierdo, eje de simetría; laterales con rodillos y fondo fijo; **E0 = 29.9 kPa** (T0b: con la ficha, ln(1/E0)); la malla, por su estudio |
| **053**, SLP-101 | (−50,0)-(0,0)-(75,25)-(150,25)-(150,−25)-(−50,−25); c′ 25, φ′ 30, γ 20 | kh hacia fuera del talud (−x); dos variantes: seco con kh = 0.432 y ru = 0.5 con kh = 0.132; ψ y E por la 009 |
| **054**, SLP-46 | (0,0)-(0,20)-(40,20)-(90,40)-(140,40)-(140,0) ft; terraplén 0/35°/125 pcf; arcilla cu = 300 + cz z, γ 100 | z desde la cima de la arcilla (y = 20); cuatro variantes, cz = 0, 5, 10 y 15 psf/ft; unidades coherentes en pies y libras |
| **055**, SLP-34/100 y SLP-31/94 | Baker 2003 ej. 3 (a 3.39344, b 0.6, d 0.152; MC c′ 6, φ′ 32) y ej. 1 (a 1.10721, b 0.86, d 0; MC c′ 11.64, φ′ 24.7); γ 18 | La coronación en 6.434 (T0b: la Parte 4 rotula 6 y dibuja 6.43); asociados (r = 1, ψ = φ); cuatro variantes y los cocientes |
| **056**, SLP-70 | ACADS 1(b): c′ 32, φ′ 10, γ 20; la franja de 4 m llena de agua | Comparación (Giam 1.65), como el caso 020 |

Tolerancias, escritas en cada `caso.md` antes de medir (T0b).

## Anomalías que se vigilan (regla 6)

- La serie de Gibson con E0 → 0 y ν < 1/2: la compresibilidad de la capa más blanda da un término
  logarítmico en el asiento de la superficie (`gibson.py`); el 50 mm de Gibson es el límite ν = 1/2.
- La curva cerca del vértice (φi → 90°): Newton y la tangente.
- La anomalía de Zhang et al. (2022) (el factor mayor con el corte a tracción) frente a lo que dé
  la franja.
- La coronación de los ejemplos de Baker (6 frente a 6.434).
