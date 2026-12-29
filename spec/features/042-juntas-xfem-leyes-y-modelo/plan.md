# Plan — Spec 042, juntas, XFEM, leyes y modelo

> **Borrador del 2026-12-17**, con D1–D35 de `spec.md` como propuestas. El qué y el porqué, en la spec; aquí, el
> cómo: las fórmulas con su fuente o «por deducir», los módulos, el orden y los riesgos. Se revisa al abrirla,
> con el OK de la propietaria.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: versiones v0.0.N… en el orden (D34), la
> máquina libre en los riesgos; N4 y N12 están en `spec.md`.

JCZ es Jaeger, Cook y Zimmerman (2007); P&Z, Potts y Zdravković (1999); dB17, de Borst (2017); Z&T, Zienkiewicz y
Taylor (2000). Convenio del motor: tracción positiva (regla 10).

## El orden

Tres sesiones (D1), cada parte con su versión:

1. **Sesión 1, el modelo**: REP-27 antes, en una versión puntual si se aprueba (D1); después la parte A (D2–D8) y
   la B (D9–D13).
2. **Sesión 2, juntas, sostenimiento y leyes**: la parte C (D14–D21) y la E (D28–D32). La E va primero si T1 dice
   que alguna fuente no da lo esperado: así se cierra pronto lo que no se hace.
3. **Sesión 3, XFEM**: la parte D (D22–D27), de la identidad más sencilla (031-11, el SSR) a la que levanta una
   regla del acoplamiento (036-08).

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Las versiones se numeran al abrir la spec, a
partir de la que tenga `main` ese día, en el orden en que se cierran las partes (D34): con este orden, REP-27 la
v0.0.N, A la v0.0.N+1, B la v0.0.N+2, y en la sesión 2 la que se cierre primero de C y E, la siguiente.

## Formulación

### A. El defecto «laterales y base» (D2) y la nota del SSR (D3)

Sin fuente: es geometría. Con el contorno externo (sus vértices en orden) y la tolerancia de `edit._scale`:

    xmin, xmax, ymin = extremos de los vértices del externo
    lateral:  tramo recto con |xa − xb| ≤ tol y xa ∈ {xmin, xmax}      → fijo en X
    base:     tramo recto con |ya − yb| ≤ tol y ya = ymin               → fijo en X e Y
    resto:    superficie                                               → libre

Es la regla de `model/import_slip2d.py` (comparación exacta allí; aquí con tolerancia), que se saca a una función
común en `model/conditions.py` y que la apertura de Slip2D llama con «laterales en X e Y». Un nudo en la esquina
toma la unión, como hoy (004, D16): la esquina base–lateral queda fija en X e Y.

El nuevo valor de `default_restraint` (por ejemplo `"sides_and_base"`) entra en `DEFAULT_RESTRAINTS`, en
`stage_conditions` (paso 1), en el lienzo (`gui/canvas/marks.py`) y en el informe (`report/info.py`).

D3: en una fase con SSR, los nudos de los tramos «superficie» con alguna componente fija dan la nota, con sus
tramos, en el resultado del SSR (`engine/strength_reduction.py` la recibe del modelo; el motor no sabe qué es
la superficie, regla 11: la nota la calcula `model/` y la lleva el resultado).

### A. Los extremos de las juntas (D5)

En `edit.add_joint` y `add_joint_network`: un extremo de la línea que cae, con la tolerancia del modelo, sobre el
externo, una excavación o un hueco (un contorno de `CLOSED_KINDS`) nace `open_* = True`. El resto, como hoy. La
nota de un extremo cerrado sobre un contorno libre, en el resumen de la fase (`model/stages.py::summary`).

### A. El resto de A

- D4: el rótulo en `gui/dialogs/loads.py`; la línea de «lo que decide el programa» en `model/translate.py`, con
  `fem.deciding.*` como las demás.
- D6: en `results/calculate.py`, el texto de la pieza solo si `not err.whole`.
- D7: `interfaces=…installed` y `piles=…installed, head_loads` en `stages._each_stage_table`. El test construye un
  modelo con un elemento de cada tabla por fase y comprueba `md.problems` tras insertar y borrar.
