# Plan de implementación — Spec 008, leyes de la fase 2

> **Aprobado (2026-12-03)**, con D1–D16 de `spec.md`.
> Tres partes (D16): **A, v0.0.18**, el contrato y el Mohr-Coulomb completo; **B, v0.0.19**,
> Drucker-Prager y Hoek-Brown generalizado; **C, v0.0.20**, el modelo, los resultados y la interfaz.
> A y B tocan `rust/`: cada una en su rama corta `dev/…`, con la CI en verde en las tres plataformas
> antes de fusionar. C va en `main`.

## Enfoque

0. **T0, antes de programar.** El OK de D1–D16 y las fuentes de los huecos frágiles: las dos cosas,
   hechas el 2026-12-03 (Park y Kim 2006 y Hoek y Brown 1980, conseguidas por la propietaria).
1. **Parte A, v0.0.18: el contrato y el Mohr-Coulomb completo.**
   - Primero lo que no cambia ningún número: el contrato y el estado en la referencia (D1, D2), con
     el Mohr-Coulomb de hoy pasado al contrato **bit a bit** en los casos 001 a 008; y el hallazgo de
     la 007 (D14), con su test.
   - Después cada capacidad nueva en Python, con su prueba en un punto de Gauss antes de usarla en un
     modelo (regla 8): MC en axisimetría (D12), el corte a tracción de Clausen (D3), el residual (D5).
   - Luego Rust, en la rama: el estado por la frontera y las mismas tres capacidades, con la
     identidad a 1e-10.
   - Por último los casos, **escritos antes de medir** en un commit propio: la zapata c–φ y la
     circular (D13), su estudio de malla, y STR-30 con Park y Kim (2006).
2. **Parte B, v0.0.19: Drucker-Prager y GHB en el motor.** Cada ley en Python con su punto de Gauss,
   después en Rust; DP en la zapata c–φ; STR-03 con Hoek y Brown (1980) y Park y Kim (2006).
3. **Parte C, v0.0.20: el modelo y la interfaz.** El material con su ley en el modelo y en el
   archivo (versión 3), la operación, la importación de Slip2D, el estado y el modo en el `.h5`, el
   factor de resistencia, el diálogo, la interpretación y el cierre. Los casos 009 y 010 ganan su
   `modelo.ogrfem2d`, como el 008.

