# 082 — Columna de roca con una junta XFEM: el plano de debilidad (Jaeger)

| Campo | Valor |
|---|---|
| Fichas de trabajo | `VER-STR-06` y `VER-STR-27` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Caso de la 015 | `031-columna-con-junta-plano-de-debilidad`: el mismo modelo con la malla que sigue la junta |
| Fuente científica | Jaeger (1960), en Jaeger, Cook y Zimmerman (2007), §3.5, ec. (3.28): `spec/features/015-juntas/comprobaciones/plano_debilidad.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca Mohr-Coulomb (STR-06) o elástica (STR-27); junta Mohr-Coulomb **XFEM** |

## Qué comprueba

La resistencia de una columna atravesada por una junta que **la malla no sigue**: el modelo entero
(propiedad, junta XFEM, mallador general, traducción, motor), con las diez variantes del 031. Si la
junta desliza, el bloque de encima se mueve como un sólido sobre ella y la carga de colapso es la de
la (3.28) cualquiera que sea el reparto de tracciones.

## Geometría, materiales, contorno y fases

Los del 031: columna de 5 × 10 m, la junta recta por su centro de lado a lado con el buzamiento de
cada variante, sus materiales, su contorno y sus fases (STR-06 por carga; STR-27 por desplazamiento).
La junta, XFEM (031, D16): el mallador no la fuerza.

## Valor esperado y de dónde sale

El del 031 (σ1 de cada variante).

## Tolerancias, escritas antes de medir

**Las del 031**: 0.5 % donde rige la junta y en la horizontal; 1 % en la de 60° desde la vertical.
Por qué: la carga de colapso por la junta no depende del reparto de tracciones, y la de la roca, de la
malla como en el 031.

## Malla y resultado

Mallador general, T6, h = 0.5 m, sin seguir la junta: el estudio (h = 1, 0.5 y 0.25 m), en la T9.
