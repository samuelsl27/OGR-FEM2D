# Plan — Spec 042, juntas, XFEM, leyes y modelo

> **Reescrito el 2027-01-02** sobre la v0.0.212, con las decisiones de «Revisión del 2027-01-02» de `spec.md`. El qué
> y el porqué, en la spec; aquí, el cómo: las fórmulas con su fuente, los módulos, el orden y los riesgos.

JCZ es Jaeger, Cook y Zimmerman (2007); P&Z, Potts y Zdravković (1999); D80, Duncan et al. (1980); HM14, Hoek y Martin
(2014); dB17, de Borst (2017); Z&T, Zienkiewicz y Taylor (2000). Convenio del motor: tracción positiva (regla 10).

## Formulación

### A. El defecto «laterales y base» (D2) y la nota del SSR (D3)

Con los vértices del externo y la tolerancia geométrica de la malla (`ARC_TOL` por el tamaño del modelo):

    lateral:    tramo recto con xa = xb ∈ {xmin, xmax}     → fijo en x
    base:       tramo recto con ya = yb = ymin             → fijo en x e y
    superficie: el resto                                    → libre

Griffiths y Lane (1999), pág. 391, usan ese contorno. La regla vive en `model/terrain.py` y la usan `conditions.py`,
el lienzo, la apertura de un `.ogr` (que sigue poniendo sus laterales en x e y) y la nota del SSR. Un nudo toma la unión
de sus tramos, como hoy.

La nota de D3 mira los nudos de los tramos de superficie en la fase del SSR: si alguno tiene una componente fija y no
pertenece también a un lateral o a la base, el factor sale con la nota y los tramos.

### A. El resto

- D4: el rótulo del diálogo y una línea por condición en «lo que decide el programa».
- D5: `add_joint(open_start=None, open_end=None)`. `None` es «donde llegue a un contorno libre»: el extremo cae sobre el
  externo, una excavación o un hueco, y no hay ahí otra línea que lo ataje. En una red, `open_ends=None`, guardado.
- D6: `results/calculate.py`, sin la pieza si `err.whole`.
- D8: `_show_weight` deja el peso activo si el modelo tiene una fase dinámica.
- REP-30: el campo del peso de la columna, σv = Σγh, σ′h = K σ′v, σ′z = Kz σ′v, sin cambios: en axisimetría z es la
  dirección circunferencial. Se quita la negativa. En una superficie horizontal es el campo de estratos.

### B. La geometría y la malla

- **El tramo común (D9)**: por cada par de segmentos que se solapan, los extremos de cada uno que caen dentro del otro
  se insertan en él. Después, el tramo es un lado de los dos.
- **La cuerda (D10)**: un punto sobre la cuerda de un arco está dentro del casquete, así que cuenta en la región del lado
  del arco.
- **La razón de crecimiento (D11)**, con n partes y razón r, en longitud o en ángulo:

      l₁ = L (r − 1)/(rⁿ − 1),   lᵢ = l₁ rⁱ⁻¹        (r = 1: partes iguales, bit a bit como hoy)

  con productos y no potencias, como `mesh/radial.py`, para que dé lo mismo en todas las plataformas.
- **El externo automático (D12)**: el rectángulo de los vértices dibujados más los cuatro márgenes, sin defecto.

### C. Juntas y sostenimiento

- **El muelle estático (D14)**: f = −k (u − u_inst) en su nudo y componente. Se instala sin fuerza, y al quitarlo su
  fuerza se libera en esa fase, como la de un revestimiento.
- **Bandis (D16)**, JCZ 12.18–12.20, con δ el cierre:

      σ = κ₀ δ/(1 − δ/δm),   δ = σ δm/(σ + κ₀ δm),   κn = κ₀/(1 − δ/δm)²

  Desde 0.999 δm, recta con la tangente de ese punto; a tracción, recta con κ₀. Al deslizar con dilatancia, el cierre
  cambia con el multiplicador: una ecuación escalar, |τ| − ks dλ − S(σn(dλ)) = 0, por Newton acotado.
- **El anillo (D17)**. La pared lleva el agua, p, como tensión total. Si el terreno estaba en equilibrio con ella, no se
  mueve. Una junta sin tracción se abre y deja al anillo p entero:

      N = p r       (con n lados inscritos, el del polígono: p r cos(π/n) en el centro de cada lado)

- **Las historias de una viga (D21)**: en el punto más cercano del revestimiento, interpolando N, V y M de su viga.

### D. XFEM, por identidades

- Cerrada (rígida y sin rotura) = sin junta: elementos infinitos (D23), deformación térmica (D24) y contornos dinámicos
  (D25). D25 reparte por partes, como `_cut_edge_forces`.
- **Junto a un elemento acoplado (D26)**: la ley actúa sobre la tracción efectiva, t′ = t + p n con p la media de las
  caras (dB17, pág. 13), y el residuo lleva t′ − p n. Un bloque sobre una junta horizontal con presión p rompe en

      τ = c + (σn − p) tan φ

### E. Las leyes

- **G = g p0′ (D29)**: el tercer corte de `cam_clay.py`. p0′ es el p_c del punto, que cambia con el endurecimiento: su
  derivada entra en el jacobiano.
- **φ variable (D30)**, D80 ec. 12: φ = φ₀ − Δφ log₁₀(σ3/pa), con c = 0. σ3 se acota por abajo como en el módulo.
- **El corte de Hoek-Brown (D31)**: a la superficie se añaden los planos σᵢ = σt, con flujo asociado, y el retorno
  busca el conjunto activo (superficie, planos, aristas y vértice). Con σt = s σci/mb da la ley de hoy.
- **Las variaciones (D32)**: el valor en cada punto lo da el núcleo (`DiscreteFunction`, `UndrainedDistanceToSlope`); la
  distancia, a la superficie de D2. Con dos puntos, la tabla es la ley lineal.

## Módulos

| Parte | Archivos |
|---|---|
| A | `model/terrain.py` (nuevo), `model/conditions.py`, `model/model.py`, `model/import_slip2d.py`, `model/edit.py`, `model/stages.py`, `model/translate.py`, `results/calculate.py`, `api/ops/`, `gui/` |
| B | `model/cuts.py`, `mesh/geometry.py`, `mesh/discretize.py`, `mesh/mapped.py`, `model/edit.py`, `api/ops/`, `gui/` |
| C | `model/model.py`, `model/translate.py`, `engine/analysis.py`, `engine/reference/joint.py`, `engine/laboratory.py`, `results/store.py`, `gui/`, `validacion/casos/` |
| D | `engine/model.py`, `engine/analysis.py`, `engine/reference/`, `model/model.py`, `validacion/casos/` |
| E | `engine/reference/cam_clay.py`, `duncan_chang.py`, una ley nueva de Hoek-Brown con corte, `engine/interface.py`, `model/variations.py`, `gui/dialogs/materials.py` |

El archivo pasa a la versión 37. `rust/`, OGR-Core, OGR-GUI y Slip2D no se tocan (D35).

## Riesgos

- **D2 y D5 cambian lo que se crea, no lo guardado.** Los tests que crean modelos con `project_new` o juntas con
  `add_joint` y dependen del valor de antes lo dirán de forma explícita; ningún caso guardado cambia.
- **Las leyes nuevas** se prueban antes en un punto, contra su fuente (regla 8), con la tangente por diferencias.
- **La suite**: el equipo tiene poca memoria libre; con `--jobs 4` o 5.
