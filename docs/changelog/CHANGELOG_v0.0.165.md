# OGR FEM2D v0.0.165

**Spec 034, parte D (T12 y T13): los casos 088 y 089 y el cierre.** Hecha el 2026-12-16 y cerrada por la
propietaria ese día («las apruebo»): D1–D22 aprobadas.

## Lo nuevo

- **El caso 088 (VER-THM-07)**, la columna con conducción y advección: los tres sentidos del flujo en
  estacionario y dos en transitorio a 150 días, contra Bredehoeft y Papadopulos (1965) deducida de nuevo
  por Kurylyk et al. (2014). **Cumple**: 1.7·10⁻³ °C con tolerancia 0.002; el horizontal, la recta al
  redondeo; a 150 días, 1.5·10⁻³ °C con 0.003.
- **El caso 089 (VER-THM-08)**, el deshielo con advección, el caso de referencia 3 de Kurylyk et al.
  (2014), contra Lunardini (1998): **cumple**. El frente del calor latente, a −0.41 a −0.61 % de
  Lunardini (tolerancia 1 %; el numérico publicado, −0.6 %) y **el del prototipo a sus cinco cifras**;
  el frente de T = 0, a 3.6 mm (tolerancia 4 mm).
- Las fichas VER-THM-07 y -08 con su «Seguimiento» (la errata de la exponencial, anotada en la 08). La
  ayuda, con el tema «Calor: el agua que lo lleva» y sus casos.

## Lo encontrado

- **El NCZ converge con la matriz de advección, que no es simétrica**, en 4 a 6 pasadas por paso: su
  prueba (matrices de Stieltjes) no lo cubría.
- **El caso 089 confirma lo publicado**: la diferencia entre la solución completa y la aproximada de
  Lunardini a los 20 días es −1.55 mm aquí y −1.6 mm en Kurylyk et al. (2014): el error es de Lunardini.

## Comprobado

- `tests/test_cases_088_089_v0165.py` (3): los dos casos con su registro, y los archivos de los casos,
  que son sus modelos (`tests/_case_088_089.py`, `tests/_advection_models.py`).
- La suite entera, en verde antes del commit.
