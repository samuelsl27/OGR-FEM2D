# Los resultados: `modelo.h5` y lo que se interpreta de él

Spec 005 (`spec/completed/005-resultados/`), ADR-0003. El código, en `ogr_fem2d/results/`. Este
documento sirve para leer el archivo con cualquier herramienta de HDF5 (h5py, MATLAB, HDFView…) sin
este programa, y para saber qué es cada número que entrega la capa de interpretación.

## El archivo

`<raíz>.h5`, junto a `<raíz>.ogrfem2d` y con la misma raíz. Lo escribe `results.calculate`, a
`<raíz>.h5.tmp`, y lo mueve sobre el anterior al terminar (`os.replace`): un corte a mitad de la
escritura deja el `.h5` de antes (RF-2, D13).

**Lo que va dentro es lo que dio el motor, y lo que se sigue de ello sin elegir nada** (D6):

- **el convenio del motor**: tensión positiva en tracción, deformación positiva en alargamiento;
- **las unidades guardadas**: m, kN, kPa.

No va el convenio del usuario: es una costumbre, y se aplica al leer. Los valores recuperados en los
nudos dependen de un método, y D6 los dejaba fuera. **Desde la v0.0.15 una fase puede llevarlos**
(spec 006, T36; D6 modificada por la propietaria el 2026-11-27), en `recovered/<tensor>` y
marcados con su método y su versión. Un lector solo los usa si la marca es la de su método; si no,
los recupera otra vez, así que un método mejor se sigue viendo en los resultados viejos (el motivo
de D6). Se escriben al calcular para que el primer dibujo de una fase no los espere (D15). Son
opcionales: un archivo sin ellos se lee como antes, y no cambian `format_version`.

**Desde la v0.0.75 una fase de un modelo acoplado a su agua lleva su exceso** (spec 019, D11):
`excess_nodes` (por nudo), `excess_pressure` (por punto, NaN en los inactivos) y `coupled` (0/1 por
elemento), con los atributos `duration` (s) y `theta`; su `pore_pressure` es entonces la presión
**total** (la de la fase más el exceso). Desde la v0.0.210, el atributo `excess_volume` (dos f8): la integral del
exceso en los elementos acoplados al principio y al final de la fase (spec 041, D7). `Results.excess` y `Results.consolidation` los leen; sin
ellos, None. La magnitud `excess_pore_pressure` sale de ahí.

**Desde la v0.0.32 una fase con agua lleva su presión intersticial** (spec 010, D12), `pore_pressure`:
una por punto de integración, en compresión positiva y NaN en los puntos de los elementos inactivos.
Su `stress` es entonces la tensión **efectiva** que da el motor (las leyes solo ven esa), y la total
es σ = σ′ − p m. Es opcional y no cambia `format_version`: un archivo sin ella no tenía agua, y sus
tensiones son totales y efectivas a la vez (`Results.pore_pressure` da None).

**Desde la v0.0.41 una fase con construcción lleva lo que entró y lo retenido** (spec 012, D10):
`entered_nodes` y `entered_elements`, los nudos y los elementos que entraron en la fase (sus nudos
empiezan con desplazamiento cero, así que su `displacement` es el de después de su colocación, D2),
y `held`, la fracción de la fuerza de excavación de cada elemento que sigue retenida (D1). Son
opcionales y no cambian `format_version`: una fase sin ellos no tenía nada que entrara ni nada
retenido. Las fuerzas de excavación (`StageOutcome.excavation_forces`) no se guardan: las usan las
fases siguientes y el SSR dentro del mismo cálculo.

**Desde la v0.0.17 cada fase lleva sus incrementos** (spec 007, D11), y un cálculo que se paró porque
una fase no convergió lleva, en `/failed`, hasta dónde llegó esa fase (D2). También son opcionales y
no cambian `format_version`: un archivo anterior no los tiene, se lee como antes y lo dice.

### Atributos de la raíz

| Atributo | Qué es |
|---|---|
| `format` | `"ogr-fem2d-results"` |
| `format_version` | `1`. Un lector se niega con una posterior a la suya |
| `written_by` | `"OGR FEM2D <versión>"` |
| `core` | `"ogr-core <versión>"` |
| `engine_variant` | la variante del motor que resolvió (`reference`, `rust`) |
| `model_fingerprint` | la huella del modelo (`fingerprint.model_fingerprint`, spec 004, D12). Otra que la del `.ogrfem2d` hace los resultados **obsoletos** (RF-3) |
| `analysis` | `plane_strain` o `axisymmetric` |
| `units_stored` | `"m, kN, kPa"` |
| `sign_convention` | `"tension positive, lengthening positive (the engine's)"` |
| `status` | `complete`, `incomplete` (una fase no se resolvió) o `cancelled` (se paró entre dos fases o, desde la v0.0.17, dentro de una) |
| `stopped_at` | la fase (desde 0) que no se resolvió o en la que se paró; −1 si `complete` |
| `reason` | por qué se paró; vacío si `complete` |
| `n_stages` | cuántas fases hay escritas |

