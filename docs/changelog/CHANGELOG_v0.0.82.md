# OGR FEM2D v0.0.82

**Spec 020, segunda vuelta: D1–D22 revisadas y los casos 054 y 056 explicados.** A petición de la
propietaria, cada decisión se contrastó con la documentación, la bibliografía y la red; la tabla de
veredictos está en `spec/completed/020-complementos-ssr/spec.md` («Segunda vuelta de D1–D22»). La
nueva referencia independiente es el equilibrio límite de OGR Slip2D 0.1.549 sobre los mismos
modelos. Los números completos están en `Referencias/Analisis_spec020/`, fuera del repositorio.

## Los casos

| Caso | Antes (v0.0.81) | Ahora | Por qué |
|---|---|---|---|
| **056**, SLP-70 | 1.5625 frente al árbitro 1.65: −5.3 % (hallazgo) | 1.5625 frente a 1.584: **−1.4 %** | El equilibrio límite del mismo modelo da 1.584 con la grieta llena, 1.669 seca y 1.688 sin grieta. El 1.65 del árbitro es el de la grieta seca. La comparación pasa al equilibrio límite del mismo modelo (D18) |
| **054**, SLP-46 | 0.789, 0.934, 1.057, 1.145, sin búsqueda lineal; colapsos falsos con ella y con H/20 | 0.789, 0.934, 1.059, 1.152, con la búsqueda lineal; H/20 al 0.25 % | El terraplén pasa de c = 0 a **c = 0.1 kPa** (2 psf), dicho en el caso |

## Lo encontrado

- **054: los colapsos falsos venían del terraplén de c = 0.** Es el fallo conocido del motor con
  Mohr-Coulomb y c = 0 en una superficie libre (spec 016). Los puntos quedan en el vértice del cono,
  sin rigidez, y pruebas por debajo del colapso fallan por una tangente singular o porque se agota
  la búsqueda lineal. Con 0.1 kPa ninguna prueba falla, F crece con cz y la malla converge.
- **054: la referencia está bien.** El equilibrio límite (Spencer) del mismo modelo en OGR Slip2D
  da 0.755, 0.903, 1.033 y 1.134, frente a los 0.75, 0.90, 1.03 y 1.13 de Duncan y Wright.
- **054 a sigue en el borde del 5 %.** Mide +4.95 a +5.5 % y es una diferencia de método: el SSR
  da la carga de colapso del continuo. El SSR del programa de referencia en la ficha da +4 %. La
  propietaria **lo aceptó el 2026-12-12**: la variante lleva el campo «aceptado» (fecha, motivo y
  error máximo, 5.5 %), y pasa hasta ese error, no más. La tolerancia del caso sigue en el 5 %, y el
  banco dice la aceptación con el resultado. RS2 no hace falta.
- **056: el agua de la grieta como presión intersticial reproduce el empuje del equilibrio
  límite** (D3 confirmada). Seca, el SSR da 1.645, frente a 1.650 y 1.669 del equilibrio límite.
- **056: la franja bajo el pie** baja F un 2 % más que la franja solo tras la coronación (1.566
  frente a 1.598 con h = 1.0), porque debilita el lado pasivo. La ayuda del diálogo del agua de la
  grieta lo dice ahora (D2).
- **D12**: con E cerca de 0 en la superficie, la malla no converge. La ayuda del diálogo de las
  variaciones lo dice ahora.
- **D6**: el resultado pseudoestático por elementos finitos depende de la extensión del dominio
  (Kontoe, Pelecanos y Potts, 2013). Un caso nuevo con sismo mide su dominio.
- **D8**: el SSR con envolventes potenciales usa en la literatura la tangente de Mohr-Coulomb (Fu y
  Liao, 2010). Aquí la superficie es la envolvente exacta, con el gradiente de esa tangente.

## Cambios

- `validacion/casos/056-…/esperado.json` y `caso.md`: valor esperado 1.584, la comparación
  `F_slip2d` y el árbitro anotado.
- `validacion/casos/054-…/esperado.json` y `caso.md`: `c_kPa` 0.1 con su motivo, búsqueda lineal,
  lo medido, `F_slip2d` y la aceptación de la variante a (sin hallazgo). `tests/_cases_020.py` lee
  `c_kPa`.
- `validacion/banco.py`: una variante con «aceptado» pasa hasta su `error_maximo`; test nuevo en
  `test_bench_v0020` (la aceptación mueve el veredicto, y no más allá de su error).
- Los modelos de 054 (a a d) y de 056, reescritos.
- `gui/dialogs/complements.py`: las notas de D2 y D12, con su traducción.
