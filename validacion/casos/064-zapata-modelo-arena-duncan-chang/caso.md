# 064 — Zapata modelo en arena con Duncan-Chang (Duncan y Chang 1970, fig. 18)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-14`: es, sin decirlo, la zapata modelo de las figs. 17 y 18 de la fuente (la ficha la atribuye a Tomlinson, 2001) |
| Fuente científica | Duncan y Chang (1970), págs. 1646–1649, figs. 17 y 18: la zapata, la malla, el contorno, los parámetros, los incrementos y **su curva calculada** |
| Tipo de referencia | publicada (el resultado numérico de la fuente, leído de su figura) |
| Tipo de análisis | deformación plana; drenado; Duncan-Chang con ν constante y el módulo de rotura de la fuente; carga creciente por escalones |

## Qué comprueba

Duncan-Chang en un problema de contorno con c = 0: el módulo que depende del confinamiento (n =
0.55), el de rotura con el valor de la fuente y las zonas sin confinamiento (D27).

## Geometría, material, contorno y fases

- Zapata corrida de 2.44 in de ancho (la mitad, 1.22 in = 0.031 m, por simetría) a 20 in (0.508 m)
  de profundidad, en el fondo de un pozo; el dominio, de 20 in de ancho y 20 in bajo la zapata
  (fig. 17).
- **El pozo** (pág. 1647): la zapata se carga aparte de la «skin» del pozo, que es **una superficie
  vertical sin rozamiento** (los rodillos de la fig. 17 a lo largo de x = 1.22 in, por encima de la
  zapata); dentro del pozo, tres columnas de elementos de módulo muy pequeño (el aire): aquí, sin
  elementos.
- Contorno: el eje bajo la zapata y el lado derecho, solo en vertical; la base, fija; lo demás,
  libre (pág. 1647).
- Arena del Chattahoochee: K = 300, n = 0.55, Rf = 0.83, c = 0, φ = 35.5°, γ = 91 lb/ft³ (14.30
  kN/m³), **ν = 0.35** (fig. 18 y pág. 1648); pa = 1 atm = 101.325 kPa; **E_f = 10 lb/ft² (0.479
  kPa)**, el de la fuente (pág. 1648).
- **La zapata**: «a single row of elements with large modulus values» (pág. 1647); aquí, una fila de
  0.5 in (0.0127 m) de canto, elástica con E = 2·10⁷ kPa y ν = 0.2, sin peso.
- **Lo que la fuente no da y aquí se fija**: el canto y el material de la zapata (arriba) y **la
  tensión inicial**: la fuente suma «the stresses due to gravity» sin decir cómo; aquí, una primera
  fase con la arena elástica (E = K pa, ν = 0.35) y el peso propio, con el pozo abierto y la zapata
  sin carga, cuyas tensiones son las iniciales de Duncan-Chang (en las fases siguientes, el material
  cambia y los desplazamientos se cuentan desde ahí).
- La presión, uniforme sobre la zapata, en incrementos de 2.5 psi (pág. 1647) hasta 20 psi, un
  escalón por incremento; la variante con cuatro escalones por incremento dice cuánto mueve el
  esquema (D25).
- El asiento: el desplazamiento vertical del centro de la base de la zapata.

## Valor esperado y de dónde sale

**Los círculos de la fig. 18** («Finite Element Analysis»; asiento en in frente a la presión media
en psi), leídos el 2026-12-13 antes de ejecutar el programa: el centro de cada círculo, hallado en
el escaneo como el máximo local de un filtro de disco, con los ejes calibrados por los lados del
recuadro (las presiones leídas salen a 0.06 psi de 2.5, 5, …, 20). Los de 2.5 y 5 psi (0.002 y
0.011 in) son del orden de la lectura (±0.003 in): no se comparan.

| p (psi) | 7.5 | 10 | 12.5 | 15 | 17.5 | 20 |
|---|---|---|---|---|---|---|
| asiento (in) | 0.028 | 0.050 | 0.083 | 0.134 | 0.203 | 0.308 |

**Tolerancia: 25 % hasta 15 psi y 40 % a 17.5 y 20**, escritas antes de medir: la fuente no da la
tensión inicial, la zapata ni su elemento, y del tramo final dice que lo mueven E_f, ν y φ (pág.
1648).

## Malla

Por su estudio (regla 9), en `esperado.json`: la de la fuente tenía 204 elementos y 234 nudos.

## Medido: un hallazgo (2026-12-13, spec 022, T19)

Con el escalón del cálculo de la fuente (D33, v0.0.96) y la familia de `tests/_footings_022.py`,
r = 1 a 4, uno y cuatro escalones por incremento (`spec/completed/022-…/comprobaciones/estudio_063_064.txt`):

- **La zapata se hunde entre 5 y 10 psi** con todas las mallas y los dos números de escalones; desde
  7.5 psi el asiento salta con la malla y con los escalones (de 0.10 a 5.7 in a 7.5 psi): no hay
  malla que cumpla el criterio, ni asiento que comparar.
- **Ya a 2.5 psi** (fuera de la comparación) el asiento converge a unos 0.017 in, ocho veces el de
  la fuente (0.002 in), del orden de la estimación elástica con el Ei de la tensión de gravedad
  (≈ 0.011 in). Con una tensión inicial geostática, como si el pozo estuviera lleno, 0.008 a
  0.009 in: la tensión inicial, que la fuente no da, mueve el número, pero no lo lleva a la fuente.
- **Sin malla fijada** (`"malla": null`) y en la lista de pendientes de la suite con su motivo: un
  hallazgo, para la propietaria. La tolerancia no cambia.
