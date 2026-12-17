# 076 — La barra con un flujo de calor en el extremo

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-03` |
| Fuente científica | Jaeger, Cook y Zimmerman (2007), ec. (7.144), pág. 203, aplicada al flujo; la forma con ierfc, deducida (`spec/completed/029-termico-conduccion/plan.md`) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; solo térmico, transitorio; propiedades constantes |
| Modelo | barra de 20 × 1 m; Q4, la malla mapeada de 400 × 1 |

> **Escrito antes de medir el programa** (spec 029, T0b, 2026-12-15). Las tolerancias salen de
> `spec/completed/029-termico-conduccion/comprobaciones/conduccion_1d.txt` (un elemento de una dimensión
> ajeno al programa; el Q4 de un elemento de ancho, con los lados adiabáticos, es ese elemento), con
> margen, y no se mueven por ninguna medida.

## Datos

k = 1 W/(m·°C), ρc = 1 J/(m³·°C); la barra a 0 °C; un flujo de **1 W/m² que entra** por el extremo
izquierdo (la ficha escribe «W/m»: es por metro de contorno y por metro fuera del plano); el resto,
adiabático. Hasta t = 1 s en **100 pasos iguales**, θ = 1, capacidad consistente.

## Valor esperado y de dónde sale

T(x, 1) = 2(1/π)^½ exp(−x²/4) − x erfc(x/2): en el extremo, 2/√π = 1.12838. La barra de 20 m es un
semiespacio para t = 1 (el frente penetra unos 2 m).

## Tolerancia y por qué

El prototipo con esta malla y estos pasos da un error máximo de 0.0015 (0.13 % de T(0)) en 0–2.5 m
(con 200 pasos, la mitad: es el orden 1 de θ = 1). Se fija **0.5 % de T(0, 1)** en el perfil, cada
0.05 m entre 0 y 2.5 m.

## Seguimiento

- [x] Medido (spec 029, T10, 2026-12-15, v0.0.133): **cumple**. El modelo, en `modelo.ogrfem2d` (400 Q4).
  T(0, 1) = 1.12691 (la exacta, 1.12838); el error mayor del perfil, 0.130 % de T(0, 1), el del prototipo:
  el Q4 de un elemento de ancho es el elemento de una dimensión. Todo el calor que entró (1 J/m), almacenado.
  Lo mide `tests/test_cases_075_077_v0133.py`.
