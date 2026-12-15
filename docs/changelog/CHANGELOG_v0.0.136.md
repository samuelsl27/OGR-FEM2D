# OGR FEM2D v0.0.136

**Spec 030, parte C (T9): la dilatación en la ventana.**

## Lo nuevo

- **Térmico > Propiedades térmicas**: el campo «Dilatación térmica α (1/°C)», con su ayuda (desde el
  final de la primera fase; en deformación plana con la componente fuera del plano; 0, ninguna).
- **Soporte > Propiedades de revestimiento**: el mismo campo para sus vigas ((1 + ν)αΔT en cada
  componente; un geosintético no tiene).
- **Interpretar**: la magnitud «Deformación térmica» entre las térmicas, con su unidad (—), su convenio
  (positiva cuando alarga) y de dónde sale (αΔT desde el final de la primera fase, la media de los
  puntos de cada elemento).
- Todos los textos nuevos, con su español (regla 2). Sin acción nueva: los dos campos están en
  diálogos de un menú (regla 3).

## Comprobado

- `tests/test_gui_thermal_strain_v0136.py` (4): los dos diálogos muestran la dilatación y la dan en una
  operación; un valor que no es un número se dice y el diálogo sigue abierto; la magnitud en Interpretar
  con su unidad, su convenio y su procedencia; el español.
- Mutaciones (por script), 2 de 2: el α sin leer de su campo; el α del revestimiento sin mostrar.
