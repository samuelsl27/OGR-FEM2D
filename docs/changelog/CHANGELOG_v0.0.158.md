# OGR FEM2D v0.0.158

**Spec 033, parte C (T10 a T12): el agua que se hiela en la ventana.** Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **Térmico > Propiedades térmicas**: el bloque **«Agua que se hiela»** (D18), que se marca o no: la
  porosidad, el contenido de agua y la densidad seca; la curva de la fracción no helada (lineal,
  exponencial o tabla) con la líquidus, la sólidus, la anchura, la fracción residual y la tabla; el calor
  latente; la capacidad (la ρc de arriba o por componentes, con el calor de los sólidos); y la
  conductividad (la de arriba, Johansen con su textura y su suelo seco, o Côté y Konrad con κ, χ y η).
  **Solo están activas las casillas de la curva, la capacidad y la ley elegidas**, y las otras se mandan
  vacías (regla 7). Desmarcado, quita el agua. Un único `thermal_property_set`.
- **Térmico > Ajustes térmicos**: las constantes del agua y del hielo, con su fuente escrita debajo.
- **Interpretar**: «Contenido de agua no congelada», «Contenido de hielo» y «Fracción helada» entre las
  magnitudes del calor, adimensionales, con su procedencia (la fracción con la temperatura del centro de
  cada elemento) y su convenio en la leyenda.
- Todo en español (regla 2).

## Lo encontrado

- **Un tipo de magnitud nuevo necesita sus cuatro tablas en la ventana** (la unidad, la unidad propia,
  la procedencia y el convenio): sin la primera, elegir la magnitud rompía el dibujo (`KeyError`). El
  test de Interpretar lo encontró.
- **La regla 2 no admite una traducción igual al inglés**: «Johansen», «χ (W/m/°C)» y «η» pasaron a
  «Johansen's law», «χ of the dry soil» y «η of the dry soil», con su español.
- **La guía de interfaz** (lista del diálogo): los valores por defecto de la líquidus y de la fracción
  residual salían de un literal del diálogo; ahora, del modelo. La validación sigue siendo al aceptar,
  como en el resto de diálogos térmicos de la 029 (sin validación en línea: queda como estaba).

## Comprobado

- `tests/test_gui_freezing_v0158.py` (6): el bloque del agua de ida y vuelta, con el cambio de curva
  que vacía la sólidus y el desmarcado que quita el agua; una casilla que no es un número; la ley de
  Côté y Konrad y la capacidad por componentes; las constantes de los ajustes; las magnitudes en
  Interpretar; el español.
