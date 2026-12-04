# OGR FEM2D v0.0.19

**Fase 2, spec 008, parte B: Drucker-Prager y Hoek-Brown generalizado** en el motor, la referencia y
Rust. En la rama `dev/leyes-plasticas`. Este archivo cuenta lo que fue entrando, tarea a tarea.

## T11 y T12 — Drucker-Prager (2026-12-04)

**La ley** (D7), `engine/reference/drucker_prager.py` y `rust/src/drucker_prager.rs`, de de Souza
Neto, Perić y Owen (2008) leído sobre la página: la superficie (6.121), los tres ajustes a
Mohr-Coulomb (6.122)–(6.124), el potencial no asociado (6.162)–(6.165), el retorno a la parte lisa
y al vértice (8.112)–(8.123) con c constante (forma cerrada, Remark 8.4) y la tangente consistente
(8.132)–(8.133), cero en el vértice (8.140). Perfectamente plástica, sin estado; en deformación plana
con T6. El ajuste por defecto es el de deformación plana (6.124): es el que da la carga de Prandtl en
el ejemplo de dSN §8.4.3. El modo es `SHEAR` en el cono y en el vértice.

Lo que se encontró al leerlo:

- **Las ecs. (8.118) y (8.120), impresas, tienen las barras de α y β cambiadas** (p. 327): ponen el
  vértice en c ξ/η̄, que con ψ < φ no está sobre la superficie. La subrutina SUDP (p. 336, líneas
  114–115) tiene α = ξ/η̄ y β = ξ/η, que es lo que dice la función de fluencia (Φ = 0 con J2 = 0 da
  p = c ξ/η). Manda SUDP; el test lo comprueba con ψ ≠ φ.
- **La p. 349 llama «de extensión» al cono exterior**; la p. 167 y las ecs. (6.122)–(6.123) dicen lo
  contrario. El test escribe los ajustes aparte y comprueba que el exterior toca a Mohr-Coulomb en su
  meridiano de compresión (σ1 = σ2 > σ3, tracción positiva) y el interior en el de extensión.
- **Con ψ = 0 el retorno al vértice «no tiene sentido»** (p. 327): se rechaza con `ReturnMappingError`,
  como el Mohr-Coulomb.

**Rust da lo de la referencia bit a bit**, punto a punto, con los tres ajustes (el índice del ajuste
va en la fila del material).

**El test**, `tests/test_drucker_prager_v0019.py`, 9 tests: los ajustes frente a (6.122)–(6.124)
escritas aparte y su vértice común c cot φ; los meridianos de contacto; cada retorno contra sus
condiciones (Φ = 0, desviador escalado, presión p_trial − K η̄ Δγ; en el vértice J2 = 0 y p = c ξ/η);
la tangente frente a la derivada numérica, elástica dentro y cero en el vértice; Rust igual punto a punto y en el anillo grueso de la spec 001 con dos ajustes; el
dominio (ψ > φ, c < 0, un ajuste desconocido, axisimetría y T3, rechazados por su nombre).
Mutaciones, 5 de 5 cazadas: el exterior y el interior cambiados; η̄ tomado como η (asociado siempre);
el vértice del texto impreso; el término volumétrico de la tangente sin η̄; Rust sin el índice del
ajuste.

**La variante Drucker-Prager del caso 009** (T12, 2026-12-04), con la malla y el dominio que fijó la
de Mohr-Coulomb (T8: W = D = 30 m, h0 = 0.25 m): con el ajuste en deformación plana, **P_lim a
+1.470 %** de N_c c y meseta 0.003 % (el Mohr-Coulomb, +1.471 %): dentro del 2 %. El cono exterior da
2.4227 N_c c y el interior 1.1724 N_c c (mesetas 0.006 % y 0.004 %), los dos por encima: tres ajustes,
tres cargas (35.9 c, 17.4 c y 15.05 c; de Souza Neto et al. dan 35.7, 17.3 y 15.0 con su malla). El
caso va al banco (`validacion/banco.py`, changelog v0.0.18, T8), que mide las dos variantes y los
tres ajustes; en la suite, `tests/test_bench_v0020.py` comprueba en la malla gruesa que el ajuste en
deformación plana da la carga del Mohr-Coulomb dentro de la tolerancia de la meseta, y los conos más.

