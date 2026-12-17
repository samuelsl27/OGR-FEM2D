# 091 — La columna estacionaria con el balance energético superficial

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: VER-THM-10 compara con el numérico de Hwang (1976) en un punto que la ficha no documenta, con el clima solo en gráficas (spec 035, D26) |
| Fuente científica | Saito y Šimůnek (2009), *Journal of Hydrology* 373, ecs. (1), (8), (14), (15), (30), (39)–(41), (49); Saito, Šimůnek y Mohanty (2006), *Vadose Zone Journal* 5, pág. 786 (L_w); Allen et al. (1998), FAO-56, cap. 3, ecs. 21–25, 34–35 |
| Tipo de referencia | analítica (la raíz de la ecuación de la columna, resuelta aparte) |
| Tipo de análisis | deformación plana; calor estacionario (spec 029) con el balance superficial (spec 035) |
| Modelo | columna de 1 × 10 m; T3, la malla mapeada de 1 × 10 |

> **Escrito antes de medir el programa en este caso** (spec 035, T1b, 2026-12-16). Los valores y la
> tolerancia salen de `spec/completed/035-termico-contornos-especiales/comprobaciones/balance_superficial.txt`.
> No se mueven por ninguna medida.

## Datos

**k = 1.5 W/(m·°C)**, **2 °C en la base**; arriba, el balance del clima: **aire a 10 °C, viento de 2 m/s
a z_ref = 2 m**, albedo 0.2, **ε_s = 0.95, ε_a = 0.75**, **C_a = 1200 J/(m³·°C)**, suelo desnudo (d = 0,
z_H = z_m = 0.001 m), **evaporación 10⁻⁸ m/s**; **S del FAO-56 a 65° N el día 180 con n/N = 0.6** (a_s =
0.25, b_s = 0.50): **261.585 W/m²**. Dos variantes: la estabilidad por el número de Richardson y la
neutra. Picard con tolerancia 10⁻⁹ °C y 200 pasadas.

## Valor esperado y de dónde sale

En una columna estacionaria el calor que entra arriba baja por ella: **G(T_s) = k (T_s − T_b)/L**, una
ecuación de cuarto grado en T_s (con ψ y L_w de T_s), resuelta por bisección al redondeo. Los elementos
lineales dan la recta exacta, así que el nudo de arriba del programa cumple la misma ecuación:

- **Richardson: T_s = 15.2370498749 °C, G = 1.9855574812 W/m²**;
- **neutral: T_s = 17.9233977351 °C, G = 2.3885096603 W/m²**.

## Tolerancia y por qué

- **T_s a 10⁻⁶ °C**: el Picard del programa con 10⁻⁹ converge (la comprobación lo reproduce: con 10⁻⁸
  quedan 6·10⁻⁸ °C con Richardson).
- **G a 10⁻⁵ W/m²** (G = k ΔT/L: 10⁻⁶ °C × 0.15).
- **El balance**: lo que entra por el balance igual a lo que sale por la base, a 10⁻⁸ W.

## Lo que se espera encontrar

Que la corrección de Richardson enfríe la superficie (una atmósfera inestable sobre un suelo más caliente
que el aire saca más calor sensible): 2.7 °C menos que la neutra.

## Seguimiento

- [x] Medido (spec 035, T13, 2026-12-16, v0.0.169): **cumple**. Los modelos, en `modelo_*.ogrfem2d` (20
  T3). Richardson: T_s = 15.23704987 °C en los dos nudos de arriba, G = 1.9855574812 W/m², 66 pasadas de
  Picard; neutral: T_s = 17.92339774 °C, G = 2.3885096603 W/m², 33 pasadas; los dos a menos de 10⁻⁶ °C de
  la raíz; el balance (lo que entra por la superficie y sale por la base) a 10⁻¹⁴. La estabilidad enfría la
  superficie 2.69 °C, como se esperaba. Lo mide `tests/test_cases_090_091_v0169.py`.
