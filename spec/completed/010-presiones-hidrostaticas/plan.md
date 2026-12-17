# Plan de implementación — Spec 010, presiones intersticiales hidrostáticas

> **Aprobado por la propietaria (2026-12-06)**, con D1–D17 de `spec.md`.
> Cuatro partes (D17), **todas en `main`**: la presión entra como una fuerza que se monta en Python y
> no toca `rust/` (D1).
> - **A, v0.0.31**: el agua en el motor.
> - **B, v0.0.32**: el modelo, el preproceso con el núcleo, `TI-GRAV`, el archivo, las operaciones,
>   el `.h5` y el informe.
> - **C, v0.0.33**: la interfaz.
> - **D, v0.0.34**: los casos medidos y el cierre.
>
> Después, la robustez de la 011 con ψ < φ (decisión de la propietaria del 2026-12-06). Si una tarea
> acaba necesitando cambiar Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).

## Enfoque

0. **T0 y T0b, antes de programar.**
   - El OK de D1–D17, la petición a OGR-Core (`pedido_ogr_core_agua.md`) y el plan de desarrollo al
     día, en un commit propio.
   - **Los casos 022 y 023 escritos antes de medir** (`caso.md` y `esperado.json`, la malla a
     `null`, en `PENDING`), en otro commit propio. No necesitan código.
1. **Parte A, v0.0.31: el agua en el motor.** El motor recibe por fase, si los hay, una presión y un
   peso específico por punto de integración. Monta con ellos la fuerza de la presión y la de masa, y
   guarda y entrega tensiones efectivas (D1, D5). Con todo a None, ningún número cambia: es lo
   primero que se prueba. Después, las identidades del motor sobre modelos discretos, con p dada a
   mano. **La parte A no necesita el núcleo.**
2. **Parte B, v0.0.32: el modelo y el preproceso.**
   - Primero la fijación del núcleo con la capa del agua (T4). **Si no ha llegado, la parte B se para
     y se dice.**
   - Después:
     - las superficies, el agua de cada material y de cada fase, γw y la rejilla en el modelo
       (formato 5);
     - el preproceso que da p, el peso por punto y el embalse;
     - `TI-GRAV` y el agua en el campo de estratos;
     - las operaciones;
     - la apertura de Slip2D;
     - el `.h5`, el catálogo y el informe.
3. **Parte C, v0.0.33: la interfaz.**
   - El menú *Agua*, con sus diálogos: superficies, propiedades hidráulicas por material y por fase,
     ajustes y rejilla.
   - El dibujo del agua y del embalse.
   - La interpretación con σ, σ′ y u.
   - La lista por componente de `spec/constitution/guia-de-interfaz.md`.
4. **Parte D, v0.0.34: los casos y el cierre.**
   - Los estudios de malla, los casos en el banco y OGR Slip2D al lado.
   - Las medidas sin criterio: la curva del ej. 5 de G&L y SLP-14.
   - Las fichas, el plan de desarrollo y la hoja de ruta.

## Formulación

Z&T es Zienkiewicz y Taylor (2000), vol. 1; D&S, Davis y Selvadurai (2002); G&L, Griffiths y Lane
(1999); DWB, Duncan, Wright y Brandon (2014); JCZ, Jaeger, Cook y Zimmerman (2007). Las páginas son
las del libro.

**Tensión efectiva** (D1). Z&T, ec. (4.44), pág. 103, con tracción positiva: σ′ = σ + m p. D&S,
ec. (1.25), pág. 21, con compresión positiva: σ′ = σ − u I. Dentro del motor, con tracción positiva y
p = u ≥ 0 en compresión:

    σ = σ′ − p m,   m = (1, 1, 1, 0) para (σxx, σyy, σzz, τxy)

La componente fuera del plano lleva p porque la presión es isótropa (D&S, ec. 1.25). En deformación
plana σzz no trabaja, y en axisimetría es la circunferencial.

