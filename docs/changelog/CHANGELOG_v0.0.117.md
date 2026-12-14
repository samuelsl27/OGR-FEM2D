# OGR FEM2D v0.0.117

**Spec 027, parte D (T9, T10): el caso 069 y el cierre.**

## Lo nuevo

- **El caso 069, «Kirsch con la tensión de campo incierta»** (D22): el modelo y la malla del caso
  005 (T6, 28 066 elementos, regla 9) con la tensión de campo del ejemplo de T08 (σ1 = 30 ± 5 MPa
  horizontal, σ3 = 15 ± 2 MPa, σz = 10 MPa) y sus dos variables, en su propio
  `modelo.ogrfem2d`; `tests/_case_069.py` lo calcula con `calculate` (estimas puntuales y el
  hipercubo latino de 8 muestras con la semilla 1) y lo compara con Kirsch
  (`tests/_kirsch_069.py`); `tests/test_case_069_v0117.py`.
- Las fichas `VER-SLP-91` y `EJ-SEE-03`, con su «Seguimiento» (fuera, D24, con lo que falta).

## Lo encontrado

- **069 cumple**, con la tolerancia del 005 escrita antes de medir (0.5 %), en los 212 puntos de
  integración del contorno: **(A) estimas puntuales**, la media a 0.366 % y la desviación a 0.388 %
  del peor punto; **(B) hipercubo latino**, 0.372 % y 0.417 % frente a Kirsch en las mismas 8
  muestras; **(C) la identidad**, la media de las estimas puntuales y el cálculo base, a 2.1·10⁻¹⁴.
  Los errores son los de la malla del 005 (su identidad 30/15 dio 0.344 % en σθ): la desviación,
  hecha de dos soluciones, apenas suma.
- **Los límites de las variables, cambiados antes de medir** (su `caso.md` lo dice): con ±3σ una
  muestra puede tener σ1 < σ3, que el modelo niega (σ1 es la mayor); con ±2σ los dos rangos no se
  tocan. El truncamiento no entra en ninguna referencia.
- **El coste**: unos 2 minutos (el base y las muestras del 005, 20 s cada una, en cuatro procesos
  como mucho: el caso fija su reparto para no competir con la suite por la memoria).

## Comprobado

- `tests/test_case_069_v0117.py` (3): el modelo es el del 005 con el campo y las variables (su
  malla y su material bit a bit); la referencia escrita en `esperado.json` es la de Kirsch; **el
  caso, dentro de su tolerancia**, con las muestras del plan del núcleo con su semilla.
- **Mutaciones**, 2 de 2: σθ sin los términos cruzados de la covarianza; la desviación de las estimas
  puntuales con n − 1.
- La suite entera.
