# Las juntas en el motor

> Spec 015 (D2–D7, D11, D13, D14) y, la junta que se abre, spec 053. Código: `ogr_fem2d/engine/reference/joint.py` (el elemento y su
> ley), `ogr_fem2d/engine/analysis.py` (las fases), `ogr_fem2d/mesh/joints.py` (los nudos
> partidos); tests: `tests/test_joints_engine_v0053.py`, `tests/test_joints_stages_v0053.py`,
> `tests/test_joint_gap_v0196.py`. La entrada, en `entrada.md`.

## El elemento

Una junta es un elemento de **espesor nulo** entre dos filas de nudos coincidentes (Vignollet, May y
de Borst 2015, §2): una cara ⁻ con los nudos (a, b) o, con T6, (a, b, m), y una cara ⁺ con
(a′, b′, m′), en el mismo orden. s va de a a b y n es s girado 90° a la izquierda: **la cara ⁺ es la
de la izquierda**. En el par de nudos k, el salto [[u]] = u⁺ − u⁻ tiene

| Magnitud | Qué es |
|---|---|
| δn = n · [[u]] | el salto normal, **positivo al abrirse** |
| δs = s · [[u]] | el deslizamiento, positivo cuando la cara ⁺ va hacia +s respecto a la ⁻ |
| σn, τ | la tracción en los ejes de la junta, **tracción positiva** (regla 10) |

La integración es de **Newton-Cotes en los nudos** (D2; Vignollet et al. 2015, ec. 19; Schellekens y
de Borst 1993): cada par de nudos es un punto de la ley, con peso L/2 · (1, 1) con T3 y
L/2 · (1/3, 4/3, 1/3) con T6 (Simpson), desacoplado de los demás. Así no oscila la tracción a lo
largo de una junta muy rígida, como sí con Gauss. Las fuerzas del par son f⁺ = w (σn n + τ s) y
f⁻ = −f⁺; su rigidez, w Bᵀ D B con D la tangente de la ley. Un sólido rígido no da salto ni fuerza;
un par cuyos dos nudos son el mismo (una punta cerrada) no aporta nada.

**Solo en deformación plana** (D14): en axisimetría se rechaza.

## Las leyes

Cada par se integra desde el estado del inicio del escalón con el incremento de salto de todo el
escalón, como los puntos de los triángulos; la tracción de prueba es t₀ + diag(kn, ks) Δ[[u]], con el hueco sumado
al salto normal si el par estaba abierto (abajo).

| Criterio | Qué hace | Fuente |
|---|---|---|
| Elástica | σn = kn δn, τ = ks δs | — |
| Mohr-Coulomb | Corte a tracción σn ≤ σt (asociado) y Coulomb \|τ\| + σn tan φ ≤ c con el potencial \|τ\| + σn tan ψ: el retorno de Coulomb (4.15) si acaba con σn ≤ σt, si no el de tracción (4.6) si acaba dentro de Coulomb, si no la esquina (4.33), σn = σt y \|τ\| = c − σt tan φ. Tangentes consistentes (4.18), (4.9) y cero en la esquina. Límites: c ≥ 0, 0 ≤ ψ ≤ φ < 90°, 0 ≤ σt ≤ c/tan φ | Lourenço (1996), §4.2, sin ablandamiento |
| Barton-Bandis | \|τ\| ≤ σ′ tan[mín(φr + JRC log₁₀(JCS/σ′), φmáx)] con σ′ = −σn; φr por encima de σ′ = JCS; sin tracción; φmáx = 70° por defecto; el mismo potencial con ψ. El multiplicador, por Newton escalar (la dirección del retorno es fija); la tangente, la continua en el punto final | Barton y Choubey (1977), ec. (2), pág. 4; Hoek (2023), cap. 4 |

**El cierre de Bandis** (spec 042, D16). Con un cierre máximo δm, la rigidez normal crece al cerrarse la junta
(Jaeger, Cook y Zimmerman 2007, ecs. 12.18–12.20, pág. 370, de Bandis, Lumsden y Barton 1983):

    σ′ = kn·δ / (1 − δ/δm),   δ = σ′·δm / (σ′ + kn·δm),   dσ′/dδ = kn / (1 − δ/δm)²

con δ el cierre y kn la rigidez de la junta **sin tensión**. Vale con cualquiera de los tres criterios. A partir de 0.999
δm la curva sigue recta con su tangente: más allá de δm no hay tensión definida, y una iteración puede pasarse. A tracción
es recta con kn. La junta que entra en una fase con tensión entra ya cerrada por ella. Si desliza con dilatancia, el
multiplicador sale de |τ| − ks·Δλ − S(σ′(Δλ)) = 0 por Newton. Sin cierre máximo, la ley es la de siempre, con sus números.

