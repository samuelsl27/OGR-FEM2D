# Pedido a OGR-Core: el flujo estacionario en axisimetría (OGR FEM2D, spec 017, D2)

> De la sesión de OGR FEM2D, 2026-12-08, con el OK de la propietaria (D2 de la spec 017). Para la
> sesión de OGR-Core, a través de la propietaria. En OGR FEM2D no se copia nada de esto, y en Slip2D
> no se toca nada. Mientras no llegue en una etiqueta, FEM2D **se niega** a resolver el flujo en
> axisimetría, con su motivo, y solo espera el caso 039 (GW-15); el resto de la spec sigue.

## Lo que se encontró

OGR FEM2D v0.0.62 fija `ogr_core` v0.2.23. Su spec 017 resuelve el flujo estacionario con
`ogr_core.fem.seepage` (`SeepageSolver`, `UnsaturatedSeepageSolver`) sobre un `ogr_core.fem.Mesh`
que construye con los triángulos de su propia malla. Su análisis tensional tiene **axisimetría**
(spec 002) y dos casos de verificación del agua la piden: VER-GW-15 (pozo en un acuífero confinado,
Thiem) y VER-GW-16 (acuífero libre).

**El solver del núcleo solo resuelve en deformación plana** (por metro fuera del plano):

| Dónde | Lo que hace hoy |
|---|---|
| `SeepageSolver.assemble` / `_element_matrix` | Ke = A (∇N)ᵀ K ∇N |
| `SeepageSolver.assemble`, infiltración | q L / 2 a cada nudo del lado |
| `SeepageSolver.flux_through_segment` | ∫ v·n ds |
| `UnsaturatedSeepageSolver`, `TransientSeepageSolver` | Heredan el montaje |

## Lo que se pide

**Una opción axisimétrica del solver** (por ejemplo `axisymmetric: bool = False` en el
constructor; el nombre y la forma los decide OGR-Core), con **r = x** (el eje, x = 0) y **todo por
radián**, sin cambiar un bit con la opción desactivada (Slip2D no la usa):

1. **La conductividad de un T3**: Ke = r̄ A (∇N)ᵀ K ∇N, con r̄ la x del centroide. Es exacta: ∇N es
   constante en el T3 y ∫ r dA = r̄ A.
2. **La infiltración de un lado** de nudos a y b, de longitud L: ∫ Nᵢ q r ds, es decir
   q L (2 rₐ + r_b) / 6 al nudo a y q L (rₐ + 2 r_b) / 6 al nudo b.
3. **El caudal nodal** (`NODAL_FLOW`): por radián, como lo da quien llama.
4. **Las reacciones** de los nudos de altura fija: por radián (salen así del montaje).
5. **La velocidad y el gradiente** por elemento: los de siempre (no dependen de r).
6. **`flux_through_segment`**: ∫ (v·n) r ds, por radián.
7. **El no saturado** (Picard, cara de rezume, rescate): sin cambios; heredan el montaje.
8. **El transitorio** (`TransientSeepageSolver`): la matriz de masa también pesada con r, si os es
   fácil; FEM2D no lo necesita ahora (es de su spec 018).

## Cómo se comprobará en FEM2D

- **Thiem** (Darcy y continuidad en un cilindro): h(r) = H − Q/(2πkb) ln(re/r), en un acuífero
  confinado de espesor b con el caudal Q impuesto en la pared del pozo como infiltración, y el caudal
  de una sección vertical igual a Q/(2π) por radián. Es el caso 039 de FEM2D (VER-GW-15: rw = 0.15,
  re = 40, b = 5 m, H = 16 m, Q = 0.125 m³/s, k = 0.002 m/s).
- **El campo uniforme**: h lineal en y con flujo vertical, exacto también en axisimetría.
- **La regla 7** de FEM2D: la opción mueve el número.

Para los tests del núcleo, si os sirven: el campo h = A + B ln r es exacto para el problema continuo;
con T3, el error de la malla se va con h². Se fija la etiqueta nueva en FEM2D en un commit propio, y
la fila de FEM2D en `docs/consumidores.md` la corrige OGR-Core.

## Hallazgo (2026-12-08, T7): las líneas de corriente dependen de la escala de la velocidad

Encontrado al trazar las líneas de flujo de FEM2D con `ogr_core.fem.streamlines.trace_streamline`
(regla 6: se reporta antes de tocar nada; en el núcleo no se toca nada desde FEM2D).

- **Lo que pasa**: en un campo uniforme (el flujo 1D confinado de un rectángulo de 10 × 4 m, h de 8 a
  5 m, k = 1e-5 m/s: v = (3e-6, 0) m/s en todos los triángulos), la línea que sale de (1, 2) se aparta
  de y = 2 hasta **1.38 m**. Con las mismas velocidades multiplicadas por 1e6, o con v = (3, 0), sale
  recta (4e-14 m y 0).
- **La causa, vista en el código**: `_trace_one_way` pasa a `_exit` `eps = 1e-12 * size`, una
  longitud, y `_exit` lo compara con el parámetro `t` del rayo `point + t v`, que es un tiempo. Con
  |v| ≈ 1e-6 m/s, la salida por el lado de entrada (a una distancia de redondeo, ~1e-16 m) da
  t ≈ 1e-10 > eps, y el trazador sale por donde entró. Con |v| ≈ 1 las dos magnitudes coinciden.
- **Lo que afecta**: cualquier campo con velocidades de suelos reales (Slip2D también lo usa).
- **Lo que hace FEM2D mientras tanto**: pasa al trazador las velocidades divididas por la mayor (las
  líneas de flujo son las mismas para el campo por cualquier constante), dicho en
  `results/flow.py` (`FlowView._directions`). Si el núcleo lo corrige, se quita.
- **Cómo se comprobaría**: la línea de un campo uniforme de 3e-6 m/s, recta a redondeo.
