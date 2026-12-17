# Tareas — Spec 044, longitud de arco y la meseta de colapso

> **Borrador del 2026-12-17**, con D1–D17 de `spec.md` y el plan de `plan.md`, sin el OK de la propietaria.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`), con la
  máquina libre;
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D17, y en especial a D2, D5 y D9 (las dudas abiertas). Si la 038 ya está
  cerrada, se mira antes qué cambió en la meseta.
- [ ] T1. **Las lecturas y el prototipo, sin tocar el motor**, con la máquina libre:
  - las ecuaciones del plan, cada una en la imagen de su página (dSN págs. 107–112 y 120–123; Cr91 págs. 271–289);
  - Cr91 §2.2.5 (el vector de carga efectivo con desplazamientos impuestos), para D4;
  - de Borst (1986), §5.2 y §4.4.2: el control indirecto y si la barra con ablandamiento da una curva cerrada (D10);
  - Sysala et al. (2021, 2023): si dicen algo de la continuación hasta el colapso (011-06);
  - si el registro de historias de la 028 sirve en una fase estática (D13);
  - **el prototipo** (`comprobaciones/prototipo_arco.py`), con la referencia parcheada en memoria:
    - el 013 con 0.125 m y el 009 con 0.125 m y 64 δe, con el asiento impuesto escalado: ¿llegan?;
    - la zapata de Tresca con la presión del 016 llevada hasta el colapso: λ_max frente a (2 + π) c;
    - las dos cosas con y sin búsqueda lineal, para ver lo que pierde D9;
  - lo que salga contra D2, D5 o D9 se reporta antes de seguir (regla 6).

## Parte A — (versión al abrirla): el motor

- [ ] T2. La iteración con longitud de arco (D3, D4) en `solver.py`, con su test de identidad: en un modelo elástico
  lineal, la fase llega a λ = 1 con los mismos desplazamientos que sin la opción.
- [ ] T3. El predictor, la longitud y la partición (D8), con un test de una cuadrática sin raíces que parte.
- [ ] T4. El final de la fase (D5): λ = 1 rehecho y el colapso con λ_max; el test de la regla 7 (con presión por
  encima del colapso, sin la opción no converge y con ella termina en colapso).
- [ ] T5. Las negativas (D12), con sus tests.
- [ ] T6. `Increment` y `StageResult` con lo nuevo (D13); las dos variantes, el mismo λ.
- [ ] T7. El changelog; la suite; el commit.

## Parte B — (versión al abrirla): el modelo, la ventana y el resultado

- [ ] T8. La opción de la fase y los parámetros en el modelo y en el archivo (D6), con la lectura de los archivos
  viejos.
- [ ] T9. Las operaciones (`analysis_configure` y la de la fase), la línea de órdenes y el servidor MCP.
- [ ] T10. El diálogo de la fase y «Ajustes del cálculo», con su traducción y en su menú (reglas 2 y 3).
- [ ] T11. El `.h5`, el resumen de la fase, el informe y la interpretación: λ_max, el colapso y los parámetros (regla
  12).
- [ ] T12. El changelog; la suite; el commit.

## Parte C — (versión al abrirla): la validación, la meseta y el cierre

- [ ] T13. Los valores por defecto (D7), con su estudio y el protocolo escrito antes de medir.
- [ ] T14. El caso nuevo de Prandtl con presión hasta el colapso (D10): el estudio de malla, el caso y su test.
- [ ] T15. La identidad del post-pico con la ley del 066 (D10); la barra de de Borst, si T1 la encontró cerrada.
- [ ] T16. La meseta (D11): el 013 y el 009 con la opción, y lo que salga en `docs/motor/convergencia.md`.
- [ ] T17. `pendientes.md`: las 3 entradas marcadas (011-06, abierta si no se resuelve) y lo nuevo (la combinación
  con la búsqueda lineal; el control de un nudo).
- [ ] T18. Los criterios de finalización; el changelog; la suite; el commit.
