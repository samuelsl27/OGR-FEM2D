# Plan — Spec 052, contraste con la reproducción

> **Borrador del 2026-12-29**, con D1–D15 de `spec.md`, **sin el OK de la propietaria**. El qué y el porqué, en la
> spec; aquí, el cómo: las fuentes, los archivos, el orden y los riesgos. Si T0 cambia una decisión (sobre todo D2),
> este plan se rehace antes de empezar.

La «carpeta de datos» es `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio. Se lee, y no se
escribe en ella salvo lo que diga D13 (quitar una línea de `anulados_sin_converger.csv`, con el OK de la
propietaria).

## Enfoque

Tres pasadas, de lo barato a lo caro:
1. **Leer** (parte A): las notas, los CSV, los `datos.md` y los modelos de la carpeta de datos, y las fuentes
   publicadas que estén en `Bibliografia` o en la lista B. Cubre RF-1, RF-2 y RF-3.
2. **Calcular con FEM2D tal como está** (partes B y C): los modelos de la reproducción con un dato cambiado, desde
   scripts en `comprobaciones/`. Cubre RF-4 y RF-5.
3. **Con la licencia** (parte D), solo si la propietaria lo autoriza.

Cada conclusión cita su fuente: el archivo de la carpeta de datos, la página de la fuente publicada o la salida del
script.

## Archivos que se tocan

| Archivo | Qué cambia | RF |
|---|---|---|
| `spec/features/052-…/conclusiones.md` | nuevo: las conclusiones por caso, la tabla de avisos, la tabla del manual frente al modelo, los bloqueos del traductor y el código propuesto para cada ficha en duda | RF-1, RF-2, RF-3, RF-5 |
| `spec/features/052-…/comprobaciones/` | nuevo: los scripts de THM-01, XFM-15 y STR-31 y sus salidas `.txt` | RF-4 |
| `spec/pendientes.md` | al cerrar: las entradas nuevas para la 038 (u otra spec) y REP-32 a REP-39 marcadas | RF-6 |
| `docs/changelog/` | uno por parte, con lo encontrado | — |

No se toca nada de `ogr_fem2d/`, `rust/`, `tests/` ni `validacion/`.

## Formulación

Ninguna nueva. Las referencias son las de los casos que ya existen:
- THM-01: el centro a 200 °C por superposición de los cuatro problemas girados (el 075; Zienkiewicz y Taylor (2000),
  ecs. (7.6)–(7.17)).
- XFM-15: la velocidad transmitida por una junta que desliza, v_t = min(v_i, c/Z), con Z = ρVs (el 093).
- STR-31: las cargas últimas del fuste por Coulomb con σn = K γ z, y la punta dada (el 036).

## Decisiones de diseño

- **Una conclusión de cuatro posibles por SRF en duda** (D6), en vez de un texto libre: la 043 necesita saber qué
  hacer con cada ficha, y las cuatro le dan un código.
- **Solo se revisan frente al manual los modelos que se usan** (D8): son 690, y la mayoría no se va a usar.
- **FEM2D se corre tal como está**: si un modelo no calcula, eso es un hallazgo para la 038, no algo que se arregle
  aquí con otro ajuste.
- **La conclusión de STR-31 se busca cambiando una cosa cada vez**, con la lista escrita antes de medir (D11), para que
  no salga una coincidencia sin razón (regla 1).

## Estrategia de pruebas

No hay tests nuevos: nada cambia en el programa. Cada script de `comprobaciones/` escribe su salida con la versión de
FEM2D y la fecha. La suite entera en verde antes de cada commit, como siempre, aunque solo cambien documentos.

## El orden

1. **T0 y T1**: el OK (D2 primero) y las lecturas.
2. **A**: CON-02, los ensayos hasta la rotura y el resto de avisos (D7); los once SRF (D6), con la tabla del manual
   frente al modelo (D8) a la vez.
3. **B**: THM-01 (D9), XFM-15 (D10) y STR-31 (D11). Pueden ir en paralelo con la A.
4. **C**: el traductor (D12), con la máquina libre.
5. **D**: solo con el OK de D13.
6. **Antes de cerrar la 043**: `conclusiones.md` pasa a la 043 el código de cada ficha en duda (043, T31b).

## Riesgos

- **Que la causa de un SRF en duda no salga leyendo.** Es lo esperable en alguno: la conclusión es «sin causa
  encontrada», y la ficha sigue sin caso.
- **Que la causa esté en un ajuste del programa de referencia que solo se ve repitiendo su cálculo** (SLP-28: otra
  malla, otra tolerancia, otra resistencia residual). Sin la licencia, se dice como hipótesis y no se da por
  comprobada.
- **Que XFM-15 con la E del modelo no termine**: es REP-06, de la 038. Se anota con su motivo.
- **Que STR-31 apunte a un fallo de FEM2D**: se reporta antes de tocar nada (regla 6) y va a la 038; el 036 no cambia.
- **El traductor tiene su propio margen de error**: sus avisos dicen qué aproximó. Un SRF del traductor se usa solo
  después de mirar sus avisos para ese modelo.
- **La ruta antigua en `fea_a_fem2d_LEEME.md`** de la carpeta de datos: al usar el traductor, con la ruta nueva.
