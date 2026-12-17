# OGR FEM2D v0.0.18

**Fase 2, spec 008, parte A: el contrato de ley y el Mohr-Coulomb completo** en el motor. En la rama
`dev/leyes-plasticas` (D2: toca `rust/`). Este archivo cuenta lo que fue entrando, tarea a tarea.

## T0 — La spec, el plan y las tareas (2026-12-03)

Revisados contra el código, el núcleo `v0.2.13`, OGR Slip2D, las fuentes y las fichas, y aprobados
con D1–D16 (`spec/completed/008-leyes-plasticas/`, commit `a5ee0d3`). Lo que se encontró al
revisarla:

- **El motor no tiene variables de estado**: la frontera con las variantes pasa tensiones y nada más.
  El residual (y la fase 5) pide ampliarla, y eso toca `rust/` (D2).
- **El modelo de usuario sigue siendo elástico**: el Mohr-Coulomb del modelo, la resistencia de los
  archivos de Slip2D, el estado de plastificación y el factor de resistencia los dejaron aquí las
  specs 004, 005 y 007 (parte C).
- **VER-STR-30 es incoherente**: con su tabla (c = 30 MPa, φ = 30°, q = 30 MPa) la resistencia a
  compresión es 103.9 MPa > 2q y el hueco no plastifica. Se hará con parámetros propios (D13).
- **dSN trae dos casos con solución publicada** que el borrador no tenía: la zapata corrida con
  φ = 20° frente a Prandtl (14.8 c) y la circular en axisimetría frente a Cox et al. (20.1 c).
- **Clausen (2007) fija el signo del corte a tracción**: f_R = σ1 − σt con σ1 la mayor y tracción
  positiva (ec. 5.25).
- **Ninguna fuente da un algoritmo para la caída frágil a residual ni el factor de resistencia**: los
  dos son decisiones (D5, D10), validadas con soluciones cerradas e identidades.
- Erratas nuevas de dSN: p. 327 (α y β del vértice de Drucker-Prager con las barras cambiadas; manda
  SUDP) y el Box 8.10.
- Las fuentes de los huecos frágiles, de pago, las consiguió la propietaria (Hoek y Brown 1980, Park y
  Kim 2006, Sharan 2003, Carranza-Torres 2004); la bibliografía quedó ordenada por temas.

## T1 — El contrato y el estado (2026-12-04)

**El contrato** (D1), `engine/reference/laws.py`: una ley da `n_state`, `integrate(stress, state,
strain_increment)` (tensión, estado, modo y tangente consistente del escalón) y `replace(**cambios)`.
La elástica y el Mohr-Coulomb pasan a él sin cambiar ninguna cuenta: `solver.update_stress`, que hacía
el trabajo por tipo de material, ahora llama a la ley. El modo es un conjunto de bits (`SHEAR`,
`TENSION`, `RESIDUAL`); el Mohr-Coulomb de hoy da `SHEAR` en todos sus retornos. Documentado en
`docs/motor/leyes.md`.

**El estado en el bucle** (D2): `solve_stage` guarda el estado del principio del escalón junto a sus
tensiones, lo pasa a la variante en cada iteración y solo se queda con el que dio el escalón que
converge. `StageResult` y `StageOutcome` llevan el estado y el modo de cada punto, y `analysis` pasa el
estado de una fase a la siguiente. La variante recibe el estado **solo si alguna ley del modelo lo
guarda**: Rust y la de NumPy, que todavía no lo llevan (la T3), siguen igual con los modelos de hoy, y
una variante que no devuelve el estado de una ley que lo guarda se rechaza por su nombre. El estado y
el modo quedan fuera de la comparación de `StageOutcome` hasta que el `.h5` los guarde (T19), como
hizo la 007 con los incrementos.

**Bit a bit**: la huella de los casos (`comprobaciones/huella_casos.py`: el anillo de Mohr-Coulomb con
ψ = 0 y ψ = φ en dos mallas, con la referencia y con Rust; la zapata del caso 008 en dos fases; un
modelo elástico de tres fases), 60 de 60 resultados iguales bit a bit con los del `main` de antes.

