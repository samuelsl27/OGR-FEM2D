# 087 — La conductividad de Johansen con el cuarzo

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-12` (la parte de Johansen; la de Lu et al., sin fuente) |
| Fuente científica | Johansen (1975), como lo citan Côté y Konrad (2005), *Can. Geotech. J.* 42: ecs. (4) y (5), pág. 445; (14), pág. 447; (27), pág. 448; el k_dry de un suelo natural, Dai et al. (2019), ec. (4) |
| Tipo de referencia | analítica (la ley en un punto: regla 8) |
| Tipo de análisis | deformación plana; térmico estacionario (spec 033, ampliación); una fase a 20 °C |
| Modelo | cuatro columnas de 0.1 × 1.1 m de once capas, S_r = 0, 0.1, …, 1; Q4, la malla mapeada de 1 × 11 |

> **Escrito antes de medir el programa** (spec 033, ampliación, D28, 2026-12-16). Lo esperado sale de
> `spec/completed/033-termico-cambio-de-fase/comprobaciones/conductividad_thm12.txt`, calculado con la
> forma escrita aparte. No se mueve por ninguna medida.

## Datos

La tabla 12.1 de la ficha: **arena 1**, n = 0.407, gruesa, cuarzo 0.74, ρ_d = 1600 kg/m³; **arena 2**,
igual con cuarzo 0.51; **franco limoso**, n = 0.5074, fino, cuarzo 0.47, ρ_d = 1330; **franco
arcillo-limoso**, n = 0.518519, fino, cuarzo 0.36, ρ_d = 1300. La k de las partículas, **desde el cuarzo**
(D26); k_dry de suelo natural; k_w = 0.6. **La saturación se da por capa** (la ficha la hace variar con la
presión del agua: la 034). 20 °C arriba y abajo.

## Valor esperado y de dónde sale

La k de cada capa, W/(m·°C), para S_r = 0 a 1 (`conductividad_thm12.txt`); saturados: arena 1, 2.21376;
arena 2, 1.84196; franco limoso, 1.48343; franco arcillo-limoso, 1.35328. La ficha lee en su figura 12.2
unos 2.2, 1.85, 1.5 y 1.35.

## Tolerancia y por qué

**10⁻¹⁰ relativa**: es la ley en un punto, al redondeo.

## Lo que se espera encontrar

Que el k_s del cuarzo sea el de Johansen, 7.7 W/(m·°C), y no el 8.8 de Dai et al. (2019): con él, los
saturados coinciden con lo que la ficha lee. La ley de Lu et al. (2007), la otra de la ficha, queda fuera:
sus α y β no están en ninguna fuente que se tenga.

## Seguimiento

- [x] Medido (spec 033, ampliación, 2026-12-16, v0.0.160): **cumple**. Los modelos, en
  `modelo_arena_1.ogrfem2d`, `modelo_arena_2.ogrfem2d`, `modelo_franco_limoso.ogrfem2d` y
  `modelo_franco_arcillo_limoso.ogrfem2d` (11 Q4, una capa cada uno): la k de cada capa frente a la forma
  escrita, a 2.6·10⁻¹² relativa. Lo mide `tests/test_case_087_v0160.py`.
