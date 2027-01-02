# El banco de ensayos de laboratorio

> Spec 022, D12–D16 (parte C). Código: `ogr_fem2d/engine/laboratory.py` (el motor, sin unidades y
> en tracción positiva), `ogr_fem2d/model/laboratory.py` (el ensayo del usuario, en kPa y en
> compresión positiva) y la operación `laboratory_run`. El ensayo no se guarda en el proyecto: se
> define, se calcula y se exporta.

## Qué es un ensayo

Un **estado homogéneo** en uno de los dos análisis:

- **axisimetría**, la probeta del triaxial: r, z y θ, con σθ = σr y εθ = εr (u_r/r en un campo
  radial homogéneo);
- **deformación plana**, la del biaxial: x, y, con εz = 0.

Una **tensión inicial isótropa** σ0 (la misma en las tres direcciones normales) y una serie de
**tramos**. En cada tramo, **cada una de las dos direcciones** (la lateral, x o r, y la axial, y o
z) **se controla por su tensión o por su deformación**, con un objetivo **total** al final del tramo
(regla 10; spec 001, D2), al que se llega en `steps` escalones iguales desde donde empieza el tramo.
Las deformaciones se cuentan desde el estado inicial.

| Ensayo con nombre | Lateral | Axial |
|---|---|---|
| `triaxial_compression` | tensión σ0 | deformación, acortamiento |
| `triaxial_extension` | tensión σ0 | deformación, alargamiento |
| `constant_volume` | deformación −εax/2 (axisimetría) o −εax (deformación plana) | deformación |
| `oedometer` | deformación 0 | tensión |
| `uniaxial` | tensión 0 | deformación |
| `pq` (axisimetría) | tensión p − q/3 | tensión p + 2q/3 |

Descarga y recarga son tramos más.

## Los dos niveles

**El punto** (`point_test`): la ley sola. En cada escalón, las deformaciones de las direcciones
controladas por deformación se imponen; las de las controladas por tensión se buscan con Newton y la
tangente consistente de la ley, desde el estado convergido del principio del escalón (como el
solver, de Souza Neto et al. 2008, Box 4.2), hasta 1e-12 de la escala de las tensiones. La primera
iteración es el predictor elástico (la tangente de la ley sin incremento), como la primera
corrección del motor. El escalón de la ley es el que llama el solver: Duncan-Chang, con su escalón
de elementos finitos (`increment`, spec 022, D33), y con `exact=True` con su actualización exacta
(`integrate`, el punto medio resuelto: los caminos de tensión de la fuente, caso 062).

**La probeta** (`element_test`): el cuadrado 1 × 1 apoyado en x = 0 (el eje) y en y = 0, calculado
por `analysis.run` como cualquier modelo, con el elemento que se elija: dos triángulos por la
diagonal (T3, T6), un cuadrilátero (Q4) o una malla de 2 × 2 Q8 (un Q8 solo con 2 × 2 tiene su modo
de energía nula, spec 021, D3). En una dirección controlada por tensión, la presión del objetivo en
su cara (carga de lado normal); **en una controlada por deformación, su campo homogéneo (u = ε x o
v = ε y) impuesto en todos los nudos no sujetos en ella**: la primera iteración del motor mueve solo
los nudos impuestos, y con solo la cara un T6 tiene puntos en tracción en ese tanteo, que una ley con
poca resistencia no puede devolver (el vértice de Drucker-Prager con ψ = 0) o lleva a su vértice,
aunque el ensayo no pase nunca por ahí. Una fase por escalón (`steps` 1, sin cortes, sin búsqueda lineal ni camino
regularizado, tolerancia 1e-10) y una primera con las cargas de σ0, que no mueve nada. **Cada
tramo se calcula desde el final del anterior** (la reanudación de `analysis`, la de `stage_from`:
los mismos números que calcularlo todo; desde la spec 023, cuando los 30 tramos de un ensayo de
`VER-STR-13` hacían el coste cuadrático). Con Cam-Clay (spec 023) y con el endurecimiento y
ablandamiento (spec 024), solo T6 y Q8, los validados.

**El cortante libre** (spec 025, D17; `Test.shear = "free"`): τ = 0 con γ libre, en deformación
plana y con la dirección lateral controlada por tensión en todos los tramos: el biaxial de una ley
que acopla el cortante con las normales (los planos inclinados de una roca diaclasada; la
anisótropa girada de la 022), cuyo estado el cortante sujeto no puede ser. En el punto, γ es una
incógnita más de su Newton, con el objetivo τ = 0; en la probeta, la base apoyada en v con solo el
nudo (0, 0) fijo en u, la presión lateral en las caras x = 0 y x = 1 y la axial como siempre: u =
εx x + γ y queda libre, y su deformación es (u(1, 0), v(0, 1), 0, u(0, 1)). Por defecto, el cortante
sujeto de siempre (`"held"`). La roca diaclasada, solo T6 y Q8, los validados.

