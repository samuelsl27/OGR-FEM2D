# Spec 043 — El reparto de las 201 fichas sin caso (propuesta)

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre. Es la propuesta de D2 a D5 de `spec.md`,
> ficha a ficha. **Nada de esto está aprobado**: la sesión que resuelva la spec la comprueba en T1 y la propietaria
> la aprueba. Las fichas están fuera del repositorio (`Referencias/Ejemplos/Casos_por_problema`); aquí solo va la
> propuesta, y al cerrar la spec el resultado pasa a `spec/pendientes.md`, §«Fichas».
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las fichas con un SRF de la referencia en
> duda o sin valor calculado (REP-32) van marcadas, y esperan a la 052 (D3 y D31 de `spec.md`). Los códigos y el
> recuento no cambian.

## El criterio (plan de cierre, §2.c, aprobado el 2026-12-17: «Sí, así»)

Una ficha pasa a caso **solo si** el programa hace su función, o la hará una spec aprobada, **y** tiene una referencia
externa: una solución cerrada o un valor publicado que no sea el resultado de otro programa. Si no, «sin caso: motivo».

## Cómo se hizo esta propuesta

- La lista de las 201 es la de `pendientes.md`, §«Las fichas sin caso, por familia».
- La columna «Referencia» es el «Tipo de referencia» de la tabla maestra de `Casos_por_problema/00_INDICE.md`, sin los
  nombres de los programas.
- El motivo sale de las entradas de `pendientes.md` que nombran la ficha, con su «Plan» o su «Cierre» del
  2026-12-17, y de las parejas de fichas que da el índice («Problemas repetidos entre partes»).
- **No se ha leído cada ficha.** Las marcadas **R**, **C** y **F** se leen en T1 antes de decidir.

## Leyenda

| Código | Qué propone |
|---|---|
| **C** | Candidata a caso: la función está y la referencia es externa. Se confirma la fuente en T1 |
| **E-0NN** | Espera la spec 0NN; después se decide como C |
| **F-B** | Espera su fuente de la lista B del plan de cierre (§4); si no llega, «sin caso: sin fuente» |
| **F** | Su fuente no está en la bibliografía ni en las listas A y B (D5) |
| **R** | Por revisar en T1: un SSR frente a un factor de equilibrio límite publicado (D3) |
| **D** | Duplicada o ya cubierta por un caso que existe |
| **D6** | EJ-SEE-01, con su decisión propia |
| **S-prog** | Sin caso: solo se compara con otro programa |
| **S-func** | Sin caso: pide una función cerrada sin hacer |
| **S-ref** | Sin caso: sin referencia, o con datos incompletos |
| **S-fuente** | Sin caso: su fuente se cerró «sin fuente» (no está en las listas A y B) |

## Recuento del borrador

| Código | Fichas |
|---|---:|
| R | 51 |
| F-B | 28 |
| S-ref | 27 |
| S-func | 27 |
| S-prog | 26 |
| S-fuente | 26 |
| F | 5 |
| D | 4 |
| E-038 | 2 |
| E-041, E-042, E-048 | 1 cada una |
| C | 1 |
| D6 | 1 |
| **Total** | **201** |

**Lo que dice el recuento**: con el criterio, casi ninguna ficha pasa a caso sin más. Lo que decide el número es D3
(las 51 R, casi todas de taludes) y lo que llegue de la lista B (28 F-B).

## Hallazgos del reparto

- **017-04 cerró como «sin fuente» fichas cuya fuente sí se busca.** VER-GW-01 pide Harr (1990), y VER-SLP-37, -40
  y -114 (con su pareja -39) piden Duncan y Wright (2005): las dos están en la lista B, por 017-02, 017-03 y 020-09.
  Aquí van como F-B.
- **VER-STR-18 ya está cubierta**: la zapata circular sobre Tresca la validan 010, 015 y 060 contra Cox et al.
  (1961), y la referencia de la ficha (Terzaghi y Peck 1967) es aproximada.
