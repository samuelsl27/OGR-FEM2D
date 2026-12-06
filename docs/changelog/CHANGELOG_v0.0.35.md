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

## E2: Drucker-Prager (2026-12-06)

`engine/reference/drucker_prager.py`. La ley lleva el mismo parámetro, `viscosity`, con 0 por
defecto.

**La fuente**: Duretz, de Borst y Le Pourhiet (2019), ec. (15), pág. 5, leída sobre la página,
Δλ = F(σ_trial) / (G + K sin φ sin ψ + η^vp/Δt + H). Su Drucker-Prager es el del motor con η =
sin φ, ξ = cos φ y η̄ = sin ψ. Con la notación de de Souza Neto (ecs. 8.112–8.117) y H = 0:
**Δγ = Φ(σ_trial) / (G + K η η̄ + η_v)**. En la tangente, el término entra en la A de la ec. (8.132),
donde iría el endurecimiento: Duretz, ec. (18), lo pone en el mismo denominador que H. El vértice
con viscosidad se rechaza, porque no tiene fuente (ni Duretz ni Hageman lo tratan con un retorno).

**Con η_v = 0, los mismos bits**: 180 000 de 180 000 actualizaciones frente a la v0.0.34, con los
tres ajustes y ψ = 0, 10° y 30°.

**El test** (4 tests más en `test_viscous_return_v0035.py`):
- el Δγ de la ec. (15), en más de 1000 retornos al cono con los tres ajustes, dos ψ y tres η_v;
- el estado fuera del cono por η_v Δγ, y la presión de la ec. (8.105);
- la tangente es la derivada numérica;
- el vértice con viscosidad se rechaza;
- η_v = 0 es la misma ley.

Mutaciones, 4 de 4 cazadas: Δγ sin el término o con él dos veces; la tangente sin él; el vértice
viscoso tomado como el de sin viscosidad.

## E3: la columna y los rechazos (2026-12-06)

- **La columna**: η̄ cruza en la **última columna** de la tabla de materiales (`interface.VISCOSITY`,
  la 15 de 16), la misma para todas las leyes. La frontera no cambia, y la de una ley sin término
  vale 0. `material_row` la escribe, y `from_row` de Mohr-Coulomb y Drucker-Prager la lee.
  `MATERIAL_COLUMNS` la llama `viscosity`.
- **Los rechazos de D15**, con su mensaje:
  - un término negativo (MC y DP);
  - un Mohr-Coulomb con caída frágil y término viscoso;
  - una fila de Hoek-Brown con término viscoso.
- **Rust** rechaza una tabla con término viscoso hasta la parte F. Lo comprueba en `compiled.py`,
  sin tocar `rust/`. La variante NumPy, que no se mantiene (spec 002, D4), lo rechaza siempre. Una
  tabla de otra anchura sigue rechazándose por la anchura, como antes.
- La referencia, preparada con una tabla con término viscoso, integra la ley viscosa: las mismas
  tensiones que `mohr_coulomb.update`, bit a bit.

**El test**: 6 tests más en `test_viscous_return_v0035.py`. Mutaciones, 7 de 7 cazadas: la fila sin
el término; `from_row` de MC y de DP sin él; Rust lo acepta; Hoek-Brown lo acepta; la caída frágil lo
acepta; un término negativo aceptado.

## E4: el punto de Gauss (2026-12-06)

La regla 8, antes de usar la ley en un modelo. Son 5 tests más en `test_viscous_return_v0035.py`.

- **La relajación con la deformación fija.** En el plano, la sobretensión baja Φ_{k+1} = Φ_k η̄ /
  (a + η̄), a 1e-11. Es el Euler implícito de la relajación exponencial de de Souza Neto, ec.
  (11.33), pág. 445, con a en el lugar de E y η en el de μσ_y. Con n pasos de un mismo pseudotiempo,
  el cociente converge a exp(−aT/η) con orden uno: el error baja a la mitad al doblar n.
- **η̄ ≡ 4h en el plano.** La tangente viscosa es la familia con endurecimiento de Vermeer y de
  Borst (1984), a 5e-16 del módulo con ψ = 0. El tensor acústico da det Q < 0 con 0.98 η̄_c y > 0
  con 1.02 η̄_c, para ψ = 0, 10° y 20°, con η̄_c = 4 h_c = E (sin φ − sin ψ)² / (4 (1 − ν²)) (su
  ec. 8.7). Con el material de los casos y ψ = 0 es 0.15625 G, lo que midió el prototipo de la 007.

**Hallazgo (regla 6): la relajación en un punto no siempre termina en el retorno sin viscosidad.**
La spec (D20) y el plan daban por identidad que «la relajación con la deformación fija termina en el
retorno sin viscosidad del mismo trial». Medido con 3600 trials, sin corte y con corte, ψ = 0, 10° y
30°, y η̄ = 0.05, 0.2 y 2 G:

| Durante la relajación | Casos | Termina en el retorno sin viscosidad |
|---|---|---|
| Los puntos no cambian de región | 1745 | **Todos**, a 2e-12 |
| Cambian de región (por ejemplo, de la arista al plano) | 1634 | 47 sí; **el resto, en otro estado admisible**, también con ψ = φ |

El desvío, medido contra el tamaño de la corrección plástica sin viscosidad, crece con η̄:

| η̄ | Sin corte: mediana, p90, máximo | Con corte: mediana, p90, máximo |
|---|---|---|
| 0.05 G | 0, 1.0 %, 2.1 % | 0, 2.5 %, 4.9 % |
| 0.2 G | 0, 3.1 %, 7.8 % | 0, 8.1 %, 17 % |
| 2 G | 0.4 %, 15 %, 29 % | 3.6 %, 21 %, 47 % |

**Por qué**: con varios mecanismos, la deformación plástica de la relajación se acumula en las
direcciones de las superficies por las que pasa, y no solo en las activas al final. El estado final
es admisible, pero no el del retorno de un paso. De Souza Neto (Remark 11.4) da el límite: con η̄ →
0 se recupera el retorno sin viscosidad.

**Qué significa para la spec**:
- el test de la E4 comprueba la identidad donde vale y la admisibilidad donde no;
- el cierre de D18 (equilibrio y admisibilidad con las leyes sin viscosidad) no comprueba la
  dirección del flujo de lo que relajó, y es así por cómo es el método;
- el estudio de D19 debería preferir un κ pequeño.

**Queda para la propietaria**, sin tocar todavía la spec.

## El cierre de la parte E

- `docs/motor/leyes.md`: el término viscoso, su columna y lo que se rechaza.
- La versión pasa a 0.0.35.
- Rust sigue sin el término: lo rechaza hasta la parte F, en la rama `dev/011-viscoso`.
