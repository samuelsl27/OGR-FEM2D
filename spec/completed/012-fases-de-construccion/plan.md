# Plan de implementación — Spec 012, fases de construcción completas

> **Aprobado por la propietaria (2026-12-07)**, con D1–D13 de `spec.md`.
> Cuatro partes (D13), **todas en `main`**: nada de esto toca `rust/` (D9). Si una tarea acaba
> necesitándolo, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.40**: el motor (relleno, reactivación, material por fase, relajación, piezas sin
>   sujetar) y sus identidades.
> - **B, v0.0.41**: el modelo, el archivo (versión 7), las ediciones, la traducción, las
>   operaciones, el resumen por fase, el `.h5` y el informe.
> - **C, v0.0.42**: la interfaz.
> - **D, v0.0.43**: el caso 024, `docs/motor/fases.md` y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** El OK de D1–D13 y el plan de desarrollo al día, en un commit
   propio; el caso 024 escrito antes de medir (`caso.md`, `esperado.json` con los valores de
   Salençon a pi = 6 MPa y a 0, la malla del 002, en `PENDING`), en otro.
1. **Parte A.** Lo primero, que un modelo sin nada nuevo dé los mismos bits (la suite entera y un
   `==` sobre los campos de modelos de cada clase). Después, cada mecanismo con su identidad.
2. **Parte B.** El modelo guarda lo que el motor ya sabe hacer; la traducción lo lleva; el archivo,
   las operaciones y los resultados lo conservan y lo dicen (regla 12).
3. **Parte C.** La interfaz deja de rechazar y enseña: color por fase, relajación, resumen.
4. **Parte D.** El caso 024 en la suite, el convenio de D5 escrito, las fichas y el cierre.

## Formulación

Z&T es Zienkiewicz y Taylor (2000), vol. 1; A09, Alcoverro (2009); dSN, de Souza Neto, Perić y Owen
(2008). Tracción positiva (regla 10); f_int(e, s) = Σ Bᵀ s w sobre los puntos del elemento e (la
rutina `solver.internal_forces` de la referencia, con N/r en axisimetría).

**La carga de la fase hoy** (001, D2; 010, D1): el motor resuelve la fase k sobre sus elementos
activos A_k, desde las tensiones σ con que empieza, hacia la carga total

    f(k) = f_ext(k) = cargas + Σ_{e ∈ A_k} [f_masa(e, k) + f_presión(e, k)]

y la fase lleva el desequilibrio f(k) − f_int(A_k, σ) a cero. Un elemento quitado deja de sumar en
f_int y en f_ext: su aportación al equilibrio de los nudos que se quedan,

    E_e = f_int(e, σ) − f_masa(e) − f_presión(e),

pasa a ser carga de la fase (Z&T, ec. 2.13b). Es lo que el motor ya hace sin calcularla.

**La fuerza retenida** (D1). Cuando el elemento e se quita en la fase r, el motor calcula E_e una vez,
con las tensiones al empezar la fase r y la carga que el elemento llevaba en la fase r − 1 (si
r = 0, el estado inicial y la carga que tendría en la fase 0: su peso y su presión de esa fase), con
la referencia. En cada fase k ≥ r en que sigue fuera, `held_e(k)` ∈ [0, 1] es la fracción que sigue
retenida, en totales, y

    f(k) = f_ext(k) − Σ_{e ∉ A_k} held_e(k) · E_e

sobre los nudos que siguen en el sistema (los demás se descartan, como hoy). Con held = 1 la fase
no ve la excavación; con held = 1 − λ ve la fracción λ: es la presión de la pared bajada hasta
(1 − λ) veces la inicial (A09, §1; Clausen 2007, §6.7.1). Con held = 0 en todo, f(k) es la de hoy, y
E no se calcula (los mismos bits). Reglas: held ∈ [0, 1], finito; solo en elementos fuera en esa
fase que estuvieron dentro antes, o fuera desde la primera; held no sube de una fase a la siguiente
mientras el elemento sigue fuera; un elemento no vuelve con held > 0 en la fase anterior (la
fuerza retenida desaparecería sin decirlo).

E viaja con el estado (`StageOutcome.excavation_forces`, elemento → vector de sus grados), para que
`stage_from` (el SSR) resuelva una fase con fuerzas retenidas de antes.

**Lo que entra** (D2). Un elemento activo en k y no en k − 1 empieza con σ = 0 y variables
internas nulas en todos sus puntos. Un nudo que está en el sistema en k y no en k − 1 empieza la
fase con u = 0. Como el solver trabaja con el incremento de la fase (la deformación sale de Δu), el
convenio no cambia ninguna tensión. `StageOutcome.entered_nodes` y `entered_elements` dicen lo que
entró.

**El material por fase** (D3). `Stage.element_material` (o None: el del modelo). Si un elemento
activo en k − 1 y en k cambia de material, sus puntos conservan σ, sus variables internas vuelven a
cero, y el solver los devuelve a la superficie de la ley nueva antes del primer incremento
(`solve_stage`, `project_start`, ahora también por puntos: una máscara; Ugai 1989, fig. 1; 009, D4).
El desequilibrio que eso deja es parte de la carga de la fase. El peso de un elemento es el de su
material en la fase. El SSR (`trial_model`) reduce o copia en elástico también los materiales de
cada fase.

