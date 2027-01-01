# Plan — Spec 040, interfaz y resultados

> **Adaptado el 2027-01-01** a la v0.0.201 y a la revisión de `spec.md`. Una versión por parte, de la v0.0.202 (A) a la
> v0.0.208 (G).

JCZ es Jaeger, Cook y Zimmerman (2007), en `Bibliografia/04_Elasticidad_y_mecanica_de_rocas/`. Convenio del motor:
tracción positiva; la ventana convierte a compresión positiva en `conventions` (regla 10). Las rutas son de
`ogr_fem2d/`.

## Formulación

### Las unidades (D3, D4)

El modelo guarda SI; la ventana convierte con `gui/units.py` (`from_user_value`, `to_user_value`, sobre
`ogr_core.units`). Una magnitud compuesta se convierte con los factores de sus partes, sin una `Quantity` nueva:

    f_L = from_user_value(m, 1, LENGTH),    f_S = from_user_value(m, 1, Q_S)
    datum_SI = datum · f_L,    cutoff_SI = cutoff · f_S,    rate_SI = rate · f_S / f_L

Q_S es la `Quantity` con la que Define Materials ya lee E y c (T2 la confirma; no se supone). Lo mismo para α
(1/longitud: `ONE_OVER_LENGTH`), mv (1/tensión: 1 / f_S), las alturas (longitud), el caudal por metro
(`FLOW_RATE` / f_L) y la infiltración (velocidad: f_L / segundo). La permeabilidad sigue su propia unidad
(`PERMEABILITY_UNITS`, con `ft/s` = 0.3048 m/s y `ft/d` = 0.3048/86400 m/s, definiciones exactas).

Los decimales de `fields.Number` (D4): los que den al menos tres cifras significativas del valor mostrado,
`max(3, 2 − floor(log10|v|))`, con el tope que admita el `NumberBox`. **Por comprobar en T2** con los valores de
I-35 (1e-5) y con los de siempre (que nada cambie para 1 ≤ |v| < 1e5).

### El tiempo (D5)

Ya está: `units.time_to_user` y `time_from_user` con `TIME_UNITS` (spec 037, D19). Solo se llevan a los sitios de
D5. El reloj de la ventana de cálculo («Time (s)», el tiempo transcurrido) no es tiempo del modelo y no cambia.

### La tensión normal y tangencial a una línea (D32)

Para cada tramo de la línea, con dirección t = (cos α, sin α), del primer punto al segundo, y normal
n = (−sin α, cos α), la tracción sobre el plano de normal n es T = σ n (Cauchy), y:

    σn = n · σ n = σxx sin²α + σyy cos²α − 2 τxy sin α cos α
    τ  = t · σ n = (σyy − σxx) sin α cos α + τxy (cos²α − sin²α)

Es la transformación del tensor en el plano, JCZ ecs. (2.26) y (2.27), p. 19, con θ = α: la normal es la componente
y'y' de los ejes de la línea, y la tangencial, la x'y'. σ es el tensor recuperado que ya da la consulta (`results/recovery.py`), y
σn se enseña con compresión positiva. En un vértice de la polilínea, cada lado usa su tramo.

**Identidad de control** (antes del caso): σn(α) + σn(α + 90°) = σxx + σyy, y τ(α + 90°) = −τ(α).
**Validación**: caso 005, a lo largo de un radio θ = cte, t = e_r y n = e_θ, así que σn = σθ y τ = τrθ (JCZ
§8.4, ecs. 8.90–8.92), con las tolerancias del caso.

### La pérdida de volumen (D33)

Sobre la superficie Γ_s (la línea elegida, recorrida en x) y el contorno de la excavación Γ_e:

    V_s = −∫_Γs u_y dx          (el asiento neto; también se da la parte donde u_y < 0, la cubeta)
    ΔA  = +∮_Γe u · ν ds        (ν, la normal hacia fuera del terreno en Γ_e, es decir, hacia el hueco)
    V_L = V_s / A_0             (A_0, el área de la excavación sin deformar)

Con ν hacia el hueco, el producto es positivo cuando el hueco se cierra: el signo menos del borrador estaba mal
(corregido el 2027-01-01, al deducirlo).