**La junta abierta** (spec 053). Un par se abre cuando su retorno acaba en el corte a tracción o en la esquina.
Abierto **no lleva nada** (σn = τ = 0, sin rigidez, sin factor) y **recuerda su hueco** g, la distancia entre las caras:

- al abrirse, g = σn,prueba / kn: lo que queda de la abertura cuando el muelle kn devuelve lo que llevaba;
- mientras está abierto, el movimiento cruza primero el hueco: σn,prueba = kn (g + Δδn). Si sale positiva, sigue abierto,
  con cualquier σt, porque ya no hay nada que tire;
- si sale 0 o negativa, **las caras se tocan**: g = 0 y se hace el retorno de la tabla con toda la resistencia. Vuelven
  c, φ y σt, o los residuales si el par está marcado. El corte empieza en cero, y el movimiento de ese escalón cuenta
  entero como hecho en contacto.

El contacto con hueco y su penalización son los de Cerfontaine y otros (2015), §3.1, ecs. 2, 5 y 6: no hay presión
mientras hay hueco, y sin contacto tampoco corte. **Que la cohesión y σt vuelvan al cerrarse no lo da ninguna fuente
leída**: es una decisión de la propietaria (2026-12-30). En la fuente de la tabla (Lourenço 1996) la abertura es un
desplazamiento plástico permanente y la esquina conserva c − σt tan φ de corte. Hasta la v0.0.192 el programa hacía eso:
una junta abierta seguía resistiendo y tomaba compresión en cuanto empezaba a volver.

No tienen hueco, y dan lo de siempre, la junta elástica, la que todavía no desliza (abajo) y la de kn = 0.

**La residual** (D7) es una **marca** del par: marcado, la ley usa (c_r, φ_r, σt_r), o JRC = 0 en
Barton-Bandis (τ = σ′ tan φr). Un par sin marcar que acaba el escalón en su superficie (por corte,
por tracción o en la esquina) **llega**: si tiene residual, se marca al converger el escalón y el
escalón se repite (la caída de la spec 008, D5 bis, y de los bulones, 014, D4); si no, es
perfectamente plástico.

**«Desliza desde la fase»** (D7): antes de esa fase, la ley es la elástica. En esa fase la tracción
vuelve a su superficie antes del primer incremento (como el material que cambia, 012, D3): lo que
eso desequilibra es carga de la fase.

El estado de un par: (σn, τ, marca, δn, δs, deslizamiento plástico, modo, hueco), con modo 0 elástico, 1 desliza,
2 abierta. El hueco pasa de una fase a la siguiente y a los ensayos del SSR; una junta que sale de la fase y vuelve entra
con hueco 0.

## Las fases

- **Antes de instalarse**, las copias de un nudo que separa una junta sin instalar son **un nudo**:
  la menor de ellas lleva sus grados, lo que actúa sobre una copia actúa sobre ella y al final de la
  fase todas tienen su desplazamiento. Una junta sin instalar da los mismos números que la malla sin
  partir, bit a bit.
- **Un elemento junta instalado está en la fase si están activos los elementos de sus dos caras**
  (la referencia quita la junta si se excava un lado). Uno que sale deja de sumar y lo que aportaba
  pasa a ser carga (`fases.md`); vuelve, con lo de abajo, si vuelven los dos.
- **Entra en equilibrio** (D5): la tracción de cada par es la media de σ·n de sus dos elementos en
  ese punto, con el campo de cada uno (constante en el T3; en el T6, el lineal por sus tres puntos
  en el centro de los lados, σ(L) = Σ_k σ_k (1 − 2 L_{k+2})); sus saltos, cero. En un campo
  constante o lineal (el gravitatorio) eso no mueve nada, con T3 y con T6 (medido en
  `test_joints_stages_v0053`): el reparto en los nudos del trapecio (constante por triángulo) y de
  Simpson (lineal) es el de los triángulos. Sin la «deformación inicial» de la referencia.
- **Une las piezas** (012, D7): los nudos de sus dos caras van en la misma pieza.
- **Con agua en la fase** (spec 036, D2; antes, el error `joint_water` de la «fase 4»): la junta lleva
  **la presión del terreno**, una sola y continua (de Borst 2017, §3.1): su fuerza es
  ∫B_dᵀ(t_d − p n) dΓ (su ec. 48), t_d la tracción de su ley, **en efectivas**. El término de p no
  depende de u en la fase y pasa a la carga en totales, como la fuerza del agua de los elementos
  (`agua.md`): `analysis.joint_water_force`, Σ_k w_k p_k r_n,k con la regla de Newton-Cotes de la
  junta. p_k, la media de las caras que tienen elemento, cada una el campo de presión de su elemento
  en el punto (constante en el T3, el plano por sus tres puntos en el T6; en una parte de un elemento
  cortado, la media o el plano de los puntos de la parte): con el campo continuo, la del terreno;
  donde cambia de un material a otro, la media de los dos lados (de Borst 2017, pág. 13). **La
  identidad**: con p uniforme y el agua también por fuera, la fuerza de la junta anula la que los
  elementos dejan en sus caras y nada se mueve; sin ella, la junta se cierra (`test_joint_water_v0170`).
  **En una fase acoplada**, una junta lleva el exceso de sus caras, abajo; la presión de la
  fase (la de la 010 bajo el exceso), como arriba.
