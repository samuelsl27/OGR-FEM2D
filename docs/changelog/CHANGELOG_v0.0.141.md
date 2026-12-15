# OGR FEM2D v0.0.141

**Spec 031, parte C (T8): las juntas XFEM en la ventana.** En un commit con las partes B y D.

## Lo nuevo

- **Propiedades > Juntas**: la columna «XFEM»; marcada, los extremos abierto y cerrado no se ofrecen
  (los da la geometría, D3: regla 7), y la nota lo explica.
- **Contornos > Redes de juntas**: «XFEM: la malla no sigue sus juntas (cortan los elementos)».
- **El dibujo** (D14): una junta XFEM, con trazo discontinuo; con la malla a la vista, un anillo en
  cada nudo con copias.
- Los textos, en español.

## Pruebas

`tests/test_gui_xfem_v0141.py`: la columna y los extremos, la red, el trazo y los anillos, el
español. La lista por componente de la guía de interfaz, repasada en los diálogos (sin revisión a mano
en pantalla: solo los tests sin pantalla).