### `/beams` (opcional, v0.0.46: los revestimientos, spec 013)

| Dataset | Tipo | Qué es |
|---|---|---|
| `nodes` | i8 (b × 3) | los nudos de cada viga, −1 después del último |
| `liner` | i8 (b) | el revestimiento del modelo de cada viga (su índice) |

Cada fase con vigas tiene `/stages/NNNN/beams`: `active` (u1, b), `rotations` (f8, los giros, en
totales), `ends` (b × 6: N, V y M en el primer nudo y en el último, en el signo del motor: N tracción
positiva, M positivo tracciona la cara derecha, V = dM/ds; `docs/motor/vigas.md`), `points`
(b × p × 5: s, N, M, Q y si plastificó), `parts` (b × p × c × 2: N y M de cada componente), `states`
(b × p × w: el estado de los puntos) y `rotation_reactions` (k × 2: giro y momento de su apoyo); NaN
donde la viga no está instalada. Las consultas los dan con N con compresión positiva
(`results/liners.py`, `conventions.user_axial`) y, en los nudos entre dos vigas de un revestimiento,
N y V en los ejes de la bisectriz de las dos (spec 013, D17); el archivo guarda los de cada viga.

### `/bolts` (opcional, v0.0.50: los bulones, spec 014)

| Dataset | Tipo | Qué es |
|---|---|---|
| `head_tail_spacing` | f8 (n × 5) | la cabeza (x, y), la cola (x, y) y la separación fuera del plano de cada bulón |

Cada fase con bulones tiene `/stages/NNNN/bolts`: `active` (u1, n), `bars` (n × b × 6: s al principio
y al final, N, si está en su límite, si está marcada y si era una fuerza constante), `interface`
(n × p × 4: s, τ, δ y si desliza), `points` (n × q × 2: s y el desplazamiento según el bulón),
`states` (n × b × 8: el estado de las barras) y `displacements` (los grados propios de los bulones);
**por metro**, como el motor, tracción positiva; NaN donde el bulón no está instalado. Las consultas
los dan **por bulón**, multiplicados por su separación (`results/bolts.py`,
`conventions.user_bolt`).

### `/joints` (opcional, v0.0.55: las juntas, spec 015)

| Dataset | Tipo | Qué es |
|---|---|---|
| `elements` | f8 (n × 7) | por elemento junta: la junta del modelo, su lado a lo largo de ella, sus dos esquinas (x, y) y su número de pares (2 o 3) |

Cada fase con juntas tiene `/stages/NNNN/joints`: `active` (u1, n: instalado), `values` (n × p × 7:
σn, τ, δn, δs, el deslizamiento plástico, el modo —0 elástico, 1 desliza, 2 abierta— y si está en
su residual) y `states` (n × p × 8: el estado del motor, con el hueco al final; `docs/motor/juntas.md`); **tracción
positiva**, como el motor; NaN donde el elemento no está en la fase. Hasta la v0.0.192 `states` tenía 7 columnas, sin el
hueco: esos archivos se leen con hueco 0. Las consultas dan σn con **compresión positiva** (`results/joints.py`,
`conventions.user_joint_normal`), por junta y a lo largo de ella.

Con agua en la fase, `joints/pressure` (f8, n × p; v0.0.207): la presión del agua dentro de la junta en cada punto,
en kPa, con la que acabó la fase —la suya y el exceso— (`analysis.joint_pressures`); NaN donde el elemento no está. Un
archivo anterior no la tiene.

### `/deciding`

Tabla de texto (k × 3): lo que decidió el resultado y no se dibujó (`translate.deciding_values`,
regla 12): qué, el valor (en JSON) y por qué.

### `/mesh`

Copia de la malla del `.ogrfem2d` (la huella garantiza que es la misma), para leer el archivo solo.