**El test**, `tests/test_law_contract_v0018.py`, 12 tests: la elástica y el Mohr-Coulomb por el
contrato dan bit a bit lo de antes (400 estados aleatorios, las cinco regiones del retorno); la copia
con otros parámetros; una ley que guarda menos variables deja las demás; con una ley de prueba que
guarda una y una variante que la incrementa en cada llamada, el estado final del anillo con
particiones es el número de incrementos convergidos, aunque la variante se llamó muchas más veces y
siempre con el estado del principio del escalón; el estado inicial y el de fase a fase; una variante
de las de antes sigue resolviendo un modelo sin estado; el modo llega al resultado, igual en Rust.
Mutaciones, 7 de 7 cazadas: el estado guardado en cada iteración, el del incremento partido guardado,
las columnas de más perdidas, el estado inicial ignorado, el de una fase sin pasar a la siguiente, el
modo del Mohr-Coulomb a cero y `replace` sin cambiar nada.

## T2 — Una fase que no cambia nada, después de una plástica (2026-12-04)

El hallazgo de la T13 de la 007 (RF-12, D14). Una fase plástica termina convergida con su tolerancia
(1e-7) y deja un desequilibrio de ese orden; el solver decidía que una fase «no tiene carga» por su
residuo (`NO_LOAD`, 1e-12 de las fuerzas en juego), así que una fase repetida después de ella se
volvía a resolver sobre ese desequilibrio, con todos sus incrementos «por el suelo de redondeo».

Ahora `analysis` compara los datos de la fase con los de la anterior antes de resolverla
(`same_data`): los elementos activos, las restricciones, los desplazamientos impuestos y las tres
clases de carga. Iguales, la fase no se resuelve y el resultado lo dice (`solved` falso), por el mismo
camino que ya tenía la fase sin carga. Los ajustes del cálculo no cuentan: dicen cómo llegar al
estado, no cuál. El suelo de redondeo se queda para lo demás (una fase con otros datos que piden el
mismo estado, como dos cargas que suman lo mismo).

**El test**, `tests/test_unchanged_stage_v0018.py`, 5 tests: la zapata flexible del caso 008 en su
malla gruesa a 0.9 (2 + π) c dos veces (la segunda no se resuelve y su estado es el de la primera,
bit a bit); la misma con otra tolerancia y otros escalones; una fase que cambia la carga sí se
resuelve; un modelo elástico, como antes; cada dato, cambiado solo, hace distintas las fases.
Mutaciones, 5 de 5 cazadas.

## T3 — El estado y el modo por la frontera de Rust (2026-12-04)

**La tabla de materiales, de ancho fijo** (D2): 16 columnas (`interface.MATERIAL_WIDTH`), el tipo de
ley, E, ν y los parámetros de la ley en su orden, el resto a cero. Cada ley da su `KIND` y su
`table_row()`, y la referencia la vuelve a leer con `from_row` (`solver.LAWS`). Rust rechaza por su
nombre una tabla de otro ancho: antes de esta comprobación, una tabla de 6 columnas se leía fuera de
su final (lo encontró el test de la variante de NumPy, que construía la suya a mano; ahora la
rellena).

**Rust lleva el estado y el modo**: `integrate` y `update` reciben, opcional, el estado del principio
del escalón (n × m, cualquier m) y lo devuelven con el que dé cada ley, y dan el modo de cada punto
(`SHEAR` en todos los retornos del Mohr-Coulomb). Sin estado, la llamada es la de antes. La variante
de NumPy (`poc/`) no lo lleva: es de la prueba de concepto, y el solver la sigue usando sin estado.

