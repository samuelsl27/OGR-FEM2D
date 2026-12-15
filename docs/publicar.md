# Publicar una versión de OGR FEM2D

> Spec 032 (D11, D13). La orden del agente es `.claude/commands/release.md`, que sigue estos pasos.
> **Publicar es decisión de la propietaria**: el agente prepara la versión y se para antes del commit;
> la etiqueta y el push los pide ella.

Dos cosas distintas llevan el nombre de «versión»:

- **Cada tarea terminada sube el tercer número** (0.0.x) con su changelog y su commit en `main`
  (AGENTS.md, «Flujo de trabajo»). No lleva instalador.
- **Una versión publicada** es una etiqueta `vX.Y.Z` que la propietaria sube: el flujo
  `.github/workflows/release.yml` construye los cinco instaladores y crea la versión de GitHub con
  ellos y sus notas (`docs/notas/vX.Y.Z.md`). Si la etiqueta no es la versión del paquete, no publica.

## Preparar una versión

1. **La versión en todos sus sitios.** La lista que manda es `VERSION_SITES` de
   `tests/test_release_v0144.py` (hoy `pyproject.toml` y `ogr_fem2d/__init__.py`). «Acerca de», la
   autoprueba y los instaladores la leen de `ogr_fem2d.__version__`: ninguno lleva un literal. Si la
   versión sube también la fijación del núcleo o de `ogr-gui`, es un commit suyo (AGENTS.md, «Un núcleo
   y varios programas»), y siempre a una etiqueta.
2. **El changelog**, `docs/changelog/CHANGELOG_vX.Y.Z.md`: **qué se encontró**, no solo qué se
   escribió, con los caminos equivocados.
3. **La suite entera**, con el registro de los casos:

   ```bash
   OGR_FEM2D_REGISTRO=build/registro QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8
   ```

   Verde es `Failed: 0` sin fugas ni tramos muertos. Con `SERIAL RUN DUE`, la serie
   (`tests/_runner.py` sin argumentos). Un patrón o `--fast` no valen.
4. **El banco**, si la versión toca leyes o el solver o va a publicarse: 
   `OGR_FEM2D_REGISTRO=build/registro .venv/Scripts/python validacion/banco.py --jobs 8`.
5. **Las páginas de los casos**: `.venv/Scripts/python validacion/paginas.py --registro build/registro`
   (salen en `build/paginas/`). Un caso que no cumple sale en rojo; uno sin medir, dicho.
6. **El resumen a la propietaria antes de ningún commit**: la versión, lo encontrado, la suite, los
   casos que no cumplen o no se midieron.

## Publicar (solo con la propietaria)

7. **Las notas** de la versión, `docs/notas/vX.Y.Z.md`: qué hace el programa, qué está validado y
   contra qué, las limitaciones, que los instaladores no están firmados y cómo abrirlos la primera
   vez en cada sistema.
8. **Windows en este PC** (opcional, antes de la etiqueta):
   `.venv/Scripts/python packaging/build.py` y `.venv/Scripts/python packaging/check_installers.py`.
9. **La etiqueta**, que sube la propietaria: `git tag vX.Y.Z && git push origin vX.Y.Z`. El flujo
   `release` construye y comprueba los cinco y publica. Sin etiqueta, el flujo lanzado a mano deja
   los instaladores como artefactos y no publica nada.
10. **Después**, la CI de la etiqueta en verde; si la fijación del núcleo cambió, la fila de este
    programa en `docs/consumidores.md` de OGR-Core se corrige allí (se le dice a la propietaria).
