# OGR FEM2D v0.0.120

**Spec 027, ampliación, parte E (T12 a T14): la correlación en las estimas puntuales, los
acumuladores con pesos, la estadística de los soportes y guardar las muestras.** D27–D38 aprobadas
por la propietaria el 2026-12-14.

## Lo nuevo

- **La correlación en las estimas puntuales** (D27; corrige D9): entre dos variables del mismo
  objeto, una correlación por variable, con los pesos de Rosenblueth (1975, Fig. 1): el peso de cada
  vértice, el producto por parejas de (1 + s_a s_b ρ) entre 2ⁿ (`statistics.point_weights`); los
  vértices, los mismos. **Un vértice de peso 0** (ρ = ±1) no se calcula, y la cuenta de cálculos lo
  dice. La sensibilidad la sigue negando (barre una variable cada vez).
- **Los acumuladores con pesos** (D28): Welford con pesos (W += w; μ += w δ / W; M += w δ (x − μ));
  sin pesos, los mismos bits que antes. La desviación de los factores del SSR en el resumen, con los
  pesos (la ec. 1 de Rosenblueth).
- **La estadística de los soportes** (D29): por fase, de cada viga de revestimiento la media y la
  desviación de N, V y M en sus extremos y la probabilidad de plastificar; de cada barra de bulón,
  las de N y la de estar en su límite; de cada bulón, las del N de mayor valor absoluto y del
  porcentaje de su longitud en el límite. En `/statistics/stages/NNNN/liners` y `bolts`.
- **Guardar las muestras** (D33): la opción `keep_samples` del análisis; con ella, cada muestra en
  `<raíz>.samples/NNNN.h5`, comprimida y con sus valores recuperados; la carpeta se rehace en cada
  cálculo (y se va sin la opción). Fuera de la huella.
- **El archivo 24** (D34): `statistics.keep_samples`; lee la 23. `/statistics` lleva el peso de cada
  muestra (`weight`) y la carpeta (`kept`); un archivo de antes se lee con pesos 1 y sin carpeta.
- «Lo que decide» dice la correlación de las estimas puntuales «por los pesos de Rosenblueth».

## Lo encontrado

- **Con una correlación de ±1 la mitad de los vértices pesa 0**: se ahorran sus cálculos (dos de
  cuatro con dos variables).
- Los tests que decían «las estimas puntuales niegan la correlación» (tres) cambian a la
  sensibilidad, que la sigue negando.

## Comprobado

- `tests/test_statistics_extension_v0120.py` (10): los pesos de las Figs. 1 y 2, su suma; la salida
  lineal con la covarianza, exacta (10⁻¹²) con ρ de −0.9 a 0.8; el plan con ρ = 1 (pesos 2, 0, 0, 2;
  dos cálculos); Welford con pesos igual a la ec. 1 (10⁻¹²) y, sin pesos, los mismos bits que el de la
  v0.0.119; una corrida con correlación igual a la ec. 1 sobre las muestras calculadas una a una;
  un vértice de peso 0 sin calcular; **los soportes** de un túnel revestido y bulonado (las medias
  de las vigas, las de las muestras); **las muestras guardadas**, cada una el cálculo de su modelo
  bit a bit, y la carpeta que se va sin la opción; la huella sin `keep_samples`; el archivo 24 y el 23.
- **Mutaciones**, 3 de 3: el signo de ρ en los pesos, la media sin w/W, los vértices de peso 0
  calculados.
- Los tests de la versión del archivo, a la 24.
- La suite entera.