**Coste A/B** (`comprobaciones/coste_ab.py`, la mediana de 40 llamadas a `update` de Rust, alternando
el `main` de antes y el de ahora, tres veces): el anillo del caso 002 en la malla de su caso (1536
puntos) da 0.526–0.541 ms antes, 0.529–0.544 ms ahora y 0.534–0.561 ms con un estado de una columna;
la zapata del caso 008 en su malla gruesa (1596 puntos), 0.485–0.517, 0.500–0.512 y 0.480–0.515 ms.
**El mismo coste**, dentro del ruido. La huella de los casos, otra vez 60 de 60 bit a bit.

**El test**, `tests/test_rust_state_v0018.py`, 6 tests: la fila de cada ley y su lectura; Rust rechaza
otra anchura; el estado pasa por `integrate` y por `update` de Rust como vino; el modo de Rust es el de
la referencia sobre una nube que llega a las cinco regiones; el anillo con una ley que dice guardar un
estado se resuelve con Rust como con la referencia. Mutaciones, 4 de 4 cazadas (el script de
mutaciones ahora recompila Rust para las que caen en `rust/`).

## T4 — Mohr-Coulomb en axisimetría (2026-12-04)

RF-10, D12. La fuente: de Souza Neto et al. (2008), subrutina SUMC (p. 311, líneas 57–65): en
axisimetría la deformación circunferencial del tanteo entra en su presión, el par del plano se
descompone y la tensión circunferencial es la tercera principal. El retorno es el de deformación
plana, con la dirección circunferencial en el sitio de zz; como su deformación es una variable del
problema, la tangente es de 4 × 4: C conserva su fila y su columna, (P De)[i][j] con i, j en (alta,
baja, circunferencial), y el giro deja quieta la dirección circunferencial. En la referencia y en Rust
(`update_axisymmetric`). El motor acepta ya Mohr-Coulomb con T6 en axisimetría; con T3 lo sigue
rechazando (`plasticity_not_validated`).

Dos tests de antes codificaban la D6 de la spec 002 (Mohr-Coulomb rechazado en axisimetría) y se
adaptan a la D12: `test_engine_input_v002` (T6 en axisimetría se acepta; T3, no) y
`test_axisymmetry_v002` (su clase `TestRefused` se va; lo que protegía pasa al test nuevo).

**El test**, `tests/test_mc_axisymmetric_v0018.py`, 7 tests: después de plastificar, las principales
(el par del plano y la circunferencial) cumplen el plano principal de dSN (p. 297), y en una arista
también el segundo, en las cinco regiones; las trayectorias triaxiales con εr = εθ (compresión y
extensión según z) vuelven cada una a una arista y conservan σr = σθ; **la deformación plana es la
axisimetría sin deformación circunferencial** (la misma tensión y la tangente de 3 × 3 es la de 4 × 4
sin la fila ni la columna circunferenciales); la tangente es la derivada numérica en las cinco
regiones; Rust da lo de la referencia en 2000 puntos y en la cavidad esférica del caso 003 hecha de
Mohr-Coulomb y excavada (1e-10); T3 se sigue rechazando. Mutaciones, 5 de 5 cazadas en la referencia
(la deformación circunferencial fuera del tanteo, su fila de la tangente, los términos cruzados, el
giro aplicado a la circunferencial); la de Rust, pendiente de repetir: otra sesión corría la suite de
este árbol con `--dev-core` y tenía abierto `_engine.pyd`, que no se dejó recompilar.

## T5 — El corte a tracción (2026-12-04)

RF-1, D3. **La fuente**, leída sobre la página: el «Mohr-Coulomb modificado» de Clausen (2007), §5.5,
págs. 53–58. El plano de Rankine f_R = σ1 − σt, ec. (5.25), con σ1 la mayor y tracción positiva (el
signo que el borrador tenía como duda: los manuales que lo escriben sobre σ3 usan otra notación), con
flujo asociado junto a los planos de Mohr-Coulomb con el suyo no asociado; sus rectas y sus puntos,
ecs. (5.26)–(5.27); nueve regiones (fig. 5.9, tabla 5.4); las tangentes del plano de Rankine, ec.
(5.28), y de la recta l_R1, ec. (5.29).

