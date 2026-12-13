# 066 — Triaxiales y biaxial de endurecimiento y ablandamiento

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: `VER-CNS-01` queda fuera (spec 024, D21) |
| Fuente científica | Vermeer y de Borst (1984), «Non-associated plasticity for soils, concrete and rock», *HERON* 29(3), §6–7: el parámetro de endurecimiento (6.3)–(6.4), el endurecimiento por rozamiento (6.8), la fluencia (7.1), el ablandamiento de la cohesión (7.2), el potencial y su flujo (7.3)–(7.4), (7.7), la dilatancia de Rowe (7.9)–(7.10); «Eq. (7.6a) can be integrated when the stress path is given» (pág. 41) |
| Tipo de referencia | analítica (la solución de las ecuaciones de la fuente en forma cerrada en κ, con cuadratura) |
| Tipo de análisis | estado homogéneo (el banco de ensayos, spec 022): el punto de Gauss, y la probeta de Q8 para la identidad (los drenados); triaxial drenado y a volumen constante en axisimetría, biaxial drenado en deformación plana; control de desplazamiento |

## Qué comprueba

La ley entera en un punto: la fluencia con rozamiento y cohesión movilizados, las dos leyes de
endurecimiento (la de la fuente y la tabla), el ablandamiento hasta la resistencia última, el flujo
no asociado con la dilatancia de Rowe (contracción y dilatancia), la arista del triaxial (dos lados)
y un lado de la superficie (el biaxial), y el número de escalones con el que el retorno de D7 (de
primer orden) da la solución.

## Material, ensayos y escalones

- **A, los cinco triaxiales de la fig. 7.3 de la fuente**: E = 30 000 MPa, c = 10 MPa, φ = 30°,
  εᶠ = 2 %, εᶜ = 1 % (los de la figura); ψ = 10° y ν = 0.2, **nuestros** (la figura no los da: ν no
  cambia εa ni q en el triaxial drenado; ψ cambia la εa del pico). σ₃ = 0, 10, 20, 30 y 40 MPa;
  εa hasta el 3 %.
- **B, una tabla**: E = 200 000 kPa, ν = 0.25, ψ = 0, la tabla (κ, φ, c) = (0, 0°, 0), (0.002, 25°,
  0), (0.005, 35°, 0), (0.01, 42°, 0), (0.02, 44°, 0), (0.04, 38°, 0), (0.08, 35°, 0): una arena
  densa de ensayo, nuestra, con pico y caída; φcv = 35° (el final). σ₃ = 300 kPa; εa hasta el 12 %.
- **C, biaxial en deformación plana**: E = 50 000 kPa, ν = 0.3, φ = 40°, ψ = 10°, c = 0, εᶠ = 1 %.
  σ₃ = 100 kPa; εa hasta el 5 %. σz queda intermedia: un lado de la superficie.
- **D, triaxial a volumen constante**: E = 50 000 kPa, ν = 0.3, φ = 32°, ψ = 2°, c = 0, εᶠ = 0.5 %;
  p′₀ = 200 kPa; εa hasta el 5 %. p′ baja (contracción, φ* < φcv = 30.2°) y vuelve a subir.
- **Las filas**: 30 filas iguales de εa; cada fila, un tramo del banco en control de desplazamiento
  (σ₃ fijo, o εr = −εa/2 a volumen constante) con n subescalones iguales; la familia 1, 2, 4, …, 64,
  y el caso se queda con **el primer n con el que los ocho cumplen** (regla 9;
  `comprobaciones/estudio_066.py`, de la parte D).

## Valor esperado y de dónde sale

**La referencia** (`tests/_strain_hardening_024.py`): con σ₃ fijo, la fluencia (7.1) da q = 2(σ₃
sin φ* + c*)/(1 − sin φ*) como función de κ; la deformación plástica por unidad de κ sale del flujo
(7.4) y de la definición (6.3) (en el triaxial, los dos lados con multiplicadores iguales; en el
biaxial, uno con εzᵖ = 0); las deformaciones elásticas, de las tensiones; la respuesta a una εa es
la raíz en κ, con las integrales en κ por cuadratura adaptativa a 1e-12. A volumen constante, p′ =
p′₀ − K εvᵖ(κ) y q de la fluencia en p′. Sin subescalones: es la solución de las ecuaciones de la
fuente, no un esquema.

**Tolerancia: 1 %** de su mayor valor absoluto en el ensayo, en q y εv (a volumen constante, q y
p′), en las 30 filas de los ocho ensayos. Escrita antes de medir el programa: el retorno de D7 toma
el flujo y el endurecimiento al final del escalón, de primer orden; la estimación a priori de su
error (`comprobaciones/error_a_priori.py`, el mismo esquema escrito en la forma reducida de cada
ensayo) es, en el peor (εv de B), un 20 % con un escalón por fila, un 2.5 % con ocho, un 1.2 % con
dieciséis y un 0.6 % con treinta y dos.

## Comparaciones (no son la validación)

- **Los picos de la fig. 7.3 de la fuente** (`comprobaciones/figura_73.py`), digitalizados: 27.6,
  39.4, 53.3, 69.6 y 85.9 MPa; las ecuaciones (7.1), (6.8) y (7.2) dan 27.56, 39.32, 53.25, 68.73 y
  85.43 (−0.07 a −1.25 %); con c cos φ* en lugar de c*, −2.6 a −5.9 %. Confirma la lectura de la
  fuente, no el programa. Tolerancia de la comparación: 3 % (la lectura de la figura).

## Seguimiento

- Escrito el 2026-12-13 (spec 024, T0b), antes de medir el programa. Durante el desarrollo de la ley
  (parte A) se comprueba en el punto su igualdad con el esquema reducido y su convergencia de primer
  orden a esta referencia; el estudio de la parte D fija los subescalones.
- Medido el 2026-12-13 (spec 024, T8; `comprobaciones/estudio_066.txt`): con 32 escalones por fila
  cumplen los ocho (el peor, εv de B, 0.61 %); con 16, 1.23 %. **El caso, 32.** Lo mismo que la
  estimación a priori, número a número: el punto del banco es el Euler implícito reducido a 1e-12.
  La probeta de Q8 da lo del punto de 5.2·10⁻¹³ a 4.6·10⁻¹² en los siete drenados
  (`estudio_066_probeta.txt`); **el de volumen constante no se puede calcular en la probeta**: con
  las dos direcciones en deformación, todos sus nudos van impuestos y el motor no tiene ningún
  grado de libertad libre (un hallazgo del banco de la spec 022, que se dice y no se cambia aquí).
