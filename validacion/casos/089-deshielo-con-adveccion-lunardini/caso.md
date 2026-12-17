# 089 — El deshielo con conducción, advección y cambio de fase (Lunardini)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-08` |
| Fuente científica | Lunardini (1998), deducida en detalle por Kurylyk, McKenzie, MacQuarrie y Voss (2014), *Advances in Water Resources* 70, ec. (33), pág. 176; los datos, su caso de referencia 3 («run 10»), tablas 1 y A1, págs. 178 y 183 |
| Tipo de referencia | analítica (aproximada: su error crece con el número de Stefan, aquí 0.019) |
| Tipo de análisis | deformación plana; flujo estacionario (spec 017) y calor transitorio con advección (spec 034) y cambio de fase (spec 033); fases a 5, 10, 15 y 20 días |
| Modelo | columna de 0.01 × 2 m; T3, la malla mapeada de 1 × 400 (h = 5 mm) |

> **Escrito antes de medir el programa en este caso** (spec 034, T1b, 2026-12-16). Las tolerancias salen
> de `spec/completed/034-termico-agua-y-calor/comprobaciones/adveccion.txt` (el prototipo de una
> dimensión con la entalpía y el NCZ de la 033) y de `plan.md`. No se mueven por ninguna medida.

## Datos

Los de Kurylyk et al. (2014), tabla A1, con n = 0.5, que son los de la ficha: **k = 1.839 W/(m·°C) y
ρc = 3.201·10⁶ J/(m³·°C)** constantes (la zona helada está a T_f: su k y su C no cuentan, §2.3 de la
fuente; la ficha da 2.649 y 2.163·10⁶ helada), **n = θ = 0.5**, la curva **lineal de T_f = 0 a
T_s = −0.0005 °C** sin fracción residual (la de la tabla A1, con S_res = 10⁻⁴ despreciado como en sus
soluciones, S_wf = 1), calor latente, **L = 334 000 J/kg, ρ_w = 1000 kg/m³, c_w = 4182 J/(kg·°C)**. El
flujo, del núcleo: **Ks = 3.17·10⁻⁶ m/s** y las cabezas **3 arriba y 1 abajo** (gradiente 1, q = Ks =
100.04 m/año, hacia abajo; la ficha, 11 y 1 en 10 m). **−0.001 °C al principio y en la base, 1 °C
arriba**; θ = 1, capacidad concentrada, **20 pasos por fase**, tolerancia 10⁻⁶ °C.

## Valor esperado y de dónde sale

**X + (α/v_t)[exp(−v_t X/α) − 1] = v_t S_T t**, con α = k/(ρc) = 5.745·10⁻⁷ m²/s, v_t = q ρ_w c_w/(ρc)
= 4.1415·10⁻⁶ m/s y S_T = ρc (T_s − T_f)/(ρ_w θ L) = 0.019168:

| | 5 días | 10 días | 15 días | 20 días |
|---|---|---|---|---|
| X de Lunardini (m) | 0.110442 | 0.165118 | 0.211374 | 0.253599 |
| el prototipo, frente del calor latente (m) | 0.10999 | 0.16431 | 0.21020 | 0.25206 |
| el prototipo, frente de T = 0 (m) | 0.10998 | 0.16496 | 0.20997 | 0.24999 |

La ficha escribe **exp(+v_t X/α)**: **errata** (con ella X(20 d) = 0.061 m; la ficha lee ≈ 0.25 m en su
figura). **El frente del calor latente** es el agua deshelada por unidad de área sobre θ: la parte
latente del balance entre ρ_w L θ y el ancho.

## Tolerancia y por qué

- **El frente del calor latente a ≤ 1 % de Lunardini** en las cuatro fases: el prototipo queda a −0.4 a
  −0.61 % con cualquier malla y paso (200 a 1600 elementos, 20 a 320 pasos), y **Kurylyk et al. dan
  −1.6 mm (−0.6 %) a los 20 días para su numérico** en este mismo caso: es el error de la solución
  aproximada, no del programa. **Y a ≤ 0.2 mm del prototipo.**
- **El frente de T = 0 a ≤ 4 mm de Lunardini** (el prototipo, 3.6 mm: ese frente se queda en los nudos, a
  5 mm) **y a ≤ 0.2 mm del prototipo**.
- **El balance**: lo almacenado igual a lo que entra, el agua incluida, a 10⁻⁴ (la tolerancia del NCZ).

## Lo que se espera encontrar

Que el NCZ converja con la matriz de advección, que no es simétrica (su prueba de convergencia no la
cubre: 033, D4); y que el frente del calor latente no dependa de la malla, como en el prototipo.

## Seguimiento

- [x] Medido (spec 034, T12, 2026-12-16, v0.0.165): **cumple**. El modelo, en `modelo.ogrfem2d` (400
  T3). El frente del calor latente a 0.10999, 0.16431, 0.21020 y 0.25206 m (Lunardini, 0.11044, 0.16512,
  0.21137 y 0.25360: −0.41, −0.49, −0.56 y −0.61 %; **el prototipo a sus cinco cifras**); el frente de T = 0
  a 0.10998, 0.16496, 0.20997 y 0.24999 m (a 3.6 mm de Lunardini a los 20 días, el del prototipo). **El
  NCZ converge con la matriz no simétrica** en 4 a 6 pasadas por paso; el balance, a 3·10⁻⁶. El Péclet de
  celda, 0.018. Lo mide `tests/test_cases_088_089_v0165.py`.
