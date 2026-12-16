# OGR FEM2D v0.0.163

**Spec 034, parte B (T5 a T9): la advección en el modelo, el archivo, los resultados y las
operaciones.**

## Lo nuevo

- **El ajuste** (D7): `ThermalSettings.advection`, desactivado por defecto. Activado, cada fase del
  calor toma **la velocidad de Darcy del flujo de su fase** en cada punto de integración: la del
  triángulo del flujo que contiene el punto (D5; `model/thermal._velocities`). El cálculo pasa al calor el
  flujo de cada fase (`results/calculate.py`). **Una fase sin flujo, con la advección activada, se
  niega** nombrando la fase (regla 7), antes de escribir nada.
- **El archivo 33** (D12): `advection` en los ajustes térmicos; un archivo de la 32 se lee sin ella.
  **La huella** la lleva solo activada, y con ella ρ_w y c_w: un modelo sin advección guarda su huella.
- **Con el resultado** (D11): en `notes`, `advection` (el método, ρ_w, c_w, ρ_w c_w, de dónde sale la
  velocidad, el mayor Péclet de celda y su centro); en el balance, el calor que trae el agua; en lo que
  decide el número (`deciding`), la advección con ρ_w y c_w y su porqué; en el informe, una fila por fase.
- **La operación** `thermal_settings` acepta `advection` (D14); el catálogo, regenerado.
- `docs/modelo/formato.md` (la versión 33) y `docs/resultados/formato.md`.

## Lo encontrado

- **La columna de T3 de la malla mapeada da unas tres veces el error del prototipo de una
  dimensión** en el estacionario de VER-THM-07 (1.7·10⁻³ °C con 2 × 30 frente a 5.4·10⁻⁴ con 30 elementos
  lineales): las diagonales de los triángulos acoplan los nudos de una fila. Es error de malla: baja con
  h² (4.5·10⁻⁴ con 4 × 60 y 1.0·10⁻⁴ con 8 × 120) y cabe en la tolerancia del caso 088 escrita antes.

## Comprobado

- `tests/test_advection_model_v0163.py` (12): la negativa sin flujo; la columna de Bredehoeft y
  Papadopulos por el modelo, hacia abajo y hacia arriba; el flujo horizontal, la conducción al redondeo;
  la velocidad de cada punto, la del flujo del núcleo; el archivo 33 y el de la 32; la huella (con agua
  que se hiela, solo la advección la mueve); el balance, las notas, `deciding` y el informe por el
  cálculo; la operación. **Tres mutaciones** (la velocidad fuera del sistema, `advection` fuera del
  archivo y fuera de la huella), cada una hace fallar alguno.
- Los tests que fijaban la versión 32 del archivo, a la 33; `tests/_format.py`, con `without_33`.
