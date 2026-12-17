# 074 — La presión súbita en una cavidad esférica

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-DYN-14` |
| Fuente científica | Jaeger, Cook y Zimmerman (2007), §11.7, ecs. (11.142)–(11.144), págs. 350–351 (leídas sobre la página). Blake (1952), la de la ficha, no está |
| Tipo de referencia | analítica |
| Tipo de análisis | axisimétrico; elástico lineal; una fase dinámica; contorno exterior absorbente |
| Modelo | un cuarto de círculo entre r = 10 y R = 100 m; T6, una malla radial de 90 × 24 |

> **Escrito antes de medir el programa** (spec 028, T0b, 2026-12-15). Las tolerancias salen del error
> que pone esta malla y este paso en un prototipo de una dimensión que no usa el programa
> (`spec/completed/028-dinamico/comprobaciones/ondas_1d.txt`), con margen, y no se mueven por ninguna
> medida.

## Datos

De la ficha: E = 2.4975·10⁷ kPa, ν = 0.25, γ = 16.75 kN/m³, p₀ = 1 kPa; puntos a r = 20.51, 34.24 y
48.67 m (en horizontal). c_L = 4189.58 m/s. **El radio de la cavidad no está en la ficha**: se toma
**a = 10 m**, el que ella misma deduce de las asíntotas de la figura, y con él se calcula todo: el
caso es propio. El manual atribuye a un modelo «deformación plana»; la solución es esférica: aquí,
axisimetría con el eje en r = 0 y simetría en y = 0.

La presión actúa de golpe en t = 0. El contorno exterior, a 100 m, absorbente. El cálculo llega a
**0.04 s**: el frente sale a los 21.5 ms, y lo que el contorno devolviera estaría de vuelta en
48.67 m a los 33.7 ms.

## Valor esperado y de dónde sale

La ec. (11.144), con el signo hacia fuera (`blast`, en `tests/_dynamics_028.py`). Los picos:
1.0353e-07 m a 20.51 m, 5.3251e-08 m a 34.24 m, 3.5081e-08 m a 48.67 m. El libro avisa de una errata de signo en
Graff (1975); la expresión de la ficha tiene corchetes sin cerrar y no se usa.

## Tolerancia y por qué

Paso de 5·10⁻⁵ s. El prototipo radial con 90 elementos cuadráticos y el mismo contorno viscoso a 100
m da, en media cuadrática, 0.11, 0.24 y 0.82 % del pico de cada punto, y en máximo 1.4, 2.0 y 3.5 %.
**El del punto lejano es del contorno, no de la malla**: con el contorno a 400 m baja a 0.17 % (el
amortiguador no sostiene la parte estática de una onda esférica; D12). Se fijan **1.5 % en media
cuadrática y 5 % en máximo**, del pico de cada punto.

## Seguimiento

- [x] Medido (spec 028, T15, 2026-12-15, v0.0.128): **cumple**. El modelo, en `modelo.ogrfem2d`
  (4320 T6, 800 pasos; minuto y medio). En media cuadrática, 0.24, 0.29 y 0.83 % del pico de cada
  punto; en máximo, 1.2, 1.5 y 3.8 %; como estimó el prototipo (0.11, 0.24 y 0.82 %; 1.4, 2.0 y
  3.5 %), y el del punto lejano, del contorno. Lo mide `tests/test_cases_070_074_v0128.py`.