## T13 y T14 — Hoek-Brown generalizado (2026-12-04)

**La ley** (D8), `engine/reference/hoek_brown.py` y `rust/src/hoek_brown.rs`, de Clausen (2007),
capítulo 6, leído sobre la página: el criterio (6.7) con tracción positiva y σ1 ≥ σ2 ≥ σ3; el vértice
σa = s σci/mb (6.8); las aristas l1 (σ1 = σ2) y l2 (σ2 = σ3), (6.11)–(6.12); el potencial (6.13) con
sg = s, ag = a y mg el parámetro de dilatancia, 0 ≤ mg ≤ mb; los retornos de §6.3 a la superficie, a
las aristas con la regla de Koiter y los potenciales vecinos (6.48)–(6.52), y al vértice (6.33)–(6.41);
el paso atrás hacia el vértice de (6.24) con ρ = 0.9; dkg/dσ1 (6.43). Cada retorno es un sistema
implícito resuelto por Newton en todas sus incógnitas; la región se elige en el orden de §6.4.2 (la
superficie; l1 si deja σ2 ≥ σ1, l2 si deja σ2 ≤ σ3; el vértice si ninguna, y solo si su corrector cae
en el cono de las direcciones del vértice). La tangente consistente sale del mismo sistema (teorema
de la función implícita), con el término de rotación del Mohr-Coulomb; cero en el vértice. El modo es
`SHEAR` en la superficie y las aristas y `TENSION` en el vértice (la resistencia biaxial a tracción).

**La caída frágil a residual** (D5) es la regla del Mohr-Coulomb: una variable de estado, la marca; un
punto sin marcar que rompe la superficie de pico vuelve a la residual (mb_r, s_r, a_r, el mismo mg) en
el mismo escalón y queda marcado.

Lo que se encontró al programarlo:

- **Las normales de los planos que limitan la región del vértice tienen que orientarse**
  (6.33)–(6.38): el producto vectorial las da con un signo que depende del orden de los factores y de
  los parámetros. Se orientan hacia la región del vértice, la que contiene el eje hidrostático más
  allá de él (suma de componentes ≥ 0). Quitar la orientación de la del plano p_IV-II resultó una
  mutación equivalente en los estados del test (con sus tres juegos de parámetros sale ya orientada);
  la del plano p_IV-III, no, y el test la caza.
- **Con mg = 0 el retorno al vértice no es posible**, como con ψ = 0 en Mohr-Coulomb: se rechaza.
- **Newton puede caer exactamente en el vértice**, donde la derivada del potencial no existe: ese
  retorno se da por no encontrado y se prueba el siguiente.

**Rust da lo de la referencia** a 7e-15 (las mismas operaciones en otro orden), con la marca.

**El test**, `tests/test_hoek_brown_v0019.py`, 10 tests: cada retorno contra sus condiciones escritas
aparte (f = 0 y trial − σ = Δλ D b con Δλ ≥ 0; en las aristas con los dos multiplicadores ≥ 0; el
vértice en (σa, σa, σa)), con a = 0.55 y a = 0.5, asociado y no, y con s = 0; la elección de Clausen;
a = 0.5 es el Hoek-Brown de 1980 en la forma de Clausen; mg = 0 no llega al vértice; la tangente frente
a la derivada numérica en la superficie y en las aristas; la caída a residual, marcada; Rust igual punto a punto y en el anillo grueso, con y sin caída y con las marcas; el
dominio (a fuera de [0.5, 1), mg > mb, residual por encima del pico, mg > mb_r, axisimetría,
rechazados por su nombre). Mutaciones, 6 de 6 cazadas y una equivalente (arriba): el potencial tomado
como el criterio; el vecino de l1 el de l2; sin el paso atrás de (6.24); la normal del plano p_IV-III sin
orientar; la caída juzgada con el residual; Rust sin la fila residual.

