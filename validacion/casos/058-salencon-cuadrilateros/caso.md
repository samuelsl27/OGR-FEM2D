# 058 — Hueco circular en Mohr-Coulomb (Salençon) con Q4 y Q8

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-02` (en `../Referencias/Ejemplos/Casos_por_problema/`), que pide Q4 |
| Fuente científica | Salençon (1969), *Annales des Ponts et Chaussées*, IV, págs. 231–236, §5, ecs. (2″), (3″) y (9″); el desplazamiento, la solución exacta del modelo del caso 002 (spec 001, D8) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb perfectamente plástico, ψ = 0° y ψ = 30°; Q4 y Q8 con Gauss 2 × 2 (spec 021, D2, D3) |

## Qué comprueba

La plasticidad de Mohr-Coulomb en deformación plana con los dos cuadriláteros (spec 021, D6): con
el Q8 (la integración reducida de las fuentes) y con el Q4, que con flujo isócoro (ψ = 0) puede
bloquearse (de Souza Neto et al. 2008, cap. 15).

## Geometría, material, tensión inicial y fase

Los del caso 002: a = 1 m, cuarto de corona hasta b = 100 m, rodillos en los ejes, contorno
exterior fijo, 30 MPa hidrostáticos de compresión, excavación sin presión interior en una fase de
5 escalones; E = 10 000 MPa, ν = 0.2, c = 3.45 MPa, φ = 30°, ψ = 0° y 30°.

## Valor esperado y de dónde sale

Los del caso 002: R0 = 1.734998 m; u_r(a) = 0.0083175 m (ψ = 0°) y 0.0194475 m (ψ = 30°), de la
solución exacta del modelo con la zona de arista (D8 de la spec 001).

Tolerancias, las del caso 002, escritas antes de medir: **2 %** en u_r(a), en el peor nudo del
hueco, y **R0 dentro de un tamaño de elemento**.

La reproducción P02 del programa de referencia (con su malla de 840 elementos, Q4 −11.1 % y Q8
−1.9 %) no es valor esperado: dice que con malla gruesa el elemento importa.

## Malla

Por variante (elemento y ψ), la familia del caso 002 (`esperado.json`, «estudios»).