**Cómo**: Clausen da las regiones por los planos frontera que generan las direcciones plásticas de sus
vecinas (§4.2). Aquí cada retorno candidato se resuelve con sus ecuaciones lineales de consistencia, y
la región es la de multiplicadores no negativos cuya tensión queda dentro de todas las superficies y
ordenada: la misma condición, escrita como de Kuhn-Tucker. En el punto σR1 se cortan cuatro planos
(el principal y el izquierdo coinciden allí), y el cono de sus cuatro direcciones es la unión de los
de tres (Carathéodory): el punto se prueba con cada trío. Sin corte (σt ausente), el retorno de antes,
sin cambios; con él, se queda el de Mohr-Coulomb si deja σ1 ≤ σt. La tangente de cada retorno, la
fórmula de las aristas sobre sus superficies activas, P = I − D_A (G D_A)⁻¹ G, y cero en un punto.
Rango: 0 ≤ σt < c cot φ (por encima, el vértice de Mohr-Coulomb ya limita la tracción), cualquiera con
φ = 0; fuera, rechazado por su nombre. En la referencia y en Rust; la fila de la tabla gana si hay
corte y σt.

**Lo comprobado**: por fuerza bruta, sobre unos 10 000 tanteos plásticos con ψ = 10°, ψ = 0 y Tresca,
**ningún tanteo tiene más de un retorno válido** (todos los conjuntos activos de uno a tres planos), y
el elegido es ese.

**El test**, `tests/test_mc_tension_v0018.py`, 10 tests: cada retorno cumple sus condiciones escritas
aparte en el test desde Clausen (las superficies activas a cero, las demás sin violar, ordenada, y la
diferencia con el tanteo una combinación no negativa de las direcciones plásticas activas) en las
diez regiones; la región es única; los puntos de la ec. (5.27); la tangente del plano de Rankine es la
ec. (5.28) y la de l_R1 la (5.29), cero en los puntos, y en (x, y) la derivada numérica; una tracción
uniforme llega a σ1 = σt y se queda; donde el corte no actúa, bit a bit sin él; el modo; el rango; Rust
punto a punto. Mutaciones, 6 de 6 cazadas.

## T6 — La caída frágil a residual (2026-12-04)

RF-1, RF-7, D5, D6. Con valores residuales (c_r, φ_r y, si hay corte, σt_r) el Mohr-Coulomb guarda una
variable de estado, la marca del punto roto (`n_state` = 1; sin ellos, 0, y nada cambia). **Sin
fuente del algoritmo** (D5): un punto sin marca cuyo tanteo rompe la superficie **de pico** (por corte
o por tracción) vuelve a la **residual** en ese mismo escalón, con la tangente del retorno residual, y
queda marcado; marcado, es siempre la ley residual. Es lo que suponen las soluciones cerradas del hueco
frágil que lo validan (Park y Kim 2006, tras Brown et al. 1983: un pico elástico y una zona plástica
toda en residual), y la caída por tracción lleva también el corte a residual (la opción del programa
de referencia, D01, queda así siempre activa). El modo de un punto marcado lleva `RESIDUAL`. Un solo ψ
(D6), con ψ ≤ φ_r. La marca se guarda solo al converger el escalón (D2). En la referencia y en Rust;
la fila de la tabla gana si hay residual, c_r, φ_r y σt_r.

**El dominio** (RF-7, `engine/model.residual_problems`), rechazado por su nombre sin corregir nada:
c_r y φ_r juntos; residual no por encima del pico (c_r ≤ c, φ_r ≤ φ, σt_r ≤ σt); ψ ≤ φ_r; un σt_r
exactamente cuando hay corte, en su rango.

