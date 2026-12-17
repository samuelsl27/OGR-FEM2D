# 070 — La columna que cae por su peso: su periodo

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-DYN-01` |
| Fuente científica | La ecuación de la barra y su solución por ondas, Jaeger, Cook y Zimmerman (2007), §11.2, ecs. (11.3)–(11.11) y (11.19), págs. 322–326. La ficha cita el manual de otro programa: no es fuente |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico lineal; una fase dinámica; sin amortiguamiento |
| Modelo | columna de 1 × 10 m; T6, una malla estructurada de 1 × 10 cuadrados partidos en dos |

> **Escrito antes de medir el programa** (spec 028, T0b, 2026-12-15). Las tolerancias salen del error
> que pone esta malla y este paso en un prototipo de una dimensión que no usa el programa
> (`spec/completed/028-dinamico/comprobaciones/ondas_1d.txt`), con margen, y no se mueven por ninguna
> medida.

## Datos

Los de la ficha: E = 50 000 kPa, ν = 0, γ = 20 kN/m³, g = 9.81 m/s² (ρ = 2.038736 t/m³, c = √(E/ρ) =
156.6046 m/s). La base, fija; los laterales, con x impedido; la cabeza, libre. La columna empieza sin
tensiones y en reposo, y su peso actúa de golpe en t = 0. Con ν = 0 el módulo edométrico es E.

## Valor esperado y de dónde sale

u_tt = c² u_xx − g, u(0, t) = 0, u_x(L, t) = 0, en reposo. La cabeza cae libre, −gt²/2, hasta que le
llega la onda del pie en t = L/c; la solución tiene el periodo **4L/c = 0.255420 s** (la ec. 1.1 de la
ficha) y es simétrica respecto a 2L/c, donde vale **−g(L/c)² = -0.040000 m**, el doble del asiento
estático. La función, en `tests/_dynamics_028.py` (`column_top`).

El manual da 0.255 s y, en su figura, un mínimo de ≈ −0.036 m: es una lectura de la gráfica, no un
valor; el de esta solución es −0.040 m.

## Tolerancia y por qué

Paso de 5·10⁻⁴ s, 1 s de cálculo (casi cuatro ciclos), γ = ½ y β = ¼. El prototipo con 10 elementos
cuadráticos da el periodo a 0.13 % (la lectura de los mínimos entre muestras), el mínimo a 0.012 % y
la historia a 0.15 %. Se fijan **0.2 % en el periodo, 0.5 % en el mínimo y 0.5 % del mínimo en todos
los instantes de la historia**.

## Seguimiento

- [x] Medido (spec 028, T15, 2026-12-15, v0.0.128): **cumple**. El modelo, en
  `modelo.ogrfem2d` (malla mapeada, 20 T6); el motor compilado. El periodo, 0.255476 s (a 0.022 %);
  el mínimo, −0.040006 m (a 0.015 %); la historia de la cabeza, a 0.12 % del mínimo en todos los
  instantes. Lo mide `tests/test_cases_070_074_v0128.py`.
