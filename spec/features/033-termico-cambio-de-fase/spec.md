# Spec 033 — Térmico: cambio de fase y leyes de propiedades térmicas

> **Borrador de alcance, sin aprobar.** Sale de la partición del borrador de la 030 (2026-11-23),
> decidida al abrir la 030 el 2026-12-15 (030, D1): su texto, en lo que toca a este bloque. Solo el
> **qué** y el **porqué**, sin fórmulas ni decisiones tomadas. **Antes de abrirla hay que
> reevaluarla** como la 030 (contrastar con el código, mirar el núcleo, leer las fuentes, convertir las
> dudas en decisiones); después, plan y tareas con el OK de la propietaria.

## Depende de

- **Spec 029** (conducción, contornos, condición inicial, tiempo) y **030** (la deformación térmica,
  si el hielo la cambia).
- **Specs 017 y 018**: la retención (`ogr_core/hydraulic/hydraulic_properties.py`, **una sola curva,
  la de van Genuchten, para todos los modelos**, 018, duda 2) para el agua no congelada «a partir del
  contenido de agua», y la saturación que piden las conductividades de estado.

## Contexto y objetivo

El **cambio de fase agua-hielo** con su calor latente y su curva de agua no congelada (`TER-CAMBIO`,
13 casos), con la capacidad calorífica de Jame y Newman (`OTRO`, 2) y las conductividades que dependen
de la saturación y del estado helado (`TER-K`; 029, D10, las dejó aquí). T12 da a este escalón
dificultad alta, y le faltan piezas: el esquema de iteración y la «compensación de entalpía» que la
referencia usa para el cambio de fase no están documentados (T12 §1.4).

## Historias de usuario

- H1: Como ingeniero quiero activar el calor latente y elegir la curva de agua no congelada de cada
  material, para ver avanzar un frente de congelación o de deshielo.
- H2: Como ingeniero quiero conductividades y capacidades que dependan del agua y del hielo, cada una
  con su fuente y sus constantes a la vista.

## Requisitos funcionales (EARS, del borrador)

- CUANDO un material tiene calor latente, EL SISTEMA lo incluye con el método que se decida con su
  fuente (duda 1) y con la curva de agua no congelada que elija el usuario (duda 2).
- EL SISTEMA ofrece la capacidad calorífica constante (helada y no helada), por tabla y la de Jame
  (1977) y Newman (1995), y las conductividades que se decidan (duda 4), cada una probada en un punto
  contra su fuente antes de usarse en un modelo (regla 8).
- EL SISTEMA da con el resultado la posición del frente (la isoterma de congelación) y su evolución, y
  el balance de energía por etapa con el calor latente incluido.
- Las constantes del agua, el hielo y el aire salen de una fuente, no de la tabla de T12 con sus
  erratas de unidades (T00 §3.3), y se muestran con el resultado (regla 12; duda 5).

## Validación numérica (del borrador)

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-THM-05`, deshielo de una columna | Solución de Neumann, en Carslaw y Jaeger (la ficha cita 1986) | Perfiles de temperatura a 10, 50 y 100 días; necesita Jame-Newman y una curva muy empinada |
| `VER-THM-11`, conductividad de Côté y Konrad | Côté y Konrad (2005), forma cerrada; Kersten (1949), ensayos | Conductividad frente a saturación, helado y no helado; prueba de la ley en un punto |
| `VER-THM-12`, conductividad de Johansen y de Lu | Johansen (1975, tesis; traducción de 1977); Lu et al. (2007); Tarnawski et al. (2009), ensayos | Conductividad frente a contenido de agua en cuatro suelos; prueba de la ley en un punto |
| `VER-THM-06`, tubería enterrada que congela | Coutts y Konrad (1994), numérica publicada | Extensión del frente bajo la tubería y a su lado a 730 días |
| `EJ-THM-01`, `-02` | Yan et al. (2019), numérica; sin referencia | Ejemplos, no casos de cierre |
| Sin calor latente | — (identidad) | El mismo campo que la 029 |
| Balance de energía con cambio de fase | — (identidad) | Calor almacenado, latente incluido, igual al flujo neto en cada etapa |

## Fuentes por conseguir

- Cambio de fase: Carslaw y Jaeger (solución de Neumann); el método de calor latente efectivo de T12
  y la «compensación de entalpía», sin fuente ni formulación publicadas (por localizar).
- Agua no congelada: Mackenzie, Voss y Siegel (T12: 2006, incompleta, escrito «Mackenze»; la ficha de
  EJ-THM-04 cita McKenzie, Voss y Siegel 2007); Lebeau y Konrad (2009); Anderson y Tice (1972) (T12
  cita también un «Tice y Anderson 1976» que no está en su lista).
- Capacidad: Jame (1977), tesis; Newman (1995), tesis de máster.
- Conductividad: Johansen (T12: 1977; THM-12: tesis de 1975 y traducción de 1977); Farouki (1981)
  (Johansen y De Vries); Lu et al. (2007) (T12 lo cita como «1977»); Côté y Konrad (2005); Tarnawski
  et al. (2009); Kersten (1949).
- Las de los casos: Coutts y Konrad (1994), Yan et al. (2019).

## Casos límite

- Curva de agua no congelada casi vertical (THM-05: sólido total a −0.001 °C); temperatura
  exactamente en la de congelación; frente más fino que un elemento; paso que salta el frente.
- Material seco con calor latente.

## Dudas abiertas (del borrador)

- [NECESITA ACLARACIÓN] **1. Método del cambio de fase**: capacidad aparente con la pendiente de la
  curva (lo que escribe T12), entalpía u otro, con fuente. La «compensación» de la referencia no tiene
  formulación publicada: no se puede reproducir ni conviene imitarla sin fuente.
- [NECESITA ACLARACIÓN] **2. Curvas de agua no congelada**: cuáles (la exponencial de T12, la de
  Anderson y Tice, la derivada del modelo hidráulico, la instantánea, la tabla). T12 duda del signo del
  exponente de Anderson y Tice, de una temperatura mal escrita en la exponencial y de las unidades de
  la conversión a succión; la derivada del modelo hidráulico hereda la retención única del núcleo.
- [NECESITA ACLARACIÓN] **3. Jame-Newman**: T12 la escribe con pesos unitarios y la ficha de THM-05 da
  el calor específico en kJ/t/°C; las dimensiones se fijan con la fuente original.
- [NECESITA ACLARACIÓN] **4. Conductividades de estado**: ¿todas (Johansen, Johansen para turbas,
  Johansen-Lu, De Vries, Côté y Konrad) o las que pide un caso? ¿La saturación sale del flujo (THM-11,
  -12) o se da?
- [NECESITA ACLARACIÓN] **5. Constantes térmicas**: T12 da la densidad del hielo con una unidad que no
  cuadra y calores específicos con magnitudes de otra unidad (T00 §3.3). Valores con fuente,
  ¿constantes o dependientes de la temperatura?, y siempre a la vista (regla 12).
- [NECESITA ACLARACIÓN] **6. El hielo y la deformación térmica de la 030**: ¿cambia α con el hielo, y
  hay levantamiento por helada? (la 030 lo dejó fuera).