| Campo | Forma | Qué es |
|---|---|---|
| `nodes` | N × 2, f8 | x, y de cada nudo (en axisimetría, r y z) |
| `elements` | E × 3 o E × 6, i8 | los nudos de cada elemento, esquinas antihorarias y, en T6, los intermedios de los lados 1-2, 2-3 y 3-1 |
| `element_region` | E, i8 | la región de cada elemento (spec 004, D3) |
| `element_material` | E, i8 | el material de cada elemento, por su lugar en el modelo |
| `points` | P × 2, f8 | x, y de cada punto de integración, elemento a elemento y en el orden de su regla (spec 002, D1) |
| `point_element` | P, i8 | el elemento de cada punto |

### `/stages/NNNN` (desde `0000`)

Atributos: `id` y `name` (los de la fase del modelo), `solved` (0 si la fase no cambiaba nada y no
se resolvió), `steps`, `tolerance` y `cuts` (los ajustes del motor y los cortes que hizo).

| Campo | Forma | Qué es |
|---|---|---|
| `displacement` | N × 2, f8 | u_x, u_y **totales** al final de la fase (los de un nudo retirado, los que tenía) |
| `stress` | P × 4, f8 | σxx, σyy, σzz, τxy (axisimetría: σr, σz, σθ, τrz), **totales**, tracción positiva; NaN en los puntos de los elementos inactivos |
| `strain` | P × 3 o P × 4, f8 | B u, con la B del motor: εx, εy, γxy en deformación plana; εr, εz, εθ, γrz en axisimetría; γ ingenieril; alargamiento positivo; NaN en los inactivos |
| `plastic` | P, u1 | 1 si el punto plastificó en el último escalón de la fase |
| `active` | E, u1 | 1 si el elemento está activo en la fase |
| `removed_nodes` | i8 | nudos sin ningún elemento activo |
| `axis_held` | i8 | nudos del eje sujetos en u_r por el motor (axisimetría; spec 002, D1 bis) |
| `reaction_nodes` | R, i8 | nudos con alguna componente restringida o impuesta |
| `reactions` | R × 2, f8 | R = f_int − f_ext en cada uno (kN por metro de espesor; en axisimetría, del anillo entero) |
| atributo `brittle_repeats` | i8 | los incrementos de la fase repetidos por la caída frágil (v0.0.207; spec 008, D5 bis); un archivo anterior no lo tiene |
| `history` | H × 3, f8 | incremento (contando los partidos), iteración y residuo relativo de cada iteración |
| `increments` | I × 4, f8 | opcional (v0.0.17). De cada incremento probado, en orden: factor de carga inicial y final (de 0 a 1 de la carga de la fase), iteraciones, y residuos de más evaluados por la búsqueda lineal |
| `increment_status` | I × 2, texto | opcional (v0.0.17). El estado de cada incremento y el motivo: `converged`; `floor`, convergió por el suelo de redondeo y no por la tolerancia (spec 007, D12); `cut`, no convergió y se partió en dos, con el motivo que dio el motor |
| `mode` | P, u1 | opcional (v0.0.20, spec 008, D11). El modo de rotura de cada punto en el último escalón, en bits: 1 corte, 2 tracción, 4 residual; 0 elástico |
| `state` | P × m, f8 | opcional (v0.0.20, spec 008, D2). Las variables de estado de cada punto (m, las de la ley que más guarde; la marca de rotura del frágil); NaN en los inactivos |

Desde la v0.0.20 el archivo lleva además **`/materials`** (M × 16, f8, opcional): la tabla de
materiales del motor (`interface.MATERIAL_COLUMNS`), una fila por material, con la que los
resultados calculan el factor de resistencia (spec 008, D10). Un archivo de antes no la tiene, y
entonces el factor no se calcula (se dice).

**Con qué resistencia se juzga cada sitio** (v0.0.23). En un punto de integración, con la suya: la
residual si el punto está marcado (`state`), la de pico si no. En los nudos y en un punto cualquiera de
un elemento no hay un punto de integración al que preguntar, y se juzga con la marca del elemento:
residual si alguno de sus puntos está marcado. Por eso el factor dibujado, que va por los nudos, puede
bajar de 1 en los elementos del frente de rotura de un material frágil, mientras que en los puntos
ninguna tensión guardada da menos de 1.

Los campos grandes van con gzip y el filtro *shuffle*, los dos de cualquier HDF5.

### `/failed` (opcional, v0.0.17)

Solo cuando el cálculo se paró porque una fase no convergió (`status` es `incomplete` y `stopped_at`
dice cuál). **Esa fase no se escribe**: no hay estado válido que guardar. Aquí queda hasta dónde
llegó (spec 007, D2):

