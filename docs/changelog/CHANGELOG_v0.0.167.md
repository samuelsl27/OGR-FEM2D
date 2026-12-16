# OGR FEM2D v0.0.167

**Spec 035, parte B (T6 a T10): los contornos especiales en el modelo, el archivo, los resultados y
las operaciones.**

## Lo nuevo

- **La junta que aísla** (D3–D6): `JointProperty.insulation` («none», «perfect», «conductance») y
  `conductance` (W/m²·°C, sin defecto). **Los nudos del calor** de cada fase (`model/thermal.heat_nodes`):
  las copias de un nudo se unen por las caras de las juntas que no aíslan y quedan separadas por las que
  aíslan; sin ninguna que aísle, los nudos de antes (`canonical_nodes`). Los contactos de las juntas con
  conductancia (`contacts`). **Se niega**: una junta que aísla instalada a mitad de un transitorio, y
  una propiedad que aísla puesta en una interfaz, un pilote o una junta XFEM (regla 7).
- **Las rejillas de temperatura** (D7): `TemperatureGrid` (puntos y el método de `ScatteredField` del
  núcleo, sin defecto) y `ThermalProperty.grid`. **El campo dado** (D8): el de la rejilla del material en
  cada nudo, o su temperatura propia, o la del modelo; con el resultado, de dónde sale cada una.
- **La temperatura estática** (D10, D11): `ThermalSettings.static`; cada fase toma el campo dado de sus
  materiales, sin resolver el calor; ni transitorio, ni advección, ni condiciones activas.
- **Las condiciones nuevas** (D9, D12, D13, D15): los factores n de una temperatura, la función de h de
  una convección o un termosifón, el **termosifón** (`thermosyphon`, con `maximum` y `difference`, sin
  defecto) y el **balance superficial** (`surface_balance`, con su clima). **Los climas** (`Climate`,
  D19): los datos sin defecto se dan; los de suelo desnudo, a_s, b_s, la estabilidad y la evaporación
  nula, con el resultado.
- **El archivo 34** (D24) y la huella (cada cosa solo donde se usa); `tests/_format.py`, con
  `without_34`; los tests que fijaban la versión 33, a la 34.
- **Con el resultado**: en `notes`, `insulation`, `n_factors`, `thermosyphons`, `surface_balance` y
  `given`; en el balance, `surface`; en `deciding`, una fila por cada cosa nueva; en el informe, el
  balance superficial y cada termosifón.
- **Las operaciones**: `temperature_grid_set` y `_delete`, `climate_set` y `_delete`; `thermal_settings`
  (`static`), `thermal_property_set` (`grid`), `thermal_condition_set` (los campos nuevos) y
  `joint_property_set` (`insulation`, `conductance`). El catálogo, regenerado.
- `docs/modelo/formato.md` (la versión 34) y `docs/resultados/formato.md`.

## Lo encontrado

- **Una junta que llega de borde a borde con sus extremos cerrados no parte ningún nudo** si la malla no
  tiene nudos interiores en ella (la columna de 1 × 3 m con un elemento de ancho): el caso 090 la abre
  por sus dos extremos. No es un fallo: es la regla de los extremos de la 015.

## Comprobado

- `tests/test_boundaries_model_v0167.py` (19): la junta con conductancia, perfecta y sin aislar a las
  resistencias en serie en todos los nudos; los nudos de antes sin aislamiento; las negativas; el
  balance de un transitorio; la rejilla por la cota y el plano por TPS, exactos; la estática; el balance
  superficial de la columna del caso 091 a la raíz de su ecuación (a 3·10⁻¹⁰ °C); los factores n, el
  termosifón por su regla; las reglas; el archivo 34, el de la 33 y la huella; las operaciones. **Cinco
  mutaciones** (los nudos unidos también por las juntas que aíslan, la conductancia 1 en todos los
  contactos, la rejilla leída en el centro del elemento, los factores n fuera de `stage_conditions`,
  `static` fuera del archivo), cada una detectada.

- Los modelos de los tres tutoriales, reescritos en el archivo 34 (`tutoriales/construir.py`: solo la
  versión y las claves nuevas); el mensaje nuevo de las operaciones, con su español.

## Suite

La suite entera (`--jobs 8`, sobre la instantánea en un worktree): **2928/2933**. Tres fallos eran
reales y se arreglaron (un mensaje sin español y los modelos de los tutoriales en el archivo 33: el
autotest y los dos tests que los rehacen paso a paso); los otros dos son los de reloj de siempre
(`test_during_the_ssr` y `test_the_default_grace_stops_between_stages`, que fallan cuando el equipo está
cargado). Con los arreglos, los cinco archivos de esos tests, en verde sobre la instantánea corregida
(42/42).
