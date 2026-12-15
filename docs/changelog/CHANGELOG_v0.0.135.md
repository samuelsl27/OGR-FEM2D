# OGR FEM2D v0.0.135

**Spec 030, parte B (T5 a T8): la deformación térmica en el modelo, el archivo 27, los resultados y las
operaciones.** Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **`ThermalProperty.expansion` y `LinerProperty.expansion`** (α, 1/°C, 0: ninguna; D5, D9, D12), con
  sus reglas: un número finito; un geosintético no se dilata.
- **`model/thermal.py`**: `expands(m)` (el análisis térmico activado y algún α; D10) y
  `with_strains(m, engine, heat)`, **los totales de D8**: en cada punto, la temperatura interpolada con
  las funciones de forma de su elemento (D6), ε(1) = 0 y ε(k) = ε(k − 1) + α(T_k − T_{k−1}) con el α
  del material de la fase k, nula donde el elemento no está o entra (D7); las vigas, con el α de su
  propiedad y la temperatura de sus nudos (un nudo propio, la del nudo de la malla en su sitio). Niega
  antes de calcular, nombrándolo, la fase sin calor o sin converger, la ley de rigidez dependiente de
  la tensión (por el material) y la fase dinámica o acoplada (D4, D11).
- **`calculate`**: con dilatación, el calor de todas las fases primero y el motor con sus totales (el
  calor no depende de las tensiones, JCZ §7.8); el SSR y el probabilístico, por el mismo camino.
- **El archivo, versión 27** (D15): `expansion` en la propiedad térmica y en cada propiedad de
  revestimiento; la 26 se lee con 0. **La huella**, con la dilatación solo si el térmico está activado
  y no es nula: los modelos de la 029 guardan su huella (comprobado con la de la v0.0.133).
- **Los resultados** (D14): `strain` en `/stages/NNNN/thermal` (la deformación térmica de cada punto, en
  totales), la magnitud **«deformación térmica»** (la media de cada elemento) con su consulta; con el
  resultado, α de cada material y revestimiento y lo que significa (la referencia, la hipótesis fuera
  del plano, lo que no se dilata); el informe, la dilatación y el intervalo de la deformación térmica.
- **Las operaciones**: `thermal_property_set` y `liner_property_set` aceptan `expansion`; el catálogo de
  operaciones, regenerado.

## Lo encontrado

- **El SSR no cambia su factor con la dilatación** (la prueba lo midió: 1.297 con y sin ella en un corte
  vertical calentado), aunque sus pruebas sí toman la deformación térmica (el desplazamiento de la prueba
  de F = 1 se multiplica por más de 2). Es lo que dice el análisis límite: en plasticidad perfecta la
  carga de colapso no depende de una deformación impuesta ni de tensiones autoequilibradas. D13 lo dice
  ahora; la regla 7 del SSR se comprueba en el desplazamiento de una prueba.
- **El anillo en deformación plana converge como predijo el prototipo de una dimensión**: σ_θ a
  5.3·10⁻³, 9.9·10⁻⁴ y 1.5·10⁻⁴ de max|σ_θ| con 4 × 10, 8 × 20 y 16 × 40 Q8 (mapeados, con arcos).

## Comprobado

- `tests/test_thermal_strain_model_v0135.py` (17): **la columna libre** por todo el programa
  ((1 + ν)αΔT en cada nudo, a 10⁻¹⁰; la deformación de los puntos en el `.h5`); sin α, nada cambia y la
  huella de la v0.0.133 se conserva (075 B, 077 y un modelo con revestimiento); α mueve el número en el
  terreno, en la viga de un revestimiento y en las pruebas del SSR (regla 7); **los totales**, el bloque
  que entra y el α que cambia de material; **el anillo frente a Timoshenko y Goodier (247)**; las
  negaciones (Duncan-Chang por su material, la fase dinámica, el geosintético, α no finito); el archivo
  27 y la lectura de la 26; los resultados, la consulta y el informe; las operaciones.
- Mutaciones (por script), 5 de 5: los totales sin la fase anterior, el elemento que entra con su
  total, el α del material de la fase anterior, la deformación sin escribir, α nulo en la huella.
