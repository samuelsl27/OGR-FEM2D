# 075 — La placa cuadrada estacionaria

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-01` |
| Fuente científica | La conducción, Zienkiewicz y Taylor (2000), ecs. (7.6)–(7.17), págs. 141–144; el centro, exacto por superposición, y la serie de Fourier, deducidos (`spec/completed/029-termico-conduccion/plan.md`) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; solo térmico, estacionario; conductividad constante |
| Modelo | placa de 1 × 1 m; A, la malla mapeada de 8 T3; B, la mapeada de 20 × 20 con T6 |

> **Escrito antes de medir el programa** (spec 029, T0b, 2026-12-15). Las tolerancias salen de
> `spec/completed/029-termico-conduccion/comprobaciones/placa.txt` (elementos lineales sobre la misma
> rejilla, ajenos al programa), con margen, y no se mueven por ninguna medida.

## Datos

k = 10 W/(m·°C). El lado superior a **500 °C** (con sus dos esquinas: dos condiciones en sus vértices,
que mandan sobre las de los lados), los otros tres a **100 °C**.

## Valor esperado y de dónde sale

- **El centro, 200 °C exactos**: la suma de los cuatro problemas girados (un lado a 1 y los demás a 0)
  es la placa a 1 en todo su contorno, y por simetría cada uno da ¼ en el centro. **La ficha da 200.11
  por la serie: es un hallazgo del manual** (la serie, sumada, da 200.000).
- **A**: con 8 T3 en triángulos rectángulos, el elemento lineal es la estrella de cinco puntos: el nudo
  central es la media de sus cuatro vecinos, (100 + 100 + 100 + 500)/4 = 200, **a redondeo** (10⁻⁹).
- **B**: la serie de Fourier en siete puntos interiores (`esperado.json`), con 401 términos.

## Tolerancia y por qué

A, a redondeo. B: los elementos lineales en la rejilla de 1/20 se equivocan como mucho en 0.31 °C (en
(0.5, 0.75), el más cercano a las esquinas, donde la temperatura salta); con 1/40, 0.08 °C. Los T6 de
1/20 tienen los nudos de la rejilla de 1/40 y un orden más: se fija **0.5 °C en cada punto**.

## Seguimiento

- [x] Medido (spec 029, T10, 2026-12-15, v0.0.133): **cumple**. Los modelos, en `modelo_a.ogrfem2d` (8 T3, 9
  nudos) y `modelo_b.ogrfem2d` (800 T6). A: el centro, 200 a 3·10⁻¹⁴. B: el error mayor de los siete
  puntos, 2.5·10⁻⁴ °C en (0.5, 0.75); el centro, 200 a 3·10⁻¹². Lo mide `tests/test_cases_075_077_v0133.py`.
