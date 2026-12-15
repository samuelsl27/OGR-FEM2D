# OGR FEM2D v0.0.140

**Spec 031, parte B (T5 a T7): las juntas XFEM en el modelo, el mallador, el archivo 28 y los
resultados.** En un commit con las partes C y D (v0.0.141 y v0.0.142).

## Lo nuevo

- **El modelo** (D16): `Joint.xfem` y `JointNetwork.xfem` (la red lo pasa a sus juntas); `add_joint`,
  `add_joint_network` y sus operaciones (`joint_add`, `joint_edit`, `joint_network_add`,
  `joint_network_edit`) con `xfem`. Se niegan una junta XFEM que toca una conforme, una interfaz o un
  pilote (su cruce no tiene fuente), las juntas XFEM con cuadriláteros, con bulones y con el
  probabilístico (sus puntos varían de elemento a elemento).
- **El mallador** (D17): las juntas XFEM no entran en su entrada (`joints.conforming`, `line_of`);
  sus vértices siguen siendo puntos del modelo. **El enriquecimiento no se guarda** (D10): la traducción
  lo calcula de la malla y las juntas (`model/xfem.laid`) y el contexto lleva la malla con sus copias.
- **La traducción**: las copias, los elementos cortados, los tramos y `xfem_active` por fase; las
  condiciones de un lado sujetan las copias cuyo trozo lo toca (D25, `conditions.segment_nodes`) y las
  de un vértice, las que tocan el contorno; las cargas repartidas encuentran las copias de sus nudos;
  el campo de tensiones iniciales, por los puntos de cada elemento.
- **El archivo 28** (D18): `xfem` en cada junta y red; un archivo de la 27 se lee con falso. Los tests
  que comprobaban la 27 pasan a la 28; `tests/_format.py`, `without_28`.
- **Los resultados** (D13): los tramos son juntas del `.h5`, en orden a lo largo de su junta
  (`calculate.xfem_rows`), y la tabla y el gráfico de la 015 los leen igual; `strains.geometry` con los
  puntos de los cortados; la recuperación en los nudos, con un número de puntos variable; el informe
  dice, por junta XFEM, la longitud representada, los elementos cortados, los nudos con copias, las
  astillas unidas con su τ y la regla de integración (regla 12).

## Lo encontrado

- **Un tramo que cruza un elemento de lado a lado no lo partía** a veces: su extremo, ajustado al
  lado, quedaba a 10⁻¹⁷ fuera de la recta del lado y la unión de Shapely no lo anudaba. Cada tramo se
  alarga 10⁻⁷ (en las coordenadas del elemento) para formar las caras. Con ello la columna con junta
  XFEM y la conforme dan lo mismo a 2·10⁻⁸ con h = 1 m y a 10⁻⁹ con h = 0.5 m.

## Pruebas

`tests/test_xfem_model_v0140.py`: el modelo, la red, las negativas, la traducción (las copias de la
base), las fases, la regla 7, el archivo 28 y la 27, los resultados a lo largo de la junta, el
informe.
