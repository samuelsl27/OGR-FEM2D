# OGR FEM2D v0.0.90

**Spec 022, parte C (T7 a T9): el banco de ensayos de laboratorio sin Qt** (`docs/motor/ensayos.md`).

## Lo nuevo

- **El motor** (`engine/laboratory.py`): un ensayo es un análisis (axisimetría, la probeta del
  triaxial, o deformación plana), una tensión inicial isótropa y tramos con cada dirección (lateral
  y axial) controlada por su tensión o por su deformación, en totales. **El punto**
  (`point_test`): la ley sola, Newton con su tangente consistente desde el estado convergido del
  principio del escalón, con el predictor elástico como primera iteración. **La probeta**
  (`element_test`): el cuadrado 1 × 1 con T3, T6, Q4 o una malla de 2 × 2 Q8, calculado por
  `analysis.run`, una fase por escalón. **La identidad** (`compare`) y su límite, 1e-8.
- **El ensayo del usuario** (`model/laboratory.py`): kPa, compresión y acortamiento positivos, la
  conversión en `conventions.engine_lab`; los ensayos con nombre (compresión y extensión triaxial,
  volumen constante, edómetro, uniaxial, trayectoria p–q); las magnitudes de cada escalón (p, q, el
  desviador con su signo, εv, εq, σ1/σ3); la tabla CSV en las unidades del modelo.
- **La operación** `laboratory_run` (con su catálogo).

## Lo encontrado

- **En la probeta, la deformación impuesta solo en la cara no vale con poca resistencia**: la
  primera iteración del motor mueve solo los nudos impuestos, y un T6 con solo los de arriba
  desplazados tiene puntos en tracción en ese tanteo; Mohr-Coulomb con ψ = 0 no puede volver a su
  vértice y el escalón falla, aunque el ensayo no pase nunca por ahí. El campo homogéneo de la
  dirección (u = ε x o v = ε y) se impone en todos los nudos no sujetos en ella.
- **En el punto, el primer tanteo con incremento nulo en las direcciones de tensión** lleva una
  descarga rápida al vértice; con el predictor elástico (como la primera corrección del motor) no.
- **Un estado homogéneo exige que la ley no acople el corte** (la anisótropa con su ángulo) ni dé
  σθ distinta de σr en axisimetría: el punto lo comprueba y niega el ensayo con el tramo y el
  escalón.
- **La identidad medida**: del orden de 1e-16 en los elásticos y de 1e-12 en Mohr-Coulomb con
  plasticidad, descarga y recarga, con los cuatro elementos donde el motor admite la ley.

## Los tests

`tests/test_laboratory_v0090.py` (14): contra la fuente, el triaxial elástico (q = E εa, εr = −ν
εa), el biaxial de deformación plana (E/(1 − ν²), −ν/(1 − ν)), el edómetro (el módulo
edométrico), Mohr-Coulomb en su resistencia (4.10) de JCZ y su descarga elástica; la anisótropa
(el uniaxial a lo largo de su eje 2 da −ν21; en deformación plana, el cociente de la compliancia
reducida escrita aparte de (5.185)–(5.188); los ejes que acoplan el corte, negados); la identidad
del punto y la probeta con la elástica, la anisótropa y Mohr-Coulomb en los dos análisis y con cada
elemento que el motor admite; una diferencia sembrada; lo que no alcanza la resistencia; un ensayo
mal escrito; los ensayos con nombre, las magnitudes y los signos, el CSV y la operación.
Mutaciones, 9 de 9 (εθ = εr, la columna de εθ en la tangente, la comprobación del estado homogéneo,
el campo impuesto solo en la cara, las deformaciones en la identidad, εq, el signo de la conversión,
el volumen constante y el predictor elástico); dos sobrevivieron a la primera vuelta y endurecieron
el test: la identidad sin las deformaciones (ahora se siembra también una) y el predictor (ahora,
una ley que no admite tracción en un tanteo).
