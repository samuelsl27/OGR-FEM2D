# 069 — Kirsch con la tensión de campo incierta

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna del índice (spec 027, D22): el ejemplo didáctico del manual de teoría del probabilístico (T08 §1.6), **sus datos**, no su resultado |
| Fuente científica | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.5, ec. (8.116), pág. 220 (la del caso 005); la identidad de la salida lineal de las estimas puntuales (spec 027, `plan.md`) |
| Tipo de referencia | analítica (Kirsch con las medias y las desviaciones de la entrada) e identidad (la media de las estimas puntuales y el cálculo base) |
| Tipo de análisis | deformación plana; elástico lineal; una fase de excavación; probabilístico (estimas puntuales y el hipercubo latino) |
| Modelo | el del caso 005 (`../005-kirsch-malla-general/modelo.ogrfem2d`), con su malla, la tensión de campo y las variables de abajo |

> **Escrito antes de medir el programa** (spec 027, T0b, 2026-12-14). La tolerancia es la del caso
> 005 en la misma malla y no se ha movido por ninguna medida.

## Por qué este caso

La spec 027 se cierra con identidades y un caso analítico propio: los dos casos del índice que
piden `PROB` no tienen resultados publicados de lo probabilístico (`VER-SLP-91`) o los tienen de
otro programa con campos aleatorios (`EJ-SEE-03`). En elasticidad lineal, la tensión del contorno de
un hueco circular es **lineal en las tensiones de campo** (Kirsch): la media y la desviación de σθ
para unas tensiones de campo independientes son **cerradas**, y las estimas puntuales de dos puntos
las dan **exactas** (la identidad del plan). Lo que queda es la discretización, que el caso 005 ya
midió en esta malla.

## Datos

El modelo del caso 005: hueco de radio a = 1 m en un cuadrado de semilado 100 m, fijo; E = 10 000
MPa, ν = 0.2 (en elasticidad plana con el hueco libre, σθ no depende de E ni de ν); T6, 28 066
elementos, la malla guardada. **La tensión de campo**, la del ejemplo de T08 (compresión positiva):
σ1 = **30 MPa**, horizontal (ángulo 0), σ3 = **15 MPa**, σz = 10 MPa. **Las variables**: σ1, normal,
**s1 = 5 MPa**; σ3, normal, **s3 = 2 MPa**; límites relativos ±2σ (20–40 y 11–19 MPa); independientes.

> **Cambiado al escribir el modelo, antes de medir** (2026-12-14, spec 027, T9): los límites eran
> ±3σ (15–45 y 9–21 MPa), y con ellos una muestra puede tener σ1 < σ3, que el modelo niega (σ1 es la
> mayor: regla `field`). Con ±2σ los dos rangos no se tocan. El truncamiento no entra en (A), que lee
> solo σ, ni en (B), que compara con Kirsch en las mismas muestras: no mueve ninguna referencia.

## Valor esperado y de dónde sale

En r = a, con c = cos 2θ (θ desde x): σθ = (1 − 2c) σ1 + (1 + 2c) σ3 (JCZ 8.116), lineal en σ1 y σ3.

- **(A) Estimas puntuales** (4 cálculos): en cada punto de integración sobre r = a, la media
  **μ_θ = (1 − 2c) 30 + (1 + 2c) 15 MPa** y la desviación **σ_θ = √((1 − 2c)² 5² + (1 + 2c)² 2²)
  MPa**: en la clave (θ = 90°) 75 ± 15.13 MPa; en el hastial (θ = 0) 15 ± 7.81 MPa. La de cada
  punto, del tensor medio y su covarianza (spec 027, D7): σθ es una combinación lineal de las
  componentes en el punto.
- **(B) Hipercubo latino, 8 muestras, semilla 1**: Kirsch es exacto en cada muestra, así que la
  referencia es **la media y la desviación muestral (n − 1) de Kirsch evaluado en las 8 muestras que
  el programa dice haber usado** (las de su archivo). La comparación no depende del azar de las
  muestras.
- **(C) Identidad**: la media de las estimas puntuales en cada punto es el cálculo base (las medias)
  en ese punto: la media de cuatro soluciones de un problema lineal es la solución de la media.

- **(D) Estimas puntuales con correlación** (spec 027, ampliación, D36; escrito antes de medir el
  2026-12-14): **ρ = −0.5** entre σ1 y σ3, los pesos de Rosenblueth (1975, Fig. 1), (1 ± ρ)/4. La
  media, la de (A); la desviación, **σ_θ = √(a² s1² + b² s3² + 2ab ρ s1 s3)**, a = 1 − 2c, b = 1 + 2c
  (los pesos dan a la pareja la covarianza ρ s1 s3, y la salida es lineal): en la clave 75 ± 16.09
  MPa; en el hastial 15 ± 9.54 MPa.

## Tolerancia y por qué

- **(A), (B) y (D): 0.5 %** relativo al valor de Kirsch en el punto, en la media y en la desviación, en
  **todos** los puntos sobre r = a. Es la del caso 005 en la misma malla y el mismo elemento (regla
  9): su identidad anisótropa (σ1 = 30, σ2 = 15 MPa) dio 0.344 % en el peor σθ, y el contorno fijo
  a 100 m, menos de 0.1 %. La media es una solución del 005 con la tensión media; la desviación,
  la norma de dos soluciones de influencia (por unidad de σ1 y de σ3) escaladas, con el error de la
  malla en cada una. Donde la desviación es menor (c ≈ 0.36, 3.7 MPa) domina el término de σ3, de
  coeficiente 1.7: su error relativo es el de una solución, no el de una resta. **Si no se cumple,
  es un hallazgo**, no se afloja.
- **(C): 10⁻⁹** relativo: solo redondeo (la resolución es la misma con cuatro cargas distintas; la
  media de cuatro soluciones y la de la media difieren en el orden del épsilon por el
  condicionamiento).

## Seguimiento

- [x] Medido (spec 027, T9, 2026-12-14, v0.0.117): **cumple**. En los 212 puntos de integración
  del contorno, el peor: (A) la media a 0.366 % y la desviación a 0.388 %; (B) 0.372 % y 0.417 %
  (8 muestras, semilla 1); (C) 2.1·10⁻¹⁴. Unos 2 min (`tests/test_case_069_v0117.py`).
- [x] (D) medido (spec 027, ampliación, T18, 2026-12-14, v0.0.123): **cumple**, el peor punto del
  contorno a 0.366 % en la media y 0.404 % en la desviación (ρ = −0.5, cuatro cálculos).

