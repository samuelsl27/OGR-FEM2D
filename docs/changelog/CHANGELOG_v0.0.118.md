# OGR FEM2D v0.0.118

**Spec 027, cerrada por la propietaria (2026-12-14)**: D1–D26 aprobadas, con los hallazgos, y el
arreglo de un fallo de antes que encontró.

## Corregido

- **`Calculated.path` era `None` en un cálculo `incomplete`** (desde que la spec 011 añadió el
  camino regularizado): en `results/calculate.py`, la variable local `path`, la ruta del archivo de
  resultados, se pisaba con `getattr(err, "regularized", None)` cuando una fase no convergía; el
  resumen del trabajo de `analysis_run` decía entonces `"results": "None"`. La encontró la
  sensibilidad del SSR de la spec 027 (una cohesión baja deja la fase sin converger), que lo rodeaba
  leyendo la muestra por su ruta. Ahora la variable del camino regularizado tiene su nombre y la
  muestra lee `done.path`. El archivo escrito no cambia: solo lo que `calculate` devuelve.

## Comprobado

- `tests/test_probabilistic_run_v0114.py`: un cálculo incompleto (la faja con c = 10 kPa) devuelve
  la ruta de su archivo, que existe; con el código de antes, el test falla.
- La suite entera.