- D8: `gui/dialogs/materials.py::_show_weight` deja activo el peso si `dynamics.has_dynamics(m)`; el motor ya lo
  usa como masa (`translate._materials`, `inertia`).

### B. El tramo común (D9)

En `model/cuts.py::cut`, en lugar de `ModelError("overlap")`: para cada par de segmentos rectos que se solapan
(`_overlap`), los extremos de cada uno que caen dentro del otro se insertan en él con `edit.insert_vertex` (que
ya rechaza un lado con divisiones forzadas). Repetido hasta que no quede solape; al final, los lados comunes son
el mismo lado (`_same_side`). Los arcos sobre el mismo círculo, igual con el ángulo. Geometría elemental, sin
fuente: los tests, por identidades (todo punto puesto está en los dos segmentos; el tramo común queda con los
mismos vértices en los dos contornos).

### B. La razón de crecimiento (D11)

Con n divisiones y razón r en un segmento de longitud L (o de ángulo total en un arco):

    l_1 = L (r − 1) / (r^n − 1)  (r ≠ 1),   l_i = l_1 r^(i−1),   Σ l_i = L

Es la serie geométrica; la misma que `engine/mesh_radial.py::graded_radii`, que se reutiliza (con productos y no
potencias, como `mesh/radial.py`, para que dé lo mismo en todas las plataformas, spec 003, D11). La razón va con
las divisiones forzadas del segmento (`MeshSettings`), con el sentido del segmento (de su primer vértice al
último). En la malla mapeada, `mapped.py` toma los nudos de los lados tal cual; la ec. (9.49) de Z&T los
interpola. En la graduada, `discretize.py` pone los nudos del segmento antes de mallar el interior.

### B. El contorno automático (D12)

El rectángulo [xmin − mi, xmax + md] × [ymin − mb, ymax + ms] de los vértices de todos los contornos, con los
cuatro márgenes del usuario, sin defecto. Se añade como un externo más con `edit` y `cuts` (regla de siempre).

### C. Los muelles estáticos (D14)

En una fase estática, un muelle k en la componente c del nudo n:

    K[2n + c, 2n + c] += k,   f_int[2n + c] += k (u − u_inst)

con u_inst el desplazamiento del nudo al instalarlo (D14; la alternativa, u_inst = 0). Elemental, sin fuente.
`NodeElement` ya lleva el muelle; lo nuevo es su fase de instalación, su retirada y su estado (u_inst), y que
`solve_stage` lo monte también en las fases estáticas. Al retirarlo, su fuerza se devuelve como la de un
elemento que se quita (spec 012), por la misma vía que los revestimientos.

### C. Bandis (D16)

La hipérbola de la rigidez normal, kn(σn), de JCZ ecs. 12.18–12.20: **por leer en T1**. No se escribe nada aquí
antes de leerla. Va en `engine/reference/joint.py` como una opción de la propiedad de junta, con su tangente.

### C. El anillo con presión exterior (D17)

Por deducir en T1: el equilibrio de medio anillo de radio r con presión uniforme p da N = p r (por metro); la
comprobación con Lamé (JCZ 8.78–8.81) en el límite de un anillo delgado. El caso: un hueco circular revestido con
interfaz y presión de poro uniforme en el terreno.

### D. Las identidades XFEM

- **Cerrada = sin junta**: kn y ks altos (los mismos órdenes que el caso 081) y una resistencia que no se alcanza.
  Desplazamientos y tensiones a la tolerancia de las identidades de la 031.
- **XFEM = conforme**: la misma junta en la misma línea, con la malla que la sigue; para el SSR (D22), el mismo
  factor dentro de la tolerancia de la búsqueda (spec 009).
- **D25**: el reparto por partes de `engine/analysis.py::_cut_edge_forces`, aplicado a los contornos que absorben,
  al campo libre, a la entrada y a la fuerza sobre un lado (`engine/model.py::_xfem_stage_problems`).
- **D26**: la tracción efectiva de dB17 (ec. 31) con la presión media de las caras (pág. 13), que ya calcula
  `engine/analysis.py::joint_pressures`; la fuerza, ecs. 47–48. El caso, por deducir en T1: un bloque sobre una
  junta horizontal con presión de poro p constante, τ_rotura = c + (σn − p) tan φ.

