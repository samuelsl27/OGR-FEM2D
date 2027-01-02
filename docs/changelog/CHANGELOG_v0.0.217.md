# v0.0.217 — Lo que les faltaba a cuatro leyes y a las variaciones

Fecha: 2027-01-02. Spec 042, parte E (T27–T32). No cambia ningún resultado: todo lo nuevo se da a propósito.

## Qué se encontró

- **La probeta a volumen constante ya funcionaba** (024-07). Con las dos direcciones en deformación no queda ningún grado
  libre, y desde la v0.0.138 una fase así se calcula. Faltaba el test.
- **La solución publicada de Potts y Zdravković (§9.7.2) no se podía reproducir** porque su G crece con la superficie, y la
  ley solo tenía G o ν constantes. Con la forma nueva sale al 0.7 % (caso 103). Lo que separa es el volumen específico, que la
  fuente toma constante.
- **Duncan et al. (1980) dan φ = φ0 − Δφ log10(σ3/pa) solo para suelos sin cohesión** y dentro de las presiones
  ensayadas. Con c > 0 la ley la rechaza, y fuera de esas presiones φ se acota a [0, 89°]. De un módulo volumétrico en
  rotura no dicen nada: no se pone.
- **Hoek-Brown permite más tracción de la que tiene una roca.** Hoek y Martin (2014, pág. 292) ajustan la de la roca intacta
  como σci/(8.62 + 0.7 mi); la del criterio es s σci/mb. La ventana escribe las dos.
- **En el plano σ1 = σt el potencial de Hoek-Brown es una recta**, así que todos los retornos con el corte son lineales, sin
  iteración propia.

## Qué cambia

- **Cam-Clay: G proporcional al tamaño de la superficie** (D29, 023-01), la tercera opción de *Define Materials*.
- **Duncan-Chang: Δφ**, la caída de φ por cada diez veces σ3 (D30, 022-03); también en el factor de resistencia.
- **Hoek-Brown: un corte a tracción dado** (D31, 008-04), con o sin residual, en deformación plana y axisimetría, y como
  matriz de la roca diaclasada. Solo en la referencia de Python, como las demás leyes nuevas: la variante de Rust integra la
  fase con ella.
- **Variaciones de E y de c con la distancia al terreno o por una tabla de cotas** (D32, 020-07). Las dos llegan también
  desde un `.ogr` de OGR Slip2D, que antes las perdía con un aviso.
- Junto al resultado, cada una con su valor, y Hoek-Brown sin corte, con la tracción que permite (regla 12).
- El formato 37 guarda lo nuevo.

## Tests

- `test_laws_v0217.py` (21). El corte de Hoek-Brown, contra la proyección en la energía hecha por un minimizador que no
  conoce las regiones; las tangentes, contra diferencias; φ, contra la presa de Oroville de la fuente; y el **caso 103**.
- `test_laws_model_v0217.py` (15) y `test_gui_laws_v0217.py` (7): modelo, archivo, huella, API, ventana e importación. Una
  tabla de dos filas es la ley lineal.

## El cierre de la spec 042

- La spec pasa a `spec/completed/042-juntas-xfem-leyes-y-modelo/`. D1–D35 quedan para la revisión de la propietaria.
- Resuelve 30 entradas de `spec/pendientes.md` (una, XFEM con cuadriláteros, se cierra sin hacer) y deja cinco: 042-01 a
  042-05. La 042-01 la decide la propietaria: si una junta elástica entre elementos acoplados lleva el exceso de agua.
- Las partes A a E (v0.0.213 a v0.0.217) van en un solo commit.

## Suite

En una copia del árbol, `ogr_core 0.2.42`, Python 3.14 en Windows, con `--jobs 6`:

- **Primera pasada: 3456 de 3458.** Los dos fallos eran textos del corte directo de una junta: un rótulo que se leía como el
  nombre de un producto, y un símbolo sin anotar como igual en español.
- **Segunda pasada, con eso corregido: 3458 de 3458.**
