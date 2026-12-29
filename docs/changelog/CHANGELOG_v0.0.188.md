# v0.0.188 — Sin memoria, un ensayo no cuenta como que no converge (anomalía 038-11)

Fecha: 2026-12-29.

## Qué hay

- **La corrección de la anomalía 038-11**, con el OK de la propietaria («Sí, corrígelo», 2026-12-29). Una
  factorización a la que le falta memoria es ahora un `MemoryError` con sus palabras («not enough memory to factorise
  a system of N unknowns»), en Rust y con SuperLU, y no una tangente singular: ni recorta el incremento ni cuenta como
  un ensayo de la reducción de resistencia.
- **Con varios procesos, la tanda se repite en la mitad**, hasta uno, como ya se hacía cuando un proceso se caía. Vale
  para la reducción de resistencia y para el análisis probabilístico. Los números son los mismos con cualquier número
  de procesos. **Con uno solo, el cálculo se para** y dice que falta memoria.
- Las listas grandes de `rust/src/sparse.rs` se piden de forma que, si no caben, salga ese mismo error. Antes
  cerraban el proceso sin explicación (parte de la 038-09, que sigue abierta para el resto).
- Ningún resultado cambia cuando hay memoria. El módulo compilado sube a 0.0.188.

## Qué se encontró

- **El fallo era real, y daba un número equivocado.** Reproducido con la memoria del proceso limitada: la zapata del
  caso 008 con 6251 nudos y F = 1, que converge al 100 % de la carga, salía «no converge» al 17 % o al 33 % según el
  límite, con «the tangent stiffness is singular (the LU is singular: Generic(OutOfMemory))». La búsqueda lo habría
  tomado por un ensayo fallido y habría dado un factor más bajo, sin avisar.
- Pasaba con el motor compilado, que es el de siempre. Con SuperLU, SciPy ya da un `MemoryError` cuando no caben los
  factores, aunque sin ningún texto; cuando le falta una lista de trabajo da un `RuntimeError` con las palabras de
  SuperLU, que también se tomaba por una matriz singular. Las cinco factorizaciones del motor de referencia pasan
  ahora por un solo sitio (`engine/reference/lu.py`): las dos del solver, las dos del térmico y la del arranque
  dinámico.
- **Para los resultados ya guardados**: desde la v0.0.186 cada ensayo que no converge guarda su motivo. Si fue
  por la memoria, ahí o en alguno de sus incrementos recortados se lee «OutOfMemory».
- **Lo que queda**: si la memoria falta en otra lista del motor compilado, el proceso se cierra (038-09). No da un
  número equivocado: con varios procesos se repite en la mitad, y con uno el cálculo acaba con error.

## Tests

`tests/test_no_memory_v0188.py`: 12 tests. El del motor compilado limita de verdad la memoria de un proceso aparte
(solo en Windows; en Linux y macOS se salta), y comprueba que al devolvérsela el mismo solver factoriza y resuelve
bien. Los demás corren en todas partes. **Mutaciones**: once, nueve en Python (con el control sin mutar en verde) y
dos en Rust; todas hacen fallar algún test.

## Suite

La suite entera (`--jobs 6`, sobre la instantánea en un worktree): **3054/3055**, sin fugas ni tramos muertos. El que
falla, `test_the_default_grace_stops_between_stages`, da al cálculo 5 s para parar solo antes de matarlo, y con el
equipo cargado no le bastaron. Repetido solo pasa 4 de 4, y su archivo entero, 8 de 8. Los tres que fallaron en la
v0.0.187 esta vez pasan.
