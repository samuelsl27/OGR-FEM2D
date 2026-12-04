# OGR FEM2D v0.0.20

**Fase 2, spec 008, parte C: las leyes en el modelo, los resultados y la interfaz.** Hasta aquí el
usuario solo podía calcular con materiales elásticos: las leyes de las partes A y B estaban en el
motor y nada más. Este archivo cuenta lo que fue entrando, tarea a tarea.

## T17 — El material con su ley en el modelo (2026-12-04)

**El material** (D15), `model/model.py`: `Material.law` (`elastic`, `mohr_coulomb`,
`drucker_prager`, `hoek_brown`) y los parámetros de cada ley, en las unidades del usuario y en grados:
Mohr-Coulomb c, φ, ψ, el corte a tracción y los residuales c_r, φ_r, T_r; Drucker-Prager c, φ, ψ y el
ajuste; Hoek-Brown σci, mb, s, a (o GSI, mi y D), mg y los residuales. ψ = 0, mg = 0 y el ajuste en
deformación plana son los valores por defecto, y se dicen con el resultado. Un parámetro de otra ley,
una ley desconocida o un valor no finito se rechazan por su nombre.

**El archivo**, versión 3 (`docs/modelo/formato.md`): la ley y sus parámetros. Uno de la versión 1 o
2 se lee elástico, como era, y se escribe en la 3. La huella cambia con cada parámetro de la ley: los
resultados de antes quedan viejos.

**La traducción** (`model/translate.py`): grados a radianes; Hoek-Brown por GSI, mi y D pasa por el
núcleo (`ogr_core.materials.calculate_hoek_brown`, Hoek, Carranza-Torres y Corkum 2002), y un GSI o
un D que el núcleo recortaría se rechaza (RF-7): no se calcula con otro valor del que escribió el
usuario. Un parámetro que la ley necesita y falta es `material_incomplete`.

**Lo que va con el resultado** (regla 12): la ley y su fuente; el corte a tracción, «ninguno» cuando
no hay (D4); la dilatancia, con el aviso de RF-13 cuando ψ < φ (el flujo no asociado puede no
converger, y la carga depende de ψ); el ajuste de Drucker-Prager con su η, ξ y η̄; los mb, s, a de
Hoek-Brown y de dónde salen. Con un material plástico, los escalones de los ajustes del cálculo llegan
al motor y se dicen.

## T18 — La operación y la importación de OGR Slip2D (2026-12-04)

**`material_set`** toma todos los parámetros de las leyes; una ley o un ajuste desconocido se rechaza
por su nombre; `clear` devuelve un valor opcional a «ninguno» (el corte a tracción, los residuales);
cambiar la ley quita los parámetros de la anterior (se conservan ψ, mg y el ajuste, que tienen valor
por defecto). Documentado en `docs/operaciones/catalogo.md`.

**La importación de un `.ogr`** (RF-15): el Mohr-Coulomb de Slip2D (cohesión y ángulo de rozamiento)
llega como `mohr_coulomb`; su Hoek-Brown generalizado (σci, mb, s, a) y el clásico (σci, m, s; a =
1/2) como `hoek_brown`; con dilatancia 0 y sin corte a tracción, dicho en el informe como valores por
defecto. Cualquier otro criterio llega elástico, dicho material por material. Antes llegaba todo
elástico.

**El test**, `tests/test_model_laws_v0020.py`, 15 tests. Mutaciones de la T17 y la T18, 7 de 7
cazadas: la ley sin escribir; un archivo de la versión 2 leído sin ley; los grados sin convertir; el
recorte del núcleo aceptado; sin el aviso de ψ < φ; el cambio de ley que conserva los parámetros de la
anterior; el Hoek-Brown clásico importado con otra a.

## T19 — El estado y el modo en los resultados, y el factor de resistencia (2026-12-04)

**El `.h5`** (`docs/resultados/formato.md`) guarda por fase el modo y el estado de cada punto, y la
tabla de materiales del cálculo. `StageOutcome` vuelve a comparar el estado y el modo: el resultado
leído del archivo es el del motor, entero. Un archivo de antes se lee, sin modo.

**El factor de resistencia** (D10), `results/strength.py`: una definición de este programa, dicha
como tal (ninguna fuente leída lo define): F = √J2_max(p, θ)/√J2, el √J2 que admite la superficie de
la ley del punto con la misma tensión media y el mismo ángulo de Lode, entre el del punto. 1 sobre la
superficie, mayor dentro. Mohr-Coulomb en invariantes (dSN, ec. 6.119, con el ángulo de Lode de la
6.97); Drucker-Prager (6.121); Hoek-Brown por bisección a lo largo del radio del desviador. Con la ley
del estado del punto: la residual si está marcado. Sin número, y con el porqué, donde no tiene
sentido: material elástico, estado hidrostático, más allá del corte a tracción o del vértice. Es una
magnitud del dibujo y de las consultas, con las leyes que escribió el cálculo.

**`results_yielded`**: los puntos que plastificaron, su modo (corte, tracción, residual) y cuántos de
cada uno; en un archivo de antes dice por qué no puede.

**El test**, `tests/test_results_laws_v0020.py`, 8 tests: el factor vale 1 en la superficie de cada
ley después de un retorno, y más de 1 dentro; las dos formas de la superficie de Mohr-Coulomb (la de
invariantes con el ángulo de Lode y la de principales) dan el mismo factor, que comprueba el signo
del ángulo de Lode; sin número y por qué; un punto marcado se juzga con su residual; el convenio del
usuario; el archivo guarda el modo y el estado; `results_yielded`.

## T20 — La interfaz (2026-12-04)

**El diálogo de materiales** tiene la ley y una página por ley, con todos sus campos (regla 7: cada
uno mueve el modelo por un `material_set`); los valores por defecto se muestran (ψ = 0, «sin
límite», el ajuste en deformación plana); un valor opcional vaciado vuelve a «ninguno». En la página
de Hoek-Brown, el GSI, mi y D dicen qué mb, s y a da el núcleo, sin escribirlos.

**Los puntos plastificados** en Ver › Puntos plastificados (regla 3): cruces donde rompió por corte,
círculos donde por tracción, y otro color si está en residual.

**La ayuda** cuenta las leyes. Todo el texto nuevo pasa por `tr()` con su traducción.

**El test**, `tests/test_gui_laws_v0020.py`, 4 tests. Mutaciones de la T19 y la T20, 5 de 5
cazadas: el ángulo de Lode con el otro signo; el residual no tomado para un punto marcado; el modo
sin escribir; la tabla de materiales sin escribir; el diálogo sin `clear`.
