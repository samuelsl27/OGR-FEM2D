# Spec 046 — HS-Small, y después Hardening Soil en Rust

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. Es la spec 046 del plan de cierre
> (`spec/plan-de-cierre.md`, §1). Recoge 3 entradas de `spec/pendientes.md`:
> - [026-01](../../pendientes.md#p-026-01), HS-Small (la ley de pequeñas deformaciones de Benz 2007);
> - [026-05](../../pendientes.md#p-026-05), Hardening Soil en Rust, su lentitud y el túnel con c = 10 kPa que no
>   converge;
> - [026-06](../../pendientes.md#p-026-06), la comparación con los internos de Benz (caso 068, F).
>
> Ningún REP de la reproducción de los ejemplos del programa de referencia es de esta spec.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: solo lo caducado (las versiones y «Lo que
> hay hoy», a revisar al abrir). La reproducción terminada no trae dato nuevo para esta spec.
>
> **Las decisiones de fondo**, para revisar primero: **D2** (qué HS-Small: el de Mohr-Coulomb, sin
> Matsuoka-Nakai), **D3** (la dilatancia de Benz o la de la 026), **D4** (una ley nueva, tipo 11), **D8** (la
> comparación F como validación, escrita antes de medir) y **D11** (el paso complejo en Rust).

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Este apartado es de la v0.0.178. Entre medias
solo han entrado la v0.0.180 (Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (el núcleo pasa a
`ogr-core` v0.2.36, el mismo que fija OGR Slip2D); nada de aquí depende del núcleo. Se vuelve a mirar al abrir.

- **Hardening Soil** (spec 026): `engine/reference/hardening_soil.py` (752 líneas), tipo 10, clase
  `HardeningSoil`, solo en la referencia (`interface.PYTHON_ONLY`).
  - Su fila ocupa 1 + 14 columnas (E_ur^ref, ν_ur, m, p_ref, c, φ, ψ, R_f, σ_t, E_i^ref, α, K_s/K_c, OCR,
    s_min) y la viscosidad la 16.ª: **la tabla de 16 columnas está llena**. HS-Small necesita dos parámetros
    más (G_0^ref y γ_0.7): **no cabe sin la tabla ancha de la 045** (D2 de la 045).
  - Su estado: `n_state = 3` (la marca, γ^p, p_p).
  - Integra con un Euler implícito en principales y un Newton cuyo jacobiano sale del **paso complejo**
    (`_Step`, el residuo escrito para números complejos). Es lo que lo hace lento (026-05).
  - La calibración de los tres internos (E_i^ref, α, K_s/K_c), `engine/hardening_soil_calibration.py`
    (`calibrate`, `e50`, `oedometer`): 20 a 80 s por material (CHANGELOG_v0.0.110).
- **El túnel de prueba** con c = 10 kPa (φ = 35°, 300 kPa, sin sostenimiento, α = 1) no converge en 4
  escalones: la búsqueda lineal se agota en el 11; con 10 escalones o con c = 50 kPa, sí. Cálculo de 12 a 75 s
  en Python (CHANGELOG_v0.0.111). Queda anotado como límite cerca del vértice (corte a tracción en 0), que es lo
  que corrige la 038 en Mohr-Coulomb.
- **El caso 068** cumple sus partes A a E (identidades y soluciones cerradas). La F y la G son comparaciones sin
  tolerancia (026, D18). La F, en `spec/completed/026-…/comprobaciones/internos_benz.txt`:
  - con los internos de Benz, la ley devuelve E_50, E_oed y K_0^nc de su ap. D a menos del 0.5 % en las tres
    arenas (D.1 densa y suelta, D.3), y del 4 al 35 % en los demás;
  - nuestra calibración da su E_i^ref con un 75 % de más en los dos Keuper y no halla los internos de la
    caliza.
  - **Hallazgo**: 026-06 lo atribuye a «los suelos con cohesión», pero **la arcilla de la Tabla D.1 tiene
    c = 0** y se desvía un 7 %. La diferencia no es la cohesión.
- **HS-Small no existe** en ninguna parte del código. Tampoco la historia de deformaciones por punto.
- **Lo que niega Hardening Soil hoy** (026, cerrado en 026-04): el SSR de un material marcado, el acoplamiento
  de la 019, las variaciones con la profundidad y los valores por punto; en el probabilístico, los internos
  calibrados (027, D3).

### Las fuentes

- **Benz (2007)**, tesis, en `Bibliografia/10_Suelos_endurecimiento/` (página = PDF − 15). **Leído para este
  borrador**:
  - §6.1.1, págs. 59–62: la historia de deformaciones desviadoras H_kl, su vuelta en cada dirección principal
    (6.1)–(6.6) y la medida escalar γ_Hist (6.7);
  - §6.1.2, págs. 62–63: el módulo de Hardin y Drnevich modificado, secante (6.8) y tangente (6.9); la
    integración sobre el incremento (6.10), con el coeficiente 0.385; K de G con ν constante (6.11);
  - §6.1.3, págs. 63–65: las reglas de Masing; γ_0.7 doble en descarga y recarga; la rigidez mínima G_min y
    el multiplicador G_m (6.12)–(6.13);
  - §7.3.1, págs. 83–85: G_0 con σ3 (7.28); el corte inferior en G_ur y su γ_c (7.29)–(7.31); la rigidez
    (7.32); **el endurecimiento reescrito (7.33) con h_i (7.34)**;
  - §7.3.2, págs. 85–86: la dilatancia movilizada: Rowe con corte en 0 (7.35) y la de HS-Small, de Li y
    Dafalias simplificada, (7.38)–(7.40), solo para la contracción;
  - ap. D, págs. 179–180: las Tablas D.1 y D.2 se titulan «HS-Small parameters» y dan **E_0^ref y γ_0.7** de
    cada material, además de los de Hardening Soil y los tres internos.
- **Por leer en T1**: el Box 6.1 (la forma incremental); el ap. A (el código del modelo de la historia, págs.
  167–172: se lee como descripción, no se copia); §7.3.3–7.3.4 (Matsuoka-Nakai, solo «HS-Small(MN)»); §7.4
  (la integración, ya leída para la 026, con lo que cambie); §3.3.3 (de dónde sale a = 0.385); cap. 8.1 (los
  ensayos de elemento).
- **No está**: Hardin y Drnevich (1972), citado por Benz [52]. No hace falta si se toma la forma de Benz (6.8).

### Decisiones

**Alcance y forma**

- **D1. Dos tramos, en este orden**: primero **HS-Small en la referencia** (026-01, 026-06), después
  **Hardening Soil y HS-Small en Rust** (026-05), que necesita la tabla de la 045.
- **D2. El HS-Small de Mohr-Coulomb**: la ley de la 026 con el modelo de la historia (cap. 6 y §7.3.1) y el
  endurecimiento de (7.33)–(7.34). **Sin Matsuoka-Nakai** (§7.3.3–7.3.4, «HS-Small(MN) only»): cambiaría la
  rotura y la integración de la 026.
  - *Alternativa*: también la de Matsuoka-Nakai, como opción. Es otra superficie de rotura, con su propia
    integración y sus esquinas.
- **D3. La dilatancia**: la de Benz para HS-Small, (7.39)–(7.40) en la contracción y Rowe (7.35) en la
  dilatación, como dice §7.3.2.
  - *Alternativa*: la de la 026 tal cual (Rowe con corte en 0). Es menos trabajo, pero no sería el HS-Small de
    las tablas del ap. D.
  - **Pide leer el ap. B en T1**: si el código de Benz usa (7.39), D3 es la que hay que tomar para D8.
- **D4. Una ley nueva, `hs_small`, tipo 11**, que reusa el código de Hardening Soil. El caso 068 y los modelos
  con Hardening Soil no cambian.
  - Los parámetros nuevos: **E_0^ref** (como el ap. D; G_0^ref = E_0^ref / (2 (1 + ν_ur)), 7.27) y **γ_0.7**.
  - El estado: el de Hardening Soil más la historia H (4 componentes en deformación plana y en axisimetría) y
    G_m. Su número exacto sale del ap. A (T1).
  - *Alternativa*: una opción de la ley de Hardening Soil. Mezcla dos leyes en una y obliga a repasar todo el
    068.
- **D5. La calibración** de los tres internos se hace con la propia HS-Small (la misma de la 026, D7, con
  `e50` y `oedometer` sobre la ley nueva). Si con HS-Small no halla una solución, lo dice, como hoy.

**Lo que se ve**

- **D6. La ventana y el modelo**: la ley «HS-Small» en el diálogo de materiales, con E_0^ref y γ_0.7 y sus
  explicaciones (reglas 2 y 3); el archivo del modelo sube de versión; el informe. **Regla 12**: a = 0.385,
  γ_0.7 doble en recarga y el corte en G_ur se dicen con el resultado.
- **D7. Los resultados**: γ_Hist y G / G_0 en cada punto, como magnitudes nuevas, solo con HS-Small.

**La validación**

- **D8. Un caso propio** (número al abrirla), escrito antes de medir:
  - **(A) la curva de la historia en un punto**: un corte simple monótono desde un estado virgen, dentro del
    rango elástico de la ley, con el módulo secante de (6.8) y el tangente de (6.9). Identidad con la fuente.
  - **(B) la vuelta**: tras invertir el corte, la recarga con γ_0.7 doble (§6.1.3, segunda regla de Masing).
  - **(C) el corte**: a partir de γ_c (7.31), el módulo tangente es G_ur.
  - **(D) los internos de Benz** (ap. D, Tablas D.1 a D.3): con sus parámetros de HS-Small, la ley da sus
    E_50, E_oed y K_0^nc, **con una tolerancia fijada antes de medir** (la de las arenas en la 026, 0.5 %).
    Esto convierte la comparación F del 068 en validación, si cumple.
  - Si (D) no cumple, no se toca nada para que cumpla: se para y se reporta (regla 6), y queda como comparación.
- **D9. Los ensayos de elemento del cap. 8.1**: comparación, leída en sus figuras, sin tolerancia.

**Rust**

- **D10. Hardening Soil y HS-Small a `rust/`**, con la tabla de 24 columnas de la 045, cuando la 045 esté
  cerrada. Identidad con la referencia a 1e-10 (ADR-0001), como en la 045.
- **D11. El jacobiano en Rust**: un tipo complejo propio y mínimo (las operaciones que usa el residuo), para
  repetir el paso complejo de la referencia.
  - *Alternativa A*: el crate `num-complex` (MIT/Apache-2.0). Es una dependencia nueva y pide el OK.
  - *Alternativa B*: el jacobiano analítico, por deducir. Cambiaría el redondeo y quizá la identidad.
- **D12. El túnel de c = 10 kPa** (026-05) se repite con la 038 hecha y con Rust. Si sigue sin converger en 4
  escalones, se dice por qué se para (el escalón, la región, el punto) y queda anotado; no se cambia la ley.
- **D13. Dónde se hace**: la parte de Python, en `main`; la de Rust, como decida la 045 (D9).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Las versiones, una por parte de
    `tasks.md` (A a D), siguen la regla nueva: **se numeran al abrir la spec, a partir de la que tenga `main` ese
    día** (hoy, v0.0.182): A la v0.0.N, B la v0.0.N+1, C la v0.0.N+2 y D la v0.0.N+3.
- **D14. Lo que no se toca**: OGR-Core, OGR-GUI y OGR Slip2D.

## Contexto y objetivo

Hardening Soil toma una sola rigidez de descarga y recarga. En una excavación o un túnel eso da asientos y
levantamientos demasiado anchos, porque el suelo es mucho más rígido a deformaciones pequeñas. HS-Small (Benz
2007) añade esa rigidez con dos parámetros más, G_0 y γ_0.7. Además, las tablas de Benz con las que la 026
comparó sus internos son de HS-Small: sin él, esa comparación no se puede cerrar. Después, Hardening Soil y
HS-Small pasan a Rust, porque hoy son lo más lento del motor.

## Usuarios / actores

El ingeniero de excavaciones y túneles en suelos; quien calibra un suelo con los datos de Benz; quien mantiene
el motor.

## Historias de usuario

- H1: Como ingeniero quiero la rigidez a deformaciones pequeñas en un suelo de Hardening Soil, con E_0^ref y
  γ_0.7, para que la cubeta de asientos tenga su anchura.
- H2: Como ingeniero quiero ver γ_Hist y G / G_0 en cada punto.
- H3: Como ingeniero quiero que un modelo con Hardening Soil se calcule en Rust.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA ofrece la ley HS-Small (D2, D4), con E_0^ref y γ_0.7 además de los de Hardening Soil.
- RF-2: MIENTRAS la deformación de un punto de HS-Small esté por debajo de γ_c, EL SISTEMA usa el módulo de
  (7.32) con su historia; por encima, G_ur.
- RF-3: CUANDO un punto invierte la dirección de su deformación, EL SISTEMA rehace su historia en esa dirección
  (6.4)–(6.6) y usa γ_0.7 doble en la recarga.
- RF-4: EL SISTEMA endurece HS-Small con (7.33)–(7.34).
- RF-5: EL SISTEMA calibra los internos de HS-Small como los de Hardening Soil (D5).
- RF-6: EL SISTEMA dice con el resultado a = 0.385, el γ_0.7 de recarga y el corte en G_ur (D6, regla 12).
- RF-7: EL SISTEMA integra Hardening Soil y HS-Small en Rust con el mismo resultado que la referencia (D10).

## Validación numérica

- **Regla 8, la ley en un punto contra su fuente**: las partes (A), (B) y (C) de D8, con las ecuaciones de
  Benz (6.8)–(6.10) y (7.31). Son identidades: la tolerancia, la de la integración (10⁻⁹, como el 068).
- **La fuente publicada**: (D) de D8, los E_50, E_oed y K_0^nc del ap. D con los parámetros de HS-Small. Es la
  única referencia externa nueva y no es una solución cerrada: la tolerancia se escribe antes de medir.
- **Rust**: identidad con la referencia (ADR-0001) y el 068 con Rust, en su malla y su tolerancia.
- Los ensayos de elemento del cap. 8.1 y la G de Hostun del 068: comparaciones, no validación.

## Requisitos no funcionales

- La calibración y el túnel de prueba, medidos con Rust antes y después (la cifra, al changelog).
- El archivo del modelo lee las versiones de antes.

## Casos límite

- γ_Hist = 0 (estado virgen): G = G_0.
- Una deformación puramente volumétrica: la historia no cambia (§6.1.1, solo la parte desviadora).
- γ_0.7 ≤ 0, o E_0^ref < E_ur^ref: lo que diga Benz (§7.3.1); si no lo dice, se niega con su porqué (T1).
- σ3 + c cot φ ≤ 0 en (7.28): el mismo trato que hoy en E_ur de Hardening Soil.
- La axisimetría: la historia con sus cuatro componentes.

## Fuera de alcance

- Matsuoka-Nakai (D2).
- HS-Small en el dinámico como amortiguamiento histerético: ver «Dudas abiertas».
- El SSR, el acoplamiento de la 019, las variaciones y los valores por punto con HS-Small: se niegan, como con
  Hardening Soil (026-04, cerrada).
- Los internos calibrados en el probabilístico: se niegan, como con Hardening Soil (027, D3).

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] El caso nuevo dentro de tolerancia, o su parte (D) reportada como comparación
- [ ] El 068 con Rust dentro de su tolerancia
- [ ] Todo texto nuevo con traducción española; toda acción nueva en un menú
- [ ] Las 3 entradas, marcadas en `spec/pendientes.md`; lo que quede, anotado
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D3: ¿la dilatancia de Benz para HS-Small o la de la 026? Depende de lo que diga el ap. B
  (T1).
- [NECESITA ACLARACIÓN] D11: ¿tipo complejo propio, `num-complex` o jacobiano analítico?
- [NECESITA ACLARACIÓN] **028-03 (cerrada «sin fuente»)**: el amortiguamiento histerético se cerró por falta de
  una fuente de las reglas de Masing. Benz (2007, §6.1.3) las describe, y HS-Small daría ese amortiguamiento en
  una fase dinámica. ¿Se deja fuera, o se anota una entrada nueva para después de esta spec?
- [NECESITA ACLARACIÓN] Si HS-Small no explica la F del 068 (las arenas ya cumplen sin él, y la arcilla de c = 0
  no), ¿se cierra la F como comparación con ese hallazgo?
