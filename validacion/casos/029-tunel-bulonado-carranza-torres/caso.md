# 029 — Túnel circular con bulones radiales, anclados y adheridos (comparación)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-21` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Solución con la que se compara | El refuerzo repartido, deducido del equilibrio de la corona de roca y bulones y de la ley de Hooke (`spec/features/014-bulones/comprobaciones/carranza_torres.py`). Coincide a redondeo con la forma cerrada del manual de la referencia (Carranza-Torres 2002; publicado en Rock Mech. Rock Eng. 42, 175–228, 2009, que no se ha podido conseguir) con **tres erratas suyas corregidas** en los anclados: ρb = rb/a por a/rb; (1 + ρb + β) por (1 + ρb + βρb) en el numerador de σr^b; el signo de C1 |
| Tipo de referencia | **comparación** (decisión de la propietaria del 2026-12-07, spec 014, D15) |
| Tipo de análisis | deformación plana; roca y bulones elásticos; excavación y bulones en la misma fase |

## Por qué es una comparación

La solución reparte los bulones de forma continua; el modelo tiene 72 discretos. En 2D un bulón
atado a la roca en un punto es una carga puntual, cuyo desplazamiento crece con el logaritmo del
tamaño del elemento: la solución discreta **no converge** a la repartida al refinar la malla. El
programa de referencia lo muestra también (P04: axil de 0.448 MN frente a 0.576 MN, −22 %; ur(a)
0.0386 m frente a 0.0348 m).

## Geometría, contorno, tensión inicial y fase

- Túnel de radio a = 1 m; cuarto de corona con el contorno exterior fijo y lejano (por su estudio),
  rodillos en los ejes.
- σ0 = 10 MPa hidrostática (compresión); roca E = 250 MPa, ν = 0.3.
- 18 bulones radiales en el cuarto, a 2.5° + 5°k, de r = 1 a r = 2: Ø 25 mm, Eb = 116 667 MPa,
  separación 1 m, sin capacidad. Dos variantes: **anclados en los extremos** y **adheridos**.
- Una fase: el hueco fuera y los bulones dentro.

## Lo que se espera, escrito antes de medir

Repartido: anclados, T = 0.5761 MN por bulón y ur(a) = 0.0348 m; adheridos, T(a) = 0.8584 MN (el
máximo, en la cabeza) y ur(a) = 0.0338 m. La diferencia estimada con la flexibilidad local de una
carga puntual en deformación plana: **anclados, T entre −10 % y −30 %, ur(a) entre +3 % y +15 %**;
adheridos, por medir y explicar.

## Malla y resultado

Por su estudio (spec 014, T15), con dos mallas para mostrar la dependencia.
