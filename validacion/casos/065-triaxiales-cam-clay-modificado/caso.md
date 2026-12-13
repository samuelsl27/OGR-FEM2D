# 065 — Triaxiales drenados de Cam-Clay modificado

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-13` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Potts y Zdravković (1999), *Finite element analysis in geotechnical engineering: Theory*: la ley, ecs. (7.35)–(7.40) y (7.51); **la solución cerrada del triaxial drenado**, ap. VII.2, ecs. (VII.14)–(VII.28), págs. 186–191 |
| Tipo de referencia | analítica (la solución cerrada, aplicada en subescalones con el volumen específico de D5) |
| Tipo de análisis | estado homogéneo en axisimetría (el banco de ensayos, spec 022): el punto de Gauss, y la probeta de Q8 de la ficha para la identidad; drenado; control de carga y de desplazamiento |

## Qué comprueba

La ley entera en el triaxial drenado: la elástica no lineal (K = v p′/κ) con G o con ν constantes,
la superficie, el flujo asociado, el endurecimiento del lado húmedo (ejemplos 1 y 2) y el
ablandamiento del lado seco con su pico (ejemplo 3), hasta cerca del estado crítico; y el número de
escalones con el que el retorno de D9 (de primer orden) da la solución.

## Material, ensayos y escalones

- **M = 1.2, λ = 0.066, κ = 0.0077, N = 1.788 a p′ = 1 kPa** (D3, D4). **La ficha (y la tabla 13.1
  del manual) dicen λ = 0.077 y κ = 0.0066**: están cambiados; el manual calculó sus tablas con
  estos, los de la tabla 9.3 de la fuente (`comprobaciones/tabla_del_manual.py`).
- G = 20 000 kPa constante, o ν = 0.3 constante.
- **Ejemplo 1**: p′0 = pc0 = 200 kPa (normalmente consolidado). **Ejemplo 2**: p′0 = 100, pc0 = 200
  (OCR 2). **Ejemplo 3**: p′0 = 100, pc0 = 500 (OCR 5), solo ν constante y control de
  desplazamiento (ablandamiento).
- **Las filas de la fuente** (D4): q = qcs i/31 en el ejemplo 1 (qcs = 400 kPa); en el 2 y el 3,
  cuatro escalones hasta la superficie inicial (qy = 111.42 y 293.39 kPa) y treinta de
  (qcs − qy)/31 hacia el estado crítico (qcs = 200 kPa; en el 3, bajando).
- **La trayectoria**: σr = p′0 constante; en control de carga, σa = p′0 + q de la fila; en control de
  desplazamiento, la εa de la fila de la referencia. Nueve variantes.
- **Los escalones**: cada fila, un tramo del banco con n subescalones iguales; la familia 1, 2, 4,
  8, 16 y 32, y el caso se queda con **el primer n con el que las nueve cumplen** (regla 9;
  `comprobaciones/estudio_065.py`).

## Valor esperado y de dónde sale

**La referencia** (`tests/_cam_clay_023.py`): la solución cerrada de la fuente escrita en q (q =
√3 J, M = √3 MJ; las fracciones parciales de la VII.28 son nuestras y un test las compara con la
cuadratura), de subescalón en subescalón con v congelado y actualizado al final con v exp(−Δεv)
(D5), **con 1000 subescalones por fila**: la solución de las ecuaciones de la ley con v variable.

**Tolerancia: 1 %** en q, εa y εv en todas las filas de las nueve variantes; εv, relativa a su mayor
valor absoluto en el ensayo (en el ejemplo 3 pasa por cero). Escrita antes de medir el programa:
el retorno de D9 toma la dirección del flujo al final del escalón, de primer orden; la estimación a
priori de su error en control de carga (`comprobaciones/error_a_priori.py`, el esquema escrito con
la solución cerrada) es un 18 % en εa con un escalón por fila, un 4 % con cuatro y un 0.97 % con
dieciséis.

## Comparaciones (no son la validación)

- **Las columnas analíticas del manual del programa de referencia** (tablas 13.2–13.6, guardadas en
  `esperado.json`): nuestra referencia con un subescalón por fila las reproduce a 0.26–0.43 % en εa
  y 0.06–0.6 % en εv; lo que queda es la actualización de v de su hoja, que no se publica. Con los λ
  y κ impresos en el manual, a un 25–34 %. Las de su programa siguen a su analítica (la ficha).
- **La §9.7.2 de la fuente** (tabla IX.1): q = 390.1 kPa y εv = 5.18 % a εa = 20 %, con G = 100 p0′
  (que la ley no tiene, D2); nuestra referencia con esa G da 387.8 kPa (−0.6 %) y 5.15 % (−0.6 %)
  con v actualizado, y 389.4 kPa (−0.2 %) y 5.04 % (−2.7 %) con v constante
  (`comprobaciones/potts_972.py`).

## Seguimiento

- Escrito el 2026-12-13 (spec 023, T0b), antes de medir el programa en la probeta. Durante el
  desarrollo de la ley (parte A) se comprobó en el punto su convergencia de primer orden a esta
  referencia; el estudio de la parte D fija los subescalones.
- Medido el 2026-12-13 (spec 023, T8; `comprobaciones/estudio_065.txt`): con 16 subescalones por
  fila cumplen los nueve (el peor, εa del ejemplo 1 con ν constante en control de carga, 0.97 %);
  con 8, 1.96 %. **El caso, 16.** La probeta de Q8 da lo del punto de 8.5·10⁻¹³ a 2.2·10⁻¹¹ en los
  nueve (`estudio_065_probeta.txt`).
