<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena -->

# Nota de OGR FEM2D para la sesión de OGR Slip2D (2026-12-17)

> **Borrador para la propietaria; no se ha enviado.** Desde FEM2D no se toca Slip2D: esto se le entrega a su sesión,
> que decide. Sale del plan de cierre de lo pendiente (`spec/plan-de-cierre.md`). En FEM2D, las dos primeras quedan
> cerradas al entregarlas; la tercera espera la respuesta.

1. **Leer un `.ogrfem2d`** (004-02): el formato está descrito en `docs/modelo/formato.md` de FEM2D (ADR-0004: cada
   programa tiene su formato, y FEM2D ya abre el `.ogr` convirtiéndolo). La propuesta es que Slip2D pueda abrir el modelo
   de FEM2D de la misma manera. FEM2D, por su parte, exportará una fase al `.ogr` en su spec 049.
2. **La paleta por defecto y los puntos relativos y polares** (006-12): propuestas de la spec 006 de FEM2D (D5 y D10),
   en `../Promts_desarrollo/2026_11_28_propuestas_slip2d_paleta_y_puntos.md`.
3. **Una pregunta: las estimas puntuales** (027-05). FEM2D tiene las estimas puntuales de Rosenblueth en su
   `model/statistics.py` (spec 027, D23). ¿Las quiere también Slip2D? Si las quiere, se piden a OGR-Core y FEM2D quita
   las suyas; si no, se quedan en FEM2D y la entrada se cierra.
