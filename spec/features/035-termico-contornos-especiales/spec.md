# Spec 035 — Térmico: contornos especiales

> **Borrador de alcance, sin aprobar.** Sale de la partición del borrador de la 030 (2026-11-23),
> decidida al abrir la 030 el 2026-12-15 (030, D1): su texto, en lo que toca a este bloque. Solo el
> **qué** y el **porqué**. **Antes de abrirla hay que reevaluarla** como la 030; después, plan y tareas
> con el OK de la propietaria.

## Depende de

- **Spec 029** (contornos, tiempo, funciones del tiempo de la 028) y **033** (el cambio de fase, que
  piden THM-10 y THM-14).
- **Spec 015** para el aislamiento de juntas.

## Contexto y objetivo

Dos **contornos especiales**: el balance energético superficial con datos climáticos (`TER-SEB`, 4
casos) y los termosifones (`TER-SIFON`, 2); y dos cosas que la 029 y la 030 dejaron fuera: el
**aislamiento de juntas** (029, D4: la junta no aísla) y **la temperatura estática sin transferencia**
(029, D6), la temperatura dada sin resolver el calor.

## Historias de usuario

- H1: Como ingeniero quiero imponer en superficie el clima de un año o un termosifón, y ver con el
  resultado cada constante y parámetro que el programa tomó por defecto.

## Requisitos funcionales (EARS, del borrador)

- EL SISTEMA aplica el balance energético superficial con series climáticas por etapa, cada término
  con su fuente y cada constante a la vista (regla 12), según la duda 1.
- EL SISTEMA aplica termosifones con la regla de activación y el método de conductancia que se
  decidan con su fuente (duda 2), y el aislamiento de juntas si se decide (duda 3).

## Validación numérica (del borrador)

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-THM-10`, balance energético superficial | Hwang (1976), numérica, y medidas de campo | Temperatura frente al tiempo en un punto que la ficha no documenta |
| `VER-THM-13`, `-14`, termosifones | Solo otro programa (el montaje de la -13 sigue a Haynes y Zarling 1988, sin sus datos) | **Comparaciones**, no validaciones |
| `EJ-THM-07`, `-08` | Sin referencia | Ninguna validación posible |
| Contornos especiales degenerados | — (identidad) | Balance superficial con solo el término convectivo, o termosifón con coeficiente manual: lo mismo que la convección de la 029 |

El balance superficial y los termosifones no tienen caso validable: solo identidades y comparaciones.

## Fuentes por conseguir

- Balance superficial: Hwang (1976), incompleta; Allen et al. (1998); Dingman (2008); Saito y Šimůnek
  (2009). Termosifones: Haynes y Zarling (1988); la fórmula atribuida a Yarmak (1983) es una
  comunicación personal y no se cita.

## Requisitos no funcionales

- Transitorios muy largos (THM-14: 4 años) cancelables y con el tamaño de `modelo.h5` medido.
- Temperatura en kelvin donde la fuente lo pida (radiación), convertida en un único sitio.

## Casos límite

- Clima con nieve y sin ella; termosifón que se apaga por la regla de activación.

## Dudas abiertas (del borrador)

- [NECESITA ACLARACIÓN] **1. Balance superficial**: T12 anota erratas (el exponente de la constante de
  Stefan-Boltzmann, un factor que con el valor de la referencia anula la onda larga, unidades
  inglesas, un calor latente incoherente, referencias cruzadas erróneas) y su fuente principal está
  incompleta. Cuatro casos, ninguno validable. ¿Entra, y con qué términos?
- [NECESITA ACLARACIÓN] **2. Termosifones**: dos casos, los dos comparaciones; los títulos de las dos
  tablas de T12 están cruzados y las unidades del viento no se dan. ¿Entran?
- [NECESITA ACLARACIÓN] **3. Aislamiento en juntas** (solo elementos de junta, 015): ¿aquí o en la
  015? Ningún caso lo pide.
- [NECESITA ACLARACIÓN] **4. La temperatura estática sin transferencia** (029, D6; M25: «Static
  Temperature», constante o por rejilla): ningún caso cerrado la pide. ¿Entra?
- [NECESITA ACLARACIÓN] **5. El factor N del contorno de temperatura** (T12 §1.2.F, sin fuente):
  ningún caso leído lo pide.
