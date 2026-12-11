# OGR FEM2D v0.0.78

**Spec 020, parte A (T1 a T4): el sismo pseudoestático, los valores por punto de integración y la
curva potencial en el motor.** Sin tocar `rust/`: lo que varía de un punto a otro llega a Rust por
la tabla de materiales por punto, y la curva potencial vive solo en la referencia (D10).

## Lo nuevo

- **El sismo** (D5–D7): `Stage.seismic` = (kh, kv), totales por fase en los ejes del modelo (x a la
  derecha, y arriba). La fuerza de masa de cada punto del terreno es γ (kh, kv − 1)
  (`loads.weight_force`), con el γ que la fase le da (el del material o `unit_weights`), en la carga
  de la fase y en la fuerza de excavación; sin coeficientes, el peso de siempre, bit a bit. Regla
  `seismic`.
- **Los valores por punto** (D12–D14): `Material.point_values`, para E (cualquier ley), c
  (Mohr-Coulomb y Drucker-Prager), σt y σt_r (Mohr-Coulomb) y d (la curva), un valor por punto de
  integración del modelo; `law_at` da la ley de cada punto. `solver.Model.point_laws`: la tabla por
  punto de las variantes, la rigidez elástica con la D de cada punto (`triangle.stiffness_at`) y la
  viscosidad de cada punto en el camino regularizado. El SSR reduce la ley de cada punto con su regla
  y lee de vuelta sus valores; la copia elástica de un elemento fuera de las áreas guarda la E de
  cada punto. E variable en un elemento acoplado a su agua, negado (D14). Regla `point_values`,
  que nombra el punto.
- **La curva potencial** (D8–D11; `engine/reference/power_curve.py`, tipo 4): τ = a (σn + d)^b como
  envolvente de Mohr (Jaeger, Cook y Zimmerman 2007, §4.6), F = R − D(s) con D la distancia del
  centro del círculo de σ1 y σ3 a la envolvente por su punto de tangencia; el potencial de
  Mohr-Coulomb con ψ = r φ de la tangente; los retornos al plano, a las dos aristas y al vértice como
  el Hoek-Brown de la 008; la tangente consistente por la función implícita. En el SSR, a/F.
  1/2 < b ≤ 1, a > 0, d ≥ 0, r en [0, 1]. La variante de Rust, ante una fila de tipo 4, integra la
  fase con la referencia.

## Lo encontrado

- **Las dos direcciones de una arista coinciden pasado el vértice de una envolvente curva**: con
  b < 1 la tangente es vertical en el vértice (φ → 90°), así que en la rama de Rankine de F el
  plano y la arista vecina tienen el mismo flujo y el sistema de la arista es singular. El Newton de
  una arista arranca del retorno al plano (Clausen 2007, §6.4.2, como el Hoek-Brown) o, sin él, de un
  punto con el centro del círculo en compresión (`_edge_starts`). Sin eso, trayectorias de tracción
  fuerte no encontraban retorno.
- **Con b = 1 la rama de Rankine no es la de Mohr-Coulomb**: pasado el vértice la recta sigue (la
  distancia con signo), y así la curva con b = 1 da las mismas tensiones y las mismas tangentes que
  Mohr-Coulomb en todas sus regiones (a 1e-14).
- **La columna edométrica con E lineal en la profundidad** converge a ∫ q/M(z) dz con orden 2
  (3.2·10⁻⁴ y 7.5·10⁻⁵ con 32 y 64 elementos): la E de cada punto de un T6 no es la de una
  columna unidimensional exacta, y la diferencia baja con la malla, no con la precisión.
- **«Rust = la referencia» con la curva no es bit a bit**: los puntos los integra la referencia, pero
  el sistema lineal lo sigue resolviendo `faer`; los dos coinciden a 1e-10.

## Los tests

`tests/test_ssr_complements_engine_v0078.py` (23): el sismo (el total de la carga, kh W y (kv − 1) W;
la gravedad girada y escalada en un bloque elástico; la fuerza de excavación; la regla 7; los mismos
bits sin él), los valores por punto (los mismos bits con los del material; la columna edométrica con
E lineal; Rust = referencia; el SSR punto a punto; la copia elástica; el acoplamiento negado; el
punto con nombre) y la curva (con b = 1, Mohr-Coulomb en tensiones y tangentes en todas las
regiones; con b < 1, el círculo tangente a la envolvente medido aparte; la tangente frente a
diferencias; el vértice y su negativa con r = 0; a/F; los parámetros fuera de rango; la regla 7 en
un punto y en un modelo; Rust la delega). `test_engine_input_v002` cubre las reglas `seismic` y
`point_values`. Mutaciones, 5 de 5 (el signo de kh, la tabla sin la ley de cada punto, a·F en vez de
a/F, ψ = φ sin r, los valores del SSR sin reducir).
