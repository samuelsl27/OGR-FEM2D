# v0.0.211 — El calor: una temperatura lineal en el contorno, y el agua que se hiela desde el flujo

Fecha: 2027-01-02. Spec 041, parte C (T13–T17). No cambia ningún resultado de un modelo que no use lo nuevo.

## Qué se encontró

- Las ecuaciones 17 y 19 de Dall'Amico et al. (2011) están en su §4, no en el §2 como decía el registro. Llevan la
  succión en metros y negativa, y la temperatura en kelvin.
- Un contenido de agua distinto en cada elemento habría hecho inviable el cálculo tal como agrupaba los materiales.
  Ahora el motor lo recibe por elemento y lo opera de una vez.

## Qué cambia

- **Una temperatura impuesta puede ir de un valor a otro a lo largo de su tramo** (D9, 029-03), con un valor final por
  fase. El lienzo la rotula «T=10 → 20».
- **La curva de agua no congelada puede salir de la retención** del material (D10, 034-04): un suelo con succión
  empieza a helarse por debajo de 0 °C.
- **El contenido de agua de un material que se hiela puede ser el del flujo** de cada fase (D10, 034-05). Es el mismo
  durante toda la fase, y si cambia de una a la siguiente se dice con el resultado. Sin flujo se niega.

## Documentos

- `docs/motor/termico.md` y `docs/modelo/formato.md`; el catálogo de operaciones, al día.

## Tests

- `test_thermal_inputs_v0211.py` (19): el campo lineal exacto en todos los nudos, las ecuaciones 17 y 19 punto a
  punto, el agua de la malla conservada, y el flujo saturado igual que el contenido dado, bit a bit.

## Suite

Va en el mismo commit que la v0.0.212; la suite, en su changelog.
