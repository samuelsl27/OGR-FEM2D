# 103 — Triaxial drenado de Cam-Clay con G proporcional al tamaño de la superficie

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna (spec 042, D29: el pendiente 023-01) |
| Fuente científica | Potts y Zdravković (1999), *Finite element analysis in geotechnical engineering: Theory*: los datos, tabla 9.3 (pág. 263); la solución a εa = 20 %, tabla IX.1; las ecuaciones, ap. VII.2, con G = g p0′ en la ec. (VII.18) |
| Tipo de referencia | analítica (el valor publicado de la solución cerrada de la fuente) |
| Tipo de análisis | estado homogéneo en axisimetría: el punto del banco de ensayos y su probeta de T6 y de Q8; drenado; control de desplazamiento |

## Qué comprueba

Cam-Clay modificado con la tercera forma del corte, G = g·pc: la rigidez a cortante crece con la superficie mientras el
suelo endurece. La fuente lo calcula con esta forma.

**Lo que no comprueba** (revisado el 2027-01-02, v0.0.218): a εa = 20 % el suelo está casi en estado crítico, y q y εv
dependen de la superficie y del flujo, no de G. Con G constante (20 MPa) salen 386.7 kPa y 5.14 %, también dentro de la
tolerancia. Que G vale g·pc lo comprueba la descarga de este ensayo: dq/dεs = 3·100·pc, con pc el de la superficie ya
endurecida (`test_the_soil_unloads_with_the_shear_modulus_of_its_surface`, en `tests/test_laws_v0217.py`).

## Material, ensayo y escalones

- M_J = 0.693 (M = 0.693·√3 en q), λ = 0.066, κ = 0.0077, N = 1.788 a p′ = 1 kPa, **G/pc = 100**.
- Normalmente consolidado a p′ = 200 kPa; σr constante y εa hasta el 20 %.
- 200 escalones iguales.

## Valor esperado y de dónde sale

A εa = 20 %, **q = 390.1 kPa y εv = 5.18 %** (tabla IX.1 de la fuente).

**Tolerancia: 1 %**, escrita antes de medir (D29): nuestra solución cerrada con esa G, hecha en la spec 023 sin el programa,
se queda a −0.6 % de los dos números. Lo que separa es el volumen específico: la fuente lo toma constante y la ley lo
actualiza (`spec/completed/023-cam-clay/comprobaciones/potts_972.py`).

## Seguimiento

- Medido el 2027-01-02 (v0.0.217): q = 387.31 kPa (−0.71 %) y εv = 5.144 % (−0.69 %). Con 25, 50, 100, 400 y 800 escalones,
  q a −1.52, −1.06, −0.83, −0.66 y −0.63 %: converge de primer orden a nuestra solución cerrada (387.77 kPa), no a la de
  la fuente. Las probetas de T6 y de Q8 dan lo del punto a 3·10⁻¹².
