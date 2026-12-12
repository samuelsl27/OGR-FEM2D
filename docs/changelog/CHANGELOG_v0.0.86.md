# OGR FEM2D v0.0.86

**Spec 021, parte D (T12): la ventana.**

## Lo nuevo

- **Malla > Ajustes de la malla** (D16): la clase **Mapeada** y los elementos **Cuadriláteros de 4
  nudos** y **de 8 nudos** (con una ayuda: solo con la malla mapeada). Con la mapeada, el diálogo
  toma solo el tamaño del elemento: el número aproximado de elementos, la cota B y las ventanas se
  desactivan, porque la malla mapeada no se refina (regla 7), y la nota de B lo dice.
- **En la barra de estado**: «Malla: … elementos Q8», y en su ayuda la regla del elemento
  («Cuadriláteros de ocho nudos con la regla de Gauss 2 × 2 reducida»; regla 12). Al mallar, «…
  malla mapeada» en lugar del ángulo mínimo y de B, que no tiene.
- **El lienzo** dibuja el polígono de cada elemento de cualquier clase (sus esquinas y sus nudos de
  lado), cada lado una vez.
- Todo en español.

## Lo encontrado

- **El mensaje de «Mallado» suponía la cota B**: con la malla mapeada (sin B ni ángulo mínimo) el
  formato fallaba con `None`. El test de la ventana lo encontró.

## Los tests

`tests/test_gui_quadrilaterals_v0086.py` (4): una malla mapeada de Q8 por el diálogo (lo que se
desactiva, lo que envía, Discretizar y Mallar, la barra de estado y su ayuda); los cuadriláteros con
la graduada, negados en el diálogo; el lienzo con cada lado una vez; las palabras nuevas en español.
Lista por componente de la guía de interfaz: el combo de la clase y el del elemento con sus
textos; los campos que no aplican, desactivados y no ocultos; la ayuda del elemento; la negativa,
en el diálogo, que sigue abierto.