## T15 — El caso 012 (STR-03) no sale: el hallazgo (2026-12-04)

El caso se escribió antes de medir (commit `dfcf0c6`): Hoek y Brown (1980), ecs. (92)–(106), leídas
sobre la página, en el anillo finito; a = 1 m, b = 20 m, σci = 100 MPa, pico mb = 2.515, s = 0.003865,
residual 0.5 y 1·10⁻⁵, mg = mb_r; c = 2.1453 m. **El estudio**: tensiones a 21.8 %, 19.7 % y 58.7 % de
q con 8 × 4, 16 × 8 y 32 × 16, y la de 64 × 32 no converge (escalón 34). Ninguna cumple y el error no
baja: hallazgo; el caso sigue en la lista de pendientes.

Es el mismo del caso 011 (changelog v0.0.18, T9: la caída instantánea no fija una solución única y en
el cuarto de anillo la de simetría axial no es la que se alcanza), y aquí hay dos cosas más, que se
ven con una malla de diagonales alternas, donde no queda ningún punto intacto dentro de la zona rota:

- **El frente acaba entre 2.2 y 2.4 m y no en 2.145 m**, con el motor y con el prototipo de marcas
  congeladas, y lo mismo pasa con los puntos de r < c marcados desde el principio (4.7–4.8 % de q con
  32 × 16 en los tres; con 64 × 32 el frente está en 2.31–2.36 m). El residual casi no tiene resistencia sin confinamiento (s_r = 10⁻⁵: 0.32 MPa en la pared
  sin presión interior), y la tensión radial arranca desde la pared con pendiente casi nula: con
  s_r = 0, dσr/d ln r = √(m_r σci σr) tiene dos soluciones desde σr = 0. Lo que la malla retrasa ese
  arranque en la pared desplaza toda la zona rota hacia fuera.
- **mg = mb_r fue una mala elección mía**: «asociado» en esa superficie residual es una dilatancia de
  hasta 80 en la pared (1 + a mg (mg σ3/σci + s)^(a − 1) con σ3 = 0), y u(a) sale del orden del radio
  (0.4–1.4 m con a = 1 m) y distinta según el ángulo. Las tensiones de la solución no dependen del
  flujo; lo que el modelo es capaz de aproximar, sí. Con mg = 0.02 el flujo no asociado no converge
  (robustez, spec 011). La ficha da «0°, 30°» sin decir a cuál corresponden sus figuras.

Además, la ley de Hoek-Brown solo está en deformación plana (D12): la franja en axisimetría que da la
solución del caso 011 no se puede montar para este sin ampliarla.

**La identidad de GHB con a ≥ 0.5 en un anillo** (Carranza-Torres 2004): pendiente.

## El motor y la interfaz de las variantes

`interface.py` nombra las clases 2 (Drucker-Prager) y 3 (Hoek-Brown) de la tabla de materiales; el
solver de la referencia las conoce (`solver.LAWS`) y `engine/model.py` las valida (RF-7):
Drucker-Prager con c ≥ 0, 0 ≤ ψ ≤ φ < 90° y un ajuste conocido; Hoek-Brown con σci > 0, mb > 0,
0 ≤ s ≤ 1, 0.5 ≤ a < 1 (Hoek, Carranza-Torres y Corkum 2002) y 0 ≤ mg ≤ mb, y los residuales los tres o
ninguno, no por encima del pico y con mg ≤ mb_r. Nada se corrige. Las dos leyes, solo con T6 en
deformación plana hasta que un caso valide otra cosa (D12).
