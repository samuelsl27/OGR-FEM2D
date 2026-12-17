# Para OGR-Core — un hallazgo del transitorio (spec 018 de OGR FEM2D)

> **Resuelto en OGR Core 0.2.26** (su CHANGELOG_v0.2.26: `_node_storage`, el almacenamiento y el agua
> almacenada de cada nudo, elemento a elemento; `_node_props` desaparece). Fijado aquí desde la
> v0.0.73 (2026-12-11): el caso 044 da lo que daba la columna «media por área» en todos los
> instantes (`comprobaciones/nodeprops_044.txt`).

> **Pedido el 2026-12-09** por la propietaria, con la medida de abajo. Escrito antes de medir (regla 6: se reporta antes de corregir). No se pide
> todavía ningún cambio: el caso 044 de OGR FEM2D (GW-18, dos capas) dirá cuánto pesa. Si pesa, se
> pedirá aquí la corrección, con la medida.

## Lo encontrado

`ogr_core.fem.seepage.TransientSeepageSolver._node_props` (v0.2.24):

```python
def _node_props(self):
    """Hydraulic properties per node, averaged over the elements
    sharing it (properties are defined per material/element)."""
    out: list = [None] * self.mesh.node_count
    for e in self.mesh.elements:
        p = self.props_for(e)
        for nid in e.nodes:
            if out[nid] is None:
                out[nid] = p
    return out
```

El docstring dice «averaged»; el código da a cada nudo las propiedades del **primer** elemento que
lo contiene. `_step` y `stored_water` multiplican la masa concentrada **entera** del nudo
(`_lumped_mass`, la suma de A/3 de todos sus elementos) por el almacenamiento y la retención de
ese único material: en un nudo entre dos materiales, el almacenamiento es m·Ss(primero) en lugar de
Σ (A_e/3)·Ss(e).

## Lo que se espera

Un error de una fila de nudos, que baja con el tamaño del elemento (una capa de espesor ≈ h con el
almacenamiento cambiado). En GW-18 (k y mv 1 y 10, el mismo cv) el almacenamiento de los nudos de
la interfaz sale 10 veces el de uno de los lados o el del otro, donde el correcto es su media
pesada por área. La forma correcta, con la masa concentrada por elemento:
`m_i C_i = Σ_e (A_e/3) C_e(P_i)` (y lo mismo para W en el agua almacenada).

## Dónde se medirá

`validacion/casos/044-…` y `spec/completed/018-flujo-no-saturado-y-transitorio/comprobaciones/`
(T13 de la spec 018).

## La medida (2026-12-09, T13)

`comprobaciones/nodeprops_044.py` y `nodeprops_044.txt`: el caso 044 con el núcleo tal cual y con
`_node_props` sustituido, solo en ese proceso, por el almacenamiento medio por área de los elementos
del nudo (todo saturado: solo se lee Ss). Error de ue/u0, 50 pasos por fase, T3 uniforme:

| Caso | h (m) | Núcleo | Media por área |
|---|---|---|---|
| 2 (A sobre B), t = 1 | 0.05 | 0.21 % | 0.03 % |
| 3 (B sobre A), peor | 0.05 | 0.96 % | 0.35 % |
| 2, t = 1 | 0.025 | 0.06 % | 0.03 % |
| 3, peor | 0.025 | 0.31 % | 0.34 % |

Pesa con la malla gruesa y baja al refinar (una fila de nudos). **Con la malla del caso 044 cumple
su tolerancia (1 %)**: no bloquea la spec 018. **Lo que se pediría a OGR-Core**, cuando la
propietaria lo decida: que el almacenamiento y el agua almacenada de un nudo se monten por elemento,
m_i C_i = Σ_e (A_e/3) C_e(P_i) (y W igual), o que `_node_props` y su docstring digan lo mismo.
Slip2D no se vería afectado con un solo material.