- **VER-DYN-03 y VER-DYN-09 ya son identidades en la suite** (spec 028, D26), sin carpeta de caso. DYN-03 podría
  tenerla; DYN-09 no tiene referencia.
- **VER-DYN-04 pide la misma fuente que DYN-05** (Chopra 1995), que 028-12 no nombraba para ella.
- **VER-SLP-109 y -80** son parejas de fichas con caso (022 y 023): no les hace falta otro.
- *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **ocho fichas tienen un SRF de la referencia
  en duda o sin valor calculado** (`_inventario/diferencias_manual.csv` de la carpeta
  `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, dictámenes «En duda» y «El cálculo no vale»;
  `spec/analisis-reproduccion-2026-12-29.md`, §3). Son SLP-18, 28, 29, 51 y 64, y JNT-14, en duda (11 modelos), y
  JNT-03 y JNT-05, sin valor calculado. El valor publicado manda, y mientras la 052 no dé la causa no se usa ninguno
  de los dos ([REP-32](../../pendientes.md#p-rep-32)). Las parejas SLP-84 y SLP-89 esperan con ellas. Las cifras de
  la tabla son «publicado frente a referencia», del CSV.

## La tabla

| Ficha | Referencia (índice) | Propuesta | Motivo |
|---|---|---|---|
| EJ-EXC-01 | campo | S-ref | referencia de campo sin el exponente, p_ref, R_f ni K0 (026-03) |
| EJ-SEE-01 | aproximada + sin referencia | D6 | caso I: la teoría del ángulo es una cuenta de la reproducción, sin fuente; la anisotropía ya tiene su identidad en la suite (D6). Caso II: cotas ilegibles |
| EJ-SEE-02 | sin referencia | S-ref | sin referencia (017-12) |
| EJ-SEE-03 | otro programa | S-prog | otro programa; campos aleatorios cerrados (017-06, 027-01) |
| EJ-SEE-04 | sin referencia | S-ref | sin referencia (017-06) |
| EJ-THM-01 | numérica publicada + campo | S-fuente | sin los datos de Yan et al. (2019) (029-04, 033-14); la reproducción pide reabrir 029-04 (decide la propietaria) |
| EJ-THM-02 | sin referencia | S-ref | sin referencia (033-14, 034-06) |
| EJ-THM-03 | sin referencia | S-ref | sin referencia (033-14, 034-06) |
| EJ-THM-04 | numérica publicada | S-func | bloqueo por hielo cerrado (034-02, 034-06) |
| EJ-THM-05 | numérica publicada | S-ref | sin referencia (033-14, 034-06) |
| EJ-THM-06 | numérica publicada | S-fuente | Carvalho y Zivković (2018) fuera de las listas A y B (030-08) |
| EJ-THM-07 | sin referencia | S-ref | «ninguna validación posible» (035-06) |
| EJ-THM-08 | sin referencia | S-ref | «ninguna validación posible» (035-06) |
| EJ-UNS-01 | numérica publicada + otro programa + campo | E-038 | comparación tras la 038 (016-01, REP-05) y la 048 (la lluvia en el tiempo, 018-09); la reproducción lo dejó «no validable todavía» |
| VER-CON-03 | analítica | F-B | Booker (1974), lista B (019-01) |
| VER-CON-06 | numérica publicada + analítica | S-fuente | Mandel, Terzaghi y Lewis y Schrefler fuera de las listas (019-14) |
| VER-CON-07 | sin referencia | E-041 | la consolidación desacoplada (018-04, 019-03) se valida con Terzaghi 1D deducido; la ficha no trae referencia |
| VER-CON-08 | sin referencia | S-ref | sin referencia; en dos dimensiones Terzaghi no basta (E-041 solo si aparece una) |
| VER-CON-10 | experimental + numérica publicada | S-fuente | Liakopoulos y Lewis y Schrefler (019-02) |
| VER-CON-11 | analítica | S-func | el modelo 3 pide el peso que depende de la saturación (018-11, cerrada); los modelos 1 y 2 (hidrostática y Bishop) ya los cubre el 046 |
| VER-DYN-03 | analítica | C | analítica (primer modo de la viga biapoyada y 1 GDL); ya es identidad en la suite (028, D26); la fuente de la fórmula, por confirmar en T1 (la ficha cita el manual de otro programa) |
| VER-DYN-04 | analítica | F | Chopra (1995), como DYN-05: «sin conseguir ni buscar» en la bibliografía |
| VER-DYN-05 | analítica | F | Chopra (1995), «sin conseguir ni buscar» en la bibliografía (028-12) |
| VER-DYN-06 | otro programa | S-prog | solo se compara con otro programa |
| VER-DYN-07 | aproximada | S-ref | su periodo no sale de sus datos (028, hallazgo; 028-12) |
| VER-DYN-09 | sin referencia | S-ref | sin referencia; ya es identidad en la suite (028, D26) |
| VER-DYN-11 | analítica + otro programa | S-fuente | sin la solución de su fuente (028-10) |
| VER-DYN-12 | otro programa | S-func | amortiguamiento histerético cerrado (028-03) |
| VER-DYN-13 | analítica + otro programa | S-fuente | Miller (1978) (028-11) |
| VER-DYN-15 | aproximada + otro programa | S-fuente | sin la solución de su fuente (028-10) |
| VER-DYN-16 | otro programa | S-prog | solo otros programas (028-13) |
| VER-DYN-17 | otro programa | S-prog | solo otros programas (028-13) |
| VER-DYN-18 | otro programa | S-func | licuefacción cerrada (028-02, 019-15) |
| VER-GW-01 | analítica | F-B | Harr (1990): 017-04 la cerró, pero Harr está en la lista B por 017-02/03 (hallazgo) |
| VER-GW-02 | analítica + numérica publicada | S-fuente | Streeter (1948) (017-04) |
| VER-GW-05 | otro programa | S-prog | solo otro programa |
| VER-GW-06 | numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-GW-07 | numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-GW-08 | numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-GW-09 | aproximada + otro programa | S-prog | solo otro programa |
| VER-GW-10 | aproximada + numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-GW-11 | otro programa | S-prog | solo otro programa |
| VER-GW-12 | analítica + aproximada | F-B | Harr (1990), lista B (017-03); Dupuit/Thiem para 13 y 16 si no llega |
| VER-GW-13 | analítica + aproximada | F-B | Harr (1990), lista B (017-03); Dupuit/Thiem para 13 y 16 si no llega |
| VER-GW-16 | analítica | F-B | Harr (1990), lista B (017-03); Dupuit/Thiem para 13 y 16 si no llega |
| VER-GW-19 | otro programa | S-prog | solo otro programa |
| VER-GW-20 | numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-GW-21 | numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-GW-22 | numérica publicada | S-fuente | Lam y Fredlund, Fredlund y Rahardjo, Clement, Gureghian fuera de las listas (018-14) |
| VER-JNT-01 | aproximada + otro programa | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-02 | aproximada + numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-03 | numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09); **sin valor calculado (REP-32)**: no converge en ninguna prueba; espera a la 052 (D3) |
| VER-JNT-04 | numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-05 | numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09); **sin valor calculado (REP-32)**: no converge en ninguna prueba; espera a la 052 (D3) |
| VER-JNT-06 | numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-07 | numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-08 | otro programa | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-09 | numérica publicada + aproximada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-10 | numérica publicada + aproximada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-11 | numérica publicada + aproximada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-12 | numérica publicada + aproximada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-13 | numérica publicada + aproximada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-14 | numérica publicada + aproximada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09); **SRF de la referencia en duda (REP-32)**: 0,89 frente a 1,02; espera a la 052 (D3) |
| VER-JNT-15 | numérica publicada + aproximada + otro programa | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-16 | experimental + numérica publicada | S-func | redes estadísticas cerradas (015-04) y fuentes fuera de las listas (015-09) |
| VER-JNT-17 | otro programa | S-prog | solo otro programa |
| VER-JNT-18 | otro programa | S-prog | solo otro programa |
| VER-JNT-19 | otro programa | S-prog | solo otro programa |
| VER-JNT-20 | otro programa | S-prog | solo otro programa |
| VER-JNT-21 | otro programa | S-prog | solo otro programa |
| VER-JNT-22 | experimental | S-func | ley hiperbólica cerrada (015-01) |
| VER-SLP-02 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-71 |
| VER-SLP-03 | otro programa + numérica publicada | S-prog | comparación con ACADS 1(d) (020-09) |
| VER-SLP-04 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-73 |
| VER-SLP-05 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-75 |
| VER-SLP-06 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-76 |
| VER-SLP-07 | otro programa + numérica publicada | F-B | Giam y Donald (1989), lista B (010-03) |
| VER-SLP-08 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-09 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-102 | otro programa + numérica publicada | S-ref | datos incompletos o de otro programa |
| VER-SLP-103 | otro programa + numérica publicada | S-ref | «cómo se modela, sin documentar» (020-09) |
| VER-SLP-104 | otro programa + numérica publicada | S-ref | la ficha no coincide con su fuente (010-05) |
| VER-SLP-105 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-106 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-107 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-108 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-109 | otro programa + numérica publicada | D | pareja de VER-SLP-35 (caso 022) |
| VER-SLP-111 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-112 | otro programa | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-38 |
| VER-SLP-113 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-42 |
| VER-SLP-114 | otro programa + numérica publicada | F-B | Duncan y Wright (2005): 017-04 las cerró, pero se busca por 020-09 (hallazgo) |
| VER-SLP-115 | otro programa + numérica publicada | R | anomalía: un 9 % por debajo de Taylor, que el caso 018 no reproduce (009-07); pareja de VER-SLP-47 |
| VER-SLP-116 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-41 |
| VER-SLP-117 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-43 |
| VER-SLP-118 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-44 |
| VER-SLP-119 | otro programa + numérica publicada | F-B | Duncan y Wright (2005), lista B (020-09) |
| VER-SLP-11 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-79 |
| VER-SLP-120 | otro programa + numérica publicada | E-048 | desembalse rápido (010-08, spec 048) |
| VER-SLP-13 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-81 |
| VER-SLP-15 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-82 |
| VER-SLP-16 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-17 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-83 |
| VER-SLP-18 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-84; **SRF de la referencia en duda (REP-32)**: publicado 1,34, referencia 1,47 con 500 iteraciones y 0,61 con 100; espera a la 052 (D3) |
| VER-SLP-19 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-85 |
| VER-SLP-20 | analítica + otro programa + numérica publicada | F-B | Chen (1975), lista B (009-07) |
| VER-SLP-22 | otro programa | R | SSR frente a un factor publicado: D3 |
| VER-SLP-23 | otro programa + campo | S-ref | caso de campo (020-09) |
| VER-SLP-25 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-26 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-27 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3 |
| VER-SLP-28 | numérica publicada + otro programa | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-89; **SRF de la referencia en duda (REP-32)**: H = 61 m, 1,64 frente a 1,40; H = 62 m, 1,55 frente a 1,41; espera a la 052 (D3) |
| VER-SLP-29 | numérica publicada + otro programa | R | títulos intercambiados en el manual (índice); 020-02 cerró otras formas de grieta; **SRF de la referencia en duda (REP-32)**: arcilla, 0,99 frente a 0,525; espera a la 052 (D3) |
| VER-SLP-30 | numérica publicada + otro programa | S-ref | ley sin documentar, Perry 1993 (020-09; 027-01) |
| VER-SLP-32 | numérica publicada + otro programa | F-B | Baker (2003), lista B (020-09) |
| VER-SLP-33 | otro programa + numérica publicada | R | títulos intercambiados en el manual (índice); 020-02 cerró otras formas de grieta |
| VER-SLP-37 | otro programa + numérica publicada | F-B | Duncan y Wright (2005): 017-04 las cerró, pero se busca por 020-09 (hallazgo) |
| VER-SLP-38 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-112 |
| VER-SLP-39 | otro programa + numérica publicada | F-B | Duncan y Wright (2005): 017-04 las cerró, pero se busca por 020-09 (hallazgo) |
| VER-SLP-40 | otro programa + numérica publicada | F-B | Duncan y Wright (2005): 017-04 las cerró, pero se busca por 020-09 (hallazgo) |
| VER-SLP-41 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-116 |
| VER-SLP-42 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-113 |
| VER-SLP-43 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-117 |
| VER-SLP-44 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-118 |
| VER-SLP-45 | otro programa + numérica publicada | F-B | Duncan y Wright (2005), lista B (020-09) |
| VER-SLP-47 | otro programa + numérica publicada | R | anomalía: un 9 % por debajo de Taylor, que el caso 018 no reproduce (009-07); pareja de VER-SLP-115 |
| VER-SLP-48 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-49 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-50 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-51 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03); **SRF de la referencia en duda (REP-32)**: 1,00 frente a 0,83; espera a la 052 (D3) |
| VER-SLP-52 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-53 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-54 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-55 | otro programa + numérica publicada | F-B | Leshchinsky y Han (2004), lista B (016-03) |
| VER-SLP-56 | otro programa + numérica publicada | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-57 | otro programa + numérica publicada | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-58 | otro programa + numérica publicada | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-59 | otro programa + numérica publicada | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-60 | aproximada + otro programa | F-B | Benz et al. (2008), lista B (009-01) |
| VER-SLP-61 | numérica publicada + otro programa | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-62 | otro programa | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-63 | numérica publicada + otro programa | R | SSR frente a un factor publicado: D3 |
| VER-SLP-64 | numérica publicada + otro programa | S-ref | datos incompletos o de otro programa; **SRF de la referencia en duda (REP-32)**: casos 7 a 11, 7–9 % por debajo del publicado; espera a la 052 (D3) |
| VER-SLP-65 | numérica publicada + otro programa | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-66 | numérica publicada + otro programa | R | SSR frente a un factor publicado: D3 |
| VER-SLP-71 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-02 |
| VER-SLP-72 | otro programa + numérica publicada | S-prog | comparación con ACADS 1(d) (020-09) |
| VER-SLP-73 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-04 |
| VER-SLP-74 | otro programa + numérica publicada | S-prog | no validables (009-07): comparación, sin coordenadas o círculo prefijado |
| VER-SLP-75 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-05 |
| VER-SLP-76 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-06 |
| VER-SLP-77 | otro programa + numérica publicada | F-B | Giam y Donald (1989), lista B (010-03) |
| VER-SLP-79 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-11 |
| VER-SLP-80 | otro programa + numérica publicada | D | pareja de VER-SLP-12 (caso 023) |
| VER-SLP-81 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-13 |
| VER-SLP-82 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-15 |
| VER-SLP-83 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-17 |
| VER-SLP-84 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-18, que espera a la 052 (REP-32; D3, D4) |
| VER-SLP-85 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-19 |
| VER-SLP-86 | analítica + numérica publicada + otro programa | F-B | Chen (1975), lista B (009-07) |
| VER-SLP-88 | otro programa + numérica publicada | D | pareja de SLP-24 (caso 037, comparación); 016-03 |
| VER-SLP-89 | otro programa + numérica publicada | R | SSR frente a un factor publicado: D3; pareja de VER-SLP-28, que espera a la 052 (REP-32; D3, D4) |
| VER-SLP-90 | otro programa + numérica publicada | S-func | grieta con geosintético cerrada (020-11) |
| VER-SLP-91 | otro programa + numérica publicada | S-ref | ley sin documentar, Perry 1993 (020-09; 027-01) |
| VER-SLP-92 | otro programa + numérica publicada | S-ref | ley sin documentar, Perry 1993 (020-09; 027-01) |
| VER-SLP-93 | otro programa + numérica publicada | S-ref | «cómo se modela, sin documentar» (020-09) |
| VER-SLP-95 | numérica publicada + otro programa | F-B | Baker (2003), lista B (020-09) |
| VER-SLP-96 | numérica publicada + otro programa | S-ref | datos incompletos o de otro programa |
| VER-SLP-97 | otro programa + numérica publicada | S-ref | «cómo se modela, sin documentar» (020-09) |
| VER-SLP-98 | otro programa + numérica publicada | S-ref | «cómo se modela, sin documentar» (020-09) |
| VER-SLP-99 | otro programa + numérica publicada | E-042 | clavos en el SSR (020-10, spec 042) y Pockoski y Duncan (2000), lista B (014-03) |
| VER-STR-10 | aproximada | F-B | Zingoni (1997), lista B (013-01) |
| VER-STR-11 | otro programa | S-prog | solo otro programa |
| VER-STR-17 | aproximada | F | cotas de Davis, Gunn, Mair y Seneviratne (1980), por conseguir |
| VER-STR-18 | analítica + aproximada | D | la zapata circular sobre Tresca ya la validan 010, 015 y 060 (Cox et al. 1961); la referencia de la ficha (Terzaghi y Peck 1967) es aproximada |
| VER-STR-19 | analítica | R | «Prandtl's solution» de dos estratos (Boulbibane et al. 2005; Das 2007), por ver en T1 si es cerrada |
| VER-STR-22 | aproximada | F | ábaco de Meyerhof (1957), aproximado y leído en una figura; por conseguir |
| VER-STR-23 | numérica publicada + analítica | F | cotas de Merifield et al. (1999), por conseguir; el homogéneo (Nc = 2 + π) ya lo valida el 008 |
| VER-STR-24 | analítica | S-fuente | Chen (2007/2008) (015-09) |
| VER-STR-32 | sin referencia | S-ref | sin referencia (019-14) |
| VER-THM-02 | otro programa | S-prog | otro programa; con 029-03 (spec 041) sería una comparación |
| VER-THM-06 | numérica publicada | F-B | Coutts y Konrad (1994), lista B (033-12) |
| VER-THM-09 | numérica publicada | S-func | convección natural cerrada (034-01) |
| VER-THM-10 | numérica publicada + campo | S-ref | datos en gráficas (035-13) |
| VER-THM-13 | otro programa | S-ref | datos en gráficas (035-13) |
| VER-THM-14 | otro programa | S-ref | datos en gráficas (035-13) |
| VER-XFM-01 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-02 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-03 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-04 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-05 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-06 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-07 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-08 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-09 | otro programa + numérica publicada | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-10 | otro programa | S-fuente | geometría completa no publicada (031-12) |
| VER-XFM-11 | otro programa | S-func | el flujo a lo largo de la junta, cerrado (036-07) |
| VER-XFM-12 | otro programa | S-func | la junta «seca», cerrada (036-06) |
| VER-XFM-13 | otro programa | S-func | drenes cerrados (017-10, 019-09, 036-02) |
| VER-XFM-14 | otro programa | S-prog | otro programa; los contornos sobre un elemento cortado van a la 042 (036-09) |
| VER-XFM-15 | otro programa | E-038 | otro programa; no termina deslizando (REP-06, spec 038) |
| VER-XFM-16 | otro programa | S-func | revestimiento cortado por XFEM, cerrado (031-08) |
