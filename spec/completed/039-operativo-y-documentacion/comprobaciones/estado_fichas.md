# El estado de las fichas: propuesta

> Spec 039, D13 (011-14 y 022-02). **Aprobada por la propietaria el 2026-12-31 y escrita ese día** en las fichas y en
> `00_INDICE.md`, que están fuera del repositorio. Lo que sigue es la propuesta tal como la aprobó.

Están las 63 fichas con «Resultados comparados» marcado y las dos paradas de Duncan y Chang (VER-STR-14 y -15).
Propuesta: **50 VALIDADO, 12 CON DIFERENCIAS y 3 EN CURSO**. Las otras 209 siguen en PENDIENTE.

- **VALIDADO**: un caso con referencia externa (analítica, identidad o publicada) que cumple.
- **CON DIFERENCIAS**: una comparación con otro programa, o un hallazgo aceptado.
- **EN CURSO**: un caso sin malla fijada o sin medir.
- Con varios casos, el estado más bajo. Entre paréntesis, la tolerancia escrita antes de medir.

Los números son los del «Seguimiento» de cada ficha. Que los casos cumplen hoy lo dicen la suite (v0.0.198) y el banco
de los casos largos (v0.0.196, 19 de 19).

## Lo que es un juicio

- **Cinco fichas VALIDADO tienen una parte sin reproducir** (CON-04, CON-05, CON-09, JNT-23 y THM-12). Se proponen
  VALIDADO con la nota de lo que falta; la alternativa es EN CURSO.
- **SLP-24** se comparó con OGR Slip2D, pero el SSR de este programa está sin medir: EN CURSO.
- **Cinco fichas repiten el modelo de otra** y no tienen su «Seguimiento» marcado: SLP-69 (la de SLP-01), SLP-78 (SLP-10),
  SLP-68 (SLP-101) y SLP-94 y SLP-100 (caso 055). Se dejan en PENDIENTE hasta que se mire cada una.

## Las fichas

El identificador completo lleva `VER-` delante.