**El test**, `tests/test_mc_residual_v0018.py`, 7 tests: elástico hasta romper el pico, residual desde
ese escalón y para siempre (en la superficie residual, con el modo `SHEAR | RESIDUAL`; el escalón
anterior estaba dentro del pico y fuera del residual); un punto marcado es la ley residual aunque el
pico quede lejos; la caída por tracción lleva los tres valores; **residual igual a pico es
perfectamente plástico, bit a bit**; en el anillo grueso, la marca está justo donde el modo dice
`RESIDUAL`, toda la zona plástica marcada, igual con Rust; el dominio; Rust punto a punto con la
marca. Mutaciones, 6 de 6 cazadas.

La mutación de Rust que quedó pendiente en la T4 (la fila circunferencial de su tangente), cazada.

## T7 — Los casos 009 y 010, escritos antes de medir (2026-12-04)

D13. **El valor esperado del caso 009 tiene fuente directa**, que el borrador no tenía: Davis y
Selvadurai (2002), ecs. (5.32)–(5.35), págs. 134–135, N_c = (N_q − 1) cot φ con N_q = N e^{π tan φ}, la
solución exacta del medio sin peso (pág. 177); con φ = 20°, 14.8347 c (su ec. 5.35 imprime 14.84, un
0.04 % más). De Souza Neto et al. (2008, ec. 8.150) dan «≈ 14.8». El caso 010 cita Cox et al. (1961)
por de Souza Neto et al. (ec. 8.153): 20.1 c.

- `validacion/casos/009-prandtl-zapata-c-phi/`: la zapata rígida y lisa del caso 008 con el material
  de de Souza Neto et al. §8.4.3 (E = 10⁴ MPa, ν = 0.48, c = 0.49 MPa, φ = ψ = 20°, asociado), asiento
  impuesto hasta 64 δ_e; **tolerancia del 2 %** (la del caso 008; de Souza Neto et al. quedan a
  +1.4 %) y la meseta; la variante de Drucker-Prager con el ajuste en deformación plana, para la parte
  B; los estudios de dominio (30 y 60 m) y de malla (h0 = 0.5, 0.25, 0.125 m), con sus criterios; el
  no asociado (ψ = 10°) se anota sin criterio.
- `validacion/casos/010-zapata-circular-cox/`: su análogo axisimétrico, radio a = 3 m; la presión
  media es la suma de las reacciones sobre π a² (las fuerzas del anillo entero); **tolerancia del 3 %**,
  porque la referencia viene con tres cifras y de Souza Neto et al. quedan a +2 %.
- `tests/_footing.py`: el material, la P_lim y el análisis, dados.

**El test**, `tests/test_cases_009_010_v0018.py` (en la T7, 3 tests): los valores esperados de los dos
casos; las dos variantes, iguales a 1e-10 en la malla más gruesa de cada estudio, un asiento de
2 δ_e en cuatro escalones, ya plástico.

**El caso 011 (STR-30), escrito también antes de medir**, para la T9: la fuente del hueco frágil es
Park y Kim (2006), leída sobre la página: las tensiones y el radio plástico, ecs. (13)–(17), y el
desplazamiento de su «caso 3», ecs. (34)–(39), que según ellos es el de Reed (1986), la fuente de la
ficha. `comprobaciones/hueco_fragil.py` lo escribe, con el anillo finito de u(b) = 0 como la spec 001
(lo nuestro: el anillo elástico de Lamé y la integración de su ec. 23); comprobado: en el medio
infinito la integración da su ec. (39) a 2.5e-14, y el radio del anillo finito tiende al del infinito
(3.8503, 3.8794, 3.8847, 3.8851 m con b = 40, 100, 400 y 4000 m, frente a 3.8851). **La ficha es
incoherente** y el caso usa q = 100 MPa, la de sus gráficas: con ella c/a = 1.94 y σθ salta en c de
87.6 a 174.2 MPa, lo de las gráficas. Tolerancias: 2 % en las tensiones lejos del salto, c con la
longitud de un elemento, y u(a) al 2 % solo si σz es intermedia en la zona plástica (si no, como la
zona de arista del caso 002, informativa).