**La identidad** (`compare`): la mayor diferencia de las tensiones y las deformaciones de los dos
niveles, cada una relativa a la escala de su clase; **por encima de 1e-8 el banco no vale** y el
resultado lo dice. Medida con la elástica, la anisótropa y Mohr-Coulomb (con plasticidad, descarga y
recarga): del orden de 1e-15 a 1e-11.

## Lo que el banco niega

- Un estado que no es homogéneo con el cortante sujeto: una ley cuyos ejes acoplan el corte (la
  anisótropa con un ángulo que no es 0° ni 90°, una roca diaclasada con planos inclinados: con el
  cortante libre, sí), o una en la que σθ no sale igual a σr en axisimetría (una ortótropa con el
  plano r–θ que no es de isotropía). El punto lo comprueba y lo dice con el tramo y el escalón.
- El cortante libre en axisimetría, o con la dirección lateral controlada por deformación.
- Una tensión que la ley no alcanza (más allá de su resistencia): Newton no converge o la rigidez
  se anula, y se dice con el tramo y el escalón.
- En la probeta, lo que el motor niega: una ley plástica con un elemento y un análisis que ningún
  caso valida (`plasticity_not_validated`).

## Las magnitudes de cada escalón (D16)

En compresión positiva y acortamiento positivo (la conversión, en `model/conventions.py`):

| Columna | Qué es | Fuente |
|---|---|---|
| `sigma_lateral`, `sigma_axial`, `sigma_out` | las tensiones normales; `sigma_out` es σz (deformación plana) o σθ = σr | — |
| `eps_lateral`, `eps_axial`, `eps_out` | las deformaciones; `eps_out` es 0 o εθ = εr | — |
| `p` | (σ1 + σ2 + σ3)/3 | Jaeger, Cook y Zimmerman (2007), ec. (2.153) |
| `q` | √(3 J2) | de Souza Neto et al. (2008), ec. (6.111) |
| `deviator` | σax − σlat, con su signo | JCZ, cap. 6, pág. 151 |
| `eps_v` | ε1 + ε2 + ε3 | JCZ, ec. (2.231) |
| `eps_q` | √(2/3 e:e), e el desviador de la deformación; en el triaxial 2/3 |εax − εlat| | la forma de la deformación equivalente de de Souza Neto et al., ec. (6.167), de la total |
| `sigma1_over_sigma3` | la mayor sobre la menor de las tres, vacía si la menor no es de compresión | — |

La tabla CSV lleva las tensiones en las unidades del modelo, con líneas de comentario que dicen el
material, el análisis, σ0, el convenio y, con los dos niveles, la identidad.

## El corte directo de una junta (spec 042, D18)

Código: `ogr_fem2d/engine/joint_shear.py`, `ogr_fem2d/model/joint_shear.py` y la operación `joint_shear_run`; en la
ventana, *Análisis > Corte directo de una junta*.

**El ensayo**: la junta se carga primero a σ0, sin corte, y sigue una serie de tramos. En cada tramo el deslizamiento va a
un total y la dirección normal se controla por su tensión (la carga normal constante de la caja de corte) o por su
abertura (volumen constante). Todos los objetivos son totales.

**El punto**: la ley de la junta (`joint.update_point`) sola. En un escalón controlado por tensión, la abertura sale de un
Newton escalar dentro de un intervalo. Un punto que llega a su pico y tiene residual se marca y repite el escalón, como en
el solver.

**La probeta**: dos bloques 1 × 1, T3 o T6, con la junta entre ellos, calculados por `analysis.run`. El de abajo está
quieto y todos los nudos del de arriba llevan el u del ensayo; encima, la presión, o, si manda la abertura, el v de su cara
en la junta. Con ν = 0 en los bloques el campo es uniforme, y su E no cambia nada de la junta.

**Lo que comprueba la suite** (`test_joints_bench_v0215`): es el caso 032, en sus seis variantes y en los dos niveles, a
1e-9; a volumen constante, la solución cerrada de la dilatancia, τ = ks·(d_s − Δλ) y σ′ = p + kn·tan ψ·Δλ; y la identidad de
los dos niveles, también con Bandis y con residual.

**Lo que niega**: un objetivo de tensión que no sea de compresión, y controlar por tensión una junta que está abierta, que
no lleva ninguna: primero hay que cerrarla con un tramo controlado por la abertura.