El bucle sigue en Python (Rust hace el trabajo por punto, una llamada por iteración); el bucle en
Rust es de la 011.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/mohr_coulomb.py`, `rust/src/mohr_coulomb.rs` | El retorno de dSN §8.2 con su tangente y la tolerancia del orden de la 007 (T5a) | El MC del contrato, sin cambiar sus números; la base del de tracción y del de residual |
| `engine/reference/solver.py` | `solve_stage`, `integration_points`, `StateUpdateError`, el criterio de colapso | Pasar el estado por el bucle (D2) |
| `engine/analysis.py` | Las fases en totales; `NoLoadError` → fase no resuelta | El estado de una fase a la siguiente; D14 |
| `tests/_footing.py`, `tests/_strip.py`, `engine/mesh_structured.py` | La zapata rígida y lisa del caso 008 y su malla graduada | Las zapatas c–φ y circular (D13) |
| `tests/_hole.py`, `engine/mesh_radial.py` | El anillo de los casos 001 y 002 | STR-30 y STR-03 |
| `ogr_core.materials.calculate_hoek_brown` (v0.2.13) | mb, s, a desde GSI, mi y D (HCC 2002, ecs. 3–5) | GHB por GSI (D8), sin copiarlo |
| `ogr_core.materials.GeneralizedHoekBrown`, `HoekBrown`, `MohrCoulomb` | Los criterios de Slip2D y sus parámetros | Traer la resistencia al importar (D15) |
| `model/edit.py`, `model/ogr_file.py`, `api/ops/model.py` (`material_set`) | La edición pura, el archivo, la operación | El material con su ley (D15) |
| `results/store.py`, `results/quantities.py`, `gui/interpret/` | El `.h5`, el catálogo, el dibujo | El modo y el factor de resistencia (D10, D11) |

## Archivos que se tocan

**Parte A (v0.0.18), rama `dev/leyes-plasticas`**

| Archivo | Qué | RF / D |
|---|---|---|
| `engine/reference/laws.py` (nuevo) | El contrato: `Law` (protocolo), `n_state`, `update(stress, state, strain, tangent)`, `replace`, los códigos de modo | RF-8, RF-9, D1 |
| `engine/reference/mohr_coulomb.py` | Al contrato; cuatro componentes (axisimetría); el corte a tracción de Clausen §5.5; el residual | RF-1, RF-10, D3, D5, D12 |
| `engine/interface.py`, `engine/compiled.py` | `update(start, state, du)` e `integrate(start, state, strains)` con el estado y el modo; la tabla de materiales de ancho fijo | D2 |
| `engine/reference/solver.py` | El estado del principio del escalón y su confirmación al converger; `StageResult.state` y `mode` | D2 |
| `engine/analysis.py` | El estado de fase en fase; «no cambia nada» por los datos (D14); `StageOutcome.state` y `mode` | RF-12, D14 |
| `engine/model.py` | `Material.law` con el MC nuevo; la validación de sus parámetros (RF-7); MC en axisimetría | RF-7, RF-10 |
| `rust/src/lib.rs`, `rust/src/mohr_coulomb.rs`, `rust/src/rankine.rs` (nuevo) | El estado por la frontera; axisimetría; tracción; residual | RF-5, D2 |
| `validacion/casos/009-prandtl-zapata-c-phi/`, `010-zapata-circular-cox/` (nuevos) | `caso.md`, `esperado.json`, con la tolerancia y el estudio de malla antes de medir | D13 |
| `validacion/casos/011-hueco-mohr-coulomb-fragil/` (nuevo) | STR-30 con parámetros propios, frente a Park y Kim (2006) | D5, D13 |
| `tests/test_law_contract_v0018.py`, `test_mc_tension_v0018.py`, `test_mc_residual_v0018.py`, `test_mc_axisymmetric_v0018.py`, `test_case009_*`, `test_case010_*` (nuevos) | Puntos de Gauss, identidades, casos | RF-5, RF-11 |
| `docs/motor/leyes.md` (nuevo), `docs/motor/entrada.md` | El contrato, cada ley con su fuente, su convenio y su estado | D1, RF-9 |

**Parte B (v0.0.19), rama `dev/leyes-dp-ghb`**

| Archivo | Qué | RF / D |
|---|---|---|
| `engine/reference/drucker_prager.py` (nuevo) | dSN §8.3 (SUDP, CTDP) con los tres ajustes de §6.4.4 | RF-2, D7 |
| `engine/reference/hoek_brown.py` (nuevo) | Clausen cap. 6 y apéndice E: superficie, arista, vértice, tangente, potencial (6.13), residual | RF-3, D8 |
| `rust/src/drucker_prager.rs`, `rust/src/hoek_brown.rs` (nuevos), `rust/src/lib.rs` | Lo mismo en Rust | RF-5 |
| `engine/model.py`, `engine/interface.py` | Las dos leyes en la tabla y en la validación | RF-7 |
| `validacion/casos/009-…/esperado.json` | La variante DP (escrita en la parte A, antes de medir) | D13 |
| `validacion/casos/012-hueco-hoek-brown-fragil/` (nuevo) | STR-03, frente a Hoek y Brown (1980) y Park y Kim (2006) | D13 |
| `tests/test_drucker_prager_v0019.py`, `test_hoek_brown_v0019.py` (nuevos) | Puntos de Gauss, ajustes, identidades | RF-5, RF-11 |

**Parte C (v0.0.20), `main`**

| Archivo | Qué | RF / D |
|---|---|---|
| `model/model.py`, `model/ogr_file.py`, `docs/modelo/formato.md` | La ley y sus parámetros en `Material`; versión 3, que lee la 1 y la 2 | RF-14, D15 |
| `model/edit.py`, `model/translate.py`, `model/report_messages.py` | La edición; grados a radianes y GSI a mb, s, a en un único sitio; `deciding_values` (tracción, ajuste DP, residual, aviso de ψ < φ) | RF-11, RF-13, regla 12 |
| `model/import_slip2d.py`, `model/import_messages.py` | La resistencia de Slip2D (MC, HB, GHB) y lo que no se trae | RF-15 |
| `api/ops/model.py`, `docs/operaciones/catalogo.md` | `material_set` con los argumentos de cada ley | RF-14 |
| `results/store.py`, `results/quantities.py`, `results/queries.py` | El estado y el modo por fase; la magnitud «factor de resistencia» y el estado de plastificación | RF-6, RF-16, D10, D11 |
| `report/info.py` | Las leyes, sus opciones y lo que va con el resultado | regla 12 |
| `gui/dialogs/materials.py`, `gui/dialogs/hoek_brown_calculator.py` (nuevo), `gui/interpret/`, `gui/i18n/`, `gui/help/` | El diálogo por ley; la calculadora; las marcas de corte y tracción; los textos | RF-17, reglas 2 y 3 |
| `validacion/casos/008` a `010`: `modelo.ogrfem2d` | Los casos desde el modelo, como los 005 a 007 | RF-14 |

## Decisiones de diseño

- **El contrato (D1).** Una ley es un objeto inmutable con sus parámetros, `n_state` (cuántas
  variables de estado lleva), `update(stress, state, strain_increment, tangent) -> Update` (tensión,
  estado, modo, región, tangente) y `replace(**params)`. La referencia lo implementa en Python puro
  (el oráculo); la tabla de materiales lleva el tipo de ley y sus parámetros en columnas fijas para
  que Rust reciba exactamente los mismos números. Los parámetros llegan al motor en radianes y en
  tracción positiva; los grados y la compresión positiva se quedan en `model/` (regla 10).
- **El estado por el bucle (D2).** `solve_stage` guarda el estado del principio del escalón junto a
  sus tensiones; cada iteración integra desde los dos, y solo el escalón que converge pasa su estado
  al siguiente. Así una iteración o un incremento partido no dejan marcas falsas, y el estado de
  hoy (ninguno) da los mismos números: el MC perfecto tiene `n_state = 0` y el caso 002, bit a bit.
- **El modo (D11).** Bits: 1 corte, 2 tracción, 4 residual. Lo devuelve la ley en cada punto; el
  `.h5` lo guarda por fase como `uint8` (opcional, como los incrementos de la 007: un `.h5` de antes
  se lee como «sin modo»). `plastic` sigue siendo `mode & 3 != 0`.
- **El corte a tracción (D3).** Las nueve regiones de Clausen (tabla 5.4) sobre las principales
  ordenadas, con el retorno de Rankine asociado y el de MC no asociado ya existente; las regiones
  mixtas (línea y vértice MC–Rankine) con sus ecuaciones lineales, como hoy las aristas. Sin límite
  (`T = None`), el código es el de hoy, bit a bit.
- **El residual (D5, como quedó con D5 bis el 2026-12-04).** La ley lee la marca y no la escribe:
  sin marcar, los parámetros de pico (perfectamente plástica); marcada, los residuales, desde la
  tensión del principio del incremento. El solver marca, al converger un incremento, los puntos sin
  marcar que acaban en fluencia, todos a la vez, y resuelve otra vez ese incremento; hasta que ninguno
  fluye. Residual igual a pico da los mismos números que el perfecto. (Como se escribió primero, la
  marca se ponía dentro de la integración del punto: el resultado dependía del camino de las
  iteraciones; changelog v0.0.18, T9.)
- **MC en axisimetría (D12).** La deformación fuera del plano (εθ) entra en el tanteo; σθ es la
  tercera principal, como en SUMC (dSN p. 311, líneas 57 y 65); la tangente es 4 × 4 (la del plano
  ampliada con la fila y la columna de θ, desde las mismas derivadas principales).
- **«No cambia nada» (D14).** `analysis.stages` compara los datos de la fase con los de la anterior
  (activos, restricciones, impuestos, cargas); iguales, la fase no se resuelve (`solved = False`),
  sin llegar a `solve_stage`. El `NoLoadError` por residuo se queda para lo demás.
- **Drucker-Prager (D7).** `DruckerPrager(young, poisson, cohesion, phi, psi, fit)`; η, ξ y η̄ se
  calculan del ajuste (dSN 6.122–6.124 y 6.162–6.166) dentro de la ley, y se devuelven para
  mostrarlos. Retorno y tangente de SUDP y CTDP, con las α y β de SUDP (errata de p. 327).
- **GHB (D8).** `HoekBrown(young, poisson, sigci, mb, s, a, mg, residual)`, con el retorno de Clausen
  en principales (Newton en la superficie y en la arista, como su cap. 6). GSI, mi y D no llegan al
  motor: el modelo guarda los tres y `translate` los convierte con el núcleo.
- **El factor de resistencia (D10).** En `results/quantities.py`, desde las tensiones del usuario y
  los parámetros de la ley del punto (en compresión positiva, convertidos en `model/conventions.py`):
  para MC y DP, cerrado; para GHB, el √J2 de la superficie con la misma p y el mismo θ resuelto con
  Newton. NaN con su motivo en tracción y en hidrostático; la interpretación lo dice como estado.
- **El material en el modelo (D15).** `Material` gana `law` y un bloque de parámetros por ley (un
  dataclass por ley), con los valores por defecto escritos en el archivo (regla 12). Versión 3 del
  formato: la 1 y la 2 se leen como elásticas; la huella incluye la ley y sus parámetros.

## Formulación

| Qué | Fuente | Dónde | Estado |
|---|---|---|---|
| MC en principales, retorno y tangente | dSN §8.2, Boxes 8.4–8.7, SUMC, CTMC | págs. 295–323 (PDF 320–348) | **Leído** (spec 001) |
| MC con la componente fuera del plano (axisimetría) | dSN, SUMC, p. 311 (PDF 336), líneas 57 y 65; §8.4.4 | págs. 311, 350–351 | **Localizado**; se lee al programar (T4) |
| MC en invariantes; ángulo de Lode | dSN ecs. (6.119), (6.97), (6.99) | págs. 161, 166 (PDF 186, 191) | **Localizado** (005, D4) |
| Rankine y Mohr-Coulomb modificado: regiones, retornos, tangente | Clausen (2007), §5.5, ecs. (5.23)–(5.27), fig. 5.9, tabla 5.4, §5.5.2 | págs. 53–58 (PDF 67–72) | **Leído** el criterio (5.23)–(5.25), tracción positiva, σ1 la mayor; las regiones, al programar (T5) |
| DP: superficie, ajustes, potencial | dSN §6.4.4, ecs. (6.120)–(6.124); (6.162)–(6.166); Drucker y Prager (1952), ec. (10) | págs. 166–169, 177 (PDF 191–194, 202); DP 1952, p. 159 | **Localizado**; DP 1952 fuera de `Bibliografia`, OCR malo |
| DP: retorno y tangente | dSN §8.3, ecs. (8.101)–(8.140), Boxes 8.8–8.10, SUDP, CTDP | págs. 324–343 (PDF 349–368) | **Localizado**; erratas: p. 327 (α, β) y Box 8.10 («Box 8.4» por 8.8) |
| GHB: criterio, potencial, retornos, tangente | Clausen (2007), cap. 6, ecs. (6.7)–(6.33), §6.5; apéndice E | págs. 61–84 (PDF 75–98); PDF 199–220 | **Localizado** |
| mb, s, a desde GSI, mi, D; σt | HCC (2002), ecs. (3)–(5) y (7) | PDF 3 (p. 268, deducida) | **Localizado**; en el núcleo (`calculate_hoek_brown`) |
| Zapata corrida c–φ, φ = 20°: Prandtl 14.8 | dSN §8.4.3, ecs. (8.148)–(8.151), figs. 8.25–8.26 | págs. 347–350 (PDF 372–375) | **Leído** (2026-12-03): rígida, lisa, ingrávida, asiento impuesto, MC asociado y ψ = 10°, DP tres conos |
| Zapata circular, axisimetría: Cox et al. 20.1 | dSN §8.4.4, ecs. (8.152)–(8.153), figs. 8.27–8.29 | págs. 350–351 (PDF 375–376) | **Leído** (2026-12-03): diámetro 1 m, rígida y lisa, la misma malla y cargas que la corrida |
| Hueco en MC y en Hoek-Brown frágil-plásticos: tensiones y radio plástico | Park y Kim (2006), §2–3, ecs. (1)–(7) y siguientes (las tensiones, de Brown et al. 1983) | *Int. J. Rock Mech. Min. Sci.* 43, 616–622 | **Conseguido** (2026-12-03); se lee sobre la página en la T9 |
| Hueco en MC y Hoek-Brown frágil-plásticos: desplazamientos | Park y Kim (2006), con tres definiciones de la deformación elástica en la zona plástica; Sharan (2003) para Hoek-Brown | *IJRMMS* 43, 616–622; 40, 817–824 | **Conseguido** (2026-12-03) |
| Zona rota en Hoek-Brown frágil | Hoek y Brown (1980), *Underground Excavations in Rock*, ecs. (93)–(109) | PDF 127–128 (escaneado con OCR) | **Conseguido** (2026-12-03); se lee sobre la página en la T15 |
| GHB con a ≥ 0.5 (perfectamente plástico) | Carranza-Torres (2004) | *IJRMMS* 41 supl. 1, 629–639 | **Conseguido** (2026-12-03): identidad de GHB en un anillo |
| Factor de resistencia | — (definición del programa, D10) | — | Sin fuente; T05 solo para entender |

**Convenio**: el del motor, tracción positiva, en las cuatro leyes; las fuentes ya lo usan (dSN,
Clausen). HCC y las envolventes del núcleo van en compresión positiva: se convierten solo en
`model/` (GSI) y en `model/conventions.py` (el factor de resistencia), cada una con su test de signo.

## Anomalías que se vigilan (regla 6)

- Que el contrato nuevo mueva un número de los casos 001 a 008: no debe (bit a bit).
- Que el T6 se bloquee con φ = 20° asociado (la meseta muy por encima de 14.8 o sin meseta): un
  hallazgo con su medida, no se afloja la tolerancia.
- Que el residual frágil no converja (el salto es un ablandamiento instantáneo): se mide en STR-30 con
  sus escalones y se reporta antes de tocar nada.
- Que la errata de dSN p. 327 o la de p. 349 (exterior/interior) cambie algo: se comprueba en la
  página y en SUDP antes de programar.
- Que la axisimetría pida un vértice que la deformación plana no pide (σθ como principal).
- Que una fase sin cambios, decidida por los datos, deje de resolverse donde hoy se resuelve con
  sentido (una fase que solo cambia los ajustes del cálculo).

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | El contrato: el MC de hoy por el contrato, bit a bit en los casos 001 a 008; el estado del principio del escalón, confirmado solo al converger; la copia con los mismos parámetros, bit a bit | D1, D2 |
| A | MC con tracción: cada región de Clausen contra sus ecuaciones escritas en el test; ensayo de tracción uniforme hasta σ1 = T; con T ≥ c cot φ, bit a bit sin corte; tangente frente a la derivada numérica; Rust | RF-1, D3 |
| A | MC residual: ensayo de corte que salta a residual y se queda; residual igual a pico, bit a bit; ψ > φ_r rechazado; Rust | RF-1, D5, RF-7 |
| A | MC en axisimetría: triaxial de compresión y de extensión en un punto hasta la superficie; tangente 4 × 4; Rust | RF-10, D12 |
| A | Fase sin cambios después de una plástica: no se resuelve; una que cambia una carga, sí | RF-12, D14 |
| A | Zapata c–φ (MC) y circular: la meseta dentro de la tolerancia de antes de medir, el error bajando con la malla | D13 |
| A | STR-30 (si llega la fuente): σr, σθ, ur y radio plástico | D5, D13 |
| B | DP: superficie lisa y vértice contra SUDP; los tres ajustes contra (6.122)–(6.124); DP ajustado = MC en su meridiano; tangente; Rust | RF-2, D7 |
| B | DP en la zapata c–φ con el ajuste en deformación plana; cada ajuste mueve el número | D7, RF-11 |
| B | GHB: superficie, arista y vértice contra Clausen; a = 0.5 y a ≠ 0.5; s = 0; GSI por el núcleo; tangente; Rust | RF-3, D8 |
| B | STR-03 (si llega la fuente) | D13 |
| C | El archivo: la versión 1 y 2 se leen como elásticas; la 3 guarda y lee cada ley; la huella cambia con cada parámetro | RF-14 |
| C | La operación: argumento desconocido o fuera de rango, error con su nombre; un paso de deshacer | RF-14, RF-7 |
| C | La importación: un `.ogr` con MC, GHB y un criterio sin ley aquí | RF-15 |
| C | El factor de resistencia: 1 en la superficie, > 1 dentro, NaN en tracción e hidrostático; signo | D10 |
| C | El modo en el `.h5` y en la interpretación; un `.h5` de la v0.0.17 se sigue leyendo | D11 |
| C | La interfaz: los censos de traducción y de menús; el diálogo lee del modelo y aplica por su operación | RF-17 |

Cada test lleva su cabecera (qué invariante protege) y tiene dientes: una mutación sistemática por
invariante (`{etiqueta: (archivo, texto, sustituto)}`), anotada en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| Las soluciones de los huecos frágiles suponen un medio infinito | El contorno fijo lejos y la identidad del dominio finito (spec 001, D3 bis), con su estudio de dominio |
| El salto a residual hace que Newton no converja | Se mide en STR-30 con los escalones de la 007; si no basta, hallazgo antes de seguir |
| Bloqueo del T6 con φ > 0 asociado | Tres mallas de la zapata c–φ; si no hay meseta en la tolerancia, hallazgo |
| El estado por la frontera encarece la iteración | A/B en el mismo proceso, en los casos 002 y 008, antes de cerrar la parte A |
| La rama de Rust diverge de `main` mientras dura | Partes cortas; la parte C en `main` solo después de fusionar A y B |
| El tiempo de la suite con los casos nuevos | Mallas del estudio, no las finas, en la suite; el estudio, en `comprobaciones/` |
