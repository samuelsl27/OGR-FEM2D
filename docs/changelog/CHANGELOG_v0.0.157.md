# OGR FEM2D v0.0.157

**Spec 033, parte B (T5 a T9): el agua que se hiela en el modelo, el archivo, los resultados y las
operaciones.** Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **`FreezingWater`** en `ThermalProperty.freezing` (D6–D10): la porosidad, el contenido de agua, la
  densidad seca, la curva (lineal, exponencial o tabla), la líquidus (0 °C) y la fracción residual (0),
  el calor latente (sí), la capacidad (constante o por componentes) y la ley de la conductividad (la de
  la propiedad, Johansen o Côté y Konrad). **Las constantes del agua y del hielo** en
  `ThermalSettings` (D13), con su fuente.
- **Las reglas** (D14): cada campo con lo que falta o sobra, por su nombre (regla 7 incluida: una ley
  con conductividad o tabla, la capacidad por componentes con ρc, los parámetros de una curva o una ley
  que no es la suya); **un transitorio con agua y θ ≠ 1 o la capacidad consistente no se calcula**, con
  el material.
- **La traducción** por fase a los `Water` del motor y sus `Constants`; un material con ley no necesita
  conductividad, y uno con capacidad por componentes no necesita ρc.
- **El archivo 31** (D17): `freezing` en la propiedad térmica y las constantes en `thermal`; lee la 30
  sin agua y con las constantes de D13. **La huella** lleva el agua solo si algún material la tiene, y
  con ella las constantes: un modelo sin agua guarda su huella.
- **Los resultados** (D15, D16): `water` en el grupo `thermal` del `.h5` (f, θ_u, θ_i por elemento),
  **«agua no congelada», «contenido de hielo» y «fracción helada»** en el catálogo, la parte latente del
  balance en las notas y en el informe, y lo que decide el resultado: el método, las constantes y el agua
  de cada material, con su español.
- **Las operaciones** (D19): `thermal_property_set(freezing={...})` cambia los valores dados del agua
  (un objeto vacío la quita) y `thermal_settings` acepta las constantes.
- `docs/modelo/formato.md` (la versión 31) y `docs/resultados/formato.md` (`water`); los tutoriales,
  escritos de nuevo con el archivo 31.

## Lo encontrado

- **Un modelo con una regla rota no se malla** (`translate.mesh` valida antes): los tests de las reglas
  del agua las comprueban sobre el modelo sin mallar.
- **Subir el archivo a 31 rompió lo que lo enumera** (la suite entera lo encontró): las dos listas
  explícitas de versiones de `tests/_format.py` (`as_version_13` y `lines_as_version_3`), las aserciones
  del número en los tests de los archivos de los casos 005–007 y 013–015 y en el de los complementos del
  SSR, y dos tests que quitaban a mano lo de las versiones nuevas (las vistas de la 037 y XFEM). El
  catálogo de operaciones (`docs/operaciones/catalogo.md`), escrito de nuevo con los campos nuevos.
- **Las constantes no deben mover la huella de un modelo sin agua**: los tutoriales y todos los modelos
  de antes las escriben ahora en el archivo, con sus valores por defecto, y su huella es la misma.

## Comprobado

- `tests/test_freezing_model_v0157.py` (13): las reglas del agua y la regla 7 con la propiedad; la
  negativa de θ ≠ 1 y de la capacidad consistente; el archivo 31 de ida y vuelta a los mismos bytes y
  la lectura de la 30; la huella sin agua (las constantes no la mueven) y con agua (sí); **la columna
  por el modelo, la misma que por el motor a 10⁻⁹**; las constantes llegan al motor; el cálculo entero
  con el `.h5`, las magnitudes, el balance con latente, las notas y lo que decide; las operaciones; **la
  regla 7 en cada campo del agua** (16) por el modelo.
