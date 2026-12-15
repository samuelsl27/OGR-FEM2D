# OGR FEM2D v0.0.131

**Spec 029, parte B (T4 a T7): el térmico en el modelo, el archivo, los resultados y las
operaciones.** Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **El modelo** (`model/model.py`): `Material.thermal` (`ThermalProperty`: k₁, k₂/k₁, el ángulo,
  la tabla k₁(T), ρc, la fuente y su temperatura inicial), `Model.thermal` (`ThermalSettings`),
  `Model.thermal_conditions` (`ThermalCondition`: temperatura, flujo, flujo en un vértice y
  convección, con su valor por fase y su función del tiempo de la 028) y `Model.heat_sections`.
  La regla `thermal` (`model/thermal.problems`).
- **La traducción de cada fase** (`model/thermal.py`): el dominio, los elementos activos con todos sus
  nudos, **las copias de una junta, un nudo** (D4); las condiciones en los nudos, con el vértice
  mandando sobre el tramo (también donde dos tramos se tocan en una esquina); el tiempo de las fases;
  el campo inicial uniforme, por material o estacionario; los puntos de control; y lo que se niega
  antes de calcular (`check`): un material sin conductividad (o sin capacidad en un transitorio),
  los tiempos, la temperatura inicial, el dominio que cambia en un transitorio y el estacionario que
  nada fija (D18).
- **El archivo, versión 26** (D24): lee la 25. **La huella** lleva el calor solo con el análisis
  activado (las condiciones con el contenido de su función; las secciones nunca).
- **Los resultados**: el grupo `/stages/NNNN/thermal` del `.h5`, el catálogo (temperatura, flujo de
  calor en x, en y y su módulo, gradiente), `results/thermal.py` (la consulta en un punto con las
  funciones de forma de su elemento, el dibujo, **la sección**, el balance y las historias), y el
  cálculo de cada fase dentro de `calculate`, después de la mecánica de la fase.
- **Las operaciones** (`api/ops/thermal.py`): `thermal_settings`, `thermal_property_set`,
  `thermal_condition_set`, `thermal_condition_delete`, `heat_section_set`, `heat_section_delete`,
  `thermal_results`, `thermal_section` y `thermal_run`; `results_query` da las magnitudes térmicas en
  un punto y a lo largo de una polilínea. Lo que decide el resultado (`translate.thermal_values`,
  regla 12) y la sección «Calor» del informe.
- `docs/modelo/formato.md`, `docs/resultados/formato.md` y el catálogo de operaciones, al día.

## Lo encontrado

- **Dos tramos que se tocan en una esquina con temperaturas distintas** (THM-01) chocaban aunque una
  condición en el vértice decidiera ese nudo. Ahora el vértice lo resuelve, como dice D13 del agua; si
  no hay vértice, sigue siendo un error que nombra las dos.
- **El flujo de los elementos no es conservativo; las reacciones sí**: una sección que cierra la placa
  con una fuente da lo que sacan las temperaturas impuestas con un 4.6 %, 1.4 % y 0.4 % de error con 4,
  8 y 16 divisiones (T6); el balance, a redondeo. La sección es una estima; el balance, la medida.
- **Con θ = 1 la función del tiempo se toma al final de cada paso** (ZT 18.15 con θ = 1): un flujo que
  crece de 0 a 2 en cuatro pasos mete 1.25 y no 1; el balance lo dice así, a redondeo.
- **Una tabla k₂/k₁ sola no mueve un campo a lo largo de k₁** (la barra): la regla 7 se comprueba con
  el ángulo.

## Comprobado

- `tests/test_thermal_model_v0131.py` (18): las reglas; las ediciones (con las fases que se insertan y
  se borran, el contorno que se borra con sus dependientes, la función que no se puede borrar); el
  archivo de vuelta al mismo modelo y los mismos bytes, y uno de la 25; la huella; **la placa de 8 T3
  por el modelo, 200 a 10⁻⁹** (T3 y T6); el vértice que manda; **la junta que no aísla** (el perfil
  lineal a 10⁻¹²); lo que se niega; el campo inicial por material y la función del tiempo; el arranque
  estacionario; dos fases de un transitorio; **la barra de THM-03 por todo el cálculo** (el `.h5`, la
  consulta a 0.2 %, el balance, la sección, la historia, el dibujo); sin análisis térmico, nada escrito
  ni dicho; la sección que cierra el dominio; las operaciones de punta a punta; la regla 7 de cada
  ajuste y de cada propiedad.
- Mutaciones, 7 de 7.
- Los tests que leían la versión 25 del archivo, a la 26; `tests/_format.py`, con `without_26`.