**Equilibrio** (Z&T, ecs. 4.45–4.46, págs. 104–106). La ley trabaja en efectivas. La ecuación de
equilibrio, en totales, f_int(σ) = f_ext, queda así:

    f_int(σ′) = f_ext + f_int(p m)

Aquí f_int(s) = Σ Bᵀ s w es la rutina de fuerzas internas de la referencia (`solver.internal_forces`,
con la componente N/r en axisimetría). **f_int(p m) es ∫ Bᵀ m p dV** (Z&T, ec. 4.46). Se calcula una
vez por fase, en Python y con la referencia, para las dos variantes: así ese término es el mismo bit
a bit en las dos. Es parte de la carga total de la fase (spec 001, D2): un cambio de p entre fases es
carga de la fase.

**El estado inicial** (corregido por la propietaria el 2026-12-06, en la T3). **El motor recibe la
tensión inicial en efectivas y no le suma nada.**

- Con el peso desde cero, σ′₀ = 0, y el esqueleto lleva el peso sumergido (Z&T, ecs. 4.45–4.46).
- El campo de tensión que da el usuario (constante o de estratos) es **total**. **El preproceso** lo
  convierte, en un solo sitio (`model/field.py`), en σ′₀ = σ₀ + p₁ m, con p₁ la presión de la primera
  fase, solo en los materiales que empiezan con campo. La primera fase ve entonces el desequilibrio
  de las totales, f_ext − f_int(σ₀), y no se mueve por el agua.
- El campo `TI-GRAV` (D6) se define en efectivas. En los dos campos gravitatorios, K y Kz multiplican
  la vertical efectiva (D&S, ec. 2.29, pág. 38).

*Antes decía que el motor sumaba p₁ m a toda tensión inicial*. Con el peso desde cero, eso dejaba el
esqueleto traccionado (σ′h = +14.3 kPa en la base de la columna de la identidad 1). Se reportó antes de
corregirlo (regla 6).

**El peso por punto** (D5). La fuerza de masa de un elemento se integra con la regla del elemento
(Z&T, ec. 2.13b; `loads.body_forces`). Con un peso por punto, la misma suma lleva el γ de cada punto.
Sin pesos por punto, el camino de hoy, bit a bit.

**La presión en cada punto** (D7, D8, D9 y D10; reglas del núcleo, D2). Con el método del material:

| Método | u en (x, y) | Fuente |
|---|---|---|
| Nivel freático o línea piezométrica | γw · Hu · h, con h la distancia vertical a la superficie y u = 0 si h ≤ 0 | G&L, pág. 397 (Hu = 1) |
| Hu automático | Hu = cos² α, con α la inclinación del tramo de la superficie sobre x | DWB, ec. (7.15), pág. 126 (filtración paralela al talud) |
| Ru | ru · (σv + γw · d), con σv la columna de suelo sobre el punto y d el agua embalsada | Bishop y Morgenstern (1960), a través de DWB, ec. (7.14), pág. 126; el núcleo (D249 de Slip2D) |
| Constante | u₀ (≥ 0) | — |
| Rejilla | γw(H − y), γw·hp o u, interpolado con TPS o IDW, recortado a 0 sobre el nivel freático y en la succión | El núcleo (`WaterPressureGrid`) |

**La columna** (D6, D7): σv(x, y) = Σ γᵢ · espesorᵢ de las bandas de material que corta la vertical
por x entre el punto y el contorno externo, con γsat bajo el nivel freático si el material lo pide.
Lo calcula este programa con sus regiones. Con superficie horizontal, es JCZ, ec. (13.1), pág. 400.
Bajo un talud no tiene fuente (004, D14): se valida con las identidades.

**El embalse** (D4). Sobre cada lado de elemento del contorno externo bajo el nivel freático más alto
sobre x, una carga normal γw (nivel − y) hacia el terreno. Es lineal en el lado, y se integra exacta
en un lado recto (`EdgeLoad`, normal; G&L, pág. 397 y fig. 13).

