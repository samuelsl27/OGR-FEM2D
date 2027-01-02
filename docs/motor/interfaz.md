# La interfaz estructural, el pilote, el geosintético y el enlace axial en el motor

Spec 016, D4–D9 (`spec/completed/016-interfaz-estructural-y-contornos-infinitos/`). El código de
referencia, `ogr_fem2d/engine/reference/joint.py` (la junta, de la spec 015, `juntas.md`) y
`link.py` (el enlace); lo usan todas las variantes (D17). Tracción positiva (regla 10); por metro
fuera del plano.

## La junta con una cara de revestimiento (D4, D9)

Una interfaz estructural es un revestimiento (vigas de la 013) con una junta a uno o a los dos
lados. En el motor, `Joint.liner` dice qué cara («minus» o «plus») es la del revestimiento: sus
nudos son nudos de vigas; su elemento, el triángulo de ese lado, o `None` cuando el revestimiento
tiene nudos propios (entre dos juntas). La junta está en una fase si está instalada y el elemento
de su **otra** cara está activo (así la junta de la pared de un túnel sigue cuando se excava el
hueco). **Entra** (`analysis.joint_initial_states`):

- con la tracción σ·n de la otra cara cuando la del revestimiento no tiene elemento (el revestimiento
  entre dos juntas: las dos tracciones se equilibran sobre él);
- con la media de las dos (la 015) cuando el elemento del revestimiento está activo (el
  revestimiento sobre el terreno);
- **sin tracción** cuando no lo está (el revestimiento frente a una excavación: el contacto empieza
  descargado, y la fuerza de lo que se excava es la carga, como el revestimiento adherido de la 013).
  Con la tracción del terreno, el revestimiento se llevaría de golpe toda la tensión de campo.

**Donde se abre** (spec 053). La ley es la de `juntas.md`: el contacto de un revestimiento, el fuste de un pilote y las
caras de un geosintético no llevan tracción ni corte donde se separan, recuerdan su hueco y vuelven a cargar cuando se
tocan. Un geosintético suelto por las dos caras no tiene rigidez a través, y el cálculo se para (rigidez tangente
singular), como antes.

**Lado curvo.** La pared de un túnel es un arco: el nudo intermedio de un lado de seis nudos está
sobre él, fuera del centro de la cuerda. El lado es entonces la cuadrática x(η) de sus tres nudos y,
en el par k, los ejes son los de su tangente x′(η_k) y su peso el de Simpson por |x′(η_k)|: la
rotación R de Vignollet, May y de Borst (2015, ecs. 16–17) tomada en cada punto de la regla, como en
sus interfaces curvas (isogeométricas). Un lado con el nudo intermedio en el centro (a 10⁻⁹ de su
longitud) es el recto de la 015, con sus números; uno con el intermedio fuera de la mitad central
de la cuerda, error (Zienkiewicz y Taylor 2000, §9.2, Fig. 9.6).

**La escala** (D7). `Joint.scale` multiplica la parte **tangencial** de las fuerzas y de la rigidez
de la junta; la normal queda entera; las tracciones y los saltos de los resultados no cambian. El
fuste de un pilote: perímetro / (2S), porque las dos caras de la malla son el perímetro de un pilote
cada S metros. *Decisión de la propietaria del 2026-12-08 (caso 036)*: con la junta entera escalada,
la componente normal también lo estaba, y para equilibrar el terreno que converge sobre la línea del
pilote la tensión normal subía unas 9 veces (el pilote aguantaba 3 veces la carga de Coulomb); con
la normal entera, un muro en deformación plana, σn sigue la del terreno y la meseta queda a +0.5 % y
+1 % de la de Coulomb.

## El enlace axial (D6)

Entre los nudos a y b, por la dirección unitaria e (de a a b; dada cuando coinciden), de longitud L
(la de a a b; 1 cuando coinciden: su deformación es entonces una apertura). ε = e·(u_b − u_a)/L,
positiva al alargarse; k, la fuerza por unidad de ε; fuerzas −N e en a y +N e en b; rigidez
(k_t/L) [e eᵀ, −e eᵀ; −e eᵀ, e eᵀ] (Crisfield 1991, §2.1). La ley (de Souza Neto et al. 2008, Box
6.1 y 7.1, con un lado de holgura):

    N = k (ε − εp), recortado a 0 en el lado que no resiste (la HOLGURA) y al tope en el otro

- la **holgura no es plasticidad**: εp no cambia, y el enlace vuelve a resistir al recuperar su
  longitud (un geosintético que se empujó, la punta de un pilote que se levantó);
- en el **tope**, εp crece (el retorno de Box 7.1); con una residual menor, el enlace que lo pasa
  sin marcar se marca al converger y el escalón se repite (la caída frágil de la 008, D5 bis, como
  los bulones de la 014).

El estado: (N, ε, εp, marca, modo), el modo 0 elástico, 1 holgura, 2 en el tope. Lo usan:

- **el geosintético** (D5): un enlace entre cada dos nudos consecutivos de su línea, k = J (N = J ε),
  holgura a compresión, tope a tracción con su residual (o elástico);
- **la punta del pilote** (D7): un enlace de longitud nula entre el último nudo del pilote y el del
  terreno, por la dirección del pilote, k = kb·Ab/S, holgura a tracción, tope a compresión Qb/S.

- **el muelle a tierra** de un vértice (spec 042, D14): un enlace del nudo consigo mismo (`Link.ground`), que tira de él
  hacia donde estaba con kx o ky por metro (en axisimetría, de todo el anillo). En cada componente es un enlace elástico
  sin límite. Instalado en una fase, empieza en cero; quitado, deja de sujetar. Cuenta como apoyo: un modelo que solo se
  sujeta con muelles tiene solución. En una fase dinámica es el muelle de la spec 028.

Los enlaces se instalan por fase (`Stage.links_active`); uno que entra lo hace en cero; su estado
pasa de una fase a la siguiente. Unen sus nudos en las piezas. En el SSR, sin reducir (D10).

## Las identidades (en la suite)

- El túnel del caso 025 con el revestimiento sobre copias de los nudos de la pared y una junta entre
  ellos y el terreno: con juntas muy rígidas, el adherido (10⁻⁴); con ks = 0, ninguna junta lleva
  cortante y N es el deslizamiento total de Schwartz y Einstein (1980, ec. 2.3a) a menos del 1 % con
  la malla del 025 (0.2 %).
- Una junta curva en un campo hidrostático entra en equilibrio y nada se mueve; un revestimiento
  entre dos juntas, también.
- **El anillo con agua fuera** (caso 100): con una interfaz que no aguanta tracción, N = p·r sin que cuente el terreno; con
  una que la aguanta, el reparto entre el anillo delgado, la interfaz y el terreno de Lamé.
- **Los muelles** por estática, fase a fase: la fuerza de cada uno, k·u desde que entró.
- El enlace en un ensayo uniforme: elástico, holgura y vuelta, tope y residual; su tangente, la
  derivada; en un modelo, su fuerza es la diferencia de las reacciones.
