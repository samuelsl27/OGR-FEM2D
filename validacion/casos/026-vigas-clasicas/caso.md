# 026 — Cinco vigas clásicas (estática)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-16` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | La estática de cada viga (equilibrio; la viga hiperestática por compatibilidad con el método de las fuerzas), calculada en `spec/completed/013-revestimientos/comprobaciones/vigas_clasicas.py`. La ficha no cita autor y la ley de M impresa de su viga 4 no se anula en la rótula (errata): su tabla no se usa |
| Tipo de referencia | analítica |
| Tipo de análisis | vigas solas en el plano, sin terreno; elástico; una fase |

## Qué comprueba

Las dos formulaciones de la spec 013 (D1), las rótulas y los extremos (D7), las cargas sobre una
viga (D10) y el convenio de signos (D2) contra la estática, sin terreno: es para la viga lo que la
regla 8 es para una ley.

## Las vigas

w = 10 kN/m vertical hacia abajo, L = 10 m, E = 200 000 kPa, ν = 10⁻⁵, espesor 0.1 m por metro (la
ficha no da la sección; con esta, el cortante de Timoshenko cambia la reacción de la viga 3 en
2·10⁻⁵).

1. Biapoyada: articulación fija en x = 0 y rodillo en x = L.
2. Voladizo empotrado en x = 0.
3. Empotrada en x = 0 y con rodillo en x = L (hiperestática: R = 3wL/8 en Euler-Bernoulli).
4. Empotrada en x = 0, rodillo en x = L y rótula en x = 8 m.
5. Semicírculo de r = 5 m, del arranque izquierdo al derecho por la clave, articulado en los
   arranques y con rótula en la clave; carga por unidad de longitud de arco.

Convenio (D2): N tracción positiva, M positivo tracciona la cara derecha según el sentido de la
viga (en una recta según +x, la flexión positiva habitual), V = dM/ds.

## Valores esperados

V y M de 1 en 1 m en las rectas y N, V y M de 15 en 15° en el arco (`esperado.json`). Por ejemplo,
viga 3: V(0) = 62.5 kN, M(0) = −125 kN·m; viga 4: M(0) = −400 kN·m, M(8) = 0; arco: V = −28.54 kN y
N = −78.54 kN en el arranque izquierdo, H = 28.54 kN.

## Tolerancias, escritas antes de medir

- **Euler-Bernoulli en las rectas**: 10⁻⁹ del mayor valor de su viga (con cargas consistentes, la
  viga recta da exactos sus nudos, y los esfuerzos de los extremos por equilibrio del elemento son
  los de la estática).
- **Euler-Bernoulli en el arco**: 1 % (cuerdas).
- **Timoshenko**: 1 %.

## Malla y resultado

Rectas con **10 vigas** (de tres nudos con Timoshenko): Euler-Bernoulli 9.9·10⁻¹³ del mayor valor
(exacta), Timoshenko 6.0·10⁻⁵. Arcos con **12 vigas**: Timoshenko (curvas) 0.14 %; Euler-Bernoulli
(cuerdas) 0.83 % en N y V de los vértices y 0.29 % en M, y 0.72 % en las reacciones.

**Cómo se leen N y V en el arco** (decisión de la propietaria del 2026-12-07, spec 013, D17): en un
vértice, en los ejes de la bisectriz de las dos vigas que llegan. Leídos en los ejes de cada cuerda
convergían con h (V: 33.8 % con 12 vigas, 1.06 % con 384), porque cada cuerda está girada medio
ángulo respecto al arco; en la bisectriz, con h² (0.83 %, 0.21 %, 0.052 %, 0.013 % con 12 a 96). En
los arranques, que no tienen vecina, se compara la reacción del apoyo, que no depende de los ejes.
