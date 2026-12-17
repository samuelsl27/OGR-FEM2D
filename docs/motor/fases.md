# Las fases de construcción en el motor

> Spec 012 (D1, D2, D3, D7; v0.0.40). Las decisiones, con su porqué, en
> `spec/completed/012-fases-de-construccion/spec.md`; los campos, en `entrada.md`.

Z&T es Zienkiewicz y Taylor (2000), vol. 1; A09, Alcoverro (2009). Tracción positiva (regla 10).
f_int(e, s) = Σ Bᵀ s w sobre los puntos del elemento e: la rutina `solver.internal_forces` de la
referencia, con el término N/r en axisimetría.

## La carga de una fase

El motor resuelve la fase k sobre sus elementos activos A_k, desde las tensiones con que empieza,
hacia la carga **total** de la fase (spec 001, D2):

    f(k) = f_ext(k) − Σ_{e ∉ A_k} held_e(k) · E_e

f_ext(k) son las cargas de la fase más, en cada elemento activo, su peso (con el material de la
fase) y la fuerza de su presión intersticial (spec 010). La fase lleva a cero el desequilibrio
f(k) − f_int(A_k, σ). Un elemento quitado deja de sumar en f_int y en f_ext, y lo que aportaba al
equilibrio de los nudos que se quedan pasa a ser carga: es la excavación (Z&T, ec. 2.13b, pág. 25),
que el motor no calcula aparte.

## La fuerza de excavación retenida (D1)

Cuando el elemento e sale en la fase r, el motor calcula **su fuerza de excavación**:

    E_e = f_int(e, σ′) − f_masa(e) − f_presión(e)

con las tensiones de sus puntos al empezar la fase r y la carga que llevaba en la fase r − 1 (su
peso con el material de esa fase y su presión). Si sale en la primera fase, con el estado inicial
y la carga que tendría en la primera fase si estuviera activo. Se calcula una vez, con las rutinas
de la referencia (los mismos números en las dos variantes), y **solo si alguna fase la retiene**:
sin `held`, la fase es la de siempre, bit a bit. Viaja con el estado de cada fase
(`StageOutcome.excavation_forces`), así que `stage_from` (las pruebas del SSR) resuelve una fase
con fuerzas retenidas desde una fase anterior.

`held_e(k)`, de 0 a 1, es la fracción de E_e que sigue retenida al final de la fase k, en totales.
Con held = 1, la fase no ve esa excavación (no tiene carga); con held = 1 − λ, ve la fracción λ.
En el hueco de una tensión de campo es dejar en la pared una presión (1 − λ)·p0: el método de
convergencia-confinamiento, que simula la excavación **bajando de forma monótona la presión de la
pared desde la inicial**, primero sin sostenimiento (el efecto del frente) y después con él (A09,
§1; Hoek y Brown 1980, cap. 8; Clausen 2007, §6.7.1, en elementos finitos). Por eso held no sube
mientras el elemento sigue fuera, y un elemento no vuelve con fuerza retenida.

**No se reparte la tensión de campo** (la otra opción de D1, la del programa de referencia). En
elástico da lo mismo; en plástico, repartir el campo carga el terreno alrededor de un hueco
abierto. El caso 024 (Salençon con 6 MPa en la pared) lo distingue: el radio plástico sería 1.58 m
en lugar de 1.23 m.

## Lo que entra en una fase (D2)

Un elemento activo en la fase k y no en la k − 1 (un relleno, o una región excavada que vuelve)
**empieza con tensión y variables internas nulas**; su peso entra como carga de la fase. Una
tensión inicial en un elemento nuevo no se equilibraría con nada y sería una carga sin causa (Z&T,
ec. 2.13b). En la primera fase no entra nada: el estado inicial tiene todos los elementos, y los
inactivos en ella son excavaciones de esa fase.

Un nudo que está en el sistema en la fase k y no en la k − 1 **empieza la fase con desplazamiento
cero**: su desplazamiento es el de después de su colocación. El de uno que vuelve no es el que
guardaba al salir, que era el del terreno quitado. El solver trabaja con el incremento de la fase,
así que el convenio no cambia ninguna tensión. El resultado dice qué nudos y qué elementos
entraron (`entered_nodes`, `entered_elements`).

## El material de cada fase (D3)

`Stage.element_material` da el material de cada elemento en la fase (sin él, el del modelo). Si un
elemento activo en las dos fases cambia de material:

- **conserva su tensión**, que es la del equilibrio;
- **sus variables internas vuelven a cero**: son de una ley y de su historia;
- **sus puntos se devuelven a la superficie de la ley nueva** antes del primer incremento, con la
  proyección de la spec 009 (D4; Ugai 1989, fig. 1), solo en esos puntos (`solve_stage`,
  `project_start` como máscara). El desequilibrio que deja es carga de la fase.

El peso de un elemento es el de su material en la fase: un cambio de peso es carga. El SSR
(`trial_model`) reduce, o copia en elástico, también los materiales de cada fase.

## Las piezas (D7)

Antes de resolver, los elementos activos de la fase se agrupan en **piezas** unidas por sus nudos,
y cada pieza pasa por los movimientos de sólido rígido con sus propios grados restringidos o
impuestos. Una pieza suelta da `InsufficientRestraintError` con sus elementos (`elements`), que el
modelo traduce a regiones. Un modelo de una sola pieza se comprueba como antes, con el mismo
mensaje.

## Instalación y retirada de soportes (D5, para las specs 013 a 016)

Cada objeto estructural (revestimiento, bulón, junta, interfaz) llevará su **fase de instalación**
y, si la admite, la de **retirada**, editables sin borrar el objeto; la retirada, después de la
instalación. **Retirarlo devuelve su fuerza como una excavación**: lo que el objeto aportaba al
equilibrio de los nudos que se quedan pasa a ser carga de la fase, el mismo término de arriba. Qué
pasa con un objeto cuya región se excava se decide en su spec: un revestimiento sigue instalado
(013, D9; si queda suelto, lo dicen las piezas); un bulón con un punto atado o una interfaz sin
ningún elemento activo es un error que lo nombra (014, D8, `bulones.md`), y su pretensado es el
estado con que entra (D5).

## Las identidades que lo comprueban

`tests/test_stages_engine_v0040.py`, con la referencia y con Rust: la columna rellenada (edométrica,
exacta con el T6), la zanja rellenada, el cambio de material (sin carga, con otro peso, a una ley
más débil, las variables), la fuerza retenida (toda, una fracción, en dos fases, con peso), excavar
en una fase o en dos, soltar un apoyo, la pieza suelta y el SSR con todo ello.
