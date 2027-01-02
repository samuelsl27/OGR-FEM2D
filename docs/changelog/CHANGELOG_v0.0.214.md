# v0.0.214 — La geometría y la malla

Fecha: 2027-01-02. Spec 042, parte B (T11–T15). No cambia ningún resultado. El archivo pasa a la versión 37.

## Qué se encontró

- **Un punto sobre la cuerda de un arco horizontal no se arregla solo con contar el casquete**: la regla que cuenta los
  cruces trata de otra forma los vértices a la altura del punto. El punto se toma un pelo hacia el lado del arco, y los
  vértices de esa altura, como corresponde a ese lado.
- **La mutación de `pslg` que sobrevivía** (003-08) tiene una geometría: un hueco entre dos arcos concéntricos más
  delgado que la flecha de un tramo de 10°.

## Qué cambia

- **Dos contornos que corren juntos un tramo** ya no son un error (D9, 006-05): el tramo queda como un lado de los dos.
- **Un punto sobre la cuerda de un arco** es de la región del lado del arco (D10, 004-06).
- **Las divisiones forzadas pueden crecer** (D11, 021-06): cada una, r veces la anterior, también en un arco y en la malla
  mapeada. En *Malla > Divisiones del segmento*.
- ***Contornos > Añadir externo alrededor*** dibuja el rectángulo del contorno externo con los márgenes que se den (D12,
  006-01). No tienen valor por defecto: cambian el resultado y no hay una fuente para una regla.

## Tests

- `test_geometry_mesh_v0214.py` (15), y los cortes de `test_model_cuts_v0012.py`, que ahora resuelven el tramo común.
- La mutación de 012-07: renombrar un material de la tabla de una asignación no cambia la huella (D13).
