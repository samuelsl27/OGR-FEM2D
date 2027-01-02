# 101 — Un muro claveteado: el SSR frente al equilibrio límite

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-99`, que es el «problema 60» del banco de OGR Slip2D; lo pide el pendiente 020-10 (spec 042, D19) |
| Fuente científica | Pockoski, M. y Duncan, J. M. (2000), *Comparison of computer programs for analysis of reinforced slopes*, Virginia Tech: el mismo muro con ocho programas de equilibrio límite; OGR Slip2D con el modelo de esta carpeta |
| Tipo de referencia | comparación |
| Tipo de análisis | deformación plana; Mohr-Coulomb; una fase; cinco clavos con adherencia; SSR |

## Qué comprueba

Los clavos (bulones con interfaz, spec 014) en una reducción de resistencia, frente al equilibrio límite de **OGR Slip2D con
el mismo terreno, la misma grieta, las mismas cargas y los mismos clavos**. **Es una comparación, no una validación**: el
SSR busca su mecanismo y su tensión, y el equilibrio límite supone un círculo y unas fuerzas entre rebanadas.

## El modelo

El de `slip2d_vp60.ogr`, abierto por *Archivo > Abrir* (spec 004):

- Un corte vertical de 7.62 m en arcilla sin rozamiento, c = 38.30 kPa y γ = 18.85 kN/m³, sobre una base resistente
  (elástica aquí). Una grieta de tracción seca detrás de la coronación.
- Sobrecarga: 23.94 kPa en los 1.52 m primeros y 11.97 kPa detrás.
- Cinco clavos a 15°, cada 1.524 m en el plano y fuera de él: capacidad 115.29 kN, adherencia 11.00 kN/m, con placa.

**Lo que el archivo no da**, del modelo de elementos finitos publicado: E = 47 880 kPa y ν = 0.4; clavos de 19.05 mm y E = 200
GPa. La rigidez de la adherencia, 10⁵ kN/m/m, no la da nadie.

**Un dato sin resolver**: el texto publicado dice el doble de adherencia (22.01 kN/m) que el archivo del modelo (11.00). El
caso usa la del archivo, que es la que usó OGR Slip2D, y mide también la otra.

## Con qué se compara

| Quién | Factor |
|---|---|
| Ocho programas de equilibrio límite (Pockoski y Duncan 2000) | 0.91–1.10 |
| OGR Slip2D, en el círculo crítico publicado: Spencer, Bishop, Janbu corregido, Lowe-Karafiath | 1.013, 0.996, 1.047, 1.024 |
| OGR Slip2D, con su propia búsqueda de círculos: Spencer, Bishop | 1.104, 1.097 |
| El SSR publicado de este muro | 0.98 |

## Tolerancia

Ninguna (comparación). El test comprueba que el archivo es el modelo que se describe, que **el factor cae entre los de los ocho
programas** y que sin clavos el muro no se aguanta.

## Resultado

Medido el 2027-01-02, T6 en malla uniforme, tolerancia del factor 0.01 («—»: sin medir):

| Lado (m) | Nudos | Con clavos | Clavos sin placa | Sin clavos |
|---|---|---|---|---|
| **1.0** | 1874 | 1.016 | 0.836 | 0.734 |
| 0.7 | 3802 | 1.000 | — | 0.727 |
| 0.5 | 7307 | 0.977 | 0.820 | 0.719 |
| 0.35 | 15180 | 0.953 | — | — |

Con el lado de 1 m:

| Cambio | Factor |
|---|---|
| La adherencia del texto, 22.01 kN/m | 1.094 |
| La rigidez de la adherencia, diez veces menor o mayor | 1.016 |

- **El factor no converge con estas mallas**: de 1 a 0.35 m baja un 6 %, y sigue bajando. Que con 1 m coincida con Spencer
  (1.013) al 0.3 % es en parte suerte. Con la más fina queda un 6 % por debajo de Spencer en el círculo publicado y un 3 % por
  debajo del SSR publicado, dentro todavía de los ocho programas.
- **La placa es lo que más depende de la malla.** De 1 a 0.5 m el factor baja un 2 % sin clavos o con clavos sin placa, y un
  4 % con ella. La placa es una fuerza en un nudo de la cara del corte, y en una arcilla sin rozamiento, sin reparto en un
  área, el terreno cede alrededor tanto más cuanto más pequeños son los elementos. El programa no tiene el ancho de la placa.
- Los clavos sin placa solo suben el factor de 0.73 a 0.84: sin ella, la cuña que desliza se sale de los clavos por la cara.
- El factor depende de la adherencia, y no de su rigidez.
- Los laterales, fijos en x e y cuando se midió y solo en x desde la v0.0.219: los doce factores de las tablas son los mismos.
- La búsqueda de OGR Slip2D da un círculo un 9 % más alto que el publicado; el SSR está del lado del publicado.
