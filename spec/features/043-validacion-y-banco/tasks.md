# Tareas — Spec 043, validación y banco

> **Borrador del 2026-12-17**, con D1–D29 de `spec.md` y el plan de `plan.md`, sin el OK de la propietaria.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: D30 y D31 de `spec.md`; las versiones,
> numeradas al abrir la spec a partir de la que tenga `main` ese día (v0.0.N…; el 2026-12-29, `main` está en la
> v0.0.182); T0, T1, T7 y T31 ampliadas, y T31b nueva.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`), con la
  máquina libre;
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de nada

- [ ] T0. **El OK de la propietaria** a D1–D29, y en especial a D3, D5 y D6 (las dudas abiertas). Si cambia alguna,
  se rehacen el plan y estas tareas.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: también a D30 y D31, y la D-B del análisis (§7): la 052 como spec propia o
    dentro de esta.
- [ ] T1. **Lo que hay que leer antes de decidir**, sin tocar el código:
  - las fichas marcadas R, C y F de `reparto-fichas.md`: la fuente de cada una, y si es un artículo o un libro que se
    tiene (D3), o el resultado de otro programa;
  - SE80, ec. (A.24b) (D13);
  - Kersten (1949), los suelos de VER-THM-11 y sus tablas (D16);
  - Potts y Zdravković (1999): qué problema de contorno con Cam-Clay trae y de dónde sale su número (D20);
  - la referencia numérica publicada de EJ-UNS-01 (D8);
  - la fuente de la fórmula de DYN-03 (D17);
  - TG §121: la esfera con b → ∞, y `comprobaciones/esfera_lejana.py` reproduciendo el 1.3 % de la entrada (D14);
  - qué casos cerrados cubren PESO-SAT y AGUA-EXT (D12).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: la carpeta de datos es `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`;
    se leen su `00_INFORME.md` (§5 y §7) y, de `_inventario/`, `diferencias_manual.csv` (las fichas en duda de D3)
    y `avisos_convergencia.csv` (las fases copiadas de D30).
  - Lo que contradiga una decisión se reporta antes de seguir (regla 6).

## Parte A — v0.0.N: sin máquina

- [ ] T2. El 037 sin el nombre comercial (D9), el test que lee su clave y el test nuevo de los nombres en
  `validacion/casos/`.
- [ ] T3. El veredicto «hallazgo aceptado» en el registro y en las páginas (D10), con su traducción y su test.
- [ ] T4. La regla del dominio con sismo en `validacion/README.md` (D11).
- [ ] T5. La propuesta de corrección de la ficha SLP-104 (D12), como texto para la propietaria.
- [ ] T6. El script del momento del 025 (D13) y su resultado.
- [ ] T7. El reparto (D2–D5), con lo leído en T1: `reparto-fichas.md` al día, para el OK de la propietaria.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: las fichas SLP-18, 28, 29, 51, 64 y JNT-03, 05 y 14 siguen marcadas
    «en duda» o «sin valor calculado» (REP-32) hasta la conclusión de la 052 (D3).
- [ ] T8. Las líneas de «Seguimiento» propuestas de D7, juntas para la 039.
- [ ] T9. El changelog; la suite; el commit.

## Parte B — v0.0.N+1: casos nuevos y comparaciones

- [ ] T10. La cavidad esférica en medio infinito (D14): el protocolo escrito, el estudio de malla, el caso y su test.
- [ ] T11. La junta difuminada frente a la discreta (D15): el criterio escrito antes de medir, la comparación y su
  test.
- [ ] T12. El 086 frente a Kersten (D16), si T1 dejó los datos legibles; si no, cerrar 033-18 con lo leído.
- [ ] T13. DYN-03 (D17), si T1 confirmó su fuente: su carpeta de caso con la identidad que ya está en la suite.
- [ ] T14. El changelog; la suite; el commit.

## Parte C — v0.0.N+2: cuadriláteros

- [ ] T15. Mohr-Coulomb con Q4 en axisimetría (D18): el caso, y el par abierto en `VALIDATED` solo si cumple.
- [ ] T16. Drucker-Prager con Q4 y Q8 (D18), igual.
- [ ] T17. Hoek-Brown con Q4 y Q8 (D18), igual.
- [ ] T18. La curva potencial con Q8 (D18), solo si cabe en el banco.
- [ ] T19. 025-07: la roca diaclasada con matriz de Hoek-Brown en Q8, con la identidad de la 025.
- [ ] T20. Cam-Clay con Q4 (D20), con la identidad del banco; el caso de contorno, solo si T1 encontró un número
  externo.
- [ ] T21. Las fichas de 021-10 marcadas en el reparto (D19); `docs/motor/leyes.md` al día.
- [ ] T22. El changelog; la suite; el commit.

## Parte D — v0.0.N+3: con la máquina libre

- [ ] T23. El banco con el registro y las páginas (D21). Si un caso no cumple, se para y se reporta.
- [ ] T24. Los escalones del 002 con ψ = 0 (D22): 40, 80, 160 y 320.
- [ ] T25. Las zapatas 063 y 064 (D23): las corridas largas y la hipótesis de K0.
- [ ] T26. El estudio de malla del 047 y su SSR al banco (D24).
- [ ] T27. El 041 (D25): el F de OGR Slip2D y el `BrokenProcessPool` con 8 ft.
- [ ] T28. El transitorio de 4 años (D26): cancelar y el tamaño del `.h5`.
- [ ] T29. El changelog, con lo que tardó cada cosa; la suite; el commit.

## Parte E — v0.0.N+4: después de la 038 y de la conclusión de la 052

- [ ] T30. El SSR del 037 (D27), y el 037 fuera de `PENDING` si se mide.
- [ ] T31. Los modelos de la reproducción como comparaciones (D8): SLP-24, SLP-46, SLP-31, SLP-68, EJ-UNS-01 (si la
  048 ya está) y XFM-15.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: sin usar ninguna fase copiada por el programa de referencia (D30).
- [ ] T31b. *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **la conclusión de la 052 sobre las fichas en duda** (D31). Las que
  deje listas pasan de «en duda» a C y se tratan con D3; un fallo del motor, a la 038 como entrada nueva. Si la 052
  no ha terminado, esas fichas quedan «en duda» en `pendientes.md`, con su motivo.
- [ ] T32. `pendientes.md`: las 21 entradas marcadas, el reparto en §«Fichas» y lo nuevo.
- [ ] T33. Los criterios de finalización; el changelog; la suite; el commit.