**La conversión para el usuario** (D12, regla 10), en un único sitio (`model/conventions.py`):
σ = σ′ − p m dentro del motor; fuera, con compresión positiva, σ_user = −σ y σ′_user = −σ′.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/solver.py` (`internal_forces`, `integration_points`) | Σ Bᵀ s w por punto | f_int(p m), sin integral nueva (D1) |
| `engine/reference/loads.py` (`body_forces`, `edge_forces`) | La fuerza de masa con la regla del elemento; la carga de lado normal | El peso por punto (D5); el embalse (D4) |
| `engine/analysis.py` (`stage_load`, `stage_from`), `engine/strength_reduction.py` | La carga total de la fase; la prueba del SSR desde el estado guardado | La presión como carga; presiones fijas en el SSR (D13) |
| `engine/initial_stress.py`, `model/field.py`, `model/conventions.py` | El campo de estratos, el cambio de signo | `TI-GRAV` y K en efectivas (D6) |
| `ogr_core.hydraulic.WaterPressureGrid`, `ogr_core.interpolation`, `interp_y_on_polyline`, `parse_grid_csv_text` | La rejilla y sus interpoladores; la interpolación en una polilínea; la lectura de una rejilla de texto | D9 |
| La capa sin proyecto que se pide a OGR-Core | Las reglas de u, del embalse y del peso saturado | D2, D4, D5, D7, D8, D10, D11 |
| `model/model.py` (`SsrArea`), `model/edit.py`, `model/ogr_file.py`, `api/ops/*` | Polígonos fuera de la malla; ediciones puras; archivo; operaciones | `WaterSurface` y el agua (D3) |
| `model/import_slip2d.py` | La apertura de un `.ogr` | Traer el agua (D3, D11) |
| `results/store.py`, `results/quantities.py`, `report/info.py`, `model/translate.py` (`deciding_values`) | El `.h5` por fases con grupos opcionales; el catálogo; lo que decide el resultado | D12 |
| `gui/canvas`, la herramienta de las áreas del SSR (`test_gui_ssr_areas_v0028`) | Dibujar polilíneas fuera de la malla | Las superficies de agua |
| `tests/_cases_model.py` (`model_slope`, `ssr_model`, `ssr_path`), `validacion/banco.py` (`run_ssr_case`, «F_slip2d»), `spec/completed/009-…/comprobaciones/estudio_malla.py` y `estudio_variantes.py` | Los taludes del 019 y del 021; el banco; los estudios | Los casos 022 y 023 y las medidas sin criterio |
| Los casos 004 y 005 de OGR Slip2D (`modelo.ogr`), su línea de órdenes | Arai y Tagyo ej. 1 y ej. 3 | El caso 023 y su comparación |

## Archivos que se tocan

**Parte A (v0.0.31)**

| Archivo | Qué | RF / D |
|---|---|---|
| `engine/model.py`, `docs/motor/entrada.md` | `Stage.pore_pressures` (una p por punto, o None) y `Stage.unit_weights` (un γ por punto, o None); reglas `pore_pressures` y `unit_weights` (número, finitos, γ ≥ 0) | RF-9, D1, D5 |
| `engine/analysis.py` | `stage_load` con f_int(p m) y el peso por punto; las tensiones iniciales, efectivas, sin sumarles nada; `StageOutcome.pore_pressures` | D1, D5 |
| `engine/reference/loads.py` | La fuerza de masa con un γ por punto de la regla | D5 |
| `engine/strength_reduction.py` | Nada, salvo que una prueba lo pida (D13); se comprueba | D13 |
| `docs/motor/agua.md` (nuevo) | La formulación de arriba, con sus fuentes | D1 |
| `tests/test_water_engine_v0031.py`, `tests/test_water_identities_v0031.py` (nuevos) | Entrada, bit a bit sin agua, identidades 1 a 4, 8 y 9 | D16 |

**Parte B (v0.0.32)**

| Archivo | Qué | RF / D |
|---|---|---|
| `pyproject.toml` y el `.venv` | La fijación del núcleo con la capa del agua (T4) | D2 |
| `model/model.py`, `gui/problems.py` | `WaterSurface` (id, clase, vértices); en `Material`: `pore_pressure`, `water_surface`, `hu`, `auto_hu`, `ru`, `constant_u`, `use_grid`, `sat_unit_weight`, `use_sat_unit_weight`, `k`, `kz`; el agua por fase (la superficie de cada material en cada fase); `WaterSettings` (γw); `WaterGrid` (puntos, tipo, interpolador); `GravityField` con la superficie real; reglas nuevas (`water_surface`, `water`, `grid`) | D3, D5, D6, D10, D11 |
| `model/ogr_file.py`, `docs/modelo/formato.md` | Versión 5, que lee la 4 (sin agua); el texto viejo de `TI-GRAV` | D3 |
| `model/edit.py`, `model/fingerprint.py` | Ediciones puras; la huella con el agua (γw y todo lo que cambia u) | D3 |
| `model/water.py` (nuevo) | El preproceso: p por punto y fase con la capa del núcleo, la columna, el peso por punto, el embalse por lados, la negativa con su motivo (D11), los cortes de succión contados (D10) | D2, D4, D5, D7–D11 |
| `model/field.py`, `engine/initial_stress.py`, `model/conventions.py` | `TI-GRAV` (D6) y el campo de estratos con agua, K en efectivas; **el campo total del usuario, a efectivas** (σ₀ + p₁ m, solo en los materiales que empiezan con campo) | D6 |
| `model/translate.py`, `model/report_messages.py` | `to_engine` con p, pesos y embalse; `deciding_values` del agua | RF-8, D12, regla 12 |
| `model/import_slip2d.py`, `model/import_messages.py` | Traer las superficies, las propiedades hidráulicas y la rejilla; lo que no se trae; la superficie resuelta, explícita; `allow_suction` rechazado; el texto viejo de `TI-GRAV` | D3, D10, D11 |
| `api/ops/model.py`, `api/ops/analysis.py`, `api/registry.py`, `docs/operaciones/catalogo.md` | `water_surface_set`, `water_surface_delete`, `hydraulic_set` (material, con su superficie por fase), `water_settings`, `water_grid_set`, `water_grid_delete`; `material_set` con γsat, K y Kz; `field_set` con la superficie real | D3, D6 |
| `results/store.py`, `docs/resultados/formato.md`, `results/quantities.py`, `results/queries.py`, `report/info.py` | `pore_pressure` por fase en el `.h5` (opcional); u y las efectivas en el catálogo; el informe | D12 |
| `tests/test_water_model_v0032.py`, `test_water_pressure_v0032.py`, `test_water_field_v0032.py`, `test_water_ops_v0032.py`, `test_water_import_v0032.py`, `test_water_results_v0032.py` (nuevos) | Lo de cada fila | — |

**Parte C (v0.0.33)**

| Archivo | Qué | RF / D |
|---|---|---|
| `gui/menus.py`, `gui/inventory.py` | El menú *Agua* de verdad: añadir nivel freático o línea piezométrica, editar, borrar, propiedades hidráulicas, ajustes del agua, rejilla | regla 3 |
| `gui/dialogs/hydraulic.py`, `water_settings.py`, `water_grid.py` (nuevos); `materials.py`, `field_stress.py` | Los diálogos (con el agua de cada fase, como P07); γsat, K y Kz en el de materiales; la superficie real en el de la tensión de campo | D3, D5, D6 |
| `gui/canvas` | Dibujar y editar superficies (como las áreas del SSR), su símbolo y su número; el embalse | D3, D4 |
| `gui/interpret`, `gui/i18n/es_*.py` | σ, σ′ y u en la interpretación; las traducciones | D12, regla 2 |
| `tests/test_gui_water_v0033.py` y siguientes (nuevos) | Censos, diálogos, dibujo, interpretación | — |

**Parte D (v0.0.34)**

| Archivo | Qué |
|---|---|
| `validacion/casos/022-talud-sumergido-ssr/`, `023-arai-tagyo-ej3-ssr/` | `caso.md`, `esperado.json` (T0b) y sus modelos y estudios |
| `tests/_cases_model.py`, `validacion/banco.py` | Los modelos con agua; el banco con ellos |
| `spec/completed/010-…/comprobaciones/` | Los estudios de malla y las medidas sin criterio |
| `tests/test_cases_022_023_v0034.py` (nuevo) | Como `test_cases_018_021_v0030` |

## Casos (D15)

| Caso | Datos (de la fuente) | Lo que decide este programa | Malla |
|---|---|---|---|
| **022**, SLP-35, talud sumergido | DWB, fig. 6.28 y tabla 6.4, págs. 109–110: 2.5:1, H = 30 ft, c′ = 100 psf, φ′ = 20°, γ = 128 pcf; agua 30 ft (variante a) y 60 ft (b) sobre la coronación; **Spencer 1.60** en las dos. γw = 62.4 pcf, el de los ejemplos del libro (pág. 155) | En SI, con conversión exacta: 1 ft = 0.3048 m; 1 psf = 0.04788026 kPa; 1 pcf = 0.15708746 kN/m³. **ψ = φ**. Cimiento de 15 ft bajo el pie y plataformas de la ficha (0–30 ft y 105–140 ft), con la sensibilidad de un cimiento más hondo medida. E = 1e5 kPa y ν = 0.3 (G&L, pág. 390); lados restringidos en x y base fija, como el 019. El peso desde cero en la fase del SSR, γ = 128 pcf como γ total en todo el talud | Uniforme, A con H/5, H/10 y H/20 y B intercalada; la más fina de A |
| **023**, SLP-12, Arai y Tagyo ej. 3 | El `modelo.ogr` del caso 005 de Slip2D: el talud del 021 con el nivel freático (0, 15)–(18, 15)–(30, 23)–(48, 29)–(66, 32); c′ = 41.65 kPa, φ′ = 15°, γ = 18.82 kN/m³; **Bishop 1.138** publicado | **ψ = φ**; γw = 9.81 (el defecto, como Slip2D); un solo γ; el resto, como el 021 | Como el 021 |

Tolerancias, escritas en cada `caso.md` antes de medir:

- **022, el 3 %** en el intervalo entero, como 018 y 019, y **las dos variantes con el mismo
  intervalo**;
- **023, el 5.5 %**: el 2.5 % del caso 005 de Slip2D más el 3 %.

Los dos con la tolerancia de búsqueda 0.002 y la razón `found`. Al lado, sin criterio:

- el F de Slip2D en el mismo modelo («F_slip2d», con su versión y su commit);
- en el 023, el cociente F_023 / F_021 frente a 1.138 / 1.451.

## Anomalías que se vigilan (regla 6)

- Que un modelo sin agua cambie un solo bit con el código nuevo: no debe.
- Que las identidades exactas (1 a 4) se separen más que el redondeo: con p lineal y el T6 la
  integral es exacta. Si no lo son, se busca por qué antes de seguir. Un nivel que corta elementos
  rompe la exactitud: las identidades ponen el nivel en lados de elemento.
- Que el peso como tensión inicial y el peso desde cero den F distintos en el SSR asociado (G&L,
  pág. 390): se mide en la T7 y se reporta antes de tocar nada.
- Que un punto de integración caiga justo sobre una superficie o en el borde de su x: u = 0, y la
  superficie lo cubre (cerrado en los dos extremos, como `interp_y_on_polyline`).
- Que el embalse aparezca por redondeo donde el nivel va por la superficie (SLP-12, de (18, 15) a
  (30, 23)): se mide la profundidad y se trata como cero solo si es redondeo, dicho.
- Que la capa del núcleo dé otro número que `pore_pressure_at` en un proyecto de Slip2D con la misma
  geometría: es la condición de la petición.
- Que un campo constante sin peso, con agua, mueva el modelo en la primera fase: no debe (el estado
  inicial).

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin agua (None), el mismo resultado bit a bit en los casos 005 a 021 por la suite de siempre; p = 0 explícito, igual que None | D1 |
| A | La entrada: número de presiones y pesos, finitos, γ ≥ 0, cada uno con su regla | RF-9 |
| A | **Columna hidrostática** (identidad 1): u exacta, σ′v = σv − u, σ′h = ν/(1 − ν) σ′v con el peso desde cero, reacciones = peso total | D1, D16 |
| A | **Sumergido = seco con γ′** (2), **la altura sobre la coronación** (3), **nivel bajo el modelo = seco bit a bit** (4), en un talud grueso; elástico y SSR asociado | D16 |
| A | El estado inicial: el motor no suma nada a las tensiones iniciales; un campo total convertido por quien llama (σ₀ + p₁ m) da los desplazamientos del seco | D1 |
| A | El SSR con p: la misma tabla con 1 y con W procesos; p no se recalcula en las pruebas (identidad 8); Rust = la referencia (9) | D13, D16 |
| B | La capa del núcleo: cada método, contra la expresión escrita en el test, y contra `pore_pressure_at` en un proyecto de Slip2D | D2, D7, D8 |
| B | Rejilla plana con TPS = nivel freático horizontal (5); línea piezométrica = nivel bajo el terreno, y sobre él sin embalse (6); Ru con estratos horizontales (10) | D4, D9, D7 |
| B | `TI-GRAV`: superficie horizontal, elástico, K = ν/(1 − ν), la primera fase no mueve nada; en el SSR asociado, F con el peso inicial = F desde cero dentro de la tolerancia de la búsqueda (7) | D6 |
| B | Superficie que no cubre: negativa con su motivo; material sin superficie: no válido; succión cortada y contada | D10, D11 |
| B | El archivo: la 4 se lee sin agua; la 5 guarda y lee todo; la huella cambia con cada cosa que cambia u | D3 |
| B | Las operaciones: argumentos, un paso de deshacer, el censo | D3 |
| B | La apertura de Slip2D: el caso 005 se abre con su nivel y da la u de Slip2D | D3, D11 |
| B | El `.h5`: p por fase escrita y leída; un `.h5` de la v0.0.30 se lee con p = 0; σ, σ′ y u en el catálogo y en las consultas | D12 |
| B | **Regla 7**: γw, Hu, Hu automático, γsat, interpolador, ru, u constante, la superficie de cada fase, K y Kz mueven el número | RF-8 |
| C | Censos de traducción y de menús; cada diálogo lee del modelo y aplica por su operación; el dibujo; la interpretación | reglas 2 y 3 |
| D | Los casos 022 y 023 en el banco; en la suite, que el banco los corre y que una malla gruesa da su veredicto | D15 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| La capa del núcleo no llega a tiempo | La parte A no la necesita; la B se para y se dice (D2). No se copia |
| El nivel freático corta elementos: p con un pliegue dentro de un elemento | Es la aproximación por puntos de Z&T (4.46); los casos se miden con su estudio de malla, y las identidades exactas ponen el nivel en lados |
| El SSR frente al equilibrio límite (022, 023) no tiene por qué coincidir | Tolerancias escritas antes de medir; Slip2D al lado |
| El dominio del 022 (el libro no dibuja cimiento) | La sensibilidad medida, como el dominio del 018 |
| Con ψ < φ no hay factor (009, D7) | Los casos son asociados; la 011 va después |
| El coste: un talud de H/20, de 1 a 5 minutos en el banco | Los casos en el banco; la suite con mallas gruesas |
| Un formato nuevo (versión 5) | La 4 se sigue leyendo; los modelos de los casos 005 a 021 se leen y se reescriben en el censo |
