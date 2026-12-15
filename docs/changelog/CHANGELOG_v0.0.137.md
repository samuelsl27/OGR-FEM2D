# OGR FEM2D v0.0.137

**Spec 030, parte D (T10 y T11): los casos 078 a 080 y el cierre.** Queda el OK de la propietaria a
D1–D22.

## Lo nuevo

- **Los casos**, con sus modelos en su carpeta (`tests/_case_078_080.py` los construye como lo haría un
  ingeniero y los escribe), calculados con Rust:
  - **078** (`VER-THM-15`), la columna que se dilata: A con ν = 0 (la ficha) y B con ν = 0.3;
  - **079** (`VER-THM-16`), la viga de acero en el lado de una columna blanda que se dilata igual;
  - **080**, el cilindro hueco con flujo de calor estacionario de Timoshenko y Goodier (§135, ec. 247),
    en axisimetría con w = 0 y una fila de 16 Q8.

## Lo encontrado

- **Los tres cumplen con los números que se predijeron antes de medir.** 078 A: 0.00125 y 0.00375 m (la
  ficha), error de 7·10⁻¹³; 078 B: 0.001625 y 0.004875 m, (1 + ν)αΔT, error de 2·10⁻¹². 079: 0.02 m en
  la cabeza, error de 3·10⁻¹¹, y la viga sin esfuerzos (10⁻¹³). 080: u a 3.378·10⁻⁶ de max|u|, σ_r a
  1.025·10⁻⁴, σ_θ a 1.543·10⁻⁴ y σ_z a 5.20·10⁻⁵ de max|σ_θ|: **los del prototipo de una dimensión, a sus
  cuatro cifras** (una fila de Q8 con w = 0 es ese elemento).
- **THM-15**: la referencia da αΔT porque no pone la deformación térmica fuera del plano (T12 §1.2.E); con
  ν = 0.3 el programa da (1 + ν)αΔT, la de las fuentes. **THM-16**: igual en la viga.
- **El 079 se cambió de Q8 a T6 antes de medirlo**: un modelo con revestimientos se malla con triángulos
  (021, D12). Anotado en el caso.
- **El `esperado.json` de un caso necesita `tolerancia_relativa` y una ficha de texto**: la ayuda los lee
  de todos (el 080, sin ficha, dice «ninguna»). Lo encontró la suite entera, como ya pasó en la 029.

## Comprobado

- `tests/test_cases_078_080_v0137.py` (4): los tres casos con las tolerancias de su `esperado.json`, el
  080 también contra los errores del prototipo (al 1 %), y los modelos de las carpetas iguales a los que
  se construyen.