| Ficha | Casos | Referencia | Propuesta | Por qué |
|---|---|---|---|---|
| CON-01 | 048, 094 | analitica | VALIDADO | Terzaghi: p a 0.67 % de q como mucho (1 %) |
| CON-02 | 049 | analitica | VALIDADO | Mandel: 0.44 % de q (1 %) |
| CON-04 | 050 | analitica | VALIDADO | Hill y el equilibrio: colapso en 1.2006 y 1.0174. **Parte sin reproducir**: la curva drenada elastoplástica (Yu 1992, no está) |
| CON-05 | 051 | analitica | VALIDADO | Prandtl: converge 4.75 y falla 4.9 kPa (4.83). **Parte sin reproducir**: la curva carga–asiento de Small |
| CON-09 | 046 | analitica | VALIDADO | Bishop y cada χ: 0.098 % como mucho (1 %). **Parte sin reproducir**: Aitchison, Kohgo y las tablas de χ |
| DYN-01 | 070 | analitica | VALIDADO | barra que cae por su peso: periodo a 0.022 % (0.2 %) |
| DYN-02 | 071 | analitica | VALIDADO | barra con velocidad inicial: periodo a 0.12 % (0.5 %); el pico de los frentes, 22 %, solo se anota |
| DYN-08 | 072 | analitica | VALIDADO | oscilador: 3.9·10⁻⁵ (0.5 %) |
| DYN-10 | 073, 093 | analitica | VALIDADO | onda de corte: llegada a 0.14 % (1 %) |
| DYN-14 | 074 | analitica | VALIDADO | cavidad esférica: 0.83 % del pico en media cuadrática (1.5 %); el máximo, 3.8 % (5 %) |
| GW-03 | 038 | analitica | VALIDADO | transformación conforme: 0.25 % de H (0.5 %) y el caudal +0.56 % (1 %) |
| GW-14 | 042 | analitica | VALIDADO | Gardner: 0.0009 % (1 %) |
| GW-15 | 039 | analitica | VALIDADO | Thiem: +0.15 % en la pared (0.5 %) y el caudal +0.64 % (1 %) |
| GW-17 | 043 | analitica | VALIDADO | Terzaghi: 0.28 % de u₀ (1 %) |
| GW-18 | 044 | analitica | VALIDADO | dos capas: 0.40 % de u₀ (1 %); el defecto del núcleo que se encontró, corregido |
| GW-23 | 045 | analitica | VALIDADO | Ferris: 0.30 % de ΔH (1 %) |
| JNT-23 | 032, 083 | identidad | VALIDADO | ley de Lourenço, exacta. **Parte sin reproducir**: el modelo hiperbólico y la dilatancia con límite |
| SLP-01 | 020 | comparacion | CON DIFERENCIAS | comparación con la media de 33 programas: −0.47 / −0.27 % (5 %) |
| SLP-10 | 021 | comparacion | CON DIFERENCIAS | comparación con Bishop: −3.08 / −2.95 % (6.5 %) |
| SLP-12 | 023 | comparacion | CON DIFERENCIAS | comparación con Bishop: −1.66 / −1.49 % (5.5 %) |
| SLP-14 | — | — | CON DIFERENCIAS | sin caso: medida sin criterio (1.02 con H/20); sus dos referencias, 1.08 y 1.02, difieren un 7 % |
| SLP-21 | 016 | analitica | VALIDADO | Prandtl: +0.59 a +0.83 % (2 %). De la ficha, solo la idea: la carga sobre los 10 m con su talud no se modeló |
| SLP-24 | 037 | comparacion | EN CURSO | los círculos A y B se compararon con OGR Slip2D; **el SSR de este programa, sin medir** (sin malla fijada) |
| SLP-31 | 055 | publicada | VALIDADO | Baker (2003): curva 0.967 (0.97) y Mohr-Coulomb 1.541 (1.50); 5 % |
| SLP-34 | 055 | publicada | VALIDADO | Baker (2003): curva 1.488 (1.48) y Mohr-Coulomb 1.383 (1.35); 5 % |
| SLP-35 | 022 | publicada | VALIDADO | Duncan, Wright y Brandon (2014): −0.39 / −0.27 % (3 %) |
| SLP-36 | 041 | comparacion | CON DIFERENCIAS | comparación con Duncan y Wright: 1.145 frente a 1.138 |
| SLP-46 | 054 | publicada | CON DIFERENCIAS | Duncan y Wright (2005): tres variantes dentro del 5 %; la de cz = 0, aceptada por la propietaria hasta el 5.5 % |
| SLP-67 | 047 | comparacion | CON DIFERENCIAS | comparación con Huang y Jia, sin tolerancia: los transitorios, un 6–14 % por debajo |
| SLP-70 | 056 | comparacion | CON DIFERENCIAS | comparación con el equilibrio límite del mismo modelo: −1.4 % (5 %); frente al 1.65 de la ficha, −5.3 % |
| SLP-87 | 016 | analitica | VALIDADO | los de SLP-21, su pareja; el área de búsqueda se comprueba en la suite |
| SLP-101 | 053 | publicada | VALIDADO | Loukidis et al. (2003): 1.0039–1.0059 frente a 1 (3 %) |
| STR-01 | 001, 005, 034, 057 | analitica | VALIDADO | Kirsch: 0.19 % (0.5 %) |
| STR-02 | 002, 024, 058 | analitica | CON DIFERENCIAS | Salençon: el T6 y el Q8 cumplen; con el Q4, el elemento de la ficha, y ψ = 30° ninguna malla de la familia cumple (hallazgo aceptado) |
| STR-03 | 012 | analitica | VALIDADO | anillo de Hoek-Brown frágil: 0.389 % de q con la malla de 128; el error depende de dónde cae el frente en su celda (dicho en el caso) |
| STR-04 | 004, 006 | analitica | VALIDADO | Michell: 0.0054 q (0.01 q), con un dominio mayor que el de la ficha |
| STR-05 | 008, 013, 059 | analitica | VALIDADO | Prandtl: el T6 y el Q8 cumplen (2 %) |
| STR-06 | 031, 082 | analitica | VALIDADO | Jaeger, Cook y Zimmerman, ec. 3.28: seis inclinaciones al 0.5–1 %, por carga |
| STR-07 | 025, 035 | analitica | CON DIFERENCIAS | N a −0.42 % (1 %), pero M converge a −12.6 %: comparación informativa, por decisión de la propietaria |
| STR-08 | 061 | analitica | VALIDADO | hueco transversalmente isótropo: σθ a 0.68 % (1 %) y u a 0.038 % (0.5 %) |
| STR-09 | 003, 007 | analitica | VALIDADO | Lamé: 0.34 % (0.5 %) |
| STR-12 | 027 | analitica | VALIDADO | barra con interfaz: 0.046 % (1 % y 2 %) |
| STR-13 | 065 | analitica | VALIDADO | Cam-Clay: los nueve ensayos dentro del 1 %, con λ y κ en su sitio (la tabla los lleva cambiados) |
| STR-14 | 064 | publicada | EN CURSO | el caso está escrito y es un hallazgo aceptado; ninguna malla cumple su criterio |
| STR-15 | 063 | publicada | EN CURSO | el caso está escrito y es un hallazgo aceptado; ninguna malla cumple su criterio |
| STR-16 | 026 | analitica | VALIDADO | estática de las vigas: rectas exactas; arcos a 0.83 % con 12 vigas |
| STR-20 | 028 | analitica | VALIDADO | barra adherida: 0.15 % (2 %) |
| STR-21 | 029 | comparacion | CON DIFERENCIAS | comparación con el refuerzo repartido: T a −1.4 y −5.3 % con las dos mallas |
| STR-25 | 052 | analitica | VALIDADO | serie de la capa: −0.056 % (1 %), con E0 = 29.9 kPa y no el 0.0001 de la ficha, que la malla no resuelve |
| STR-26 | 033 | analitica | VALIDADO | columnas con juntas en serie: 3·10⁻¹² |
| STR-27 | 031, 082, 092 | analitica | VALIDADO | la meseta de la reacción, exacta en las cuatro variantes |
| STR-28 | 030, 081 | analitica | CON DIFERENCIAS | Kirsch sobre la junta: cumple salvo τ en el par de la pared, 3.44 % (escrito 3 %; aceptado por la propietaria hasta el 4 % en ese par) |
| STR-29 | 062 | publicada | VALIDADO | Duncan y Chang (1970), las curvas calculadas por la fuente: 0.02 % y 0.15 % de deformación |
| STR-30 | 011 | analitica | VALIDADO | hueco frágil: 0.516 % de q; u(a) queda como informativa |
| STR-31 | 036 | analitica | VALIDADO | Coulomb en el fuste: +0.5 a +1 % (3 % y 2 %) |
| THM-01 | 075 | analitica | VALIDADO | serie de Fourier: 2.5·10⁻⁴ °C (0.5 °C); el centro es 200 °C, no 200.11 |
| THM-03 | 076 | analitica | VALIDADO | flujo en el extremo: 0.13 % (0.5 %) |
| THM-04 | 077 | analitica | VALIDADO | superficie convectiva: 0.061 °C (0.25 °C) |
| THM-05 | 084 | analitica | VALIDADO | Neumann: 0.07 °C en los 3 m de arriba |
| THM-07 | 088 | analitica | VALIDADO | Bredehoeft y Papadopulos: 1.7·10⁻³ °C (0.002) |
| THM-08 | 089 | analitica | VALIDADO | Lunardini: el frente a −0.61 % como mucho |
| THM-11 | 086 | analitica | VALIDADO | Côté y Konrad, en forma cerrada: 10⁻¹² |
| THM-12 | 087 | analitica | VALIDADO | Johansen: 3·10⁻¹². **Parte sin reproducir**: la ley de Lu et al. (2007), sin su fuente |
| THM-15 | 078 | analitica | VALIDADO | columna que se dilata: 10⁻¹²; la ficha da αΔT, que en deformación plana solo vale con ν = 0 |
| THM-16 | 079 | analitica | VALIDADO | viga que se dilata: 3·10⁻¹¹ |

## Las líneas para el «Seguimiento» de VER-STR-14 y VER-STR-15

El «Seguimiento» de las dos dice «parado» desde el 2026-12-13, antes de que se cerrara la 022. El de VER-STR-29 ya está
escrito (caso 062). Se añadiría, sin quitar nada:

**VER-STR-14**

> - **Cierre (spec 022, v0.0.97, 2026-12-13)**: medido con el escalón del cálculo de D33. La zapata se hunde entre 5 y
>   10 psi con todas las mallas de la familia y los dos números de escalones, y a 2.5 psi el asiento converge a unos
>   0.017 in, ocho veces el de la fuente. Es un **hallazgo aceptado por la propietaria**, sin malla fijada (caso 064).

**VER-STR-15**

> - **Cierre (spec 022, v0.0.96, 2026-12-13)**: medido con el escalón del cálculo de D33. Ninguna malla de la familia
>   cumple el criterio, y a 1.5 t/ft² el asiento converge un 49 % por encima del de la fuente. Es un **hallazgo aceptado
>   por la propietaria**, sin malla fijada (caso 063).