| Qué | Forma | Qué es |
|---|---|---|
| atributo `reached` | f8 | el factor de carga de la fase que alcanzó, de 0 a 1: el último incremento convergido. Acota la carga que el modelo no aguanta |
| atributo `smallest` | f8 | el incremento más pequeño que se probó: lo «suficientemente pequeño» del criterio de colapso (de Souza Neto et al. 2008, §7.5.3) |
| `increments`, `increment_status` | como en una fase | todos los incrementos probados; el último, `failed`: falló sin particiones que gastar |
| `history` | H × 3, f8 | el residuo de cada iteración de la fase |

### `/stages/NNNN/flow` (opcional, v0.0.64: el flujo de la fase, spec 017)

Solo en las fases con flujo (algún material activo de método `fem`). El formato no cambia de versión.
Por nudos de la malla del modelo; los triángulos son los del flujo (un T6 son cuatro, D1).

| Qué | Forma | Qué es |
|---|---|---|
| `head` | N, f8 | la altura total de cada nudo (m), NaN donde el flujo de la fase no está |
| `triangles`, `parent` | T × 3, T, i8 | los triángulos del flujo por nudos de la malla y el elemento de cada uno |
| `velocity` | T × 2, f8 | la velocidad de Darcy v = −K ∇h de cada triángulo (m/s) |
| `gradient`, `kr` | T, f8 | \|∇h\| y la permeabilidad relativa de cada triángulo |
| `permeability` | T × 2, f8 | Kxx kr y Kyy kr (m/s) |
| `seepage_nodes` | i8 | los nudos de la cara de rezume que acabaron sujetos a P = 0 |
| `fixed_nodes`, `fixed_flux` | i8, f8 | los nudos de altura dada y su caudal (m³/s por metro; positivo, agua que entra) |
| `applied_nodes`, `applied_flux` | i8, f8 | los caudales aplicados (en nudos y por infiltración), por nudo |
| atributos `converged`, `iterations`, `solved_in` | | si convergió, sus pasadas y la fase en que se resolvió (una fase con los datos de la anterior toma su resultado) |
| `water_content`, `saturation` | T, f8 | desde la v0.0.70 (spec 018, D14): θ y Sr = θ/θs de cada triángulo, con la retención de su material en la presión de su centro; NaN sin retención. Un archivo anterior no los tiene (se leen como NaN) |
| atributo `notes` | JSON | las condiciones ignoradas, la succión cortada, las alturas sobre el terreno sin nivel que embalse (D12), los avisos del solver, γw; desde la v0.0.69 (spec 018, D13), los puntos cuya succión toma un χ (`suction_taken`) y, en un transitorio, `time` (s), `span`, `time_steps`, `dt`, `stored_water` (m³ por metro), `storage_change`, y en la primera fase `initial` e `initial_converged` |

Las preguntas (`results/flow.py`): el caudal por una sección (exacto, positivo a la izquierda de la
polilínea), el balance, las líneas de flujo y la superficie libre (p = 0).

### `/stages/NNNN/thermal` (opcional, v0.0.131: el calor de la fase, spec 029)

Solo con el análisis térmico activado. El formato no cambia de versión. Por nudos y elementos de la
malla del modelo (los nudos propios de los revestimientos, NaN).

| Qué | Forma | Qué es |
|---|---|---|
| `temperature` | N, f8 | la temperatura de cada nudo (°C), NaN fuera del dominio de la fase |
| `gradient`, `flux` | E × 2, f8 | ∇T (°C/m) y q = −k∇T (W/m²) de cada elemento en su centro; NaN si está inactivo |
| `conductivity` | E × 3, f8 | kxx, kyy y kxy de cada elemento en su centro (W/(m·°C)) |
| `times` | T, f8 | los instantes de la fase: su comienzo y el final de cada paso (uno en un estacionario) |
| `history` | T × P, f8 | la temperatura de cada punto de control en cada instante; NaN fuera del dominio |
| `water` (opcional, v0.0.157) | E × 3, f8 | la fracción no helada f, el agua no congelada θ_u y el hielo θ_i (como agua) de cada elemento en su centro; solo cuando algún material tiene agua que se hiela (spec 033, D15); NaN en los demás |
| `strain` (opcional, v0.0.135) | G, f8 | la deformación térmica lineal αΔT de cada punto de integración, acumulada desde el final de la primera fase (o desde que entró su elemento); solo cuando las temperaturas deforman el modelo (spec 030, D14) |
| atributo `notes` | JSON | `mode` (estacionario o transitorio), θ, la capacidad, los pasos y su crecimiento, el comienzo y el final, el paso menor y el mayor, el campo inicial, las pasadas de Picard y si convergió, `balance` (`fixed`, `convection`, `flux`, `source`, `stored`: J por metro, o W en un estacionario; el anillo entero en axisimetría), los avisos (la cota de la capacidad consistente), las condiciones que no tocan el dominio (`ignored`), el contorno adiabático, `axisymmetric` y los puntos (`points`) |