- **El exceso dentro de la junta** (spec 042, D26; `analysis._joint_excess`, `SystemCoupling.joints`): en cada
  par, la media de las caras que lo tienen (de Borst 2017, pág. 13), con t = t_d − p n (ec. 31) y la fuerza
  ∫B_dᵀ(t_d − p n) dΓ (ecs. 47–48). p es una incógnita, así que entra en Q con la fila del salto normal en el
  lugar de mᵀB. En las filas de p, el mismo término es el agua que toma la junta que se abre: sale del terreno
  de al lado, como en un terreno que se dilata. Sin flujo a lo largo ni a través. Un elemento que ya no se
  acopla conserva su exceso, y su parte en la junta pasa a la carga. El caso 102.
  **Una junta elástica también lo lleva** (v0.0.218, pendiente 042-01): es la misma junta que una Mohr-Coulomb
  que no llega a su resistencia. Con la carga recién puesta sobre un terreno sin drenar el agua la toma toda, y
  la junta no se cierra hasta que el exceso se disipa: el caso 094. Hasta la v0.0.217 trabajaba en totales.
  **Lo que tiene de aproximado**: la presión de la junta no es una incógnita suya, sino la media de sus caras, así que en
  una carga instantánea una junta que recibe tensión efectiva se cierra, y esa agua entra en los elementos de al lado. Va con
  1/kn: en el caso 049 (kn = 10⁶ kPa/m), 4·10⁻⁵ de q.

## El SSR

`strength_reduction.trial_model` reduce la ley de cada junta marcada (`JointLaw.ssr`, por defecto
sí; D11): Mohr-Coulomb con las reglas de los materiales (`reduction.py`: c/F, arctan(tan φ/F), ψ
igual, σt/máx(F, 1), la residual igual); Barton-Bandis con su resistencia dividida por F en cada σ′
(tan φ total/F) y ψ igual. La identidad: un bloque sobre una junta inclinada β, con c = 0, desliza
en F = tan φ/tan β.

## Los resultados

Por fase y por elemento junta (`StageOutcome.joint_values`, `None` fuera de la fase): por par,
(σn, τ, δn, δs, deslizamiento plástico, modo, marca), tracción positiva, los saltos totales desde
que entró, el modo del último escalón convergido. `joint_states` guarda el estado para la fase
siguiente.

## Los casos (spec 015, D16)

En `validacion/casos/`, con sus tests en `tests/test_cases_030_033_v0057.py`:

- **030** (VER-STR-28): una junta radial desde la pared de un túnel en el campo de Kirsch; σn y τ
  de la junta frente a Kirsch proyectado. La casi rígida, dentro del 1 % (la identidad «junta muy
  rígida = medio continuo»); la de la ficha, σn dentro del 3 % y τ en la pared al 3.44 % del mayor
  |τ| (la perturbación de la junta flexible junto a la pared libre: un hallazgo, con su porqué).
- **031** (VER-STR-06 y VER-STR-27): la columna con una junta, la (3.28) de Jaeger, Cook y
  Zimmerman; STR-06 acotada por carga, STR-27 por la meseta con desplazamiento impuesto.
- **032** (VER-JNT-23): el corte directo de tensiones uniformes con las cuatro fases de la ficha,
  ψ = 0 a 30°, una residual y Barton-Bandis: la ley exacta (3·10⁻¹⁵) en todos los pares (RF-7).
- **033** (VER-STR-26): la roca y las juntas en serie (JCZ 12.15), dibujadas en un modelo.

Los de la junta que se abre (spec 053), en `tests/test_cases_095_098_v0196.py`:

- **095**: el ciclo de doce fases que abre la junta, la mueve abierta y la cierra, con cuatro leyes, en forma cerrada
  (6.8·10⁻¹⁰).
- **096**: un bloque que se empuja, se suelta y se empuja al revés: la longitud comprimida 3 (B/2 − e) y, al soltarlo, la
  base otra vez a N/B.
- **097**: su factor de seguridad por SSR, con la cohesión solo donde hay contacto (USACE, EM 1110-2-2100, 2005, §5-2.c):
  3.586, 2.211, 1.469 y 1.148, frente a 3.591, 2.200, 1.462 y 1.146 a mano.
- **098**: el mismo bloque con una junta que tira hasta σt y se rompe.

## Lo que la spec dejó fuera (D1)

El hiperbólico, la dilatancia con límite o direccional, la rigidez normal no lineal de Bandis, las
redes estadísticas, el bulón-junta y la axisimetría.