**Piezas** (D7). En cada fase, los elementos activos se agrupan por nudos compartidos; cada grupo
pasa por `free_motions` con sus propios grados restringidos o impuestos. El error
(`InsufficientRestraintError`) gana los elementos de la pieza, y el modelo los traduce a regiones.

**El relleno de una columna** (identidad 5, D12). Columna de anchura cualquiera con los lados en
rodillos y la base fija, terreno de altura H y relleno de espesor t, los dos elásticos con el mismo
M = E(1 − ν)/((1 + ν)(1 − 2ν)) o con dos (uno por capa). Deformación uniaxial: σv(z) = −(peso por
encima), u_y = ∫ σv/M. Con el relleno colocado sobre el terreno ya en equilibrio, el incremento del
terreno es el de la carga q = γ_r t (en su techo, u_y = −q H/M_t), y el techo del relleno, desde su
colocación, baja q H/M_t + γ_r t²/(2 M_r). Exacto con T6 (tensión lineal en z).

**Salençon con pi** (D11). Las ecs. (2″), (3″) y (9″) de Salençon (1969, §5) con pi en lugar de 0,
y la zona de arista de la 001 (D8): `comprobaciones/salencon_pi.py` llama a las funciones de
`001-…/comprobaciones/soluciones_cerradas.py` con su `PI`, y reproduce con pi = 0 los números del
caso 002.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/analysis.py` (`stage_load`, `pore_force`, `_stages`, `free_motions`) | La carga total, la fuerza de la presión por la referencia, el bucle de fases, los movimientos libres | D1, D2, D7 |
| `engine/reference/solver.py` (`internal_forces`, `integration_points`, `solve_stage` con `project_start`) | f_int por elemento; la proyección de la 009 | E (D1), el cambio de material (D3) |
| `engine/strength_reduction.py` (`trial_model`, `stage_from`) | El modelo de prueba | El material por fase en el SSR |
| `model/stages.py`, `model/model.py`, `model/ogr_file.py`, `model/translate.py`, `api/ops/model.py` | Las tablas por fase y su edición, el archivo, la traducción, las operaciones | D10, D8 |
| `results/store.py`, `report/info.py`, `translate.deciding_values` | Grupos opcionales por fase; lo que decide el resultado | D10, regla 12 |
| `gui/assign_panel.py`, `gui/canvas`, `gui/dialogs/loads.py` (tabla por fase) | Asignar por fase; dibujar regiones; una tabla de factores por fase | C |
| `spec/completed/001-…/comprobaciones/soluciones_cerradas.py`, `tests/_hole.py` | Salençon y el modelo del hueco | Caso 024 |

## Archivos que se tocan

**Parte A (v0.0.40)**

| Archivo | Qué | RF / D |
|---|---|---|
| `engine/model.py`, `docs/motor/entrada.md` | `Stage.element_material`, `Stage.held` (uno por elemento, o None); reglas `stage_material`, `held` | RF-3, RF-5 |
| `engine/analysis.py` | Sin `_not_yet`; lo que entra (σ = 0, variables a 0, u = 0); E y `held` en la carga; el material de la fase; la proyección por puntos; las piezas; `StageOutcome.entered_nodes`, `entered_elements`, `excavation_forces`, `held` | D1, D2, D3, D7 |
| `engine/reference/solver.py` | `project_start` también como máscara por punto | D3 |
| `engine/strength_reduction.py` | `trial_model` con el material de cada fase | D3 |
| `docs/motor/fases.md` (nuevo) | La formulación de arriba, con sus fuentes | D1–D3, D7 |
| `tests/test_stages_engine_v0040.py`, `tests/test_stages_identities_v0040.py` (nuevos) | Entrada, bit a bit, identidades 1 a 9 | D12 |

**Parte B (v0.0.41)**

| Archivo | Qué | RF / D |
|---|---|---|
| `model/model.py`, `gui/problems.py` | `Assignment.materials` (uno por fase o vacío) y `released` (uno por fase o vacío); fuera la regla `reactivated`; reglas `released` (de 0 a 1, solo donde está excavada, no baja, 1 antes de volver) | D2, D3, D10 |
| `model/stages.py` | `assign_material` por fase y «solo esta fase»; `set_excavated` deja volver; `set_released`; las tablas al insertar y borrar fases; `summary` (D8) | D3, D8 |
| `model/ogr_file.py`, `docs/modelo/formato.md`, `model/fingerprint.py` | Versión 7, que lee la 6 | D10 |
| `model/translate.py`, `model/report_messages.py`, `gui/i18n` | `to_engine` con el material de cada fase y `held`; los errores de pieza con sus regiones; `deciding_values` de las fases | D1–D3, D7, regla 12 |
| `api/ops/model.py`, `api/registry.py`, `docs/operaciones/catalogo.md` | `material_assign` por fase, `region_excavate` que deja volver, `region_release` (nueva), `stage_summary` (nueva) | D8 |
| `results/store.py`, `docs/resultados/formato.md`, `results/queries.py`, `report/info.py` | Por fase, opcionales: `entered_nodes`, `held`; el desplazamiento desde la colocación; el resumen en el informe | D2, D10 |
| `tests/test_stages_model_v0041.py`, `test_stages_file_v0041.py`, `test_stages_ops_v0041.py`, `test_stages_results_v0041.py` (nuevos) | Lo de cada fila | — |

**Parte C (v0.0.42)**

| Archivo | Qué |
|---|---|
| `gui/assign_panel.py` | Sin el rechazo; el material en la fase mostrada, desde ella o solo en ella |
| `gui/canvas` | El color de cada región con el material de la fase mostrada |
| `gui/dialogs/relaxation.py` (nuevo), `gui/menus.py` | *Cargas → Relajación de la excavación…*: una tabla región × fase con la fracción liberada |
| `gui/dialogs/stage_summary.py` (nuevo) | *Fases → Resumen de las fases…* |
| `gui/interpret` | El desplazamiento de un nudo que entró, «desde su colocación», dicho en la leyenda |
| `gui/i18n/es_*.py` | Las traducciones |
| `tests/test_gui_stages_v0042.py` (nuevo) | Censos, diálogos, panel, dibujo |

**Parte D (v0.0.43)**

| Archivo | Qué |
|---|---|
| `validacion/casos/024-salencon-relajacion/` | `caso.md`, `esperado.json` (T0b) y su test |
| `spec/completed/012-…/comprobaciones/salencon_pi.py` | Los valores esperados |
| `tests/test_case_024_v0043.py` (nuevo) | El caso en la suite |

## Caso 024 (D11)

| Dato | Valor |
|---|---|
| Modelo | El del 002, variante ψ = 0: a = 1 m, b = 100 m, cuarto de corona, rodillos en los ejes, contorno exterior fijo, p0 = 30 MPa hidrostática, E = 10 000 MPa, ν = 0.2, c = 3.45 MPa, φ = 30°, ψ = 0 |
| Malla | La del 002 con ψ = 0: 32 divisiones radiales, 8 angulares, crecimiento 1.69^¼, T6 |
| Fases | 1: el hueco fuera con el 80 % liberado (held = 0.2; pi = 6 MPa); 2: el resto (held = 0). 5 escalones cada una, tolerancia 1e-10, sin particiones, como el 002 |
| Esperado | Fase 1: ur(a) y R0 de Salençon a pi = 6 MPa con la zona de arista si la hay; fase 2: los del 002 |
| Tolerancia | 2 % en ur(a) en el peor nudo del hueco; R0 dentro de un elemento (las del 002) |

## Anomalías que se vigilan (regla 6)

- Que un modelo sin nada nuevo cambie un bit: no debe (held a None, sin cambios de material, sin
  elementos que entren).
- Que con held = 1 en la fase de la excavación y nada más, la fase se resuelva: no debe (sin carga).
  Si sale un resto mayor que el redondeo, E está mal definida.
- Que la identidad 2 (λ veces Kirsch) se separe más que el redondeo en elástico.
- Que las piezas dejen de ver un modelo sujeto que hoy pasa (rodillos en un eje y nada más en una
  pieza que toca a otra solo por un nudo: el nudo la une).
- Que el SSR con el material por fase reduzca un material que no está en la fase del SSR.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin nada nuevo, los mismos bits en modelos de cada clase y en la suite | D9 |
| A | Las reglas nuevas de la entrada, cada una con su sitio | RF-3, RF-5 |
| A | Identidades 1 a 7 y 9, con la referencia y con Rust | D12 |
| A | El SSR con relajación y con cambio de material, con 1 y con W procesos (8) | D12 |
| B | El archivo 6 se lee; el 7 guarda y lee todo; la huella cambia con cada cosa que cambia el resultado | D10 |
| B | Las ediciones: volver, cambiar de material desde una fase o solo en ella, liberar; insertar y borrar fases | D2, D3 |
| B | `to_engine`: held y material de cada fase donde tocan; las piezas con sus regiones | D1, D3, D7 |
| B | El resumen de cada fase; las operaciones con su paso de deshacer; el `.h5` y el informe | D8, D10 |
| B | **Regla 7**: la fracción liberada y el material por fase mueven el número | regla 7 |
| C | Censos de traducción y menús; cada diálogo lee del modelo y aplica por su operación | reglas 2 y 3 |
| D | El caso 024 en la suite | D11 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| E mal definida en la primera fase (estado inicial sin carga previa) | La anomalía de held = 1 sin carga; la identidad 2 en una sola fase |
| Un elemento que entra en plástico con σ = 0 y c = 0 no tiene rigidez a corte | Es física, no del motor; las identidades del relleno son elásticas |
| El caso 024 no converge en la fase 1 con la malla del 002 | Se mide; si no, se dice antes de tocar la malla (regla 9: otra malla es otro caso) |
| El SSR con fuerzas retenidas de fases anteriores | `excavation_forces` en el estado; test con 1 y W procesos |
