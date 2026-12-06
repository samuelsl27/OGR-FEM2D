# OGR FEM2D v0.0.35

**Spec 011, parte E: el retorno con término viscoso en la referencia en Python** (D15, D16). En
`main`, sin tocar `rust/`. El programa no cambia todavía: η̄ vale 0 en todas las leyes, y nada del
modelo lo pone a otro valor hasta la parte G.

## E1: Mohr-Coulomb (2026-12-06)

`engine/reference/mohr_coulomb.py`. La ley lleva un parámetro nuevo, `viscosity`, que es η̄ = η/Δt
en unidades de tensión y vale 0 por defecto. Con η̄ > 0, en cada superficie activa se cumple
Φ_k(σ) = η̄ Δγ_k en lugar de Φ_k = 0.

**La fuente**, leída sobre la página:
- Hageman, Sabet y de Borst (2021), ec. (17b), pág. 6;
- de Souza Neto et al. (2008), ec. (11.97), pág. 466, con ϵ = 1;
- Duretz, de Borst y Le Pourhiet (2019), ec. (15), pág. 5, con H = 0.

En cada retorno lineal, η̄ se suma a la diagonal de sus ecuaciones. En la tangente entra donde
entraría un módulo de endurecimiento (Duretz, ec. 18).

**Lo que tiene fuente y lo que no.** El plano principal es el caso de una superficie, el de esas
fuentes. **Sin fuente para Mohr-Coulomb** (D16): las aristas y las superficies de Rankine del corte
llevan un término por mecanismo, y el único análogo leído es el de los monocristales (de Souza Neto,
ecs. 16.91–16.92, pág. 724). Así lo dicen el docstring y el test. El vértice con η̄ > 0 se rechaza,
también con ψ > 0, porque tampoco tiene fuente; D16 solo nombraba el de ψ = 0, que se sigue
rechazando como siempre.

**Lo que cambió al escribir los tests: dos defectos del primer borrador, corregidos antes del
commit.** Con viscosidad, la superficie activa queda fuera por η̄ Δγ, y dejan de valer dos atajos
del retorno sin viscosidad:
- **El plano principal ya no acota a los demás.** Un retorno al plano ordenado podía dejar violada
  una arista vecina. Ahora, con η̄ > 0, cada superficie inactiva se comprueba (Kuhn-Tucker).
  - En la arista, además, los dos multiplicadores tienen que ser no negativos, y si la arista que
    elige SUMC no los cumple se prueba la otra.
  - En el corte se comprueban todas las superficies inactivas, no solo el plano principal y la de
    σ₁.
- **La esquina del corte tiene cuatro juegos de tres superficies.** Sin viscosidad la tangente de
  un punto es 0 con cualquiera, y se tomaba el primero. Con viscosidad no es 0 (P = I − D_A (G D_A +
  η̄ I)⁻¹ G), y hay que tomar el juego que eligió el retorno: `principal_derivatives` recibe el trial
  y lo busca.

Con η̄ = 0 todo sigue por el camino de antes.

**Con η̄ = 0, los mismos bits.** Comparado con la ley de la v0.0.34, leída de git y cargada en el
mismo proceso: **240 000 de 240 000** actualizaciones dan las mismas tensiones, región,
multiplicadores y tangente, bit a bit. Eso cubre ψ = 0, 10° y 30°, con y sin corte, en deformación
plana y en axisimetría.

**Hallazgo (regla 6), sin corregir: hay trials sin retorno viscoso con los conjuntos programados.**
- Medido con 5000 trials por combinación: ψ = 0 y 10°; η̄ = 0.05, 0.2 y 2 G; con y sin corte.
- Sin corte y con η̄ ≤ 0.2 G, ninguno, salvo los que ya iban al vértice.
- Con η̄ = 2 G: 3 de unos 35 000, retornos que sin viscosidad van a una arista o al plano.
- Con el corte: unos 60 de los 77 trials de la esquina y 6 de los 96 de la arista de Rankine.

Lo que piden son más superficies activas que sin viscosidad: los tres planos de Mohr-Coulomb a la
vez (el análogo viscoso del vértice) o cuatro superficies en la esquina del corte. Ninguno tiene
fuente, y no se programan. El punto falla, y el incremento se parte como hoy con el vértice de
ψ = 0. Si eso impide converger lo mide la parte G.

**El test**: `tests/test_viscous_return_v0035.py`, 11 tests.
- **Cada retorno viscoso cumple sus condiciones.** Están escritas en el test, aparte de la ley (los
  planos de la pág. 297, los flujos de las ecs. 8.54–8.59 y Clausen, ec. 5.25): trial − σ =
  Σ Δγ_k D n_k con Δγ_k ≥ 0, cada activa en Φ_k = η̄ Δγ_k, las inactivas sin violar y σ ordenada.
  Se comprueba en nubes que llegan al plano, a las dos aristas y a las regiones del corte.
- **Un trial en el que SUMC elige la arista izquierda** y el retorno viscoso es el de la derecha.
- **El estado queda fuera de la superficie** (de Souza Neto, Remark 11.3), con un Δγ menor que el
  del retorno sin viscosidad.
- **La tangente es la derivada numérica**, en deformación plana, en axisimetría y con corte.
- **El vértice con viscosidad se rechaza**, y el de ψ = 0 como siempre.
- **η̄ = 0 dado explícitamente es la misma ley.**

Mutaciones, 6 de 6 cazadas: η̄ dos veces en el plano; η̄ en un solo mecanismo de la arista; la
tangente del plano sin η̄; no probar la otra arista; el corte comprobado como sin viscosidad; la
tangente de la esquina con su primer juego. La de la otra arista sobrevivió a la primera versión del
test, y por eso se añadió el trial que la necesita.