## T8 — Los estudios de los casos 009 y 010, y el banco (2026-12-04)

Con el protocolo de sus `esperado.json`, escrito antes de medir (T7), y sin tocar un criterio. Las
salidas, en `spec/completed/008-leyes-plasticas/comprobaciones/estudios_2026-12-04/`.

**Caso 009** (Prandtl con φ = 20°, deformación plana; tolerancia 2 %). P/(N_c c) por asiento:

| δ/δe | h0 = 0.5 m | h0 = 0.25 m | h0 = 0.125 m | 0.25 m, W = D = 60 m |
|---|---|---|---|---|
| 1 | 0.74693 | 0.74139 | 0.73781 | 0.72879 |
| 2 | 1.02492 | 1.01353 | 1.00663 | 1.00765 |
| 4 | 1.02707 | 1.01409 | 1.00681 | 1.01833 |
| 8 | 1.02783 | 1.01431 | 1.00687 | 1.01861 |
| 16 | 1.02839 | 1.01448 | no converge (12 δe) | 1.01879 |
| 32 | 1.02878 | 1.01461 | — | 1.01890 |
| 64 | 1.02900 | 1.01470 | — | no converge (48 δe) |

- **Dominio**: de 30 a 60 m, P(32 δe) cambia un 0.42 % (< 0.5 %): **W = D = 30 m**.
- **Malla**: +2.901 % y **+1.471 %** (mesetas 0.008 % y 0.003 %); la de 0.125 m baja a +0.69 % en 8 δe
  y no converge en 12 δe. **La del caso, h0 = 0.25 m, g = 1.5^(1/4)**, 1924 T6: la primera que cumple.
- **No asociado** (ψ = 10°, sin criterio): no converge en 1 δe (llega a 0.375 de esa fase); en
  0.75 δe, 0.587 N_c c.

**Caso 010** (Cox et al., axisimetría; tolerancia 3 %). P/(20.1 c):

| δ/δe | h0 = 0.5 m | h0 = 0.25 m | h0 = 0.125 m | 0.25 m, W = D = 60 m |
|---|---|---|---|---|
| 1 | 0.73661 | 0.72357 | 0.71553 | 0.73115 |
| 2 | 1.04345 | 1.01481 | 0.99870 | 1.02519 |
| 4 | 1.08539 | 1.04131 | 1.01896 | 1.04914 |
| 8 | 1.09151 | 1.04324 | 1.01943 | 1.05073 |
| 16 | 1.09594 | 1.04464 | 1.01984 | 1.05219 |
| 32 | 1.09922 | 1.04605 | 1.02028 | 1.05353 |
| 64 | 1.10157 | 1.04717 | 1.02073 | 1.05462 |

- **Dominio**: de 30 a 60 m cambia un 0.71 % (< 0.75 %): **W = D = 30 m**, el del caso 009.
- **Malla**: +10.157 %, +4.717 % y **+2.074 %** (mesetas 0.073 %, 0.041 % y 0.017 %). **La del caso,
  h0 = 0.125 m, g = 1.5^(1/8)**, 7696 T6: la primera que cumple el 3 %. Tarda unos 45 minutos.

Lo que se encontró:

- **Con flujo asociado también falla la convergencia sobre la meseta**: la zapata corrida con 60 m en
  48 δe (`LineSearchError`) y con h0 = 0.125 m en 12 δe (`NotConvergedError`). Es la robustez que la
  spec 007 pasó a la 011, ahora con ψ = φ.
- **Dos censos solo fallaban en la suite entera** y se corrigieron con las partes B y C: un caso con
  la malla a `null` tiene que estar en la lista de pendientes, y los modelos de los casos 005 a 007
  se reescriben en el formato 3.

