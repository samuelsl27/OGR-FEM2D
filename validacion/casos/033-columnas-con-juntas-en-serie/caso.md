# 033 — Columnas de roca con juntas horizontales: la roca y las juntas en serie

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-26` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Jaeger, Cook y Zimmerman (2007), §12.3, ec. (12.15), en deformación plana: `spec/completed/015-juntas/comprobaciones/columna_en_serie.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca elástica; juntas elásticas; una fase |

## Qué comprueba

El salto normal de la junta en serie con la roca: el acortamiento de la columna es el de la roca más
P/kn por cada junta debajo (la ficha cita a Deb y Das 2009, sin conseguir; es la (12.15) de JCZ).

## Geometría, materiales, contorno y fase

- **Una junta**: columna de 0.1 m de ancho y 1 m de alto, junta a 0.4 m de la base, kn = 100 GPa/m,
  P = 1 MPa.
- **Dos juntas**: 50 mm de ancho y 100 mm de alto, juntas a 42 y 72 mm, kn = 30 y 9 GPa/m (ks = 100 y
  30 GPa/m, que no intervienen), P = 10 MPa.
- Roca E = 5000 MPa, ν = 0.01. Juntas horizontales de lado a lado, extremos abiertos, elásticas.
- La base con v = 0 y un punto con u = 0; los lados, libres; la presión P arriba; una fase.

## Valor esperado y de dónde sale

u(y) = P y (1 − ν²)/E + Σ P/kn de las juntas por debajo (la ficha escribe P y/E: con ν = 0.01, 10⁻⁴
menos): arriba, 2.0998·10⁻⁴ m y 1.64442·10⁻³ m; a cada lado de cada junta, en `esperado.json`.

## Tolerancias, escritas antes de medir

**10⁻⁶ relativa**: el campo es uniforme, que el T3 y el T6 representan exactamente, y la junta en
los nudos también; queda la tolerancia del solver.

## Malla y resultado

Dibujado como modelo (las juntas, contornos de clase junta) y mallado por el mallador general,
T6 con h = 0.2 del ancho. Estudio: T3 y T6 con h = 0.5, 0.2 y 0.1 del ancho, las dos variantes:
3·10⁻¹² de u arriba como mucho.
