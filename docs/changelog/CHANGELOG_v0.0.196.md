# v0.0.196 — Una junta abierta no resiste y recuerda su hueco (spec 053)

Fecha: 2026-12-31.

La spec 053 entera, aprobada por la propietaria el 2026-12-30. Cambia la ley de las juntas cuando se abren: juntas y redes
conformes o XFEM, interfaces de revestimientos, fuste de pilotes y caras de geosintéticos. **Donde ninguna junta se abre,
los números son los de antes.**

> **Recalcula los resultados con juntas abiertas.** El modelo no cambia, así que el programa los sigue dando por válidos.
> El factor de seguridad puede bajar: en el bloque del caso 097, de 1.79 a 1.47.

## Qué hay

- **Una junta abierta no lleva nada**: ni compresión, ni tracción, ni corte, ni rigidez. Antes conservaba el corte hasta
  c − σt tan φ y, con σt > 0, seguía tirando con σt.
- **Recuerda su hueco**, la distancia entre las caras. No toma compresión hasta que se tocan. Antes la tomaba en cuanto
  empezaba a volver, con las caras separadas.
- **Al cerrarse recupera toda su resistencia**, con la cohesión y σt, o la residual si ya la había alcanzado. El corte
  empieza en cero.
- El hueco pasa de una fase a la siguiente y a los ensayos del SSR. Una junta que sale de la fase y vuelve entra sin él.
- Las juntas elásticas, las que todavía no deslizan y las de kn = 0 dan los números de siempre.
- **El `.h5`** guarda el hueco en la octava columna de `states`. Los archivos anteriores se abren, con hueco 0.
- **El informe** dice, junto al resultado, qué hace una junta abierta. Lo dice también cuando el modelo solo tiene
  interfaces o pilotes, que usan la misma ley y no lo decían. La ayuda de las juntas, al día, en los dos idiomas.
- El motor en Rust no cambia: la ley de las juntas está solo en Python y las dos variantes usan la misma. El crate sigue
  en la 0.0.188.

## De dónde sale

- El contacto con hueco y su penalización: Cerfontaine, Dieudonné, Radu, Collin y Charlier (2015), *Computers and
  Geotechnics* 69, 124–140, §3.1, ecs. 2, 5 y 6. Cierra la entrada 015-12, que pedía una fuente.
- La cohesión solo donde hay contacto, en la estabilidad de un bloque: USACE, EM 1110-2-2100 (2005), §5-2.c.
- **Que la cohesión y σt vuelvan al cerrarse no lo da ninguna fuente leída.** Es una decisión de la propietaria
  (2026-12-30).

## Qué se encontró

- **La ley anterior dejaba inclinado un bloque que se empuja y se suelta**: 4.9·10⁻⁵ rad de los 1.39·10⁻⁴ que giró, con
  180 kPa en un borde donde debía haber 100.
- **El factor de seguridad de un bloque que se levanta salía alto**, porque la cohesión actuaba en toda la base: 2.39,
  1.79 y 1.54, frente a 2.20, 1.46 y 1.15 a mano.
- **Ningún caso de validación abría una junta**, y por eso no se había visto.
- **Un geosintético suelto por las dos caras para el cálculo** (rigidez tangente singular), con la ley de antes y con la
  nueva, en el mismo escalón. Es la entrada 038-02.
- **Anomalía sin corregir (053-02)**: con ks = 0 exacto, una junta comprimida que entra con más corte del que resiste
  pierde la compresión. Ya pasaba. En un punto a 100 kPa de compresión, la v0.0.192 daba 2 kPa de tracción y esta da 0.
- **La roca diaclasada (053-01)** tiene su propia ley y sigue como estaba: un plano abierto conserva la cohesión.

## Medidas

| Caso | Qué | Medido | Esperado |
|---|---|---|---|
| 095 | ciclo de 12 fases, 4 leyes, las dos variantes | error máximo 6.8·10⁻¹⁰ | forma cerrada, 10⁻⁵ |
| 096 | longitud comprimida al empujar | 2.45 m | 2.40 ± 0.1 |
| 096 | compresión máxima al empujar | 333.6 y 333.7 kPa | 333.33 ± 13.9 |
| 096 | compresión máxima al soltar | 100.28 y 100.37 kPa | 100 ± 1 |
| 097 | F con H = 120, 180, 240 y 280 kN/m | 3.586, 2.211, 1.469 y 1.148 | 3.591, 2.200, 1.462 y 1.146 |
| 098 | σt = 20: longitud y compresión máxima | 2.55 m y 332.3 kPa | 2.564 ± 0.1 y 332.0 ± 12.2 |
| 098 | σt = 50: longitud y compresión máxima | 2.95 m y 321.6 kPa | 2.940 ± 0.1 y 322.1 ± 9.3 |

Los valores esperados y las tolerancias se escribieron antes de medir. Con la ley anterior, los cuatro casos quedan fuera.

**Antes y después.** Los casos de la suite 030 a 037, 081 a 083 y 090 a 094, donde están todos los que llevan juntas,
interfaces, pilotes o geosintéticos, miden lo mismo dígito a dígito con la v0.0.192 y con esta: en ninguno queda una junta
abierta (`evaluacion.md` de la spec).

**El banco entero** (`validacion/banco.py`, 19 casos), antes y después: los 19 cumplen con las dos leyes y escriben lo
mismo línea a línea, sin contar los segundos. Ninguno lleva juntas. Las dos vueltas, con el núcleo v0.2.40: la comparación
se hizo sobre la v0.0.192, antes de unir la v0.0.194 y la v0.0.195.

## Tests

- `test_joint_gap_v0196.py` (18): la ley contra una cuenta hecha con la posición de las caras, en 60 caminos al azar por
  ley; σt antes y después de abrirse; la dilatancia; la tangente; lo que no cambia; las fases, el SSR y el archivo; un
  bloque lanzado hacia arriba, que vuelve a caer cuando debe, y otro con presión de agua; una junta que se abre en un
  revestimiento, un pilote, un geosintético y una XFEM; y lo que dice el informe.
- `test_cases_095_098_v0196.py` (4): los casos.
- **Dos tests cambian**, los aprobados en D13, los dos de `test_joints_engine_v0053.py`: el de Lourenço exige ahora
  tracción nula en un punto abierto, y sigue comprobando el retorno de la fuente; el de los ajustes gana un paso con un
  par marcado, donde σt residual mueve el número.
- **Mutaciones**: siete, y todas hacen fallar algún test. En la ley, no cruzar el hueco, dejar la cohesión en lo abierto,
  contar σt con la junta ya abierta, dejarle rigidez y abrir la de kn = 0. En el archivo, no guardar el hueco y no
  rellenar el de siete columnas.

## Suite

La suite entera, con `ogr_core 0.2.41`, Python 3.14 en Windows y `--jobs 6`: **3100 de 3100**, sin fugas ni tramos
muertos. La primera pasada dio 3099: a los casos 096, 097 y 098 les faltaba la tolerancia general que enseña la ayuda, y
lo vio `test_are_the_folders` (`test_gui_help_v0015.py`). Se añadió con el OK de la propietaria (2026-12-31): es la mayor
de las tolerancias de cada caso, sobre su valor esperado. Los tests siguen usando las que se escribieron antes de medir,
que no cambian.
