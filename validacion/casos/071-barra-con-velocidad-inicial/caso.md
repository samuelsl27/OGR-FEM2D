# 071 — La barra con velocidad inicial

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-DYN-02` |
| Fuente científica | La solución del problema de valores iniciales de la barra, Jaeger, Cook y Zimmerman (2007), §11.2, ec. (11.11), pág. 324, con las imágenes de sus extremos (11.19). Smith y Griffiths (2004), la de la ficha, no está |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico lineal; una fase dinámica desde una velocidad inicial uniforme |
| Modelo | barra de 10.5 × 0.5 m; T6, una malla estructurada de 42 × 2 cuadrados partidos en dos |

> **Escrito antes de medir el programa** (spec 028, T0b, 2026-12-15). Las tolerancias salen del error
> que pone esta malla y este paso en un prototipo de una dimensión que no usa el programa
> (`spec/completed/028-dinamico/comprobaciones/ondas_1d.txt`), con margen, y no se mueven por ninguna
> medida.

## Datos

E = 10 000 kPa, ν = 0, γ = 9.81 kN/m³ (ρ = 1 t/m³, c = 100 m/s). El extremo derecho, fijo; los bordes
largos, con y impedido. Sin peso. A t = 0 todos los puntos tienen la velocidad axial v₀ = 1 m/s.

## Valor esperado y de dónde sale

La ec. (11.11) con U = 0: u(x, t) = (1/2c) ∫ V entre x − ct y x + ct, con V continuada impar en el
extremo fijo y par en el libre (`bar`, en `tests/_dynamics_028.py`). A **0.5 m del apoyo** (la primera
fila de nudos de la ficha) la historia es un trapecio: sube hasta **v₀x/c = 0.005 m** en x/c, se
queda ahí hasta (2L − x)/c y cambia de signo con el periodo **4L/c = 0.42 s**.

La ficha anota que el manual da 0.4 s: es el 0.42 s de la fórmula, redondeado.

## Tolerancia y por qué

Paso de 5·10⁻⁴ s, 1 s, γ = ½ y β = ¼. La velocidad salta en el frente, y una malla no representa un
salto: la historia oscila detrás de él. El prototipo con 42 elementos cuadráticos da la meseta (la
media entre 2x/c y 2(L − x)/c) a 0.002 %, el periodo (los cambios de signo) a 0.10 % y la media
cuadrática del error a 2.8 % de la meseta, con un máximo de 18 % en los frentes. Se fijan **0.5 % en
la meseta, 0.5 % en el periodo y 5 % en la media cuadrática**; el máximo se anota.

## Seguimiento

- [x] Medido (spec 028, T15, 2026-12-15, v0.0.128): **cumple**. El modelo, en
  `modelo.ogrfem2d` (168 T6). La meseta, 0.0050001 m (a 0.001 %); el periodo, 0.42052 s (a 0.12 %);
  la media cuadrática del error, 3.1 % de la meseta. El máximo, 22 % en los frentes (el prototipo daba
  18 %): se anota, no se compara. Lo mide `tests/test_cases_070_074_v0128.py`.
