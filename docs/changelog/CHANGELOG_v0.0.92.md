# OGR FEM2D v0.0.92

**Spec 022, parte E (T11 y T12): el caso 061 y el cierre de las partes A a E.** Duncan-Chang (la
parte F) espera su fuente, Duncan y Chang (1970), por decisión de la propietaria (D1).

## El caso 061 (`VER-STR-08`)

El hueco de radio 1 m en un medio transversalmente isótropo, a través del programa: el cuadrado de
100 m de los casos 005 y 057 en sus bloques, malla mapeada de Q8, el material de la ficha **en la
notación de D3** (E1 = E3 = 40 000 MPa a lo largo de los estratos, E2 = 20 000 MPa, ν12 = 0.2,
ν13 = 0.25, G12 = 4000 MPa) y 10 MPa hidrostáticos. La referencia es la solución de Lekhnitskii que
transcribe la ficha, **comprobada como identidad** (`comprobaciones/lekhnitskii.py`: equilibrio
2·10⁻⁹, deformaciones de Hooke 2·10⁻¹⁰, pared libre 5·10⁻¹², campo lejano 4·10⁻⁹; casi isótropo,
Kirsch a 10⁻⁵), con las compliancias reducidas de la deformación plana.

| n (m = n/2) | Q8 | α | σθ | u |
|---|---|---|---|---|
| 10 | 900 | 0° | 2.464 % | 0.102 % |
| 10 | 900 | 30° | 4.148 % | 0.423 % |
| 20 | 3600 | 0° | 0.985 % | 0.038 % |
| 20 | 3600 | 30° | 1.897 % | 0.093 % |
| **40** | **14 400** | 0° | **0.336 %** | **0.038 %** |
| **40** | **14 400** | 30° | **0.682 %** | **0.032 %** |

Tolerancias escritas antes de medir: 1 % en σθ y 0.5 % en u. **La malla del caso es n = 40**, la
primera que cumple las dos con los dos ángulos (la familia escrita, la de 057). El error de u se
queda en 0.038 % con α = 0 al pasar de 20 a 40: es el del contorno fijo a 100 m, del orden de
(a/L)². En la suite (`tests/test_case_061_v0092.py`, unos 90 s).

## Lo encontrado

- **σθ converge más despacio que en el isótropo**: con la misma malla de 057 (n = 10, +0.18 % en
  el isótropo hidrostático), 2.5 y 4.1 %; la anisotropía concentra la tensión en la pared con más
  gradiente, y con α = 30° la concentración cae entre los ejes de la malla mapeada.
- **La ficha no dice la notación de ν**: con la de la fuente (D3), en la pared ux(0°) = −5.695·10⁻⁴
  m; con la del programa de referencia (P16b, su «v12» es nuestro ν21) serían −6.22·10⁻⁴ m. El caso
  sigue a la fuente y a la fórmula de la ficha (a12 = −νxy/Ex).

## El cierre

«Los RF, uno a uno» en `spec.md`; la ficha de `VER-STR-08` con su «Seguimiento»; el plan de
desarrollo. **Pendiente de la propietaria**: D1–D21 y la parte F (Duncan-Chang), que espera la
fuente.
