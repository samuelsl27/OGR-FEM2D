# Plan — Spec 030, la deformación térmica en el análisis tensional

> **Escrito el 2026-12-15** con D1–D22 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo:
> las fórmulas con su fuente o su deducción, los módulos y el orden.

ZT es Zienkiewicz y Taylor (2000, vol. 1); JCZ, Jaeger, Cook y Zimmerman (2007); T&G, Timoshenko y
Goodier, *Theory of Elasticity* (2.ª ed.); dSN, de Souza Neto, Perić y Owen (2008).

## Formulación

### La deformación inicial (ZT 2.5, 4.26, 4.28, 5.8; JCZ 7.125)

La ley con deformación inicial: **σ = D(ε − ε₀) + σ₀** (ZT 2.5). La térmica, isótropa, sin cortante
(ZT 4.26 y 5.8; JCZ 7.125 con el signo de tracción positiva):

    ε₀ = αΔT · m,   m = (1, 1, 1, 0)   en (xx, yy, zz, xy) y en (r, z, θ, rz)

En **deformación plana**, ε_zz = 0 total: la tercera componente de m hace aparecer σ_zz
(ZT §4.2.4: «In plane strain the z stress perpendicular to the xy plane will develop due to the thermal
expansion»). Eliminando σ_zz con la ley elástica sale la deformación inicial equivalente en el plano,
(1 + ν)αΔT(1, 1, 0) (ZT 4.28; T&G (b): «(1 + ν)α for α»): **no se usa así**, porque solo vale en
elasticidad; se usa la de cuatro componentes, que es la misma en elasticidad y sirve con las leyes
plásticas.

### En incrementos: el desplazamiento del predictor (D3)

`solve_stage` lleva una fase en incrementos de la fracción de carga λ (Box 4.2 de dSN), y en cada
iteración pide a la variante la tensión de cada punto desde la del comienzo del incremento, σₙ, con el
incremento de deformación Δε = BΔu. Con deformación inicial, el incremento de la fase, Δε₀ (de la
fase entera), se reparte como la carga: en el incremento de λₙ a λₙ₊₁, Δλ·Δε₀ con Δλ = λₙ₊₁ − λₙ. El
predictor elástico de toda ley de elasticidad lineal (dSN, Box 4.2 y §7.2.3) es

    σ_prueba = σₙ + D(Δε − Δλ Δε₀) = (σₙ − Δλ·D Δε₀) + D Δε

y la vuelta a la superficie depende solo de σ_prueba y del estado del comienzo del paso. **Se le da a
la variante σₙ − Δλ·S, con S = D Δε₀** (4 componentes, por punto, una vez por fase) y el Δε de siempre:
el resultado es el mismo que con la deformación inicial, **también la componente fuera del plano**, que
la deformación de tres componentes no lleva. Nada cambia en las variantes (Rust incluido).

**La condición se comprueba ley a ley** (D4, RF-8): para dos pares (σ_a, Δε_a) y (σ_b, Δε_b) con la
misma σ + DΔε (σ_b = σ_a + D(Δε_a − Δε_b), en cuatro componentes), la ley da la misma tensión, el
mismo estado y el mismo modo. Cumplen las de elasticidad lineal y predictor; no cumplen Duncan-Chang,
Cam-Clay ni Hardening Soil (su D depende de la tensión), que se niegan.

**D de cada ley**, 4 × 4 en el orden de la tensión: E y ν de la fila (isótropa: λ + 2G en la
diagonal normal, λ fuera, G en el cortante; S = 3KαΔT·m con 3K = E/(1 − 2ν)); la anisótropa, la
inversa de su flexibilidad 4 × 4 en ejes globales (`Anisotropic.compliance`). La roca diaclasada, la de
su matriz (E y ν de su fila).

**El residuo y la escala.** Al desplazar σₙ, las fuerzas internas de la variante cambian en −Δλ·f_S, con
f_S = ∫BᵀS dV (lineal en S: la misma rutina de las fuerzas internas); es la «fuerza de la deformación
inicial» de ZT (2.13b) con el signo de llevarla al residuo. Por eso:

