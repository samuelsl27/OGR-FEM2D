# OGR FEM2D v0.0.101

**Spec 023, parte D (T8 y T9): el caso 065 (`VER-STR-13`) y el cierre.** La spec queda hecha
(A–D, v0.0.98 a v0.0.101), para que la cierre la propietaria.

## Lo nuevo

- **065 medido** con el protocolo escrito antes de medir (`comprobaciones/estudio_065.txt`): los
  nueve ensayos en el punto del banco con 1, 2, 4, 8, 16 y 32 subescalones por fila de la fuente;
  **con 16 cumplen los nueve** (el peor, εa del ejemplo 1 con ν constante en control de carga,
  0.97 % frente al 1 %); con 8, 1.96 %. Primer orden, como decía la estimación a priori. La
  identidad con la probeta de Q8 (la de la ficha): en el estudio, los nueve con 16, de 8.5·10⁻¹³ a
  2.2·10⁻¹¹ (`comprobaciones/estudio_065_probeta.txt`, unos 90 s cada uno); en la suite, dos con 1.
- **El cierre**: «Los RF, uno a uno» en la spec; S06 (la duda 9) y la ficha `VER-STR-13` con su
  «Seguimiento», fuera del repositorio; el plan de desarrollo.

## Lo encontrado

- **El margen de 16 es corto** (0.97 % frente a 1 %): la tolerancia y el protocolo se escribieron
  antes de medir, y con el retorno de primer orden el número de escalones que cumple cae siempre
  cerca de una potencia de dos. Con 32, 0.48 %.
- **En control de desplazamiento el error es mucho menor** que en el de carga (q 0.38 % y εv 0.10 %
  con 16): cerca del estado crítico, q apenas cambia con εa, y εa (la que el control de carga mide)
  sí, mucho.

## Comprobado

- `tests/test_case_065_v0101.py` (3): los nueve ensayos con 16 dentro del 1 % y, con 8, el peor
  fuera (los escalones se fijan como la malla); el punto y la probeta de Q8 iguales a 1e-8 en un
  ensayo de control de carga y en el del pico y el ablandamiento; las columnas analíticas del
  manual reproducidas (comparación).
