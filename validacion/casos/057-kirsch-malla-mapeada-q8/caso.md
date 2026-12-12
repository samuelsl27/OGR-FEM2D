# 057 — Hueco circular elástico (Kirsch) con malla mapeada de Q8

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-01` (en `../Referencias/Ejemplos/Casos_por_problema/`), que pide Q8 |
| Fuente científica | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), *Fundamentals of Rock Mechanics*, 4.ª ed., §8.4, ecs. (8.90)–(8.92), págs. 216–218 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; una fase de excavación; Q8 con Gauss 2 × 2 (spec 021, D2, D3) en la malla mapeada del programa (D8) |

## Qué comprueba

De una vez, a través del programa: el Q8, la malla mapeada con arcos en los lados de sus bloques,
el archivo, la traducción y los resultados. Es el caso 005 (el mismo modelo con T6 y la malla
graduada) con el elemento de su ficha.

## Geometría, material, contorno y fase

- El cuadrado |x|, |y| ≤ 100 m con un hueco de radio a = 1 m en su centro, sin simetría.
- **Bloques de cuatro lados** (la malla mapeada solo malla regiones de cuatro esquinas): el hueco,
  un núcleo cuadrado |x|, |y| ≤ 0.5 m y cuatro bloques entre él y el círculo; la roca, tres anillos
  de cuatro bloques cada uno, entre el círculo y el cuadrado de 2 m, entre el de 2 m y el de 10 m y
  entre el de 10 m y el contorno, separados por las diagonales y = ±x. Las regiones del hueco son
  la excavación.
- E = 10 000 MPa, ν = 0.2; 30 MPa hidrostáticos de compresión (σzz incluida); el cuadrado exterior
  fijo en las dos direcciones; una fase con los elementos del hueco inactivos.

## Valor esperado y de dónde sale

σθ(r) = p0 (1 + a²/r²) y u_r(a) = p0 a / (2G) = 0.0036 m hacia el centro (Kirsch, campo
hidrostático). A 100 m el contorno fijo aparta la solución del medio infinito menos del 0.01 %
(caso 005).

- **σθ en los puntos de Gauss** de los elementos con un lado en el hueco, cada uno frente a Kirsch
  en su radio: los puntos de Gauss son interiores, ninguno cae en r = a.
- **u_r en todos los nudos del hueco**, esquinas e intermedios.

Tolerancia **0.5 %** en las dos, la de los casos 001 y 005, escrita antes de medir.

## Malla

Por su estudio (`esperado.json`, «estudios»), con la regla 9: la familia n = 4, 8, 16 divisiones
por cuarto de círculo.
