# OGR FEM2D v0.0.105

**Spec 024, parte D (T8 y T9): el caso 066 y el cierre.** La spec queda hecha (A–D, v0.0.102 a
v0.0.105), para que la cierre la propietaria.

## Lo nuevo

- **066 medido** con el protocolo escrito antes de medir (`comprobaciones/estudio_066.txt`): los
  ocho ensayos en el punto del banco con 1, 2, 4, …, 64 escalones por fila; **con 32 cumplen los
  ocho** (el peor, εv del ensayo de la tabla, 0.61 % frente al 1 %); con 16, 1.23 %. Primer orden,
  y lo mismo que la estimación a priori, número a número: el punto del banco es el Euler implícito
  reducido de cada ensayo (a 1e-12, D16). La identidad con la probeta de Q8: en el estudio, los
  siete drenados con 32, de 5.2·10⁻¹³ a 4.6·10⁻¹² (`comprobaciones/estudio_066_probeta.txt`); en
  la suite, dos con 1.
- **La comparación con la fig. 7.3 de la fuente**: los picos de las ecuaciones a 0.07–1.25 % de
  los de la figura (3 % de tolerancia de lectura).
- **El cierre**: «Los RF, uno a uno» en la spec; la ficha `VER-CNS-01` con su «Seguimiento»
  (fuera del repositorio); el plan de desarrollo.

## Lo encontrado

- **El ensayo de la tabla manda** en el número de escalones: su dilatancia cambia deprisa cerca del
  pico (de Rowe, con φ* de 0° a 44° en κ = 0.02) y el flujo del final del escalón se retrasa con
  ella; los cinco de la fig. 7.3, el biaxial y el de volumen constante cumplen con 8.
- **El banco no calcula en la probeta un ensayo con las dos direcciones en deformación** (el de
  volumen constante, D): todos los nudos van impuestos y el motor no tiene ningún grado de libertad
  libre («zero-size array to reduction operation»), también con Mohr-Coulomb (regla 6: se dice, no
  se cambia aquí). El punto sí lo calcula, y es lo que el caso valida.
- **`VER-CNS-01` sigue pendiente** (D21): sus parámetros son de la formulación de Pietruszczak
  (2010), que no está.

## Comprobado

- `tests/test_case_066_v0105.py` (3): los ocho ensayos con 32 dentro del 1 % y, con 16, el peor
  fuera (los escalones se fijan como la malla); el punto y la probeta de Q8 iguales a 1e-8 en el
  triaxial con ablandamiento y en el biaxial; los picos de la fig. 7.3 (comparación).