**El banco** (decisión de la propietaria del 2026-12-04: un caso de 45 minutos no puede ir en los
tests; los ejemplos se corren enteros cada cierto tiempo, como en OGR Slip2D, y los tests de la suite
no tienen que ser los ejemplos). Un caso dice dónde se mide con su malla: `"se_corre_en": "banco"` en
su `esperado.json`, con el motivo. Los corre `validacion/banco.py`, que lee del caso el valor
esperado, las tolerancias y las comparaciones y sale con 1 si alguno no cumple; se corre cuando el
programa ha avanzado mucho y antes de cerrar una spec que toque las leyes o el solver
(`validacion/README.md`). Van al banco el 009 (unos 20 minutos con sus dos variantes y los tres
ajustes) y el 010. En la suite queda lo barato: lo que dicen los casos, las dos variantes del motor en
la malla gruesa y, nuevo, `tests/test_bench_v0020.py` (13 tests): los casos que dicen ir al banco son
los que el banco corre; el banco lee del caso los ajustes, la ley y las tolerancias; su veredicto
sigue a los números (dentro, fuera, curva que sigue subiendo, curva que se paró) y su código de salida
también; y mide: la malla gruesa no cumple, y lo dice. 10 mutaciones del banco, 10 cazadas.

**Primera pasada del banco** (2026-12-04, `estudios_2026-12-04/banco_009_2026-12-04.txt`), solo el
caso 009, con su malla: cumple todo (Mohr-Coulomb +1.471 %, meseta 0.003 %; Drucker-Prager en
deformación plana +1.470 %, meseta 0.003 %; el cono exterior 2.388 veces esa carga y el interior
1.155), en 1067 s. **El 010 no se ha corrido todavía con el banco**: su +2.074 % es el del estudio,
medido con las mismas funciones (45 minutos); queda para la pasada del cierre de la spec.

## T9 — El caso 011 (STR-30) no sale: el hallazgo y su porqué (2026-12-04)

**El estudio del caso** (cuarto de anillo en deformación plana, T6, 20 escalones):

| Malla | Error de las tensiones | u(a) | c entre marcas |
|---|---|---|---|
| 8 × 4 | 83.3 % de q | 83 % | no |
| 16 × 8 | 85.2 % | 83 % | no |
| 32 × 16 | 102.1 % | 44 % | no |
| 64 × 32 | 106.6 % | 52 % | no |

Ninguna cumple y el error no baja: según el caso, es un hallazgo. No se afloja nada y el caso sigue
en la lista de pendientes, con su motivo. La propietaria pidió investigarlo y releer el caso. Las
pruebas, en `comprobaciones/estudios_2026-12-04/` (`diag_huecos_bateria.sh` las repite todas;
`diag_huecos_salida.txt`).

**Lo que está bien.** La solución cerrada (las tensiones de Park y Kim son las de Reed que cita la
ficha, releída sobre la página; el anillo finito, comprobado en la T7) y los datos (con la q = 100 MPa
de las gráficas). Y la ley en el punto de Gauss, con sus tests.

**Lo que el caso suponía y no es verdad**: que el cuarto de anillo del caso 002, con las diagonales
de todos los triángulos hacia el mismo lado, seguiría la solución con simetría axial. El modelo de la
ficha es el círculo entero con una malla radial de cuadriláteros de 4 nudos (12 060, y 90 divisiones en
el perímetro): todos los elementos de una corona son iguales.

**Por qué no sale**, de lo más firme a lo más fino:

1. **Con la simetría axial impuesta, la ley y el solver dan la solución.** El mismo problema como
   franja en axisimetría (el hueco es el eje, ε_z = 0, una fila de elementos): tensiones a 36.0 %,
   8.8 %, **1.79 %** y **0.52 %** de q con 8, 16, 32 y 64 elementos, y c entre las marcas. Con 32
   elementos da lo mismo con 1, 5, 20, 40 y 80 escalones (1.79–1.80 %).
2. **El equilibrio de la solución cerrada existe en la malla del caso.** Con los puntos de r < c
   marcados desde el principio (un problema perfectamente plástico, sin ablandamiento), el anillo
   32 × 16 del caso queda a 1.61 % de q, con u(a) uniforme (16 puntos más, junto a c, caen durante el
   cálculo); al final los marcados están en la superficie residual y los no marcados dentro de la de
   pico: cumple todo lo que la ley frágil pide.
