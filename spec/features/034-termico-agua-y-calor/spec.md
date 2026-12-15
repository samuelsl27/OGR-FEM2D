# Spec 034 — Térmico: el agua y el calor

> **Borrador de alcance, sin aprobar.** Sale de la partición del borrador de la 030 (2026-11-23),
> decidida al abrir la 030 el 2026-12-15 (030, D1): su texto, en lo que toca a este bloque. Solo el
> **qué** y el **porqué**. **Antes de abrirla hay que reevaluarla** como la 030; después, plan y tareas
> con el OK de la propietaria.

## Depende de

- **Spec 029** (el calor) y **033** (el hielo, para el bloqueo de poros).
- **Specs 017 y 018**: las velocidades de Darcy por elemento (`ogr_core/fem/seepage.py`,
  `element_fluxes`) del flujo estacionario y del transitorio, que la advección necesita. El transitorio
  del núcleo no tiene término de flotabilidad (convección natural) ni succión añadida por el hielo; la
  eliminación de Dirichlet conserva la simetría y la advección hace la matriz no simétrica (T12 §1.4).
  `ogr_core/hydraulic/permeability_models.py`: los modelos k(ψ) que el bloqueo usaría. **Lo que haya
  que cambiar en el flujo es del núcleo** (petición a OGR-Core, AGENTS.md).

## Contexto y objetivo

El **acoplamiento con el agua**: la advección del calor por el flujo (`TER-ADV`, 6 casos), la
convección natural por la densidad (`TER-NAT`, 1) y el bloqueo de poros por hielo (`OTRO`, 2).

## Historias de usuario

- H1: Como ingeniero quiero que el flujo de agua transporte calor, y que el hielo frene el flujo, para
  estudiar una pared helada con agua que la rodea.

## Requisitos funcionales (EARS, del borrador)

- CUANDO se activa la advección, EL SISTEMA transporta el calor con las velocidades del flujo de la
  017 o la 018, con el esquema de acoplamiento que se decida (duda 1); SI el número de Péclet de un
  elemento pasa el límite que dé la fuente, ENTONCES lo avisa con el elemento.
- CUANDO se activa la convección natural, EL SISTEMA añade al flujo de agua la fuerza por la densidad
  dependiente de la temperatura, con la relación que dé una fuente (duda 2).
- CUANDO se activa el bloqueo de poros por hielo, EL SISTEMA añade la succión que da la temperatura y
  la lleva a la permeabilidad del modelo no saturado (duda 3); SI el material no tiene modelo no
  saturado, ENTONCES lo dice y no lo aplica en silencio.

## Validación numérica (del borrador)

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-THM-07`, advección en una columna | Bredehoeft y Papadopulos (1965) | Perfil estacionario con flujo descendente, ascendente y horizontal; la ficha anota una errata de signo en la ecuación impresa y que el convenio de signo del caudal no se documenta |
| `VER-THM-08`, deshielo con advección | Lunardini (1998), aproximada (cuasiestacionaria); condiciones de Kurylyk et al. (2014) | Profundidad del frente en 20 días; α, velocidad y número de Stefan sin documentar en la ficha; necesita la 033 |
| `VER-THM-09`, convección natural | Yang, Feng, Luo y Chen (2010), numérica, comparación cualitativa | La ficha dice que los parámetros se ajustaron para parecerse: no valida |
| `EJ-THM-03`, `-04`, `-05` | Sin referencia; McKenzie, Voss y Siegel (2007); Carvalho y Zivković (2018) | Ejemplos, no casos de cierre |
| Péclet nulo | — (identidad) | Advección con caudal nulo igual a conducción pura |

## Fuentes por conseguir

- Frivik y Comini (1982), advección; Frind (1982), convección natural, escrita para solutos con una
  concentración media (T12 no da la relación densidad-temperatura); Kurylyk y Watanabe (2013), succión
  por el hielo; Bredehoeft y Papadopulos (1965); Lunardini (1998); Kurylyk et al. (2014).
- Las de los casos: Yang et al. (2010), Carvalho y Zivković (2018), McKenzie, Voss y Siegel (2007).

## Requisitos no funcionales

- Transitorios muy largos (THM-09: 206 años) cancelables y con el tamaño de `modelo.h5` medido.
- Lo que se pida al núcleo (succión por hielo, flotabilidad) deja a Slip2D bit a bit.

## Casos límite

- Péclet grande (T12: inestable por encima de un límite, sin estabilización por defecto).
- Material sin modelo no saturado con bloqueo activado.

## Dudas abiertas (del borrador)

- [NECESITA ACLARACIÓN] **1. Esquema de acoplamiento** agua-calor: secuencial por paso, iterado o
  monolítico, y cada cuánto se intercambian; la referencia no lo documenta. ¿Estabilización contra
  Péclet grande, con fuente, o solo el aviso?
- [NECESITA ACLARACIÓN] **2. Convección natural**: un solo caso (THM-09), sin validación posible y con
  la relación densidad-temperatura sin fuente. ¿Entra?
- [NECESITA ACLARACIÓN] **3. Bloqueo por hielo**: es un cambio en el flujo no saturado del núcleo
  (petición a OGR-Core); sus dos casos (EJ-THM-03 sin referencia; EJ-THM-04 numérica). ¿Entra, y con
  qué identidad?
- [NECESITA ACLARACIÓN] **4. Dispersividad térmica** (T12 §1.2.D, con una duda de dimensiones y ningún
  caso que la pida): fuera en el borrador.
