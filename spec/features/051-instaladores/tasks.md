# Tareas — Spec 051, instaladores

> **Borrador del 2026-12-17**, con D1–D10 de `spec.md` y el plan de `plan.md`, para revisarlas al abrirla.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones de las partes y T1.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su versión, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main` (o en la rama de D5), sin push hasta que la propietaria lo pida.

## Antes de empezar

- [ ] T0. **El OK de la propietaria** a D1–D10 y a las tres dudas abiertas (D3, D4, D8), y la confirmación de que
  lo demás está cerrado (D2).
- [ ] T1. **Lo que hay que leer o comprobar antes**:
  - las versiones de PyInstaller, Inno Setup y WiX instaladas y las de `release.yml` y `build.py`; si alguna cambió,
    se pregunta (D2);
  - la documentación de Microsoft sobre cómo elige Windows Installer una transformación de idioma incrustada:
    ¿la interfaz o el formato regional? (D3);
  - si el núcleo fijado ya resuelve el hijo congelado (pedido a OGR-Core, punto 9; D7).
    *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: la v0.2.36 no lo resuelve; se mira de
    nuevo solo si la fijación ha subido;
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: el `.exe` y el `.msi` se comprueban otra
    vez con el editor de la v0.0.180 (sin institución);
  - lo que midió la 039 (D10) del congelado de los casos.

## Parte A — v0.0.N: la corrida a mano

- [ ] T2. Con `main` subido (lo pide la propietaria), `release.yml` a mano. Lo que diga cada sistema, al changelog.
- [ ] T3. Lo que falle, en `dev/051-instaladores`, hasta una corrida a mano en verde en los tres sistemas (D5).
  macOS, como en la 027 si no llega.
- [ ] T4. El `.msi`: las dos comprobaciones en la CI y, si D4 lo pide, en un terminal normal de este PC.

## Parte B — la misma versión (o v0.0.N+1): el idioma y el tamaño

- [ ] T5. El idioma del `.msi` según D3 y T1, con su test en `test_packaging_v0148.py`.
- [ ] T6. La nota a Slip2D sobre el idioma, en `spec/pedidos/`, sin enviar (D3).
- [ ] T7. Las exclusiones de `ogr-fem2d.spec` con la medida de la 039. Cada una, con su `grep` (plan, «Riesgos»).
  El tamaño de cada instalador, antes y después (D6).
- [ ] T8. El rodeo del hijo congelado, solo si T1 dice que el núcleo lo trae (D7).

## El cierre

- [ ] T9. Una corrida a mano en verde con todo lo anterior; los cinco instaladores, sus tamaños y su autoprueba, al
  changelog.
- [ ] T10. Las notas de la primera versión, si la propietaria da el número (D8).
- [ ] T11. `pendientes.md`: las tres entradas marcadas. Los criterios de finalización; el changelog; la suite; el
  commit.
