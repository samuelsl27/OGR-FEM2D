# 062 — Triaxiales drenados con descarga y recarga de Duncan y Chang (1970)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-29` (en `../Referencias/Ejemplos/Casos_por_problema/`): son, sin decirlo, los ensayos de las figs. 15 y 16 de la fuente |
| Fuente científica | Duncan y Chang (1970), *J. Soil Mech. Found. Div.*, ASCE, 96(SM5), 1629–1653: la ley (ecs. 5, 6, 12, 13 y 15), la tabla 1 (arena de sílice densa y suelta), las trayectorias (págs. 1645–1646) y **sus curvas calculadas** (figs. 15 y 16, a trazos) |
| Tipo de referencia | publicada (el resultado numérico de la propia fuente, leído de su figura) |
| Tipo de análisis | estado homogéneo en axisimetría (el banco de ensayos, spec 022, D12–D15): el punto de Gauss y la probeta de un Q8 con 2 × 2; control de tensión en las dos direcciones; drenado |

## Qué comprueba

La ley de Duncan-Chang entera en un camino de tensiones con descargas, recargas y un cambio del
confinamiento: el módulo tangente de carga primaria, el de descarga y recarga, **el criterio de la
fuente** para pasar de uno a otro (el máximo desviador anterior, D23) y el coeficiente de Poisson
constante en el tramo en que baja σ3. La identidad del punto y la probeta (D15) va aparte, en los
tests del banco.

## Material, trayectorias y escalones

- **Arena densa** (tabla 1): K = 2000, Kur = 2120, n = 0.54, Rf = 0.91, c = 0, φ = 36.5°; **ν = 0.3**
  (la fuente, pág. 1644: «it was assumed that the value of Poisson's ratio for the sand was 0.3»;
  la ficha dice 0.32, que es del programa de referencia).
- **Arena suelta**: K = 295, Kur = 1090, n = 0.65, Rf = 0.90, c = 0, φ = 30.4°, ν = 0.3.
- pa = 1 atm = 101.325 kPa (D28) y 1 kg/cm² = 98.0665 kPa: σ3 = 3 kg/cm² son 294.2 kPa (la
  ficha, 294.3).
- E_f no actúa: ningún tramo llega a la resistencia (S < 1 en todos).
- **Densa** (fig. 15; los valores, del texto, pág. 1645): desde la tensión isótropa de 3 kg/cm² (A),
  a σ3 constante, el desviador sube a 3.9 (B), baja a 0.5 (C), sube a 6.65 (D), baja a 0.5 (E), sube
  a 6.85 (F) y baja a 3.9 (G); después σ3 baja a 2 mientras el desviador sube a 4.15 (H, los dos a
  la vez, en línea recta) y, a σ3 = 2, el desviador baja a 0.6 (I).
- **Suelta** (fig. 16; la trayectoria **leída de su panel izquierdo**, ±0.05 kg/cm²): a σ3 = 3, el
  desviador a 4.65 (B), 0.85 (C) y 5.55 (D); a E (σ3 = 4.95, q = 5.0) en línea recta; a σ3 = 4.95,
  q = 0.7 (F); a G (σ3 = 3.0, q = 1.2) en línea recta.
- **Escalones**: la fuente dividía los cambios de tensión «into small increments» (pág. 1643);
  aquí, 400 por tramo, y el caso comprueba que con el doble la deformación de los vértices no
  cambia más de 1·10⁻⁴ % (el esquema del punto medio converge, D25). Escrito antes de medir con
  200; medido el 2026-12-13, con 200 la arena suelta no cumplía ese criterio (D se movía 1.24·10⁻⁴ %
  de 200 a 400): 400, que lo cumple. La tolerancia contra la fuente no cambia.

## Valor esperado y de dónde sale

La deformación axial (acortamiento positivo, en %, desde A) en los vértices de las curvas
calculadas por la fuente (B′, C′…), **leída de las figs. 15 y 16** sobre la imagen escaneada,
recortada y ampliada, con los ejes calibrados por los cuatro lados del recuadro (el escaneo está
girado 1.7°): un píxel del escaneo son 0.0033 % en la fig. 15 y 0.033 % en la 16. Leído el
2026-12-13, antes de ejecutar el programa; para identificar cada vértice entre las líneas a trazos
se contrastó la lectura a mano con la hipérbola (4) de la fuente.

| Densa (fig. 15) | B′ | C′ | D′ | E′ | F′ | G′ | H′ | I′ |
|---|---|---|---|---|---|---|---|---|
| q (kg/cm²) | 3.9 | 0.5 | 6.65 | 0.5 | 6.85 | 3.9 | 4.15 | 0.6 |
| εa (%) | 0.190 | 0.100 | 0.577 | 0.4215 | 0.630 | 0.557 | 0.551 | 0.442 |

**Tolerancia: 0.02 % absoluto** en cada vértice: ±0.01 de la lectura (tres píxeles) y ±0.01 de lo
que la fuente no dice de su cálculo (el tamaño de sus incrementos y si pa era 1 o 1.033 kg/cm²,
que mueve un 1.5 % Ei).

| Suelta (fig. 16) | B′ | C′ |
|---|---|---|
| q (kg/cm²) | 4.65 | 0.85 |
| εa (%) | 2.35 | 2.30 |

**Tolerancia: 0.15 % absoluto**: ±0.05 de la lectura y ±0.09 de la de la trayectoria (±0.05 kg/cm²
en q con S = 0.76). D′ a G′ no se comparan: con S = 0.9, ±0.05 kg/cm² en el q de D mueven εa
±0.25 %, y la comparación no tendría dientes.
