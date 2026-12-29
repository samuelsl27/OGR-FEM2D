# Plan — Spec 043, validación y banco

> **Borrador del 2026-12-17**, con D1–D29 de `spec.md`, **sin el OK de la propietaria**. El qué y el porqué, en la
> spec; aquí, el cómo: las referencias, los módulos, el orden y los riesgos. Si T0 cambia una decisión, este plan se
> rehace antes de programar.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: D30 y D31 de `spec.md`, las versiones
> numeradas al abrir (D28), la máquina libre sin el lote (N14) y la 052 en el orden.

TG es Timoshenko y Goodier (2.ª ed., escaneada); SE80, Schwartz y Einstein (1980; página = PDF − 16); dSN, de Souza
Neto, Perić y Owen (2008). Convenio del motor: tracción positiva (regla 10).

## Las referencias

### La cavidad esférica en medio infinito (D14)

La esfera hueca de Lamé (TG §121, ecs. 197–198, págs. 358–359), la fuente del 003, con radio interior a y exterior
b. Con b → ∞ queda el medio infinito. **Las expresiones, por leer en T1 en la página** (no se han copiado aquí), con
el signo y el convenio del 003, antes de escribir el caso.

El desvío del contorno finito sale de la misma solución con b finito y el contorno fijo del 003. T1 lo escribe en
`comprobaciones/esfera_lejana.py`, y con él elige b para que ese desvío sea, en R = 5 m, menor que una décima parte
de la tolerancia. La entrada mide el 1.3 % en u_R hacia R = 4.9 m con b = 21 m: el script tiene que reproducirlo antes
de usarse (regla 1).

### El momento del 025 (D13)

SE80, ec. (A.24b), **por leer en T1**: la entrada dice que usaría la curvatura (u″ + u)/R² sin la parte de la
extensión del anillo. El script toma los desplazamientos normales de los nudos del revestimiento del 025, deriva u″
en θ por diferencias centradas, y compara el M resultante con el de la fuente. No toca el caso.

### Los cuadriláteros (D18)

Cada caso nuevo es el de T6 del que sale, con malla mapeada (spec 021) y su propia referencia:

| Par que abre | Caso de partida | Referencia |
|---|---|---|
| Mohr-Coulomb, Q4, axisimetría | 010, 060 (Cox) | Cox, Eason y Hopkins (1961), por dSN §8.4.4 |
| Drucker-Prager, Q4 y Q8, deformación plana | 009, 059 (Prandtl c–φ) | Prandtl (1921), por Davis y Selvadurai (2002) |
| Hoek-Brown, Q4 y Q8 | 012 (hueco frágil) | Hoek y Brown (1980); Park y Kim (2006) |
| Curva potencial, Q8 | 055 (Baker) | Baker (2003), solo si cabe en el banco |

Después, **025-07**: la roca diaclasada con matriz de Hoek-Brown en Q8, con la identidad del punto y la probeta de
la 025 (D16).

### Cam-Clay con Q4 (D20)

La identidad del banco de la 023 (D16): el punto y la probeta de un elemento, con la misma trayectoria, dan lo
mismo. Con Q4, como con Q8.

### Las comparaciones (D15, D16, D24, D25, D27)

Sin fórmula nueva. Cada una con su criterio escrito antes de medir y con `"tipo_referencia": "comparacion"`.

## Los módulos

| Parte | Archivos |
|---|---|
| A | `validacion/casos/037-…/caso.md` y `esperado.json` (solo el nombre, D9), el test que lee su clave, un test nuevo de nombres comerciales, `validacion/registro.py` y `validacion/paginas.py` (el veredicto de D10), `gui/i18n/` si el veredicto sale en la ventana, `validacion/README.md` (D11), `spec/features/043-…/comprobaciones/` (D13), `reparto-fichas.md` |
| B | `validacion/casos/0NN-…` nuevos (D14, D15, D16 y DYN-03), sus tests con `@registro.caso`, `comprobaciones/` |
| C | `engine/model.py` (`VALIDATED`), los casos nuevos de D18 y D20, sus tests, `docs/motor/leyes.md` |
| D | `validacion/banco.py` (solo correrlo), `esperado.json` del 047 (el estudio, D24), `comprobaciones/` (D22, D23, D25, D26) |
| E | `tests/test_validation_cases_v001.py` (`PENDING`), el caso 037 (D27) |
| Cierre | `spec/pendientes.md` (las 21 entradas y el §«Fichas»), `docs/changelog/` |

Lo de la parte D se mide con scripts en `comprobaciones/` y sus salidas `.txt`, como hicieron la 018 y la 022. Nada
de eso entra en la suite si tarda minutos.

## El orden

1. **T0 y T1**: el OK y las lecturas (A.24b de SE80, Kersten, Potts y Zdravković, las fichas R, C y F, y el
   «Tipo de referencia» de EJ-UNS-01).
2. **A**: no necesita la máquina.
3. **B y C**: los casos nuevos, cada uno con su estudio de malla.
4. **D**: con la máquina libre. Primero el banco (D21), que da la línea de base de la versión; después los estudios.
5. **E**: con la 038 cerrada.

*Completado con la reproducción terminada (2026-12-29, sin aprobar)*:
- **Versiones**: v0.0.N para la A, y una más por parte hasta la v0.0.N+4 de la E, con N la siguiente a la que tenga
  `main` el día que se abra (el 2026-12-29, `main` está en la v0.0.182) (D28).
- **La 052 se abre antes de cerrar la 043** (D31). Puede ir en paralelo con la A, la B y la C, porque no toca el
  motor; su conclusión sobre las fichas en duda tiene que estar antes de la E, que es donde se cierran.
- **El lote de la reproducción ya no corre** (N14): la máquina libre de la D y la E es solo sin otra suite ni el banco.
- **D30 en cada comparación**: antes de usar una fase de un modelo del programa de referencia, se mira que no esté en
  la columna `fases_sin_calcular` de `_inventario/avisos_convergencia.csv`.

## Riesgos

- **D3 decide el tamaño de la spec.** Si las 51 R pasan a C con sus fuentes, son decenas de casos de taludes, cada
  uno de minutos. En ese caso, la sesión propone partir: el reparto aquí y los casos en una spec nueva.
- **La A.24b puede no explicar el −12.6 %.** Entonces se dice así y M sigue informativo; el caso no se toca.
- **Un caso nuevo de cuadriláteros puede no cumplir** (D18). Se reporta antes de tocar nada (regla 6), y el par sigue
  cerrado.
- **Las zapatas 063 y 064 pueden no cumplir con ninguna malla.** Es el resultado que ya se aceptó: quedan como
  hallazgo (D23).
- **El banco puede encontrar un caso que ya no cumple**, por algo de las versiones 0.0.150 a 0.0.178 que nadie
  midió. Si pasa, se para y se reporta: es un fallo del código o de la referencia, no del caso.
- *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **la 052 puede cambiar el reparto.** Si
  concluye que un SRF en duda tiene una causa en el programa de referencia, su ficha sigue con D3 contra el valor
  publicado; si la causa está en el valor publicado o en un fallo de FEM2D, la ficha cambia de código, y un fallo
  del motor va a la 038.
- **Kersten (1949) es un escaneado con OCR**: las tablas pueden no leerse bien. Se leen como imagen, con
  `_leer_pdf.py imagenes`.