### E. Las leyes

- **D29**: G = g p0′, P&Z ec. (VII.20) y §7.10.3 (citado por la 023; **por leer en T1**). En
  `engine/reference/cam_clay.py`, como una tercera opción del corte junto a G constante y ν constante.
- **D30**: φ(σ3) de Duncan et al. (1980), págs. 30–31: **por leer en T1**. En `duncan_chang.py`, en la
  resistencia que da S.
- **D31**: lo que diga Hoek y Martin (2014): **por leer en T1**.
- **D32**: `DiscreteFunction` y `UndrainedDistanceToSlope` del núcleo, por punto, como `variations.py` hace hoy
  con la ley lineal. La distancia al talud necesita la superficie (la regla de D2 da los tramos «superficie»).

## Módulos

| Parte | Archivos |
|---|---|
| A | `model/conditions.py`, `model/model.py`, `model/import_slip2d.py`, `model/edit.py`, `model/stages.py`, `model/translate.py`, `results/calculate.py`, `engine/strength_reduction.py`, `api/ops/` (`project_new`), `gui/canvas/marks.py`, `gui/dialogs/loads.py`, `gui/dialogs/materials.py`, `gui/main_window.py`, `gui/i18n/` |
| B | `model/cuts.py`, `model/regions.py`, `model/edit.py`, `mesh/discretize.py`, `mesh/mapped.py`, `mesh/geometry.py` (`MeshSettings`), `mesh/pslg.py` (test), `model/fingerprint.py` (test), `gui/` (divisiones, contorno automático), `gui/i18n/` |
| C | `engine/dynamic.py` (`NodeElement`), `engine/analysis.py`, `engine/model.py`, `model/model.py`, `model/translate.py`, `engine/reference/joint.py`, `engine/laboratory.py`, `results/`, `gui/` (muelles, juntas, historias), `validacion/casos/` (anillo, clavos) |
| D | `engine/model.py` (las negativas), `engine/analysis.py`, `model/model.py`, `engine/strength_reduction.py`, `validacion/casos/` (el bloque con presión) |
| E | `engine/reference/cam_clay.py`, `engine/reference/duncan_chang.py`, `engine/reference/hoek_brown.py` (si D31), `model/variations.py`, `engine/laboratory.py` (test), `gui/dialogs/materials.py` |

Rust no se toca (D35): las leyes de E solo existen en Python (su paso a Rust es la spec 045), y Hoek-Brown sí
está en Rust: si D31 sale adelante, esa parte se pasa a la 045 o se pregunta.

## Riesgos

- **D2 y D5 cambian lo que crea un modelo nuevo.** Los tests que construyen con `project_new` o con `add_joint`
  y esperan `XY` o extremos cerrados cambiarán. T1 los lista antes de tocar nada; los casos de validación no
  cambian porque guardan su valor (regla 9).
- **D2 con geometrías raras**: un externo inclinado en la base o sin laterales verticales queda todo «superficie»;
  lo detecta la comprobación de movimientos libres. Se dice en la ayuda.
- **D9 puede cambiar archivos que hoy se rechazan**: solo los que fallaban; ninguno guardado.
- **D11** toca la malla de los segmentos con divisiones forzadas solo si r ≠ 1: los casos no cambian.
- **D14** añade un estado por muelle (u_inst), que tiene que viajar entre fases y por los dos caminos (referencia y
  Rust). Los de la 028 parecen montarse en Python (`engine/reference/dynamics.py`): comprobarlo en T1.
- **Parte D**: cada negativa se levantó por algo; si una identidad no sale, se para y se reporta (regla 6).
- **Las fuentes de E y C (Bandis, φ variable, G = g p0′, Hoek y Martin) sin leer**: si alguna no da lo que se
  espera, su decisión pasa a «cerrar» con el OK de la propietaria.
- **La máquina**: los casos y la suite entera, con el equipo libre. *Completado con la reproducción terminada
  (2026-12-29, sin aprobar)*: el lote del programa de referencia terminó y ya no carga el equipo (N14).