Las integrales van lado a lado de elemento, con sus funciones de forma y dos puntos de Gauss. Así son exactas, también
con seis nudos; los trapecios del borrador no lo eran.

**Identidad (el teorema de la divergencia)**: ∫_Ω div u dA = ∮_∂Ω u · ν ds. Sobre una superficie horizontal,
u · ν ds = u_y dx, así que ΔA − V_s = ∫_Ω div u dA. El test la comprueba al redondeo con cualquier ν. Si la superficie
no es horizontal, falta el término ∫ u_x dy: se dice en el módulo. Con un material
incompresible, div u = 0; con la base y los laterales sin movimiento normal, solo quedan Γ_s y Γ_e, así que el
área que gana o pierde la superficie es la que pierde la excavación: V_s = ΔA. En elementos finitos con ν < 0.5,
div u ≠ 0 y la igualdad es aproximada: la tolerancia, con ν = 0.495 y la malla del test, se escribe antes de
medir (regla 1). La integral sola se comprueba antes con un campo impuesto de área exacta (un asiento uniforme).

### El informe en PDF (D31)

`QTextDocument.setHtml(report_html)`, `QPdfWriter(path)` con A4 y márgenes de 15 mm, y
`QTextDocument.print_(writer)`. Las imágenes que el HTML ya lleva, si las lleva, van dentro. Test: el archivo
empieza por `%PDF` y su número de páginas (`QPdfWriter`) es ≥ 1; el texto se compara leyendo el HTML, no el PDF
(no hay lector de PDF en el `.venv`).

### La leyenda (D28)

Con el paso Δ entre marcas, los decimales son el menor d ≥ 0 tal que ninguna marca k·Δ cambie más de Δ/100 al
redondearla a d decimales; fuera de 1e-3 ≤ |v| < 1e5, notación científica con 3 cifras. **Por deducir y probar en
T1** con las leyendas de I-07 (milímetros en metros) y con las de los casos de siempre. `ContourSettings.automatic` no
admite `decimals`: se ponen en el resultado (corregido el 2027-01-01).

### La historia de un punto (D35)

La historia reutiliza la consulta «at» de cada fase (`results/queries.py`), así que la magnitud del flujo o la
temperatura en cada fase es la misma que «at» da hoy (identidad). El eje: `Stage.time` en la unidad del proyecto
si todas las fases que se dibujan tienen tiempo; si no, el número de fase. **Validación**: caso 045, Ferris (vía
Tao y Xi 2006, la fuente del caso), h(x, t) = h0 + ΔH erfc(x / √(4 D t)) con D = k / (mv γw), en x = 50 ft y en
cada fase, con las tolerancias del caso.

### La presión del agua en la junta (D37)

`analysis.joint_pressures` ya da la presión en cada punto de cada elemento de junta y de cada tramo XFEM. Se
guarda en `/joints` junto a σn efectiva (`results/store.py`, `_write_joints`), con el mismo orden de puntos.
**Validación**: en agua en reposo, u = γw (h_w − y) en cada punto.

### La deformada con las juntas XFEM abiertas (D38)

Los resultados ya guardan la malla del motor con las copias (`results/calculate.py`, `mesh_data`). El motor tiene ya
cada elemento cortado en sus partes, con los triángulos y los nudos de cada una (`CutElement.parts`): no hace falta
recortar nada con Shapely (corregido el 2027-01-01). Los vértices de cada parte se llevan a la deformada con sus
nudos, x = X + Σ Nᵢ(ξ) uᵢ. Solo para dibujar: el `.h5` no cambia.
**Identidad**: la separación de las dos piezas en un punto de la junta es d_n × escala (y d_s × escala a lo
largo).

### Los avisos térmicos (D11)

`engine/reference/thermal.py` deja `(código, valores)` en lugar de la frase; `model/thermal.py`, `_said`, los
guarda igual en las notas; el catálogo, en `model/report_messages.py` (con su traducción en `gui/i18n/
es_messages.py`); el informe y la ventana los dicen con `say`. Un `.h5` viejo trae una cadena: se enseña tal cual.

