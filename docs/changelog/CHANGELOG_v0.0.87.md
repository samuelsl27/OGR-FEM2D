# OGR FEM2D v0.0.87

**Spec 021, parte E (T13 a T16): los casos 057 a 060 y el cierre.** La plasticidad de Mohr-Coulomb
se abre con Q4 y Q8 en deformación plana y con Q8 en axisimetría, cada par con el caso que lo
valida (D6); Drucker-Prager, Hoek-Brown y la curva potencial siguen solo con T6.

## Los casos

| Caso | Ficha | Elemento y malla | Medido | Tolerancia |
|---|---|---|---|---|
| 057, Kirsch por el programa | STR-01 | malla mapeada de 900 Q8 en bloques (n = 10, m = 5) | σθ +0.18 %, u_r 0.057 % | 0.5 % |
| 058, Salençon | STR-02 | Q8 8 × 32 | u_r −0.060 % (ψ = 0), −0.092 % (ψ = 30°) | 2 % y R0 |
| | | Q4 32 × 128 (ψ = 0), 64 × 256 (ψ = 30°) | −0.945 %, −0.818 % | |
| 059, Prandtl (banco) | STR-05 | 962 Q8, h0 = 0.25 | P_lim +1.85 %, meseta 0.03 % | 2 % y 0.5 % |
| 060, Cox et al. (banco) | — | 3848 Q8, h0 = 0.125 | P_lim +1.44 %, meseta 0.004 % | 3 % y 0.5 % |

057 y 058 van en la suite (`tests/test_cases_057_058_v0087.py`); 059 y 060, en el banco
(`validacion/banco.py`, que ahora malla con el elemento del caso).

## Lo encontrado (hallazgos para la propietaria)

- **El Q4 con ψ = 30° no cumple con ninguna malla de la familia escrita** (hasta 32 × 128: −2.93 %).
  Converge con orden 2, rígido (error negativo), y cumple con la siguiente, 64 × 256 (−0.82 %), que
  el caso toma: ampliar la familia después de medir es para su OK. **Sin bloqueo con ψ = 0**: el Q4
  con 2 × 2 converge también con flujo isócoro en este hueco (−0.95 % con 32 × 128).
- **Las zapatas con Q8 necesitan 50 iteraciones**: con las 25 de los estudios de los casos 008 y 010
  el Newton no converge en las últimas fases de las mallas finas (059 con h0 = 0.25 en 32 δe; 060
  con 0.125 en 48 δe); con 50, el valor por defecto del programa desde la enmienda de la
  propietaria del caso 008 (por lo mismo con T6), sí. Los dos casos toman 50: para su OK.
- **060: ninguna malla de la familia escrita cumple el 3 %** (0.25 queda a +3.08 %); la siguiente,
  0.125, sí (+1.44 %). Para su OK, como la anterior.
- **El Q8 no converge antes que el T6 en las zapatas**: orden 1 en h0 los dos (059: +6.3, +3.5,
  +1.8 %; el T6 del 008: +2.7, +1.4 %). En la circular sí mejora (060 con 0.125, +1.44 % con 3848
  Q8 en 21 minutos; el 010, +2.07 % con 7696 T6 en 45). De Souza Neto et al. dan menos del 1 % con
  135 Q8 en la corrida: su malla, que no imprimen, no es la de este caso.
- **El Q8 en el hueco de Kirsch y de Salençon** converge mucho antes que el T6 de la misma familia:
  058 con 8 × 32 en las dos dilatancias; 057, con 900 Q8 el 0.18 % en σθ.

## Lo demás

- La plasticidad, por la tabla `model.VALIDATED`: Mohr-Coulomb con (Q4, deformación plana), (Q8,
  deformación plana) y (Q8, axisimetría); el mensaje lo dice (`docs/motor/entrada.md`).
- El modelo del caso 057 (`modelo.ogrfem2d`, con su malla) lo hace `tests/_cases_021.py`; los
  estudios, en `spec/completed/021-cuadrilateros-y-malla-mapeada/comprobaciones/`.
- La consulta de un punto, probada en las cuatro cuartas partes de su elemento (una mutación de la
  localización sobrevivía con un punto solo); el anillo de cada elemento, con su test (una mutación
  sobrevivía al test del lienzo, que dibuja Q4).
- Las fichas STR-01, STR-02 y STR-05 con su «Seguimiento».

## Los tests

`tests/test_cases_057_058_v0087.py` (4): 057 por el programa con su malla y su archivo de modelo, que
es el que hace el constructor; las cuatro variantes de 058 con Rust; la topología. `test_bench_v0020`:
059 y 060 en el banco, y sus zapatas malladas con Q8 en la malla gruesa. `test_quadrilaterals_v0083`:
la plasticidad donde un caso la valida. `test_validation_cases_v001`: ningún caso pendiente de la 021.
