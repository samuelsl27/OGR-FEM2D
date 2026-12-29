# Plan — Spec 051, instaladores

> **Borrador del 2026-12-17**, con las decisiones D1–D10 de `spec.md` como propuestas. Completado con la reproducción
> terminada (2026-12-29, sin aprobar) en el hijo congelado. Se rehace al abrirla. El qué y el porqué, en la spec;
> aquí, el cómo.

## Enfoque

Casi todo está escrito (spec 032). El trabajo es correrlo y arreglar lo que salga:
1. comprobar las herramientas y leer cómo elige Windows Installer el idioma (T1);
2. `release.yml` a mano, con `main` subido;
3. lo que falle, en una rama corta, hasta una corrida a mano en verde;
4. el idioma del `.msi` y el tamaño, con lo que digan T1 y la 039.

Cubre RF-1 a RF-4.

## Archivos que se tocan

| Archivo | Qué cambia | RF |
|---|---|---|
| `.github/workflows/release.yml` | solo lo que la corrida a mano enseñe | RF-1 |
| `packaging/build.py`, `packaging/windows/` | el idioma del `.msi`, si D3 lo cambia | RF-3 |
| `packaging/check_installers.py` | nada, salvo un fallo de la propia comprobación, reportado antes (regla 6) | RF-2, RF-4 |
| `packaging/ogr-fem2d.spec` | las exclusiones, con la medida de la 039 | — |
| `packaging/launcher.py` | quitar el rodeo del hijo congelado, solo si el núcleo lo trae (D7; la v0.2.36 no lo trae) | — |
| `tests/test_packaging_v0148.py` | los tests de lo que cambie | todos |
| `spec/pedidos/` | la nota a Slip2D sobre el idioma (D3), sin enviar | — |
| `docs/notas/vX.Y.Z.md` | las notas, si la propietaria da el número (D8) | — |

## Formulación

No hay cálculo.

## Decisiones de diseño

- **A mano antes que con una etiqueta** (D5): una etiqueta publica, y la primera publicación es de la propietaria
  (D8). `workflow_dispatch` hace lo mismo y deja los instaladores como artefactos.
- **La comprobación no se toca para que pase** (D4): el fallo del `.msi` es del entorno de la app (la copia privada
  del registro), no del instalador. Se comprueba donde no hay copia.
- **El idioma, como Slip2D** (D3): los dos programas construyen el `.msi` igual. Lo que se decida aquí vale para los
  dos, y por eso va la nota.

## Estrategia de pruebas

- `tests/test_packaging_v0148.py` en la suite, como hoy.
- En la CI, a mano:
  - el congelado y su autoprueba;
  - cada instalador instalado, comprobado y desinstalado en su sistema (`check_installers.py`);
  - el `.rpm`, en un contenedor Fedora.
- En este PC: el `.exe` y, en un terminal normal, el `.msi` (D4).

## Riesgos

- **La CI de macOS** puede no llegar (027). Se dice y se cierra con lo que haya.
- **Las herramientas** pueden haber cambiado de versión. Una versión nueva pide el OK (D2).
- **La transformación del idioma** puede no poder seguir a la interfaz. Por eso D3 trae las dos salidas.
- **El tamaño en Linux**: excluir algo que el programa carga solo en algún camino (un diálogo, la ayuda) lo rompe
  allí. La autoprueba no recorre todos los diálogos, así que cada exclusión se justifica con un `grep` de sus
  importaciones.
