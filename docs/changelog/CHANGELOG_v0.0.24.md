# OGR FEM2D v0.0.24

**Spec 008: el caso 011 con la malla de 128 elementos, y el coste, aceptado.** En `main`, por
decisión de la propietaria del 2026-12-04 («Me parece bien lo de 011. Coste ok»).

## El caso 011 (STR-30): la malla pasa de 32 a 128 elementos

La v0.0.22 encontró que la malla de 32 elementos cumplía por dónde caen sus bordes: el frente del
modelo es un borde de celda, y con los mismos 32 elementos y otro crecimiento el error de las tensiones
va de 1.07 a 6.13 % de q (con 64, de 0.26 a 2.76 %; con 128, de 0.08 a 1.55 %). La propietaria ha
pasado la malla del caso a la de 128 elementos, la primera que cumple caigan donde caigan sus bordes,
como hizo con el caso 012. La enmienda del estudio, hecha después de medir, está en `esperado.json` con
ese nombre. **La tolerancia (2 % de q) y las comparaciones no cambian.**

| Elementos | 8 | 16 | 32 | 64 | **128** | 256 |
|---|---|---|---|---|---|---|
| Tensiones (% de q) | 36.018 | 8.803 | 1.791 | 0.515 | **0.516** | 0.535 |

- c queda entre las marcas en las seis (3.8699 a 3.8796 m con 128; c = 3.8503 m).
- De 64 elementos en adelante el error ya no baja: es el del frente, que en las tres mallas queda en el
  mismo borde de celda (3.8746 m, a 0.024 m de c).
- Con la malla del caso, el mismo frente y el mismo error con 1 a 160 escalones (quince valores).
- u(a) sigue informativa, por lo mismo: σz solo es estrictamente intermedia en 32 de los 616 puntos
  marcados, y el motor da 0.08898 m, un 8.5 % más que los 0.08200 m de Park y Kim.

`tests/test_case_011_v0021.py` (9 tests) dice ahora lo que dice el caso: la familia de 8 a 256
elementos, el frente en un borde de celda en las seis, el error bajando hasta 64 y quieto después; y
que con los bordes en otro sitio la malla de 128 sigue dentro de la tolerancia y las de 32 y 64 no. La
ficha VER-STR-30, con su «Seguimiento» al día.

## El coste, aceptado

La propietaria acepta el coste de la llamada por iteración de Rust como quedó en la v0.0.22: de un 6
a un 8 % más que antes de la spec en el anillo del caso 002 y de un 5 a un 6 % más en la zapata del
008 (era un 12 % y un 10 %). Anotado en el requisito no funcional de `spec.md`: no se cumple del todo, y
se sabe.