3. **Lo que falla es a cuál de los equilibrios se llega: hay muchos.** Con la caída instantánea,
   cualquier conjunto de puntos rotos es admisible si los rotos están en la residual y los demás
   dentro del pico. En una corona, el primer punto que cae baja la tensión circunferencial de sus
   vecinos en θ (están en serie: transmiten la misma fuerza), que así no llegan nunca al pico: quedan
   intactos dentro de la zona rota, y la deformación se concentra en los que cayeron. En la malla
   32 × 16 del caso quedan sin marcar 350 de los 944 puntos de r < c − h, y u(a) va de 0.046 a 0.100 m
   según el ángulo. Es la localización de un ablandamiento sin regularizar; la bibliografía no tiene
   una fuente para citarla.
4. **Lo decide la malla, y los escalones al revés de lo normal.** Con las diagonales alternas (malla
   simétrica respecto de cada línea radial) u(a) sale uniforme (0.0888–0.0893 m con 32 × 16), pero
   siguen quedando puntos intactos y las tensiones a 36 %. Con esa malla y 1 escalón, 0.98 %; con 5,
   8.3 %; con 20, 35.8 %: cuantos más escalones, peor, porque los puntos caen de uno en uno. Y con la
   caída más pequeña el error baja de forma continua (c_r = 30, 25, 15 y 5 MPa: 2.7 %, 3.6 %, 30.5 % y
   81 % en 16 × 8).
5. **Ni en una dimensión es firme tal como está programado.** La marca se decide dentro de las
   iteraciones, y un punto que cae en una iteración se queda caído (su propia deformación crece). En la
   franja, el frente acaba en 4.03, 3.95, 3.91 y 3.87 m con 64 elementos y 320 escalones, 128 y 20,
   256 y 20, y 256 y 80, frente a c = 3.850 m; con 512 elementos no converge.
6. **Un prototipo con las marcas congeladas dentro de las iteraciones** (fuera del motor: se excava
   con las marcas fijas, se marcan los puntos que han llegado al pico y se repite) arregla la franja:
   mismo frente con 2 y con 20 escalones, y 3.865–3.885, 3.870–3.880 y 3.872–3.877 m con 64, 128 y 256
   elementos. En el anillo no basta: con la marca en el punto siguen quedando intactos (22.8 % con
   diagonales alternas, 57.7 % con la malla del caso); con la marca en el elemento y diagonales
   alternas, 16.9 %, 4.2 % y 1.1 % con 8 × 4, 16 × 8 y 32 × 16 (1.0–1.2 % con 1, 20 y 80 escalones).
7. **u(a) no puede dar la de Park y Kim con estos datos**, como preveía el caso: σz no es intermedia
   en casi toda la zona rota (para σr < 21.0 MPa, r < 3.70 m, la tensión está en la arista σz = σθ del
   caso 002). Integrando su ec. (23) con los dos mecanismos de la arista (lo nuestro, un diagnóstico),
   u(a) = 0.08755 m en vez de 0.08200 m. El motor da 0.08898 m, un 1.6 % más: su frente converge a
   3.875 m, un 0.6 % más allá de c (el salto de σθ deja pasar del pico a los puntos vecinos), y u(a) va
   con c a la cuarta.

**Qué significa.** No es un error de la ley en el punto ni del equilibrio: es que la caída instantánea
(D5), tal como está, no fija una solución única, y el caso se escribió para un modelo en el que la de
simetría axial no es la que se alcanza. Qué hacer es decisión de la propietaria (spec 008, tasks.md,
T9): la franja en axisimetría valida la caída con lo que el motor ya tiene; las marcas congeladas la
harían independiente de los escalones; y en un modelo general de dos dimensiones el resultado frágil
depende de la malla, cosa que el programa tendría que decir junto al resultado (regla 12).
