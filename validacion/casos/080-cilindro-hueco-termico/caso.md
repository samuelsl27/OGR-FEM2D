# 080 — El cilindro hueco con flujo de calor estacionario

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el caso sale de la fuente) |
| Fuente científica | Timoshenko y Goodier, *Theory of Elasticity*, 2.ª ed., §135: (c)–(f), págs. 408–409, con C₁ y C₂ de la pág. 412, y ec. (247), pág. 413 |
| Tipo de referencia | analítica |
| Tipo de análisis | axisimetría con w = 0 (el cilindro largo en deformación plana del libro); elástico; térmico estacionario acoplado; dos fases |
| Modelo | anillo de r = 0.3 a 1.0 m y 0.05 m de alto; Q8, la malla mapeada de 16 × 1 |

> **Escrito antes de medir el programa** (spec 030, T0b, 2026-12-15). Las tolerancias salen de
> `spec/completed/030-termico-acoplado/comprobaciones/cilindro_hueco.txt` (el elemento cuadrático de
> una dimensión con las reglas del motor, ajeno al programa; una fila de Q8 con w = 0 arriba y abajo
> es ese elemento), con margen, y no se mueven por ninguna medida.

## Datos

a = 0.3 m, b = 1.0 m (a/b = 0.3, la figura 226 del libro). E = 10⁶ kPa, ν = 0.3, α = 10⁻⁵ 1/°C, γ = 0;
k = 1 W/(m·°C). La base y la cabeza, con el desplazamiento vertical impedido (w = 0); las caras r = a y
r = b, libres. El calor, estacionario: **fase 1, 0 °C** en las dos caras; **fase 2, T_i = 100 °C** en
r = a y 0 en r = b; la base y la cabeza, adiabáticas.

## Valor esperado y de dónde sale

T = T_i ln(b/r)/ln(b/a) (n). u de (c), σ_r de (d), σ_θ de (e), σ_z de (f), con C₁ y C₂ de σ_r = 0 en
las dos caras (pág. 412). σ_r y σ_θ son las de (247) (el prototipo lo comprueba a 10⁻¹³); σ_z es la de
deformación plana, sin la C₃ de los extremos libres. Algunos valores: u(a) = 1.233924·10⁻⁴ m,
u(b) = 4.113079·10⁻⁴ m; σ_θ(a) = −976.585 kPa, σ_θ(b) = 451.987 kPa; σ_z(a) = −1292.975 kPa.

## Tolerancia y por qué

El prototipo con 16 elementos da 3.4·10⁻⁶ de max|u| en los nudos y 1.5·10⁻⁴ de max|σ_θ| en los puntos
de integración (σ_θ, el peor; con 8, 1.0·10⁻³; con 32, 2.2·10⁻⁵: orden 2.7). Se fija **10⁻⁵ de
max|u|** en u (todos los nudos) y **5·10⁻⁴ de max|σ_θ|** en σ_r, σ_θ y σ_z (todos los puntos). El
programa debería dar además los números del prototipo a redondeo.

## Seguimiento

- [x] Medido (spec 030, T10, 2026-12-15, v0.0.137): **cumple**. El modelo, en `modelo.ogrfem2d` (16
  Q8). u a 3.378·10⁻⁶ de max|u|; σ_r a 1.025·10⁻⁴, σ_θ a 1.543·10⁻⁴ y σ_z a 5.20·10⁻⁵ de max|σ_θ|: los
  errores del prototipo de una dimensión a sus cuatro cifras, como se predijo. w, 2·10⁻¹⁶. Lo mide
  `tests/test_cases_078_080_v0137.py`.
