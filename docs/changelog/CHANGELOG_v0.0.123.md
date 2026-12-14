# OGR FEM2D v0.0.123

**Spec 027, ampliación, parte H (T18 a T20): el caso 069 (D), la identidad de los soportes y el
cierre de la ampliación.**

## Lo encontrado

- **069 (D) cumple**, escrito antes de medir (0.5 %): con ρ = −0.5 entre σ1 y σ3 y los pesos de
  Rosenblueth, en los 212 puntos del contorno el peor, **0.366 % en la media y 0.404 % en la
  desviación**, frente a Kirsch con la covarianza (en la clave 75 ± 16.09 MPa; en el hastial
  15 ± 9.54 MPa). La media es la de (A) (las mismas soluciones, otros pesos que suman lo mismo); la
  desviación, el error de la malla del 005 en las dos soluciones de influencia. (A), (B) y (C), como
  en la v0.0.117.
- **La identidad de los soportes** (D36): en el túnel revestido y bulonado, todo elástico, la media
  de las estimas puntuales de N, V y M de cada viga y de N de cada barra es el cálculo con las
  medias a 10⁻⁹, sin correlación y con ella.
- El caso 069 tarda ahora unos 3 minutos (cuatro cálculos más del 005).

## Comprobado

- `tests/test_case_069_v0117.py`: la variante D, su referencia escrita (la clave y el hastial) y su
  medida dentro de tolerancia.
- `tests/test_statistics_extension_v0120.py`: la identidad de los soportes.
- La suite entera.
