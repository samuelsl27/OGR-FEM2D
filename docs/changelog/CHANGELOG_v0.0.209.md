# v0.0.209 — El agua del modelo: el embalse exacto y la grieta con su nivel

Fecha: 2027-01-02. Spec 041, parte A (T2–T6). **Cambia el resultado de un modelo con agua embalsada cuyo nivel corta
un lado de la malla** (D2). Ningún caso de validación se mueve.

## Qué se encontró

- **Un lado que el nivel del embalse corta cargaba mal** (010-11): la presión se interpolaba entre sus nudos, y si el
  punto medio quedaba seco no cargaba nada, aunque su extremo bajo estuviera mojado.
- Ninguno de los casos 022, 023 y 047 tiene un lado así: el 022 tiene 166 lados con agua y el nivel no corta ninguno, el
  023 no tiene agua embalsada y el 047 la pone como carga distribuida. Lo mide `comprobaciones/embalse.py`.
- El caudal de un pozo axisimétrico ya dice que es el del anillo entero desde la v0.0.202 (REP-29): comprobado.

## Qué cambia

- **El agua sobre un contorno se integra exacta en la parte mojada**, también en lados curvos, en axisimetría y en
  elementos cortados por una junta XFEM (D2). Un lado mojado entero da los mismos bits que antes.
- **El agua de una grieta de tracción puede seguir un nivel freático o una línea piezométrica** (D3), la que se nombre.
  Si esa superficie no cubre la grieta, no se calcula y se dice por qué (020-03).
- **Al abrir un `.ogr` de OGR Slip2D, esos dos modos ya vienen**; antes se decía que no venían.
- **El archivo del modelo pasa a la versión 36**, con los datos nuevos de toda la spec. Uno de la 35 se abre igual.

## Documentos

- `docs/motor/agua.md` y `entrada.md`; `docs/modelo/formato.md`, versión 36.

## Tests

- `test_ponded_exact_v0209.py` (11): la resultante ½ γw d² y su punto de aplicación.
- `test_crack_water_surface_v0209.py` (15): con el nivel horizontal, igual que «bajo una cota», bit a bit.

## Suite

Va en el mismo commit que la v0.0.212; la suite, en su changelog.
