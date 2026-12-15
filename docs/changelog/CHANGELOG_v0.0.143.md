# OGR FEM2D v0.0.143

**Spec 031: el τ de la junta casi rígida del caso 081, investigado** (a petición de la propietaria).
Sin cambios en el programa: la malla del caso y su documentación.

## Lo encontrado

- **El error estaba todo en el punto medio de los tramos** (la regla de Simpson del T6, D6): con 100 × 176,
  τ al 1.09 % del mayor |τ| en el punto medio y al 0.11 % en los extremos, que están sobre los lados de los
  elementos. Uno de cada dos tramos (un tipo de triángulo de cada celda) da el mayor.
- **No es la penalización**: con kn de 10⁶ a 10¹⁰ MPa/m el error del punto medio no cambia (60 × 88:
  1.06 % y 2.74 % en los dos tipos de triángulo); no hay oscilación que crezca con la rigidez.
- **Converge al refinar en ángulo**, más despacio que el de los extremos: punto medio 2.73, 1.09 y 0.78 %
  con 88, 176 y 352 divisiones (100 radiales); extremos 0.28, 0.11 y 0.05 %. Con T3 (sin punto medio),
  los extremos dan 8.3 % y 3.8 % (100 × 176 y 200 × 352): el T6 es el elemento del caso.

## El caso

- **081, la malla por su estudio** (regla 9): **100 × 352, crecimiento 1.08**, la primera con todo dentro,
  **sin tocar las tolerancias**. La de la ficha: σn 0.82 %, τ 2.23 %, pared 2.67 % (3 %, 3 %, 4 %); la casi
  rígida: σn 0.09 %, τ 0.78 %, pared 0.01 % (1 %). Con 60 × 352 la de la ficha se sale (τ 3.06 %).
- El test ya no fija el hallazgo: comprueba las tolerancias del 030 en las dos juntas.
