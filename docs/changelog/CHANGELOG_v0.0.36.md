# OGR FEM2D v0.0.36

**Spec 011, parte F: el término viscoso del retorno en Rust** (D16, D24). En la rama
`dev/011-viscoso`, que se fusiona cuando la CI de las tres plataformas y el congelado estén en verde.

## F1: Rust (2026-12-07)

`rust/src/mohr_coulomb.rs`, `drucker_prager.rs` y `lib.rs`, función a función como la referencia de
la v0.0.35:
- **Mohr-Coulomb**: η̄ en el plano, en las aristas y en los retornos del corte, y en sus
  tangentes. Con viscosidad, Kuhn-Tucker: cada superficie inactiva, los multiplicadores de la
  arista y la otra arista; la tangente de la esquina con el juego que eligió el retorno; el vértice
  viscoso, rechazado.
- **Drucker-Prager**: Δγ = Φ_trial / (G + K η η̄ + η_v) y la A de la tangente.
- **`lib.rs`**: lee la última columna de la tabla (`VISCOSITY`).

`compiled.py` deja de rechazar el término. Como en la referencia, sigue rechazando Hoek-Brown, la
caída frágil y un término negativo, con las mismas palabras. Un punto que Rust no puede devolver
con el término en su fila dice que es por el término (no «el vértice con ψ = 0»).

**Con η̄ = 0, los mismos bits que antes de la rama**: el módulo de `main` (d84e60e), compilado en un
worktree y cargado en el mismo proceso, frente al de la rama. Son **25 de 25 nubes de 20 000 puntos**
bit a bit (tensiones, tangentes, modos, estados y fallos): Mohr-Coulomb con y sin corte y frágil,
Drucker-Prager y Hoek-Brown, con ψ = 0, 10° y 30°, en deformación plana y en axisimetría. Clippy da
los mismos 12 avisos que en `main`, ninguno nuevo.

**El test**: `tests/test_viscous_rust_v0036.py`, 7 tests.
- **Punto a punto**: más de 4000 puntos comparados en deformación plana y más de 1000 en
  axisimetría, con MC con y sin corte y DP, dos ψ y tres η̄. Las mismas tensiones y tangentes a
  1e-10 de la escala, el mismo modo, y los mismos puntos rechazados.
- **La relajación** termina en el mismo sitio en las dos variantes.
- **Una fase**: el anillo de 21 m en su malla gruesa, ψ = 0 y η̄ = 0.2 G, con las dos variantes.
  Los mismos desplazamientos a 1e-10 y las mismas iteraciones.
- **Lo que Rust rechaza**, por su nombre.

`test_viscous_return_v0035` pasa a decir que Rust toma el término desde la parte F, a propósito.

Mutaciones en Rust, 5 de 5 cazadas, cada una recompilando el módulo: la columna ignorada; η̄ en un
solo mecanismo de la arista; la tangente del plano sin η̄; la otra arista no probada; el Δγ de DP
sin el término.

## F2: la CI y la fusión (2026-12-07)

La rama se subió con la decisión de la propietaria, y se abrió el PR #4 contra `main`, solo para la
CI. El run 47715913538 salió **todo en verde**:
- las ruedas de Windows, Linux y macOS (ARM);
- la suite entera con Python 3.11, 3.12 y 3.13 en las tres plataformas;
- el congelado con PyInstaller resolviendo los casos en las tres.

Con eso, la propietaria la mandó fusionar en `main` («si sale verde puedes fusionar y continuar»).

En la rama va también la corrección de D18, D19 y D20 con el hallazgo de la E4, aprobada por la
propietaria el mismo día.

**La CI de `main` después de la fusión** (run 47723067950): un fallo en macOS con Python 3.11,
`test_the_operations_calculation_and_its_log`. Es el test que vigila que la ventana no se queda
quieta más de 0.25 s mientras calcula, y hubo un hueco de 0.56 s. El mismo código había pasado
entero en el PR, y al relanzar solo ese trabajo salió en verde. Fue una pausa del runner compartido.
No se toca el test.
