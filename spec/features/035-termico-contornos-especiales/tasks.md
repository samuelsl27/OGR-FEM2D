# Tareas — Spec 035, contornos térmicos especiales

> **Escritas el 2026-12-16** con D1–D30 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D30; Saito y Šimůnek (2009), Saito et al. (2006), el cap. 3
  del FAO-56 y Zarling et al. (1990) bajados a `Bibliografia/13_Termico_y_cambio_de_fase/` y anotados
  en su `00_LEEME.md`, con lo que falta.
- [x] T1. **Las comprobaciones**: la junta y el factor n; el FAO-56, la columna con el balance y el
  Picard.
- [x] T1b. **Los casos 090 y 091 escritos antes de medir el programa** (D26), con el prototipo del
  transitorio de 090.

## Parte A — v0.0.166: el motor

- [x] T2. **El contacto de la junta** (D4) y **el factor n** (D9).

  *Hecho cuando:* la matriz de un contacto frente a su integral; la columna de dos capas a la exacta;
  h_j = 0 igual que separadas; n = 1, los mismos bits; T_s = n T_a por signo.
- [x] T3. **h variable y el termosifón** (D12, D13), en el método θ y en la entalpía.

  *Hecho cuando:* h_function constante 1 da lo mismo; un h que cambia frente al prototipo; el termosifón
  siempre activo = la convección; uno que se apaga por su regla; su calor; el balance a la identidad; el
  estacionario lo niega.
- [x] T4. **El balance superficial** (D15–D22): `climate.py` (FAO-56 y G en un punto) y los tres
  solvers.

  *Hecho cuando:* los ejemplos 8–10 del FAO-56; G en un punto frente a la fórmula escrita aparte; solo
  convección = una convección; la columna estacionaria frente a la raíz; un transitorio con el balance a
  la identidad; con entalpía.
- [x] T5. **Cierre de la parte A**: `docs/motor/termico.md`, el changelog, la suite entera.

  *T2 a T5 hechas el 2026-12-16* (CHANGELOG_v0.0.166): 27 tests y siete mutaciones; el FAO-56 reproduce
  sus ejemplos; la ψ estable de la referencia, al revés que su fuente.

## Parte B — v0.0.167: el modelo, el archivo, los resultados y las operaciones

- [x] T6. **La junta en el modelo** (D3, D5, D6): la propiedad, los nudos del calor, los contactos, las
  negativas.
- [x] T7. **Las rejillas, el campo dado y la estática** (D7, D8, D10, D11).
- [x] T8. **Las condiciones nuevas y los climas** (D9, D12, D13, D19, D23) al motor, con sus reglas.
- [x] T9. **El archivo 34** (D24) y la huella; las notas (regla 12), el informe; las operaciones.
- [x] T10. **Cierre de la parte B**: la regla 7 en cada ajuste, el changelog, la suite entera.

  *T6 a T10 hechas el 2026-12-16* (CHANGELOG_v0.0.167): 19 tests y cinco mutaciones; el archivo 34; la
  columna del caso 091 por el modelo a 3·10⁻¹⁰ °C de la raíz.

## Parte C — v0.0.168: la ventana

- [x] T11. **Los diálogos** (D25): rejillas, climas, ajustes (estática), propiedades (rejilla),
  condiciones (termosifón, balance, factores n, función de h), juntas (aislamiento).
- [x] T12. **Cierre de la parte C**: la lista de la guía de interfaz, el changelog, la suite entera.

  *T11 y T12 hechas el 2026-12-16* (CHANGELOG_v0.0.168): 6 tests y cuatro mutaciones; las entradas
  nuevas del menú Térmico, con su consejo y su ayuda.

## Parte D — v0.0.169: los casos y el cierre

- [x] T13. **Los casos 090 y 091** medidos contra su referencia con su tolerancia escrita antes; las
  fichas con su «Seguimiento»; el tema de ayuda.
- [x] T14. **Cierre de la spec**: los RF uno a uno, el registro de pendientes, el changelog, la suite
  entera, y el OK de la propietaria a D1–D30.

  *T1b y T13 hechas el 2026-12-16* (CHANGELOG_v0.0.169): los dos casos cumplen con las tolerancias escritas
  antes (el transitorio de 090, tras corregir antes de medir lo que el plan pedía: la malla de T3 mapeada no
  es una de una dimensión); el tema de ayuda. T14: los RF, el registro de pendientes (035-08 a 035-13) y la
  suite entera, hechos; cerrada por la propietaria el 2026-12-16 («Las apruebo»), D1–D30 aprobadas.