### Las fases con pilotes e interfaces (D17)

`model/stages.py`, `_each_stage_table`: al insertar la fase k, `installed` de cada pilote e interfaz recibe en k
el valor de la fase anterior (como las demás tablas), y `head_loads` de cada pilote, la fuerza de la anterior; al
borrar, se quita la entrada k. Test: insertar y borrar con un pilote y una interfaz, sin problemas nuevos.

## Módulos

| Parte | Archivos |
|---|---|
| A | `gui/dialogs/complements.py`, `gui/units.py`, `gui/dialogs/fields.py`, `gui/dialogs/flow.py`, `water_settings.py`, `dynamic.py`, `interfaces.py`, `project_settings.py`, `gui/canvas/view.py`, `model/model.py` (`PERMEABILITY_UNITS`), `gui/interpret/window.py`, `gui/dialogs/loads.py`, `gui/i18n/` |
| B | `gui/main_window.py` (`refresh`, `compute`, `act_discretize`), `gui/problems.py`, un diálogo nuevo `gui/dialogs/problems.py`, `gui/menus.py`, `gui/compute_window.py` (registro del SSR), `engine/reference/thermal.py`, `model/thermal.py`, `model/report_messages.py`, `report/info.py` |
| C | `gui/dialogs/materials.py`, `thermal.py`, `flow.py`, `hydraulic.py`, `liners.py`, `field_stress.py`, `mesh_setup.py`, `fields.py` |
| D | `model/stages.py`, `gui/dialogs/stages.py`, `flow.py` (`StageTimesDialog`), `dynamic.py`, `materials.py` (sección Water), `gui/main_window.py` (`compute` en un hilo), `gui/compute_window.py`, `gui/dialogs/` (pilotes, D17) |
| E | `gui/canvas/controller.py`, `tools.py`, `view.py`, `gui/main_window.py` (`place`, `place_liner`), `gui/dialogs/boundary_edit.py`, `gui/menus.py` |
| F | `gui/interpret/window.py`, `drawn.py`, `queries.py`, `supports.py`, `joints.py`, `statistics.py`, `gui/info_window.py`, `results/queries.py`, `quantities.py`, `store.py`, `statistics.py`, `drawing.py`, `api/ops/results.py`, `engine/reference/solver.py` (solo leer `repeats`) |
| G | `gui/main_window.py` y las ventanas de archivo (un ayudante), `model/edit.py` (`add_material`), `gui/canvas/view.py`, `gui/dialogs/thermal.py`, `dynamic.py`, `laboratory.py`, `api/ops/results.py` (I-47) |

## Orden

A → B → C → D → E → F → G, por prioridad (D1). B usa la función de reglas de la 038 (`start_problems`). D17 va al
principio de D.

## Riesgos

- **Muchos tests de la ventana dependen de la forma de los diálogos** (filas ocultas, botones, `fill()`): D12–D14
  y D18 los cambian. Se cambian con su porqué en el changelog, nunca para que pasen (regla 6).
- **La auditoría de unidades (D4) es ancha**: un campo convertido dos veces o ninguna. Un test por diálogo:
  escribir en pies, leer el modelo en SI, volver a abrir y ver lo escrito.
- **La conversión no debe tocar la API ni el MCP**, que siguen en SI: la ventana es el único sitio (004, D5).
- **Comprobar el modelo cuesta lo que cuesta su campo** (114 s en STR-31): la ventana de problemas también lo hace
  fuera del hilo de la ventana.
- **D20 en un hilo**: `session.call` y el modelo no son seguros entre hilos. El hilo trabaja sobre una copia del
  modelo y solo devuelve el trabajo lanzado; T1 lo comprueba antes de decidir (si no se puede, un proceso, como el
  mallado).
- **D25 cambia lo que crea un clic** (toda la frontera en lugar de tramos): los tests de revestimientos y
  condiciones que encadenan tramos se revisan.
- **D38**: con los resultados de otro modelo (caducados), las partes del motor no son las suyas: el elemento se
  dibuja entero, como antes, y la leyenda lo dice.
- **D41** depende de OGR-GUI: lo que no llegue se queda en su alternativa local o en `pendientes.md`.
