# Tareas — Spec 037, la interfaz al nivel de OGR Slip2D

> **Escritas el 2026-12-15** con D1–D20 de `spec.md` y el plan de `plan.md`.

Al terminar cada parte: este archivo y el changelog al día; la suite entera en verde
(`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`); el commit en `main`, sin
push. Cada componente nuevo pasa la lista de la guía de interfaz; cada acción nueva, su descripción en
la ayuda.

- [x] T0. **Spec, plan y tareas**, con D1–D20; la fila en `plan_de_desarrollo.md`.

## Parte A — v0.0.150: el fallo y lo aprobado en la 006

- [x] T1. **El enganche** (D1): los cuatro interruptores y F8/F3; un test por interruptor que mueve el
  punto enganchado.
- [x] T2. **Exportar y copiar la imagen** (D2) en las dos ventanas.
- [x] T3. **Los contextuales del lienzo** (D3): vértice, segmento, región, vacío y durante el dibujo.
- [x] T4. **El contextual de la consulta** y la lista de consultas (D4).
- [x] T5. **La barra de herramientas** (D5) y **la regla** (D7).
- [x] T6. Ayuda, español, guía; changelog v0.0.150, suite, commit.

  *T0 a T6 hechas el 2026-12-15* (CHANGELOG_v0.0.150): 15 tests; el fallo del enganche corregido.

## Parte B — v0.0.151: atajos y varias ventanas

- [x] T7. **Los atajos** (D6), tras la decisión de la propietaria, con su tabla y su test.
- [x] T8. **Varias ventanas** (D8). Changelog v0.0.151, suite, commit.

  *T7 y T8 hechas el 2026-12-15* (CHANGELOG_v0.0.151): D6 decidida por la propietaria («Sí, así»).

## Parte C — v0.0.152: selección y edición

- [x] T9. **Seleccionar** (D9): clic, Mayús, ventana, filtro, resaltado, Suprimir.
- [x] T10. **Mover, copiar, girar, escalar, convertir y editar coordenadas** (D10), por operaciones.
- [x] T11. **Arrastrar vértices** (D11). Changelog v0.0.152, suite, commit.

  *T9 a T11 hechas el 2026-12-15* (CHANGELOG_v0.0.152): las transformaciones por valores; por clics, no.

## Parte D — v0.0.153: vista, medida y anotaciones

- [x] T12. **Opciones de visualización** (D15).
- [x] T13. **Zoom ventana, pan, límites, Re Pág/Av Pág y medir** (D16).
- [x] T14. **Anotaciones** (D17). Changelog v0.0.153, suite, commit.

  *T12 a T14 hechas el 2026-12-16* (CHANGELOG_v0.0.153): el archivo pasa a la versión 29.

## Parte E — v0.0.154: interpretación

- [x] T15. **Malla deformada** (D12) con su identidad.
- [x] T16. **Ventana de gráficos** (D13) y consultas en varias fases.
- [x] T17. **Fase de referencia** (D14). Changelog v0.0.154, suite, commit.

  *T15 a T17 hechas el 2026-12-16* (CHANGELOG_v0.0.154): la deformada por elemento, decisión de la propietaria; en XFEM no se abre (hallazgo).

## Parte F — v0.0.155: ajustes y cierre

- [x] T18. **Tabla de fases, unidades de tiempo y permeabilidad, duplicar material** (D19).
- [x] T19. **La propuesta a OGR-GUI** (D18) y **el cierre**: criterios, la fila del plan, changelog.

*T18 y T19 hechas el 2026-12-16* (CHANGELOG_v0.0.155): la spec queda hecha, a falta del OK de la propietaria a D1–D20 (salvo D6 y D12) y del repaso de la guía de interfaz.
