# 024 — Hueco en Mohr-Coulomb con relajación antes de liberar el resto (Salençon con presión interior)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-02`, variante con relajación (spec 012, D11); en `../Referencias/Ejemplos/Casos_por_problema/` |
| Fuente científica | Salençon (1969), «Contraction quasi-statique d'une cavité à symétrie sphérique ou cylindrique dans un milieu élasto-plastique», *Annales des Ponts et Chaussées*, IV, págs. 231–236: §5, ecs. (2″), (3″) y (9″), **con presión interior pi**; la zona de arista, de Souza Neto, Perić y Owen (2008), ecs. (8.58)–(8.59) (spec 001, D8). La relajación como presión en la pared que baja desde la inicial: Alcoverro (2009), §1 (método de convergencia-confinamiento: Hoek y Brown 1980; AFTES 1993; Panet 1995), y Clausen (2007), §6.7.1 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb perfectamente plástico, ψ = 0°; dos fases |

## Qué comprueba

La relajación de la spec 012 (D1): el motor retiene, en totales, una fracción de la fuerza de
excavación de los elementos que quita. Retener held = 0.2 de la fuerza del hueco es dejar en la
pared una presión 0.2·p0 = 6 MPa; liberar el resto en la fase siguiente es bajarla a 0. Salençon da
la solución del hueco a cualquier pi, y la contracción es monótona en las dos fases, así que:

- **fase 1** (80 % liberado): el hueco de Salençon con pi = 6 MPa;
- **fase 2** (todo liberado): el del caso 002.

**El caso tiene dientes contra la otra opción de D1.** Si en lugar de la fuerza de excavación se
repartiera la tensión de campo (el 80 % del campo con el hueco libre), el radio plástico de la
fase 1 sería 1.584 m, y no 1.226 m.

## Geometría, contorno, tensión inicial y fases

Las del caso 002: a = 1 m, cuarto de corona hasta b = 100 m, rodillos en los ejes, contorno exterior
fijo, 30 MPa hidrostáticos de compresión en las tres direcciones. **El hueco lleva elementos**: un
abanico de triángulos de 6 nudos desde el centro a los nudos de la pared (uno por división angular),
con la tensión inicial del campo, fuera desde la primera fase. Su fuerza de excavación es la del
campo sobre la pared: con tensión uniforme, f_int del abanico en los nudos de la pared es la
integral de σ0·n en el arco, exacta con la regla de tres puntos del T6 (el integrando es de segundo
grado), y no depende de cómo se malle el interior.

- **Fase 1**: el hueco fuera, **held = 0.2** en sus elementos.
- **Fase 2**: el hueco fuera, held = 0.

Cada fase, como la del 002: 5 escalones, tolerancia 1e-10, 25 iteraciones, sin particiones.

## Materiales y parámetros

E = 10 000 MPa, ν = 0.2, c = 3.45 MPa, φ = 30°, ψ = 0°.

## Valor esperado y de dónde sale

`spec/completed/012-fases-de-construccion/comprobaciones/salencon_pi.py`, con las funciones de la
001; con pi = 0 reproduce los valores del 002 (lo comprueba al correr).

| Fase | pi | R0 | r_e (arista) | ur(a), hacia el centro |
|---|---|---|---|---|
| 1 | 6 MPa | **1.225577 m** | sin zona de arista | **0.00345953 m** |
| 2 | 0 | **1.734998 m** | 1.2814 m | **0.00831752 m** (los del 002) |

La presión crítica (Hoek y Brown 1980, ec. 106, en su forma de Mohr-Coulomb): 12.01 MPa; con
6 MPa hay zona plástica.

Tolerancias, **las del 002** (spec 001, D3): **2 %** en ur(a) en el peor nudo del hueco y **R0
dentro de un tamaño de elemento** (el punto de integración plástico más alejado frente a R0, con la
longitud radial del elemento que contiene R0), en las dos fases.

## Malla y elemento con que se fija la tolerancia

**La del 002 con ψ = 0**: T6, 32 divisiones radiales, 8 angulares, crecimiento 1.69^¼, más el
abanico del hueco (8 triángulos, que no trabajan). No se hace estudio de malla: es la malla con la
que el 002 cumple su 2 % a pi = 0, y la fase 1 tiene menos zona plástica. Si no cumple, se dice
antes de tocarla (regla 9: otra malla es otro caso).

Escrito antes de medir (spec 012, T0b).

## Lo medido (spec 012, T15; 2026-12-07, v0.0.43)

`tests/test_case_024_v0043.py`, con Rust (la referencia en Python da lo mismo a redondeo):

| Fase | Error máx. en ur(a) | R0 (punto plástico más alejado) | Tolerancia |
|---|---|---|---|
| 1 (80 % liberado, pi = 6 MPa) | **+0.96 %** | 1.2117 m (frente a 1.2256 m) | 2 %; un elemento (0.24 m) |
| 2 (todo liberado) | **−1.19 %** | 1.7284 m (frente a 1.7350 m) | 2 %; un elemento |

Las dos cumplen con la malla del 002, sin tocarla. El radio de la fase 1 queda 0.37 m por debajo
de lo que daría el reparto de la tensión de campo (1.58 m), más de un elemento: el caso distingue
las dos opciones de D1. **Liberarlo todo en una sola fase es el caso 002 bit a bit** (el mismo
sistema, la misma numeración y ninguna carga: el abanico solo aporta su fuerza), y se comprueba con
`==`. La fase 2 se aparta del 002 un poco más (1.19 % frente a 1.10 %) porque el camino es otro
(5 + 5 escalones en lugar de 5), dentro de la misma tolerancia.
