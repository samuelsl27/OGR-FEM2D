# v0.0.177 — El plan para cerrar lo pendiente (borrador)

Fecha: 2026-12-17.

## Qué hay

- **`spec/plan-de-cierre.md`**, borrador para la propietaria: el triaje de las **407 entradas abiertas** de
  `spec/pendientes.md`. Cada una lleva una acción propuesta:

  | Acción | Entradas |
  |---|---:|
  | Hacer ya | 52 |
  | Decide la propietaria (con mi recomendación) | 175 |
  | Falta una fuente | 112 |
  | Pedir a OGR-Core u OGR-GUI | 19 |
  | Cerrar sin acción | 49 |

  En 102 de las 175 decisiones la recomendación es cerrarla sin hacerla. El plan reparte lo que se puede hacer
  ya y lo que se apruebe en cinco specs nuevas: **038**, robustez del motor y Rust; **039**, operativo y
  documentación; **040**, interfaz y resultados; **041**, modelo, juntas, leyes, flujo y térmico; **042**,
  casos de validación y banco. También propone un solo pedido a OGR-Core y otro a OGR-GUI, que la
  propietaria elija qué fuentes se buscan de verdad, y un criterio para las 201 fichas sin caso.
- **`spec/pendientes.md`** añade, en «Cómo se usa», el segundo estado de cierre, «(cerrado sin hacer: decisión
  de la propietaria, fecha)», y el enlace al plan. **No cambia ninguna entrada**: eso espera a la respuesta de
  la propietaria.

## Qué se encontró

- **Los tres fallos conocidos del motor tienen la misma raíz** (016-01, 012-08 y 015-13: la vuelta al vértice de
  Mohr-Coulomb en `rust/`), y sus fuentes (de Souza Neto, Perić y Owen 2008; Clausen 2007) ya están en la
  bibliografía. El índice los ponía como «fuente que falta».
- **El índice exageraba lo que bloquea una fuente**: 185 entradas lo decían y el triaje deja 112. En muchas la
  fuente ya está, o lo primero es decidir si merece la pena.
- **Ya resueltas o desfasadas**: 009-03, 009-04, 009-05, 016-05, 007-09 (el `stash@{0}` ya no existe) y 017-17
  (la fila de FEM2D en `docs/consumidores.md` de OGR-Core ya dice `v0.2.26`). Además hay una decena de
  duplicados. El plan los lista en «Lo que el triaje encontró».
- **La consolidación desacoplada tiene referencia**: en una dimensión coincide con Terzaghi, ya deducido en
  `spec/completed/019-…/comprobaciones/terzaghi.py`. La 019, D18, decía que no la tenía.
- **Una posible errata para comprobar antes de programar**, en 035-10: FAO-56 (Allen et al. 1998) da
  z_oh = 0.1 z_om, no 0.1 h.

## Cómo se hizo

Seis agentes clasificaron cada uno un lote de unas 65 entradas, con las mismas reglas: leer cada entrada entera,
no cerrar un fallo del motor y, ante la duda, no cerrar. Después revisé a mano las 120 de «hacer», «núcleo» y
«cerrar», y comprobé tres de los cierres contra el repositorio y OGR-Core. El documento se generó de esa tabla.

## Suite

La suite entera con el registro (`--jobs 8`): ver el commit.
