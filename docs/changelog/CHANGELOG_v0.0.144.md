# OGR FEM2D v0.0.144

**Spec 032, T0 y parte A (T1 a T3)**: la spec revisada (D1–D22, para el OK de la propietaria), el
plan, las tareas y la base de la publicación. Sin cambios en el cálculo.

## La spec, revisada (T0)

Las quince dudas del borrador pasan a decisiones con el código de la v0.0.143, lo que ya tienen el
núcleo, `ogr_ui` y OGR Slip2D, y la spec 011 de Slip2D (sus instaladores, aprobados por la
propietaria el 2026-12-08). Lo de fondo: los instaladores, como los de Slip2D (D2); la ayuda, dentro
del programa y sin red (D7), cubriendo cada entrada de los menús y cada cálculo (D8); tres tutoriales
vivos (D10); el registro de lo que mide cada caso y sus páginas (D9). Pide su OK a las herramientas
de D2 (Inno Setup 6 y WiX 7.0.1, ya en este PC por Slip2D) y al archivo del agente de D13.

## Lo encontrado

- **La ayuda se había quedado en la fase 1**: sus nueve páginas dicen que «los soportes y las juntas
  llegan en fases posteriores»; no nombran el agua, los soportes, las juntas, el dinámico, el térmico,
  el probabilístico ni XFEM; no hay página por menú ni F1 en los diálogos. Ningún test lo veía: los de
  la 006 comprueban que no hay red y que los casos son los de la carpeta, no que la ayuda cubra el
  programa (D8 lo pide).
- **Nadie guarda lo que calcula una versión**: los tests de los casos comparan y callan, con 35
  archivos y formas de `esperado.json` distintas. Las páginas de los casos necesitan el registro de
  D9.
- **El caso 037 (una comparación) nombra el programa comercial** en su `caso.md` (tres líneas) y en
  una clave de su `esperado.json` (dos) (regla 6: informado, **no cambiado**; un caso no se toca para
  hacer pasar un cambio). No llega a ninguna página: el generador de la parte D se negará a escribir
  una página que nombre una marca y lo dirá. **Para la propietaria**: si quiere su página, cambiar el
  nombre por «el programa de referencia» en la ficha y en esa clave (y en el test que la lee).
- **El código está limpio de marcas**: ningún archivo de los que se distribuyen o se leen las nombra
  (las de `spec/` y `docs/changelog/` son registros de trabajo, fuera del alcance).
- El icono del programa existe, diseñado en la carpeta de la web; el repositorio no lo tenía (D20).
- La versión ya tenía su test (`test_project_setup_v001`: `pyproject.toml` y el paquete coinciden y
  el changelog existe); faltaba que fuera un número de versión y que `ogr-gui` estuviera fijado a una
  etiqueta.

## Lo hecho

- **`tests/test_release_v0144.py`** (T1): `VERSION_SITES`, la lista que manda; una sola versión
  `X.Y.Z`; los pines del núcleo y de `ogr-gui`, etiquetas. Con dientes: un sitio distinto, uno sin
  versión, una `.dev0` y un pin a `main`, cada uno en una copia, lo hacen fallar.
- **`tests/test_no_vendor_names_v0144.py`** (T2): el patrón de OGR-Core y Slip2D con las palabras
  partidas, sobre todo archivo versionado del programa, los flujos, los documentos y el propio test;
  fuera, `spec/`, `docs/changelog/` y las fichas de los casos (con su porqué en el test).
- **`docs/publicar.md`** y **`.claude/commands/release.md`** (T3): preparar una versión (los sitios,
  el changelog, la suite con el registro, el banco, las páginas, el resumen antes del commit) y
  publicarla (las notas, la etiqueta, que sube la propietaria).
- La fila de la 032 en `plan_de_desarrollo.md`.
