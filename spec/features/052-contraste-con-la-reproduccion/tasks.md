# Tareas — Spec 052, contraste con la reproducción

> **Borrador del 2026-12-29**, con D1–D15 de `spec.md` y el plan de `plan.md`, sin el OK de la propietaria. Las
> versiones se numeran al abrir la spec, a partir de la que tenga `main` ese día (v0.0.N…; el 2026-12-29, `main` está
> en la v0.0.182).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo, `conclusiones.md` y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

## Antes de nada

- [ ] T0. **El OK de la propietaria** a D1–D15, y en especial a D2 (spec propia o dentro de la 043), D12 y D13 (la
  licencia). Si cambia alguna, se rehacen el plan y estas tareas.
- [ ] T1. **Lo que hay que leer**, sin calcular:
  - en la carpeta de datos, `00_INFORME.md` (§2, §5 y §7), `_inventario/diferencias_manual.csv`,
    `avisos_convergencia.csv`, `fases_sin_converger.csv` y `anulados_sin_converger.csv`;
  - el `comparacion.md`, el `datos.md` y el `DIFERENCIAS_CON_EL_MANUAL.md` o `AVISOS_DE_CONVERGENCIA.md` de cada caso
    de D6, D7, D9, D10 y D11;
  - qué fuentes publicadas de los SRF en duda están en `Bibliografia` o en la lista B (Leshchinsky y Han 2004, Ng y
    Shi, Tandjiria, Teoman et al.);
  - lo que contradiga una decisión se reporta antes de seguir (regla 6).

## Parte A — v0.0.N: leer y clasificar

- [ ] T2. CON-02 (D7): su modelo, sus ajustes y sus diez avisos. Hecho cuando: `conclusiones.md` dice si sus
  resultados valen como comparación y por qué.
- [ ] T3. Los ensayos hasta la rotura (D7): STR-18, 19, 22, 23, 24, 27 y 32, 49 fases. Hecho cuando: cada fase dice si
  su aviso es la rotura publicada o no.
- [ ] T4. Los demás avisos (D7), 47 fases. Hecho cuando: la tabla de los 75 modelos está completa, con «se usa hasta
  la fase N» o «no se usa» y su motivo, y ninguna de las 170 fases copiadas se usa (D5).
- [ ] T5. El manual frente al modelo (D8) de los modelos que se van a usar. Hecho cuando: la tabla está en
  `conclusiones.md`, con GW-17 y XFM-15.
- [ ] T6. Los once SRF en duda y JNT-03 y JNT-05 (D6). Hecho cuando: cada uno tiene una de las cuatro conclusiones,
  con su fuente, y el código que propone para su ficha en la 043.
- [ ] T7. El changelog; la suite; el commit.

## Parte B — v0.0.N+1: corridas de FEM2D

- [ ] T8. THM-01 con las esquinas a 500 °C (D9). Hecho cuando: `comprobaciones/` tiene el script y su salida, y
  `conclusiones.md` dice si la diferencia de 0,109 °C venía del tramo sin condición.
- [ ] T9. XFM-15 con E = 2,5·10⁷ kPa y ν = 0,25 (D10). Hecho cuando: se sabe si la junta de c = 100 kPa desliza, o
  que no termina (REP-06, anotado).
- [ ] T10. STR-31 (D11): primero los datos y los avisos (T4, T5); después la lista de lo que se prueba, escrita
  antes de medir; después las corridas. Hecho cuando: hay una conclusión, o «sin causa encontrada», con su salida.
- [ ] T11. El changelog; la suite; el commit.

## Parte C — v0.0.N+2: el traductor

- [ ] T12. Los bloqueos agrupados por función de FEM2D (D12), con la spec que cubre cada uno o «ninguna». Hecho
  cuando: está en `conclusiones.md`, y lo que no tiene spec va como propuesta de entrada para la propietaria.
- [ ] T13. Las corridas del traductor que sirvan a D6 o a la 043, con la máquina libre, mirando antes sus avisos.
- [ ] T14. El changelog, con lo que tardó; la suite; el commit.

## Parte D — v0.0.N+3: con licencia, solo con el OK

- [ ] T15. **Avisar a la propietaria** antes de usar la licencia del programa de referencia (D13). Sin su OK, REP-39
  se cierra con el intervalo que hay, y esta parte no se hace.
- [ ] T16. Con su OK: EJ-UNS-01 1-2, 1-4 y 1-8 con más tiempo, y JNT-03 y JNT-05 si T6 lo pide. Hecho cuando: el
  intervalo de cada uno tiene su cota superior, o se dice por qué no.
- [ ] T17. El changelog; la suite; el commit.

## Cierre

- [ ] T18. El código propuesto de cada ficha en duda, pasado a la 043 (su T31b), antes de que la 043 se cierre.
- [ ] T19. Las entradas nuevas para la 038 (u otra spec) y REP-32 a REP-39 marcadas en `pendientes.md`.
- [ ] T20. `grep` de nombres comerciales en lo que esta spec escribió: ninguno, salvo la ruta de la carpeta de datos.
- [ ] T21. Los criterios de finalización; el changelog; la suite; el commit.
