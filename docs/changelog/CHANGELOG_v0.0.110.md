# OGR FEM2D v0.0.110

**Spec 026, parte A (T1 a T4): la ley de Hardening Soil en el motor y su calibración.** Abierta por
la propietaria el 2026-12-14; la spec revisada (D1–D26), el plan y las tareas, y el caso 068 escrito
antes de medir el programa entero, en su commit (T0, T0b). Sin tocar `rust/`: la ley es de la
referencia en Python y la variante de Rust, ante una fila de tipo 10, integra la fase con ella
(D13), como las leyes de las specs 020 a 025.

## Lo nuevo

- **Las fuentes** (D2): la habilitación de **Schanz (1998)** (§4.2 y §4.5) y la tesis de **Benz
  (2007)** (§7.2–7.4, Box 7.1, ap. B–D), descargadas de la página abierta del Institut für
  Geotechnik de Stuttgart y guardadas en `Referencias/Bibliografia/10_Suelos_endurecimiento/`; el
  artículo de Schanz, Vermeer y Bonnier (1999) no se ha conseguido.
- **La ley** (D5, D6, D8–D12): `engine/reference/hardening_soil.py`, `HardeningSoil`: el **cono**
  de superficies hiperbólicas con la dilatancia de Rowe (ψm ≥ 0), la **rotura** de Mohr-Coulomb, el
  **casquete** elíptico con su endurecimiento por σ3 y el **corte a tracción**, cada superficie con
  su plano principal y sus dos de esquina (Koiter); la rigidez E_i, E_ur con σ3 + c cot φ ≥ s_min.
  En tracción positiva, con las ecuaciones de las fuentes reescritas en la cabecera del módulo.
- **El escalón** (D5): Euler implícito en tensiones principales (el flujo, la dilatancia, la
  rigidez de las superficies y el endurecimiento al final del escalón; la elasticidad, la del
  principio, como Schanz §4.2.7), Newton con **el jacobiano por el paso complejo** (exacto a
  redondeo), tres arranques (la prueba, la tensión del principio, el último resuelto); **la búsqueda
  del conjunto activo** de la 025: el cono (o la rotura) y el casquete violados, las actualizaciones
  rápidas (fuera el multiplicador más negativo, dentro el más violado, la esquina de una familia a la
  vez) y todos los conjuntos por tamaño; **dos familias con su esquina en el mismo empate se prueban
  de tres en tres** (sus cuatro planos no son independientes: Carathéodory, como el corte de la 008).
  **La tangente consistente**, el bloque de la tensión de la inversa del jacobiano (mínimos cuadrados
  donde los multiplicadores no son únicos y la tensión sí), ensamblada como la de Mohr-Coulomb.
- **El estado** (D8, D12): la marca, γᵖ y p_p; la primera vez, γᵖ el del cono por la tensión y p_p
  = OCR · el casquete por la tensión; **fuera de la rotura o del corte, error** (RF-5). **Dos bits
  nuevos** en `laws.py`: `CAP` (64) y `FAILURE` (128).
- **La calibración** (D7): `engine/hardening_soil_calibration.py`, E_i^ref, α y K_s/K_c tales que la
  ley dé E_50^ref (la secante en q_f/2 de un triaxial drenado a σ3 = p_ref, normalmente consolidado,
  50 y 100 escalones extrapolados), E_oed^ref y K_0^nc (la tangente en el edómetro desde el estado
  K_0^nc con σ1 = p_ref); Newton en logaritmos con mitades; en memoria por material.
- **El motor** (D13–D15): el tipo 10 en la tabla y en `PYTHON_ONLY`, con su fila de 14 columnas;
  `VALIDATED` con T6 y Q8 en los dos análisis; la regla `hardening_soil` (acoplado al agua, valores
  por punto); el SSR la rechaza (`reduction.NotReducible`).
- `docs/motor/leyes.md` y `entrada.md`, al día.

## Lo encontrado

- **Errata de Benz (2007)**: su ec. (7.20) y el Box 7.1 imprimen el casquete con − p² (negativo para
  toda tensión isótropa); Schanz (1998), ec. (4.71), con + p², la que se usa (D4). **Del catálogo**
  (T07b §4.2): el denominador de sin φcv, el casquete endurecido con p_c y no con σ3, E_50 con σ1.
- **E_i^ref puede ser mayor que E_ur^ref**: Benz lo publica así para su arcilla (Tabla D.1, 14 050
  frente a 11 500): el cono deja entonces una zona elástica al principio de la carga (la regla que
  lo prohibía, del prototipo, se quitó).
- **Con los internos de Benz para la arena densa** (Tabla D.1), la calibración da E_i^ref = 65 251,
  α = 1.4751 y K_s/K_c = 1.8391 frente a sus 65 488, 1.47 y 1.84 (0.36 %): la lectura de las
  ecuaciones y de la calibración coincide con la suya. En las arcillas, hacia el 8 % (D18, caso 068 F).
- **El casquete solo existe con p > 0** (el elipse cierra el cono por el lado de la compresión): sin
  esa condición, una extensión hasta el corte a tracción quedaba «fuera» del casquete al otro lado
  del origen y no había conjunto válido; y el cono, solo con q_a > 0.
- **En el vértice** (c = 0 y σ_t = 0, la rotura y el corte en el mismo punto) los multiplicadores no
  son únicos y el Newton halla unos u otros según el arranque: un conjunto se acepta con el primer
  arranque que da multiplicadores válidos.
- **La calibración es lenta**: 20 a 80 s por material en Python (unos 30 ensayos triaxiales); se
  calcula una vez por material y datos.

## Comprobado

- `tests/test_hardening_soil_engine_v0110.py` (16): **la hipérbola del triaxial drenado** (Benz
  7.14) en cada escalón y la meseta q_f, con y sin cohesión, a 10⁻⁹; el biaxial en deformación plana
  con σz = σ3 + νq; la descarga con E_ur y la recarga a la misma hipérbola; **Rowe**, el esquema de
  la fuente en forma cerrada; **la compresión isótropa en el casquete**, exacta con m = 0 y el
  esquema de la fuente con m = 0.75; el signo (el cono y el casquete a la vez, la contracción, la
  dilatación y la rotura); **la tangente contra diferencias** en 150 estados al azar en los dos
  análisis, con el cono, la rotura, el casquete, el corte y las esquinas; el estado inicial y sus dos
  rechazos; el punto y la probeta (T6, Q8, los dos análisis) a 10⁻⁸; Rust delega (tipo 10); las
  reglas; la calibración que devuelve sus datos a 10⁻⁶ y los internos de Benz a 0.5 %; **la regla 7**
  (m, R_f, ψ, OCR, s_min, E_i^ref, α, K_s/K_c, E_ur^ref, ν, p_ref, c, φ y σ_t mueven el número).
- **Mutaciones** (los dientes): ver la lista al final de la parte (T4).