Las preguntas (`results/thermal.py`): la temperatura y el flujo en un punto (con las funciones de
forma de su elemento), el calor por una sección (Gauss en cada trozo dentro de un elemento, positivo
a la izquierda), el balance y las historias; desde la spec 030, la deformación térmica de cada
elemento (la media de sus puntos; nula donde nada se dilata); desde la spec 033, el agua no
congelada, el hielo y la fracción helada de cada elemento, y en `notes` `enthalpy`, `freezing` (el
método, T_ref, las constantes y el agua de cada material) y la parte latente del balance (`latent`);
desde la spec 034, con la advección, en `notes` `advection` (el método, ρ_w, c_w, ρ_w c_w, de dónde
sale la velocidad y `peclet`: el mayor Péclet de celda, su centro y cuántos elementos pasan de 1) y en
el balance el calor que trae el agua (`advection`, positivo si entra); desde la spec 035, en `notes`
`insulation` (las propiedades de junta que aíslan), `n_factors` (las condiciones con factor n y su
nota), `thermosyphons` (de cada termosifón, su regla, los pasos en que trabajó y el calor por sus
lados), `surface_balance` (el método, k, σ, el kelvin y los valores de cada clima, con el aviso de
latitud) y `given` (de dónde sale la temperatura dada de cada material: su rejilla con su método, la
suya o la del modelo); en el balance, el calor del balance superficial (`surface`); y una fase
**estática** (`mode` = `static`): la temperatura dada, su gradiente, sin flujo ni balance.

### `/stages/NNNN/recovered/<tensor>` (opcional; `stress` y `strain`)

Atributos: `method` (`recovery.METHOD`, hoy `"spr-by-material/1"`; cambia cuando un cambio de la
recuperación mueve algún bit) y `notes` (JSON: los parches ajustados, los rechazados y los nudos
del elemento).

| Campo | Forma | Qué es |
|---|---|---|
| `table` | K × 4, f8 | el valor recuperado de cada nudo en cada material, una vez, en el convenio del usuario (compresión positiva), como lo da `results.recovery` |
| `at` | E × n, i8 | la fila de `table` de cada nudo de cada elemento; −1 en los elementos inactivos |
| `source` | E × n, i1 | de dónde sale cada valor: 0 ninguno, 1 parche, 2 el propio elemento |

Los valores por nudo de elemento son `table[at]`, los mismos bits que dio la recuperación. En el
caso 005 el archivo pasa de 6.1 MB a 8.9 MB (12.6 MB si se guardaran por nudo de elemento).

### `/ssr` (opcional, v0.0.27: la reducción de resistencia)

Spec 009, D14. Sin cambiar `format_version`: un archivo sin él se lee como antes (`Results.ssr()` es
`None`). Atributos:

| Qué | Qué es |
|---|---|
| `stage`, `stage_id` | la fase del SSR: su índice y su id |
| `settings` | los ajustes de la búsqueda, en JSON (`ogr_file.ssr_dict`) |
| `status` | `complete`, `incomplete` (abierto y sin cerrar) o `cancelled` |
| `factor`, `lower`, `upper` | el factor crítico y el intervalo final (NaN donde no hay) |
| `reason` | por qué paró: `found`, `upper_bound`, `none_converged` o `trials_exhausted` (RF-4) |
| `computed`, `batches`, `workers` | las pruebas calculadas (con las descartadas, D18), en cuántas tandas y en cuántos procesos |
| `reduced_elements`, `elastic_elements` | los elementos con la resistencia reducida (con los elementos junta y, desde la v0.0.192, los tramos de las juntas XFEM) y los que dejaron elásticos las áreas |
| `n_trials` | las pruebas de la tabla: las del camino de la búsqueda, en su orden |
| `max_iterations`, `material_changes` | desde la v0.0.186: las iteraciones permitidas por incremento en la fase del SSR y cuántos elementos cambian de ley en ella (spec 038, D28, D31) |
| `fixed_surface` | desde la v0.0.213: los tramos de la superficie del terreno que una restricción sujeta en la fase del SSR, `[[[x, y], [x, y], "x"/"y"/"xy"], …]` en JSON (spec 042, D3) |

