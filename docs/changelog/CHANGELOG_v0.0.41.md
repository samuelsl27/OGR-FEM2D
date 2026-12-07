# OGR FEM2D v0.0.41

**Spec 012, parte B: las fases de construcción en el modelo, el archivo, las operaciones y los
resultados** (D1, D2, D3, D7, D8, D10). En `main`.

## T7: el modelo

- `Assignment` gana dos tablas, vacías cuando no dicen nada: `materials`, el material de cada fase
  (el de la primera es `material`, el del estado inicial), y `released`, la fracción de su fuerza
  de excavación liberada al final de cada fase. `Assignment.material_in(k)`, `released_in(k)` y
  `model.used_materials` (los materiales de todas las fases, para el SSR y lo que decide).
- **Fuera la regla `reactivated`**: una región excavada puede volver (D2). Entra la regla
  `released`: de 0 a 1; por debajo de 1 solo donde la región está excavada (regla 7); no baja
  mientras sigue excavada; 1 en la fase anterior a que vuelva. Y en `assignment`, que el material
  de cada fase exista y que el primero sea el de la región.
- Las ediciones (`stages.py`): `assign_material` desde una fase o solo en ella (ya no rechaza el
  cambio); `set_excavated` deja volver; `set_released` (nueva); insertar y borrar fases arrastra
  las dos tablas, escritas en su forma corta.

## T8: el archivo, versión 7

Cada asignación escribe `materials` y `released` como `{fase: valor}` o `null`; una de la versión 6
se lee con `null`. **La huella de un modelo sin las tablas es la de antes**: `null` queda fuera, así
que los resultados ya calculados no quedan viejos al abrirlos con esta versión.

## T9: la traducción

`to_engine` da a cada fase su `element_material` (None donde es el de la primera) y su `held`
(1 − liberado donde la región está excavada; None si no retiene nada). Lo que decide el resultado
(regla 12) dice las regiones que entran, el material por fase y las fracciones liberadas. Una pieza
suelta se dice con las regiones de sus asignaciones; desde esta versión el motor da siempre los
elementos de la pieza (`InsufficientRestraintError.elements` y `whole`).

## T10: el resumen y las operaciones

`stages.summary` (D8): por fase, las regiones excavadas y las que entran, los cambios de material,
las fracciones liberadas, las condiciones que empiezan y dejan de actuar y los factores que
cambian. Operaciones nuevas `region_release` y `stage_summary`; `material_assign` por fase. El
catálogo, al día.

## T11: los resultados y el informe

El `.h5` guarda, por fase y opcionales, `entered_nodes`, `entered_elements` y `held`, sin cambiar
`format_version`; `Results.construction(k)`. Las fuerzas de excavación no se guardan (las usan las
fases siguientes y el SSR en el mismo cálculo). El informe da, por región, el material por fase y
la fracción liberada.

## Las pruebas

`tests/test_stages_model_v0041.py` (14 tests): las reglas, las ediciones, el archivo 7 y el 6, la
huella, la traducción, **la regla 7** (con el 40 % liberado, los desplazamientos son 0.4 de
liberarlo todo; un material más ligero en una fase mueve el modelo), la pieza suelta por sus
regiones en un cálculo, las operaciones con su deshacer, el resumen, lo que decide y el informe, y
el `.h5`. **Mutaciones: 16 de 16 detectadas** (en `tasks.md`); una se escapó a la primera versión
(el informe sin la fila de lo liberado: el texto de lo que decide la tapaba) y el test se afinó.
Cambiados: los tests que fijaban la versión 6 del formato, `_format.py` (la 7), el censo de las
reglas (`released` por `reactivated`), el de las ediciones con su operación y `TestRF4` de
`test_model_stages_v009` (lo que antes se rechazaba ahora se hace).

## Lo encontrado

- **El informe de un modelo con superficies de agua no se puede generar** (regla 6: dicho y sin
  corregir). En «lo que decide el resultado», la superficie de cada material por fase va como un
  diccionario (`translate.water_values`, desde la v0.0.32), y el informe solo sabe escribir números
  y textos: `report.info.report` sale con `TypeError` (comprobado con el modelo del caso 023). Lo
  nuevo de esta spec va como texto para no caer en lo mismo. La corrección es de una línea, a la
  espera del OK de la propietaria.
- Que con la regla de D1 («una región no vuelve con fuerza retenida») una región excavada en una
  sola fase y rellenada en la siguiente no puede retener nada: la relajación necesita al menos dos
  fases excavadas, la que relaja y la que libera el resto. Es lo que pide el método.