- la **escala del residuo** de la fase incluye f_S (como la carga y la fuerza de los desplazamientos
  impuestos): una fase cuya única carga es la térmica no es «sin carga» (`NoLoadError`);
- la **iteración 0** de cada incremento actualiza con Δu = 0 desde la tensión desplazada (como cuando
  hay desplazamientos impuestos), para que su residuo ya vea la carga térmica.

Con incrementos cortados o automáticos, cada incremento toma su Δλ: el final elástico no depende de
cómo se reparta (identidad de la suite).

### Las vigas (D9)

La sección se integra con la deformación axial del paso, Δε, la curvatura y el cortante
(`beam.update`). En cada componente i, la tira de un metro en deformación plana (E′ = E/(1 − ν²), 013,
D5) con la deformación fuera del plano impedida: su deformación térmica equivalente a lo largo es
(1 + ν_i)αΔT (ZT 4.28 con la tira en el papel del plano). **La componente i integra con
Δε − Δλ(1 + ν_i)Δε₀ᵥ**, con Δε₀ᵥ = αΔT de la viga en el punto, igual en todo el canto. La viga
coaccionada: N = −E′A(1 + ν)αΔT; la libre, alargamiento (1 + ν)αΔT.

### La temperatura de un punto y los totales (D6–D8)

En la traducción (modelo → motor), por fase k y por punto g de un elemento e: T_g = Σ N_a(ξ_g) T_a (las
funciones de forma del elemento en el punto de su regla; T_a, la del nudo al final de la fase, de la
029). **El total** de la fase k:

    ε_g(1) = 0
    ε_g(k) = ε_g(k − 1) + α_{e,k} (T_g(k) − T_g(k − 1))   si e es activo en k − 1 y en k
    ε_g(k) = 0                                             si e entra en k (o no es activo en k)

El motor, en la fase k: Δε₀_g = ε_g(k) − ε_g(k − 1) si el elemento era activo en k − 1, y ε_g(k) (= 0)
si no. Las vigas, igual con sus puntos y su instalación (`beams_active`). Las temperaturas de los nudos
propios de un revestimiento (NaN en la 029), las del nudo de la malla con su misma posición.

### Lo que se deduce para los tests y los casos

- **Bloque coaccionado** (todo ε = 0): σ = −D ε₀ = −3KαΔT·m = −EαΔT/(1 − 2ν)·m (JCZ 7.128).
- **Columna libre en deformación plana** (σ_xx = σ_yy = 0, ε_zz = 0): con la ley de JCZ (7.125),
  ε_zz = 0 = (σ_zz − ν(σ_xx + σ_yy))/E + αΔT ⇒ σ_zz = −EαΔT, y ε_xx = ε_yy = −νσ_zz/E + αΔT =
  (1 + ν)αΔT. En axisimetría libre, ε = αΔT·m y σ = 0.
- **Vértice de Mohr-Coulomb**: un bloque coaccionado que se enfría (ΔT < 0) recibe una tensión de prueba
  hidrostática de tracción 3K|α ΔT|; más allá de c cot φ vuelve al vértice, σ = c cot φ·m (dSN §8.2:
  la vuelta al vértice); el de Hoek-Brown, s σ_ci/m_b (el vértice de la ley de la 008).
- **El cilindro hueco** (T&G §135): la deducción de C₁ y C₂ y su comprobación contra (247), el equilibrio
  y la ley (239), en `comprobaciones/cilindro_hueco.py`: a 10⁻¹³.

## Módulos