`/ssr/trials/NNNN` (desde `0000`), una por prueba. Sus atributos:
- `factor`, `converged`, `solved` (si se resolvió; una prueba que no cambia nada no se resuelve);
- `reached`, `smallest` (NaN si convergió);
- `displacement`: el mayor desplazamiento de un nudo durante la prueba, NaN si no convergió;
- `iterations`, `seconds`;
- `failure`: por qué no convergió; desde la v0.0.186, también `cause` (su clase), `place` (x, y) y `element`;
- `fields`: si tiene campos.

**Una prueba convergida tiene los campos de una fase** (los de `/stages/NNNN`, con su `recovered`).
Su desplazamiento es el de la fase del SSR desde su principio (D14: el δmax de cada análisis de
Griffiths y Lane). Lleva también `materials` y `element_material`: la tabla de leyes de la prueba
(las reducidas y las copias elásticas) y el material de cada elemento, que pide el factor de
resistencia. Una prueba que no convergió solo tiene sus `increments`.

`Results.trial(j)` lee los campos de la prueba `j` como la única fase de un archivo, así que lo que
lee una fase lee una prueba: su recuperación, sus consultas y su dibujo.

### `/statistics` (opcional, v0.0.114: el análisis probabilístico, spec 027)

Spec 027, D7 y D16. Sin cambiar `format_version`: un archivo sin él se lee como antes
(`Results.statistics()` es `None`). Lo escribe `calculate` después de las fases y el SSR del cálculo
con las medias (el «base», D5), que son las fases de siempre. Atributos:

| Qué | Qué es |
|---|---|
| `method` | `point_estimate`, `monte_carlo`, `latin_hypercube` o `sensitivity` |
| `samples` | los cálculos del plan (2ⁿ, N, o n × puntos) |
| `seed`, `points` | la semilla (−1 si el método no la usa) y los puntos de la sensibilidad (−1 si no) |
| `deviation` | `population` (estimas puntuales, la ec. 2 de T08), `sample` (n − 1) o `none` (D8) |
| `variables` | JSON: cada variable con su objeto, su id, su parámetro, su dispersión y su **media** (el valor del modelo) |
| `status`, `reason` | `complete` o `cancelled`, y por qué |
| `workers`, `asked` | los procesos con que terminó y los pedidos (D13) |

Las filas de las muestras calculadas, en su orden (una por muestra; las de una cancelada, las que
llegaron): `values` (N × n), `status` (`complete`, `incomplete` o `invalid`), `reason`,
`stages_reached`, `largest` y `yielded` (N × fases: el mayor desplazamiento y la fracción de puntos
plastificados; NaN donde no llegó), `factor` (NaN sin factor), `factor_reason` (el motivo del SSR de
la muestra), `seconds` y, desde la v0.0.120, `weight` (el peso de la muestra por 2ⁿ: 1 sin
correlación; con correlación en las estimas puntuales, el de Rosenblueth 1975, Fig. 1; un archivo
de antes se lee con 1). El atributo `kept` (v0.0.120) nombra la carpeta de las muestras guardadas
(`<raíz>.samples`, un `NNNN.h5` por muestra, D33), vacío sin ellas.

`/statistics/stages/NNNN` (solo las fases a las que llegó alguna muestra): atributos `n` (las
muestras que cuenta) y `given` (si tiene estadísticos: con estimas puntuales, solo si están todos
los puntos; en la sensibilidad, nunca). Con `given`, en el convenio del usuario (compresión
positiva, D1 de la 005):

- `points/<magnitud>/mean`, `std` (P): en los puntos de integración;
- `corners/<magnitud>/mean`, `std` (E × nudos del elemento): el valor recuperado de cada muestra en
  los nudos de cada elemento, el que se dibuja;
- `nodes/<magnitud>/mean`, `std` (N): los desplazamientos;
- `tensors/<tensor>/mean` (P × 4) y `cov` (P × 4 × 4): la media y la covarianza del tensor del
  usuario (`stress`, `effective_stress` con agua, `strain`), para la desviación de una combinación
  lineal de sus componentes;
- `yield/points` (P) y `yield/elements` (E): la fracción de muestras en que el punto (algún punto del
  elemento) plastificó (con pesos, la fracción pesada);
- desde la v0.0.120, con soportes instalados (D29): `liners/keys` (B × 2: revestimiento y viga),
  `liners/mean` y `std` (B × 6: N, V y M al principio y al final; N compresión positiva),
  `liners/yield` (B); `bolts/bars/keys` (K × 2: bulón y barra), `bolts/bars/mean`, `std` y
  `at_limit` (K; N tracción positiva, por bulón); `bolts/bolts/keys` (J), `max_mean` y `max_std` (el
  N de mayor valor absoluto de cada bulón), `limit_mean` y `limit_std` (el porcentaje de su longitud
  en el límite).

