# 061 — Hueco circular en un medio transversalmente isótropo con malla mapeada de Q8

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-08` (en `../Referencias/Ejemplos/Casos_por_problema/`), que pide Q8 y la elasticidad transversalmente isótropa |
| Fuente científica | La solución de Lekhnitskii por Amadei (1983) que transcribe la ficha, **comprobada como identidad** (`spec/completed/022-elasticidad-anisotropa-y-no-lineal/comprobaciones/lekhnitskii.py`) con la unicidad de Jaeger, Cook y Zimmerman (2007), §5.9; la ley, su §5.10, ecs. (5.185)–(5.188) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico anisótropo (spec 022, D2–D6); una fase de excavación; Q8 con Gauss 2 × 2 en la malla mapeada del programa (spec 021) |

## Qué comprueba

De una vez, a través del programa: la ley anisótropa (la compliancia de la fuente, la reducida de la
deformación plana por la que entra ν13, el giro de los ejes del material), el archivo, la traducción
y los resultados. Es el caso 057 con el material de la ficha.

## Geometría, material, contorno y fase

- El cuadrado |x|, |y| ≤ 100 m con el hueco de radio a = 1 m de 057, en sus bloques de cuatro lados.
- **Transversalmente isótropo** con los estratos horizontales (α = 0): eje 1 a lo largo de ellos,
  eje 2 su normal, eje 3 el del túnel. E1 = E3 = 40 000 MPa, E2 = 20 000 MPa, **ν12 = 0.2 en la
  notación de la fuente** (νij = −εj/εi bajo σi: cargando a lo largo de los estratos, la
  contracción en su normal; la de la ficha, a12 = −νxy/Ex), ν13 = 0.25 (en el plano de los
  estratos), G12 = 4000 MPa; de ahí ν23 = ν12 E2/E1 = 0.1 (D4).
- 10 MPa hidrostáticos de compresión (σzz incluida); el cuadrado exterior fijo; una fase con los
  elementos del hueco inactivos.
- **Variante**: los estratos a α = 30°, que la solución da girada.

## Valor esperado y de dónde sale

La solución de la ficha (Lekhnitskii, por Amadei 1983) con las compliancias reducidas de la
deformación plana, bij = sij − si3 s3j / s33 (D6). La ficha no es fuente: el módulo de
comprobaciones verifica que su campo cumple el equilibrio, que sus desplazamientos dan las
deformaciones de la ley de Hooke del material, que deja libre la pared del hueco y que tiende al
campo lejano; por la unicidad de la solución elástica, es la solución. En la pared, con α = 0:
σθ(0°) = 28.04 MPa y ux(0°) = −5.695·10⁻⁴ m; σθ(90°) = 31.63 MPa y uy(90°) = −9.467·10⁻⁴ m.

- **σθ en los puntos de Gauss** de los elementos con un lado en el hueco, cada uno frente a la
  solución en su radio y su ángulo (los puntos de Gauss son interiores): **1 %** del mayor σθ.
- **ux y uy en todos los nudos de la pared**, esquinas e intermedios: **0.5 %** del mayor |u|.

Las dos escritas antes de medir (spec 022, T0b): las de 057 y 005, con σθ a 1 % porque varía con
el ángulo. A 100 m el contorno fijo aparta la solución del medio infinito menos del 0.01 %; la
ficha lo pone a 21 m (−0.68 % en el isótropo, P01), y aquí no se copia.

## Malla

Por su estudio (`esperado.json`, «estudios»), con la regla 9: la familia de 057.
