# Tareas — Spec 042, juntas, XFEM, leyes y modelo

> **Reescritas el 2027-01-02** con la revisión de `spec.md` y el plan.

Al terminar cada parte: este archivo y su changelog, al día; la suite entera en verde
(`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 4`); el commit en `main`, sin push hasta que la
propietaria lo pida. Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [x] T0. D1–D35 y las dudas, decididas en la sesión por el encargo de completar la spec; para la revisión de la
  propietaria.
- [x] T1. Leer y medir: lo encontrado, en la revisión.

## Parte A — v0.0.213: el modelo que engaña

- [x] T2. La regla de laterales, base y superficie en `model/terrain.py`, también para la apertura de un `.ogr` (D2).
- [x] T3. El defecto `sides_base`: reglas, condiciones, lienzo, informe, menú, API; nacen con él los modelos nuevos.
  El menú ya no falla con el defecto infinito.
- [x] T4. El talud del caso 018 montado desde cero da su factor; con `xy`, otro (D2, D3).
- [x] T5. La nota de la superficie fija con el factor (D3).
- [x] T6. El rótulo de lo no impuesto y su línea en «lo que decide el programa» (D4).
- [x] T7. Los extremos abiertos al crear juntas y redes; el corte directo carga la junta; la nota del cerrado (D5).
- [x] T8. El mensaje del modelo entero libre (D6).
- [x] T9. La masa sin peso en el diálogo, con su test de la regla 7 (D8).
- [x] T10. REP-30: el campo con la superficie real en axisimetría.

## Parte B — v0.0.214: la geometría y la malla

- [x] T11. El tramo común (D9).
- [x] T12. El punto sobre la cuerda (D10).
- [x] T13. La razón de crecimiento, en la graduada y en la mapeada (D11).
- [x] T14. El externo automático (D12).
- [x] T15. Las dos mutaciones (D13).

## Parte C — v0.0.215: juntas y sostenimiento

- [x] T16. Los muelles estáticos, del modelo a la ventana (D14).
- [x] T17. Bandis, en un punto y en la ventana (D16).
- [x] T18. El corte directo en el banco, igual al caso 032 (D18).
- [x] T19. El anillo con presión exterior (D17).
- [x] T20. El dinámico con bulones (D20).
- [x] T21. Las historias de las vigas (D21).
- [x] T22. El talud con clavos, comparado (D19).

## Parte D — v0.0.216: XFEM

- [x] T23. Con elementos infinitos (D23).
- [x] T24. Con deformación térmica (D24).
- [x] T25. Los contornos dinámicos en un elemento cortado (D25).
- [x] T26. La junta plástica junto a un elemento acoplado, y su caso (D26).

## Parte E — v0.0.217: las leyes y el cierre

- [x] T27. La probeta a volumen constante (D28).
- [x] T28. G = g p0′ y la §9.7.2 como validación (D29).
- [x] T29. φ variable en Duncan-Chang (D30).
- [x] T30. El corte a tracción de Hoek-Brown (D31).
- [x] T31. Las variaciones por tabla y por distancia al talud (D32).
- [x] T32. `pendientes.md`, los criterios de finalización, el plan de cierre; la carpeta a `spec/completed/`; la suite y
  el commit.