Las magnitudes son las del catálogo que la fase tiene, menos el ángulo, los ejes del material, las
juntas ubicuas y los estados de las leyes (`probabilistic.quantities_of`). `Results.statistic(k,
path)` lee un arreglo.

## Calcular y abrir (`results.calculate`)

- `calculate(modelo, ruta_del_ogrfem2d)` traduce el modelo (spec 004), resuelve fase a fase
  (`analysis.stages`) y escribe el `.h5`. Su estado:
  - `complete`;
  - `incomplete`: una fase no se resolvió (no convergió, un punto no se actualizó, las restricciones
    dejan libre el modelo, una carga cae fuera de su elemento). Las fases anteriores quedan escritas;
  - `cancelled`: `should_stop()` lo pidió. Se consulta entre dos fases y, desde la v0.0.17 (spec
    007, D10), antes de cada corrección de una fase: la fase a medias no se escribe, las anteriores
    sí.

  `progress`, si se da, oye el camino: cada fase al empezar y al terminar y, desde la v0.0.17, cada
  iteración (el incremento, sus factores de carga, la iteración, el residuo y las particiones). No
  decide nada: los números son los mismos con él y sin él.

  Un modelo que no se traduce, o una entrada que el motor rechaza, no escribe nada.

  **Con el SSR activo** (spec 009, T12), después de las fases hace la reducción de resistencia
  (`strength_reduction.run`):
  - parte del estado del final de la fase anterior a la del SSR, que guarda en memoria al pasar;
  - **la hace también si la fase del SSR (o una posterior) no converge sin reducir**: el factor
    queda entonces por debajo de 1;
  - no la hace si no convergió una fase anterior o si se paró el cálculo, porque no hay estado del
    que partir, y `Calculated.ssr_reason` lo dice;
  - las pruebas corren en los procesos que da el porcentaje del modelo (D18);
  - el progreso oye `ssr_started`, cada prueba (`ssr_trial`: su factor, si converge, las pruebas
    hasta ahora y el intervalo que acotan) y `ssr_done`;
  - una parada llega a las pruebas, entre ellas y dentro de una, en todos los procesos. Deja las
    fases escritas y válidas, y `/ssr` con `status = cancelled`. El trabajo del cálculo acaba
    cancelado.

  Lo que el SSR no puede reducir (`ssr_material`, también si las áreas dejan todo elástico) se
  rechaza antes de escribir nada. La tabla y el factor son los mismos bit a bit con el progreso o
  sin él, y con cualquier número de procesos.
- `open_results(ruta)` da el estado:
  - `valid`;
  - `stale`: otra huella; el modelo cambió después de calcular;
  - `incomplete` o `cancelled`;
  - `missing`: no hay `.h5`;
  - `damaged`: no se lee, y dice por qué.

  Solo los válidos se entregan tal cual (`.results`); los demás que se pueden leer, con
  `.read_anyway()`. Otra versión del programa o del núcleo no los hace obsoletos, pero se dice
  (`other_version`).

`Results.solution(k)` resume cómo se resolvió una fase (los incrementos que convergieron, los que
lo hicieron por el suelo de redondeo, el máximo de iteraciones de uno, las particiones), y
`Results.failed()`, hasta dónde llegó la que no convergió. El informe y la operación `results_open`
los dicen.

## Lo que se interpreta

### Las magnitudes (`results.quantities`)

Todas en el **convenio del usuario**: tensiones en compresión positiva, deformaciones en acortamiento
positivo y desplazamientos según +x y +y. El cambio de signo está en `model/conventions.py` y en
ningún otro sitio (regla 10). Cada entrada del catálogo tiene id, clave traducible
(`results.quantity.<id>`), unidad, convenio, nombre en deformación plana y en axisimetría,
definición y fuente:

