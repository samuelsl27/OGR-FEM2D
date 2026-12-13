# OGR FEM2D v0.0.97

**Spec 022, parte F5 (T19): el caso 064 (`VER-STR-14`), un hallazgo, y el cierre de la parte F.**
La spec 022 queda hecha (A–F, v0.0.88 a v0.0.97), para que la cierre la propietaria.

## Lo nuevo

- **064 medido** con el escalón del cálculo de D33 (`comprobaciones/estudio_063_064.txt`): r = 1 a
  4, uno y cuatro escalones por incremento.
- **El cierre de F**: «Los RF, uno a uno» de la spec (RF-13 con D33; los casos de F), las tareas
  T18 y T19, el plan de desarrollo. Las fichas `VER-STR-14`, `-15` y `-29` están fuera del
  repositorio: su «Seguimiento», para la propietaria.

## Lo encontrado

- **064 es un hallazgo** (regla 6), para la propietaria: la zapata se hunde entre 5 y 10 psi con
  todas las mallas de la familia y los dos números de escalones, y desde 7.5 psi el asiento salta
  con la malla y con los escalones (de 0.10 a 5.7 in a 7.5 psi): no hay malla que cumpla el
  criterio ni asiento que comparar. Ya a 2.5 psi (fuera de la comparación) el asiento converge a unos
  0.017 in, ocho veces el de la fuente y del orden de la estimación elástica con el Ei de la tensión
  de gravedad (≈ 0.011 in); con una tensión inicial geostática, como si el pozo estuviera lleno,
  0.008 a 0.009 in. La tensión inicial, que la fuente no da, mueve el número, pero no lo lleva a la
  fuente. Sin malla fijada y pendiente en la suite con su motivo; la tolerancia no cambia.
- **Lo que tienen en común 063 y 064**: los dos son más blandos que la fuente ya donde el Newton
  convergía (v0.0.95), así que no es el esquema; y cerca del hundimiento la regla de rotura de la
  fuente (E_f con ν constante, que hunde también el módulo volumétrico) hace el resultado
  dependiente de la malla y de los escalones. Lo que lo explique (las mallas de 1970, la tensión
  inicial, la zapata) no se ha comprobado.
