# v0.0.183 — Las dudas D-A, D-B y D-C de la reproducción, decididas

Fecha: 2026-12-29.

La v0.0.182 dejó a la propietaria tres dudas (§7 de `spec/analisis-reproduccion-2026-12-29.md`). Ella encargó que se
decidieran con criterio geotécnico y con lo visto del programa de referencia. Cada decisión lleva su porqué en ese
§7, y ella puede cambiar cualquiera. **No se resuelve ninguna spec** ni se toca el código.

## Las decisiones

- **D-A**: la carpeta de la reproducción se sigue citando por su ruta, como la única cita permitida. La regla de los
  nombres comerciales protege lo que se distribuye, y el test `test_no_vendor_names_v0144` deja fuera `spec/` y
  `docs/changelog/` a propósito. Quitar la ruta no la borraría de la historia pública y rompería el camino hasta cada
  dato.
- **D-B**: la 052 va como spec propia, abierta antes de cerrar la 043. La 043 añade casos con una referencia externa,
  y la 052 juzga si la referencia vale.
- **D-C**:
  - **018-08**: el inicio de un transitorio desde un nivel freático entra en la 041 (D18, T23). Es la condición
    inicial de equilibrio: sin flujo, la carga total es la misma en todo el dominio. No pide nada al núcleo. El
    campo por material sigue cerrado.
  - **029-04**: la convección en un nudo sigue cerrada. Un tubo en un nudo es un sumidero lineal, y la temperatura
    del nudo depende de la malla y no es la de la pared. En la 041 (T24), EJ-THM-01 se mide con los 47 tubos
    dibujados como huecos, como comparación, y así se ve si la diferencia del lateral (N6) viene de la cortina
    continua.
  - **I-19**: el material propio de los elementos infinitos queda fuera. El elemento infinito continúa el mismo
    medio (Zienkiewicz y Taylor 2000, §9.13).

## Qué se encontró

- De los tres modelos del programa de referencia con elementos infinitos, solo STR-03 les da un material distinto,
  y no es el del manual: E = 6777,9 MPa y ν = 0,21, frente al medio homogéneo con E = 10 GPa y ν = 0,25. Va a REP-37
  (spec 052) como tercer caso de modelo distribuido que no casa con su manual. En STR-07 el material es el del
  terreno.

## Archivos

- `spec/analisis-reproduccion-2026-12-29.md`, §7: las decisiones, con su porqué.
- `spec/plan-de-cierre.md`, `spec/pendientes.md` (018-08, 029-04 y REP-37).
- Las specs 038, 040, 041 (D18, D19, T1, T24), 042, 043, 048 y 052: las dudas, marcadas como decididas.

---

© 2026 Samuel Sáez López — AGPL-3.0-or-later