| id | Qué es | Fuente |
|---|---|---|
| `sigma_xx`, `sigma_yy`, `sigma_z`, `tau_xy` | cartesianas; en axisimetría, radial, axial, circunferencial y rz | — |
| `sigma_1`, `sigma_3` | principales **en el plano** (en axisimetría, en el plano meridiano) | JCZ (2007) ecs. (2.37)–(2.38) |
| `theta_1` | ángulo de σ1 desde +x, antihorario, 0° ≤ θ < 180° | JCZ ecs. (2.33), (2.41)–(2.44) |
| `sigma_I`, `sigma_II`, `sigma_III` | las tres principales ordenadas (σ1, σ3 y σz) | JCZ §2.5 |
| `p` | tensión media, (σxx + σyy + σzz)/3 | JCZ ec. (2.153) |
| `q` | von Mises, √(3 J2) | de Souza Neto et al. (2008) ec. (6.111); J2, JCZ ec. (2.163) |
| `sigma_diff` | diferencial, σI − σIII | JCZ cap. 6, pág. 151 |
| `u_x`, `u_y`, `u` | desplazamientos y su módulo | — |
| `eps_xx`, `eps_yy`, `eps_z`, `gamma_xy` | deformaciones; γ ingenieril; εz = 0 en deformación plana, εθ = u/r en axisimetría | JCZ ecs. (2.181)–(2.185); Z&T ecs. (5.5)–(5.6) |
| `eps_v` | volumétrica, εxx + εyy + εz | JCZ ec. (2.231) |
| `gamma_max` | corte máxima ingenieril en el plano, ε1 − ε3 | JCZ ec. (2.195) y pág. 46 |
| `sigma_xx_eff`, `sigma_yy_eff`, `sigma_z_eff`, `sigma_1_eff`, `sigma_3_eff`, `p_eff` | las efectivas, la total menos u en las normales (spec 010, D12) | Terzaghi, a través de Davis y Selvadurai (2002), ec. (1.25) |
| `pore_pressure` | la presión intersticial u, en compresión positiva | las reglas del núcleo (spec 010) |
| `excess_pore_pressure` | el exceso sobre la presión de la fase, en compresión positiva (spec 019) | Zienkiewicz y Taylor (2000), §19.3 |

**El agua** (spec 010, D12). Las tensiones del catálogo (`sigma_*`, `p`, `q`…) son **totales**; las
`_eff`, las efectivas, que son las que ven las leyes. Por eso el factor de resistencia se calcula
sobre la efectiva. Sus valores recuperados en los nudos son los que guardó el cálculo. Las totales
se recuperan de la total, que es la efectiva más u en las normales. La conversión está en un único
sitio, `conventions.user_total_stress`. El ángulo, q y la diferencial son los mismos en las dos, y
no tienen gemela. Sin agua las dos son una, y el resumen no repite las efectivas ni la presión.

Tres erratas del libro de JCZ, vistas sobre la página: (2.149), (2.162) y (2.195) (changelog
v0.0.11, T1).

### Los nudos (`results.recovery`)

Recuperación por parches (SPR) de Zienkiewicz y Taylor (2000), §14.4, **material a material** y
solo con los elementos activos:

- el polinomio de grado p (1 en T3, 2 en T6) se ajusta a los puntos de integración del parche de
  cada nudo de esquina interior (ecs. 14.28–14.31);
- cada parche determina su nudo, los intermedios de sus radios (fig. 14.8) y los nudos del borde del
  material que tiene (fig. 14.9);
- la media, donde lo determinan varios;
- un nudo que no alcanza ningún parche toma el campo propio de sus elementos (grado p − 1), y lo dice
  (`element`).

Se recupera el tensor, y la magnitud se calcula del tensor. El resultado va por (elemento, nudo
local): un valor por material en un contacto.

### Las consultas (`results.queries`) y la tabla (`results.table`)

- `line`: n puntos a la misma distancia en toda una polilínea, o sus vértices, con la distancia
  acumulada.
- `on_boundary`: sobre un contorno del modelo, con sus arcos, o a una distancia de él hacia un lado
  (dentro o fuera; izquierda o derecha). En los vértices, por la bisectriz. La distancia por defecto es
  0.
- `all_nodes`, `all_points`, `history` (un punto en cada fase) y `summary` (extremos, desplazamiento
  máximo y reacciones totales y por contorno).
- Dentro de un elemento, los desplazamientos salen de las funciones de forma, y las tensiones y las
  deformaciones, de los valores recuperados interpolados (Z&T ec. 14.27). Un punto sobre un contacto
  da una fila por material; uno fuera o en una excavación, una fila sin valor con la razón.
- Cada fila dice su procedencia: `point`, `fe`, `spr`, `element` o `spr+element`.
- Cada consulta lleva su método y sus ajustes (`settings`, regla 12).

La tabla CSV declara en su cabecera (`#`) el programa, la magnitud, la unidad, el convenio, la fase,
los ajustes, el método y la huella. Sus columnas son fijas: `query_id, point, x, y, distance, value,
element, material, source`. Va en las unidades del sistema que se muestra.
