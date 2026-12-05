# OGR FEM2D v0.0.25

**Spec 008, T21: las zapatas desde el modelo, con la malla general (casos 013, 014 y 015).** En
`main`, con el «T21, adelante» de la propietaria del 2026-12-04.

## Por qué son casos nuevos

El plan pedía los casos 008 a 010 «desde el modelo, como los 005 a 007». El modelo guarda la malla
que le da el mallador general, y las zapatas de los casos 008 a 010 se midieron con una malla
estructurada que el mallador general no hace. Cambiar la malla de un caso es cambiar el caso (regla 9;
spec 004, D4), así que son tres casos nuevos, hermanos de aquellos:

| Caso | Hermano | Problema | Valor esperado | Tolerancia |
|---|---|---|---|---|
| 013 | 008 | Zapata en faja, Tresca | (2 + π) c | 2 % |
| 014 | 009 | Zapata en faja, φ = ψ = 20° | N_c c, N_c = 14.83 | 2 % |
| 015 | 010 | Zapata circular, axisimetría, φ = ψ = 20° | 20.1 c | 3 % |

## Escritos antes de medir (2026-12-05)

Cada caso tiene su `caso.md` y su `esperado.json` **antes de la primera medida**, en un commit propio:
la fuente, el valor esperado, la tolerancia, las dos comparaciones (la carga de la última fase y la
meseta), el dominio, el material, los factores de asiento y los ajustes del cálculo son los de su caso
hermano. La malla está a `null`, y los tres casos, en `PENDING`.

- **El modelo** (`tests/_cases_model.py`, `model_footing`): medio dominio con un vértice en el borde
  de la zapata; la superficie libre, los lados sujetos en x (el eje, en axisimetría, libre: lo sujeta
  el motor), el fondo con el defecto del contorno externo. La zapata, **un desplazamiento impuesto en
  y sobre su tramo, libre en x** (lisa), una fase por asiento en totales. El asiento de la fase k es
  f_k δ, con δ el asiento elástico del caso hermano con tres cifras (0.0191, 0.00402 y 0.00307 m): una
  escala, no una comparación. Los ajustes del cálculo, los de los estudios del caso 008, guardados en
  el modelo.
- **La malla**: el reparto de tamaños de la malla hermana, dicho con las ventanas del mallador
  general. Tres ventanas anidadas desde el eje y la superficie, con cota h hasta 1.5 m del borde de la
  zapata, 2 h hasta 6 m (4.5 m de profundidad) y 4 h hasta 15 m (9 m de profundidad), y 8 h después;
  la zapata, en piezas de h. Contada solo la geometría: 811, 2940 y 11488 elementos con h = 0.5, 0.25
  y 0.125 m (la hermana, 532, 1924 y 7696).
- **El estudio**: la familia h = 0.5, 0.25 y 0.125 m. El error de P_lim tiene que bajar al refinar, y
  la malla del caso es la primera que cumple la tolerancia y la meseta. Si ninguna cumple, o el error
  no baja, o no hay meseta, es un hallazgo y no se afloja la tolerancia.

`tests/test_cases_013_015_v0025.py` (5 tests), sin resolver nada: cada caso es el problema de su
hermano; el modelo es el caso; llega al motor como la zapata rígida y lisa (el asiento de la fase, en
totales y en y, en todos los nudos del tramo; libres en x menos la esquina del eje de simetría; el
lado y el fondo, sujetos); la presión es la suma de las reacciones entre el área; y un caso sin malla
no se construye. Mutaciones del constructor del modelo, 10 de 10 cazadas: la zapata rugosa; la
superficie sin liberar; el asiento hacia arriba; la segunda ventana con h; la presión de la circular
entre a; la presión con el otro signo; la cohesión en MPa; el eje sujeto en el modelo; los ajustes del
programa en lugar de los del caso; una fase menos.