| Archivo | Qué cambia | RF |
|---|---|---|
| `engine/reference/thermal_strain.py` | **nuevo**: D 4 × 4 de cada ley, S = D Δε₀ por punto, las leyes negadas y su porqué, la viga (1 + ν) | RF-1, RF-3, RF-4, RF-7, RF-8 |
| `engine/reference/solver.py` | `solve_stage(..., thermal_strain=, beam_thermal_strain=)`: el desplazamiento de σₙ en cada incremento, la escala, la iteración 0; la negación con dinámica o acoplamiento | RF-1, RF-4, RF-7 |
| `engine/reference/beam.py` | `update(..., d_thermal=)` y `Beams.update(..., thermal=)` | RF-3 |
| `engine/model.py` | `Stage.thermal_strains` (un total por punto) y `Stage.beam_thermal_strains` (por viga y punto); `same_data` los compara | RF-7 |
| `engine/analysis.py` | el incremento de la fase (total menos el de la anterior), a `solve_stage`; el de las vigas activas | RF-2, RF-5, RF-7 |
| `model/model.py` | `ThermalProperty.expansion`, `LinerProperty.expansion` | RF-1, RF-3 |
| `model/thermal.py` | `strains(m, engine, heat)`: los totales de D8; las reglas de D4 y D11 | RF-2, RF-4 |
| `model/ogr_file.py`, `fingerprint.py` | versión 27 | — |
| `model/translate.py` | los valores que deciden (α, la referencia, la hipótesis, lo que no se dilata) | RF-6 |
| `results/calculate.py` | con α, el calor de todas las fases antes de las tensionales y el motor con sus totales | RF-1 |
| `results/thermal.py`, `store`, `quantities.py`, `queries.py` | la deformación térmica por punto y elemento | RF-6 |
| `api`/`mcp` | `expansion` en las operaciones de las propiedades | RF-9 |
| `gui/…` | el campo α en los dos diálogos; la magnitud en Interpretar | RF-9 |
| `docs/motor/termico.md` | la sección de la deformación térmica | — |

## Decisiones de diseño

- **Desplazar σₙ y no cambiar la variante.** La alternativa, dar a la variante Δε − Δλ Δε₀, no puede
  llevar la componente fuera del plano en deformación plana (la deformación cruza con tres
  componentes) y obligaría a tocar Rust. La fuerza equivalente de ZT (2.13b) sola solo vale en
  elasticidad (la tensión saldría sin −DΔε₀ y las leyes plásticas verían la tensión equivocada).
- **El calor de todas las fases primero**, cuando hay α: el acoplamiento es en un sentido (JCZ §7.8), y
  así el motor recibe un `EngineModel` completo y el SSR y el probabilístico no cambian. Sin α, el orden
  de antes (los mismos bits).
- **Totales**: regla 10; el incremento lo hace el motor, como con las cargas.

## Estrategia de pruebas

- **Motor** (`tests/test_thermal_strain_v0134.py`): el mismo predictor en cada ley admitida (en los
  modos elástico y plástico, con estado) y su fallo en Duncan-Chang; el bloque coaccionado y la columna
  libre (plano y axisimetría, T3, T6, Q4, Q8); el vértice de Mohr-Coulomb y de Hoek-Brown, en la
  referencia y en Rust; la viga coaccionada y la libre; los incrementos cortados y automáticos; la fase
  sin otra carga; la dinámica y la acoplada, negadas; sin deformación térmica, los mismos bits.
- **Modelo** (`tests/test_thermal_strain_model_v0135.py`): los totales de D8 (el elemento que entra, el
  α que cambia, la referencia de la fase 1); el anillo en deformación plana frente a (247) con la
  convergencia medida; el SSR que se mueve; el archivo 27 y la huella; la regla 7 de α en el sólido, la
  viga y el SSR; las negaciones; los valores que deciden.
- **Ventana** (`tests/test_gui_thermal_strain_v0136.py`): los campos, su traducción, la magnitud.
- **Casos** (`tests/test_cases_078_080_v0137.py`): 078 a 080 con sus tolerancias de antes de medir.

## Riesgos

- **Una ley que no cumple el mismo predictor y se cuela**: el test por ley lo detecta; las nuevas leyes
  futuras entran negadas hasta tener el suyo (la lista de admitidas es cerrada).
- **El residuo de una fase solo térmica con mucho peso**: la escala lleva f_S; si la tolerancia relativa
  queda dominada por el peso, se ve en la identidad de los incrementos cortados.
- **Q8 con 2 × 2 en una fila** (080): si hubiera modos espurios, la fase no se factoriza
  (`SingularTangentError`) y se dice; entonces el caso cambiaría de malla antes de medir.
