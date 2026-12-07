# 016 — Reducción de resistencia bajo la presión de Prandtl, sin rozamiento

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-21` (y `VER-SLP-87`), en `../Referencias/Ejemplos/Casos_por_problema/`: de ella, solo la idea |
| Fuente científica | Prandtl (1921), *ZAMM* 1(1), 15–20, y Hill (1950), a través de de Souza Neto, Perić y Owen (2008), §7.5.4, ec. (7.178), págs. 252–255, y §8.4.3, págs. 346–349 (la del caso 013); la reducción, Griffiths y Lane (1999), *Géotechnique* 49(3), ecs. (4) y (5), pág. 390 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb con φ = ψ = 0 (Tresca); una fase con la presión; SSR en esa fase |
| Modelo | `modelo_a.ogrfem2d` y `modelo_b.ogrfem2d` (spec 009, T14 y T20) |

> **Estado (2026-12-06): medido y en el banco** (spec 009, T20; `CHANGELOG_v0.0.30.md`), con
> la familia A, h = 0.5 m (811 T6). Se escribió antes de medir, con la malla a `null` (T0b); lo medido, en
> `esperado.json`.

## Por qué este caso

Con φ = 0 la carga límite es lineal en c: con la resistencia c/F, la presión de Prandtl es
(2 + π) c / F. Así que, con una presión q, **el factor de reducción es F = (2 + π) c / q, exacto**.
Es el caso más limpio para la búsqueda y el criterio de rotura (spec 009, RF-1 a RF-4), y el único
analítico con **F < 1**.

## Geometría, material y condiciones

Las del caso 013: medio modelo 0 ≤ x ≤ 30 m, −30 ≤ y ≤ 0, con un vértice en (3, 0), el borde de la
carga. E = 250 MPa, ν = 0.2, c = 0.1 MPa, φ = ψ = 0; sin peso ni tensión inicial. El lado x = 0,
restringido en x (simetría); el lado x = 30, restringido en x; el fondo, fijo; la superficie, libre.
El material, marcado para el SSR (D11).

## La carga

Una **presión uniforme q**, vertical y hacia abajo, sobre el tramo (3, 0) → (0, 0): una fase, con la
carga entera en sus escalones. **No es la zapata rígida del caso 013** (un asiento): el SSR necesita la
carga fija y la resistencia reducida. La carga flexible y la zapata rígida y lisa tienen la misma
carga límite teórica, pero no tienen por qué tener el mismo error de malla: por eso es un caso nuevo
(regla 9).

Dos variantes:

| Variante | q | F esperado |
|---|---|---|
| a | q_c = (2 + π) c = 0.51416 MPa | **1.0** |
| b | 1.25 q_c = 0.64270 MPa | **0.8** |

En la variante b la fase sin reducir no converge (la carga pasa de la límite). El SSR tiene que
hacerse igual: solo necesita el estado del final de la fase anterior, que aquí es el inicial.

## El SSR y el cálculo

Búsqueda (D1) desde 1.0, paso 0.5, **tolerancia 0.002** (D16), F entre 0.01 y 100, 40 pruebas como
mucho. Los ajustes del cálculo, los del caso 013 (tolerancia 10⁻¹⁰, 25 iteraciones, 20 escalones, 8
particiones, búsqueda lineal).

## Valor esperado, comparaciones y tolerancia

- **F**, en cada variante: **el mayor F que converge y el menor que no, los dos**, dentro del **2 %**
  de q_c / q (la tolerancia del caso 013, con la misma geometría).
- **La identidad F_a q_a = F_b q_b**, dentro del 0.5 %: con φ = 0 el problema con c/F y q es el de c y
  F q escalado, así que el producto no depende de q. El 0.5 % es lo que dejan dos intervalos de 0.002
  sobre F de 1 y 0.8 (0.45 % como mucho).
- La búsqueda para porque encontró el factor (`found`), no por un límite.

El FE sobrestima la carga límite (el caso 013, +1.884 % con su malla y la zapata rígida): eso da un F
por encima del exacto.

## La malla, y su estudio

La malla general con las ventanas del caso 013, en dos familias:

- **A**, la del caso 013: cotas h, 2 h y 4 h en las tres ventanas y 8 h después; h = 0.5, 0.25 y
  0.125 m;
- **B**, otro crecimiento: las mismas ventanas con h, 1.5 h y 2.25 h y 3.375 h después; h = 0.5 y
  0.25 m.

**Criterio**, escrito antes de medir: el error de F tiene que bajar al refinar; la malla del caso es la
primera de A que cumple el 2 % con el intervalo entero en las dos variantes y la identidad; la de B
con el mismo h no puede separarse de ella más de la mitad de la tolerancia. Si ninguna cumple, o el
error no baja, o las familias se separan, es un hallazgo y no se afloja la tolerancia. Con las mallas
finas una prueba puede no converger sobre la meseta por robustez y no por rotura (casos 013 y 014;
spec 011): F saldría bajo, y se anota con lo que llegó.

## Dónde se correrá

En el banco: cada prueba es una fase plástica entera, y una búsqueda son de 8
a 12 pruebas. En la suite (spec 009, T6), la identidad de escala en una malla gruesa: una prueba con F
y q converge si y solo si converge la fase sin reducir con la carga F q.
