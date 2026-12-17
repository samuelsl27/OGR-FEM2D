# Spec 008 — Leyes de la fase 2

> **Aprobada (2026-12-03)**, con D1–D16 tal como se propusieron (la propietaria: «haz commit y
> empezamos»). Fase 2 del plan de desarrollo (`spec/constitution/plan_de_desarrollo.md`, «Spec 008 —
> Leyes de la fase 2»). Solo el **qué** y el **porqué**; el cómo, en `plan.md`. Las dudas del
> borrador (2026-11-23) son ahora las decisiones D1–D16. Versiones (D16):
> **v0.0.18** (parte A, el contrato y el Mohr-Coulomb completo en el motor), **v0.0.19** (parte B,
> Drucker-Prager y Hoek-Brown generalizado) y **v0.0.20** (parte C, el modelo, los resultados y la
> interfaz).
>
> **Cerrada el 2026-12-05 por la propietaria**, con las tareas T0 a T21 hechas (v0.0.18 a v0.0.25)
> y todos los criterios de finalización marcados. Lo que se decidió con ella durante la spec, fuera
> de D1–D16: la caída frágil la decide el solver (D5 bis); los huecos frágiles, con la simetría
> axial impuesta y la malla de 128 elementos (casos 011 y 012); Hoek-Brown en axisimetría, abierto
> a un modelo (D12 enmendada); las zapatas desde el modelo, como tres casos nuevos (013 a 015); y
> el coste por iteración, aceptado como quedó. Lo que la spec deja a otras, en
> `docs/changelog/CHANGELOG_v0.0.25.md` («El cierre»); lo que salió distinto de lo previsto, en
> `plan_de_desarrollo.md` («Spec 008») y en los changelog de esas versiones. Subida el mismo día:
> la CI de `9bd87f6`, en verde en las tres plataformas (run 47494514842).

## La revisión (2026-12-03)

- [x] **Contrastada con el código y con las specs cerradas desde el borrador** (007, cerrada el
  2026-11-29). Lo que hay hoy:
  - `engine/reference/mohr_coulomb.py` y `rust/src/mohr_coulomb.rs`: el Mohr-Coulomb perfecto de
    dSN §8.2 (c, φ, ψ; plano, aristas, vértice; tangente consistente), **solo en deformación plana**:
    `update` recibe tres deformaciones, y en axisimetría Rust lo rechaza (`refuse_plasticity`).
    Desde la 007, con la tolerancia del orden medida contra la escala del tanteo (T5a) y probado
    como Tresca con φ = ψ = 0 (T1);
  - **la interfaz del motor no lleva variables de estado**: `Prepared.update(start, du)` recibe las
    tensiones del principio del escalón y devuelve tensiones, fuerzas, `plastic` (un booleano por
    punto) y tangentes; `MATERIAL_COLUMNS` tiene seis columnas (tipo, E, ν, c, φ, ψ). Una ley con
    residual, o cualquiera de la fase 5, **no cabe** sin ampliarla, y eso toca `rust/` (D2);
  - `engine/model.py`, `Material.law` es `Elastic | MohrCoulomb`; la validación ya rechaza la
    plasticidad fuera de T6 en deformación plana (`plasticity_not_validated`, spec 002, D6);
  - **el modelo de usuario sigue siendo solo elástico** (004, D9): `model.Material` tiene E, ν, peso
    y carga inicial. El Mohr-Coulomb **llega al modelo con esta spec** (lo dicen la 004, D9, y la
    007, D6: STR-05 no tiene todavía `modelo.ogrfem2d`). Los ajustes del cálculo ya viven en el
    modelo (007, D9) y, con un material plástico, `translate.stage_settings` ya pasa los siete al
    motor (probado en la función, 007 T11); hoy no lo ejerce ningún modelo;
  - la importación de OGR Slip2D no trae la resistencia (`import_slip2d.py`, «no law of this
    version uses it (spec 008)»);
  - el `.h5` guarda por fase `plastic` (un booleano por punto); la 005 dejó «la plastificación como
    resultado propio» a la fase 2 y **el factor de resistencia a esta spec** (005, D4). Ninguna
    magnitud del catálogo (`results/quantities.py`) lo usa;
  - **el hallazgo de la T13 de la 007**, sin corregir y reproducido en el código: `solve_stage`
    decide que una fase «no cambia nada» por su residuo (`NO_LOAD`, 1e-12 de la mayor fuerza),
    y el que deja una fase plástica convergida con 1e-7 es cien mil veces mayor (D14);
  - las variantes del motor en producción son la referencia y Rust (la de NumPy es de `poc/`).
- [x] **Mirados el núcleo (v0.2.13 instalada; `main` en 0.2.18.dev0) y OGR Slip2D.**
  - `ogr_core.materials` tiene los **criterios de equilibrio límite**: envolventes τ(σ'n) en
    compresión positiva (`MohrCoulomb`, `HoekBrown`, `GeneralizedHoekBrown` con la inversión de
    Balmer corregida de HCC 2002, ecs. 8–10, `PowerCurve`, `ShearNormalFunction` y otros 18), con
    `tensile_strength()` (en GHB, s σci/mb). **Ninguna ley elastoplástica**, ni Drucker-Prager, ni
    dilatancia, ni residual, ni corte a tracción. **Ningún ajuste ni conversión a GHB.** El contrato
    `StrengthModel` es de dovelas y no sirve de modelo para el de aquí;
  - `ogr_core.materials.calculate_hoek_brown(gsi, mi, d)` da mb, s y a por HCC 2002 (ecs. 3–5), con
    D acotado a 1.999 y el aviso en `notes`: **se usa desde aquí** (D8), no se copia;
  - de `v0.2.13` a `main` no ha cambiado nada en `materials`: no hace falta subir la fijación;
  - OGR Slip2D ofrece los 23 criterios del núcleo y una calculadora de GSI que escribe mb, s y a sin
    guardar GSI, mi ni D. No tiene residual, tracción por material ni conversión a GHB.
- [x] **Fuentes leídas o localizadas** (2026-12-03; páginas en `plan.md`, «Formulación»):
  - **dSN** (de Souza Neto, Perić y Owen 2008): Mohr-Coulomb en invariantes, ec. (6.119), y Lode,
    (6.97); **Drucker-Prager** completo: la superficie (6.120)–(6.121), los tres ajustes a
    Mohr-Coulomb (exterior 6.122, interior 6.123, **deformación plana 6.124**, que remite a Drucker
    y Prager 1952), el potencial (6.162)–(6.166), el retorno §8.3 con SUDP y la tangente con CTDP.
    **Errata nueva**: en p. 327 (8.118)–(8.120) α y β tienen las barras cambiadas frente a (8.107) y
    a SUDP (líneas 114–115); manda SUDP. **Y dos casos con solución publicada** (leídos sobre el
    texto el 2026-12-03): la zapata corrida de §8.4.3 con φ = 20° (Mohr-Coulomb asociado y con
    ψ = 10°, y los tres conos de Drucker-Prager) frente a **Prandtl, P_lim/c ≈ 14.8** (ec. 8.150);
    y la **zapata circular de §8.4.4, en axisimetría**, Mohr-Coulomb con φ = 20°, frente a **Cox et
    al. (1961), P_lim/c ≈ 20.1** (ec. 8.153). dSN no trae corte a tracción, ni Hoek-Brown, ni
    ablandamiento frágil, ni factor de resistencia;
  - **Clausen (2007)**: el **Mohr-Coulomb modificado** (Mohr-Coulomb más Rankine, el «tension
    cut-off»), §5.5, págs. 53–58: f_R = σ1 − σt, ec. (5.25), con **σ1 la mayor y tracción
    positiva**, nueve regiones de retorno (fig. 5.9, tabla 5.4), tangente (§5.5.2); y el **Hoek-Brown
    generalizado con a cualquiera**, cap. 6 y apéndice E (Clausen y Damkilde): criterio (6.7),
    potencial (6.13) con mg, retornos a la superficie, a la arista y al vértice, tangente (§6.5),
    y un túnel con valores de Sharan (2005) (§6.7.1, cita secundaria);
  - **Drucker y Prager (1952)**, ec. (10), p. 159: el original del ajuste en deformación plana;
    **Hoek, Carranza-Torres y Corkum (2002)**: GHB, GSI, σt (ec. 7), Balmer corregido; **Hoek (1990)**
    y **Davis y Selvadurai (2002)**; **Cai et al. (2007)**, que describe el salto frágil a residual
    pero no da algoritmo. Estaban fuera de `Referencias/Bibliografia`; desde el 2026-12-03, en ella;
  - **Conseguidas por la propietaria el 2026-12-03** (la bibliografía, ordenada ese día por temas):
    **Hoek y Brown (1980)**, *Underground Excavations in Rock*, con la zona rota de un túnel en
    Hoek-Brown frágil, ecs. (93)–(109); **Park y Kim (2006)**, que escribe las tensiones de la zona
    plástica de un hueco en **Mohr-Coulomb y Hoek-Brown frágil-plásticos** (de Brown et al. 1983) y
    sus desplazamientos; **Sharan (2003)** (Hoek-Brown frágil); **Carranza-Torres (2004)** (GHB con
    a ≥ 0.5); **Hoek y Martin (2014)** (la tracción de Hoek-Brown); Yu (2006), *Plasticity and
    Geotechnics*; y Park et al. (2008) (ablandamiento, para la 024);
  - **No están**: Reed (1986), Brown et al. (1983), Balmer (1952), Cox et al. (1961), Chen (1975),
    Ottosen y Ristinmaa (2005), Owen y Hinton (1980), Pietruszczak (2010); ninguna bloquea ya.
    **Ninguna fuente, ni local ni citada, da un algoritmo de integración frágil** (D5) **ni el
    factor de resistencia** (D10).
- [x] **Fichas releídas** (su «Seguimiento», vacío en todas):
  - **VER-STR-30** (Reed 1986) **es incoherente**: con su tabla (c = 30 MPa, φ = 30°, q = 30 MPa) la
    resistencia a compresión es 2c cos φ/(1 − sin φ) = 103.9 MPa > 2q = 60 MPa y **el hueco no
    plastifica**; sus gráficas cuadran con r0 = 4 m y q ≈ 100 MPa. Su límite de tracción no se
    activa (todo en compresión) y solo cae la cohesión. Es asociado (ψ = φ);
  - **VER-STR-03** (Hoek-Brown frágil, a = 0.5): coherente (σc √s = 6.2 MPa ≪ 2P0); solo gráficas;
    la dilatancia «0, 30» es ambigua, pero las tensiones del hueco no dependen de ella;
  - **SLP-56 a 58** son una **comparación** (Pruska 2003 publica otros programas) y no documentan
    el ajuste del cono; **SLP-60** no da σci ni D (no se puede reproducir). Las dos son de la 009;
  - **ninguna ficha valida el corte a tracción** ni Drucker-Prager con referencia externa; dSN §8.4.3
    sí lo hace con Drucker-Prager (D13).
- [x] **Las specs que dependen de esta**, releídas: la **009** pide la copia con la resistencia
  reducida y deja abierta la regla de cada ley; la **020** deja abierta la conversión a GHB frente a
  un Mohr-Coulomb instantáneo; la **011** (ampliada) pregunta si la 008 trae el aviso de su RF-14
  (ψ < φ) y lleva un término viscoso en el retorno; la **024** espera la axisimetría (CNS-01 son
  triaxiales) y el corte a tracción para su casquete; la **025** quiere un modo de rotura
  ampliable más allá de corte y tracción.
- [x] Las dudas, convertidas en decisiones (D1–D16), **aprobadas el 2026-12-03** tal como se
  propusieron.

## Depende de

- Spec 007 (cerrada): el criterio de colapso (D2), los valores por defecto del cálculo, la búsqueda
  lineal, los ajustes del cálculo en el modelo y el caso 008 con su malla de faja.
- Spec `004-modelo-y-proyecto`: el material del modelo, el archivo y la importación de Slip2D.
- Spec `005-resultados`: el `.h5`, el catálogo de magnitudes y **el factor de resistencia** (su D4):
  la forma de Mohr-Coulomb en invariantes, dSN ec. (6.119), pág. 166 (tracción positiva; Lode,
  ec. 6.97); el cociente que define el factor no tiene fuente (D10).
- Spec `006-interfaz-y-calculo`: el diálogo de materiales y la interpretación.
- **La 011 en sentido contrario**: con ψ < φ el problema puede perder la elipticidad (hallazgo de la
  007, RF-8). Los casos de esta spec son asociados (D13) para no depender de ella.

## Contexto y objetivo

El motor tiene un único Mohr-Coulomb perfecto, sin límite de tracción ni resistencia residual, solo
con T6 en deformación plana (spec 002, D6), y el modelo de usuario es solo elástico. Los casos de la
fase 2 piden más: casi todos los taludes trabajan con una resistencia a tracción (la grieta de la 020
es una zona sin ella), STR-30 es un Mohr-Coulomb frágil-plástico, STR-03 un Hoek-Brown frágil,
SLP-56 a 58 comparan Mohr-Coulomb con Drucker-Prager en el SSR y SLP-60 es un Hoek-Brown
generalizado en un talud.

Ninguno de los manuales de teoría describe la integración de tensiones (T00 §3.1, duda 6 de S06):
cada ley sale de la literatura (dSN, Clausen 2007), con su referencia en Python como oráculo
(ADR-0001) y su prueba en un punto de Gauss (regla 8). El contrato común de ley se diseña ya
pensando en la fase 5 y en el SSR, que necesita copias de la ley con otros parámetros. Y con las
leyes, el material plástico llega al modelo, al archivo, a la importación de Slip2D, al diálogo y a
los resultados.

## Usuarios / actores

- **Ingeniero de taludes y de túneles**, que elige el criterio que usa en la práctica.
- **Investigador**, que añadirá leyes de la fase 5 sobre el mismo contrato.
- **La spec 009**, que reduce la resistencia de cada ley; **la 020**, que convierte la curva potencial.
- **Los tests**, que usan la referencia en Python como oráculo de Rust.
- **Agente vía MCP**, que define el material por la misma operación que el diálogo.

## Historias de usuario

- H1: Como ingeniero quiero un Mohr-Coulomb con resistencia a tracción, residual y dilatancia, para
  modelar roca frágil y taludes con zona sin tracción.
- H2: Como ingeniero de roca quiero un Hoek-Brown generalizado definido por GSI, mi y D, con pico y
  residual, para usar los parámetros del macizo como los publica la fuente.
- H3: Como ingeniero quiero un Drucker-Prager con su ajuste a Mohr-Coulomb documentado, para
  comparar con los casos publicados que lo usan.
- H4: Como investigador quiero un contrato de ley único y documentado, para añadir una ley nueva sin
  tocar el resto del motor.
- H5 (nueva): Como ingeniero quiero ver qué puntos han plastificado, por corte o por tracción, y si
  están en residual, para entender el mecanismo.
- H6 (nueva): Como ingeniero que viene de OGR Slip2D quiero que su archivo traiga la resistencia de
  cada material, para no volver a escribirla.

## Requisitos funcionales (EARS)

**Leyes**

- RF-1: EL SISTEMA integra Mohr-Coulomb completo: el corte a tracción de Rankine (D3), valores de pico
  y residuales con caída a residual tras la primera plastificación (D5) y dilatancia (D6), en
  deformación plana y en axisimetría (D12).
- RF-2: EL SISTEMA integra Drucker-Prager perfectamente plástico, dado por c, φ y ψ con el ajuste a
  Mohr-Coulomb elegido (D7); el ajuste, su fuente y los parámetros que resultan van con el resultado.
  *Modificado (D7): sin residual ni tracción, que ningún caso pide.*
- RF-3: EL SISTEMA integra Hoek-Brown generalizado (a cualquiera) con pico y residual, definido por
  σci, mb, s y a o por GSI, mi y D, con su dilatancia (D8); la tracción es la del propio criterio.
- ~~RF-4~~: *La conversión de una envolvente no lineal a GHB pasa a la spec 020 (D9).*

**Cada ley**

- RF-5: Cada ley tiene su referencia en Python, su tangente consistente comprobada contra su derivada
  numérica, su prueba en un punto de Gauss contra su fuente (regla 8) y su identidad con Rust del
  orden de 1e-10 (ADR-0001).
- RF-6: CUANDO un punto plastifica, EL SISTEMA guarda su modo (corte, tracción o los dos) y si está en
  residual (D11), para los resultados y para el factor de resistencia.
- RF-7: SI los parámetros están fuera del dominio de la fuente (dilatancia mayor que el rozamiento,
  residual mayor que pico, tracción fuera de su rango, parámetros de Hoek-Brown fuera de rango),
  ENTONCES EL SISTEMA lo rechaza con el material y el parámetro, sin corregirlo en silencio.

**Contrato común**

- RF-8: EL SISTEMA define un contrato único de ley (D1): recibe la tensión, las variables de estado y
  el incremento de deformación del punto; devuelve la tensión, las variables de estado, el modo y la
  tangente; y sabe dar una copia con otros parámetros (la regla de reducción de cada ley es de la
  009).
- RF-9: El contrato trabaja en tracción positiva (regla 10) y no conoce unidades de usuario ni la
  interfaz (regla 11); las fórmulas de las fuentes que usan compresión positiva se reescriben en un
  solo sitio, con un test de signo por ley.

**Elementos y análisis**

- RF-10: EL SISTEMA admite Mohr-Coulomb en axisimetría, validado con la zapata circular (D12, D13);
  las demás leyes en axisimetría y todas con T3 se siguen rechazando con un error.
  *Modificado (v0.0.22, D12 enmendada): también Hoek-Brown en axisimetría, validado con el hueco
  frágil del caso 012; Drucker-Prager en axisimetría y todas con T3 se siguen rechazando.*
- RF-11: Cada opción (límite de tracción, residual, ajuste de Drucker-Prager, dilatancia) tiene su test
  que mueve el número (regla 7) y su valor por defecto a la vista (regla 12).
- RF-12 (nuevo, el hallazgo de la 007): CUANDO una fase no cambia nada respecto a la anterior,
  EL SISTEMA no la resuelve y lo dice, también después de una fase plástica (D14).
- RF-13 (nuevo, el RF-14 de la 011): CUANDO un material tiene dilatancia menor que la de flujo
  asociado (ψ < φ; en Hoek-Brown, mg < mb), EL SISTEMA avisa de que el resultado puede depender de
  los escalones y de la malla (hallazgo de la 007, RF-8) (D6).

**Modelo, resultados e interfaz** (nuevos: lo que la 004, la 005 y la 006 dejaron aquí)

- RF-14: EL SISTEMA guarda en el modelo la ley de cada material con sus parámetros, en el
  `.ogrfem2d` (versión 3, que lee la 1 y la 2), con su edición, su operación y su huella (D15).
- RF-15: CUANDO se abre un archivo de OGR Slip2D, EL SISTEMA trae la resistencia de los materiales
  cuyo criterio tiene ley aquí (Mohr-Coulomb, Hoek-Brown y GHB) y dice cuáles no (D15).
- RF-16: EL SISTEMA da, por fase, el estado de plastificación de cada punto (corte, tracción,
  residual) y el factor de resistencia (D10), en las consultas, en la interpretación y en el informe.
- RF-17: El diálogo de materiales define cada ley con sus parámetros, sus valores por defecto a la
  vista y la calculadora de GSI, mi y D; todo texto por `tr()` y toda acción en un menú.

## Validación numérica

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| Punto de Gauss, cada ley (RF-5) | dSN §8.2 (MC), §8.3 (DP); Clausen §5.5 (MC con Rankine), cap. 6 (GHB) | Cada región de retorno contra las ecuaciones que debe cumplir, escritas aparte en el test; trayectorias triaxiales de compresión y extensión hasta la superficie; tangente frente a la derivada numérica; identidad Python–Rust |
| **Nuevo**: zapata corrida c–φ (dSN §8.4.3), φ = 20° | Prandtl, P_lim/c ≈ 14.8, en dSN ec. (8.150) | Mohr-Coulomb asociado y Drucker-Prager con el ajuste en deformación plana, frente a 14.8, con la tolerancia fijada antes de medir (D13) |
| **Nuevo**: zapata circular (dSN §8.4.4), axisimetría, φ = 20° | Cox et al. (1961), P_lim/c ≈ 20.1, en dSN ec. (8.153) | Mohr-Coulomb asociado frente a 20.1 (RF-10, D12) |
| `VER-STR-30`, hueco en Mohr-Coulomb frágil-plástico | Park y Kim (2006), §3 (las tensiones, de Brown et al. 1983) y los desplazamientos; Reed (1986), el de la ficha, no está | σr, σθ y ur a lo largo de un radio y el radio plástico, con parámetros propios que plastifiquen (la ficha es incoherente), fijados antes de medir (D13) |
| `VER-STR-03`, hueco en Hoek-Brown frágil | Hoek y Brown (1980), ecs. (93)–(109), y Park y Kim (2006); Sharan (2003), los desplazamientos | σr y σθ a lo largo de un radio y el radio plástico (las tensiones no dependen de la dilatancia) |
| `validacion/casos/002` y `008` | Salençon (1969); Prandtl y Hill en dSN (7.178) | Regresión: con el contrato nuevo, los mismos números (bit a bit) |
| Identidades | — | Residual igual a pico = perfectamente plástico, bit a bit; con T ≥ c cot φ el corte a tracción no actúa (bit a bit con el MC sin él); un ensayo de tracción uniforme llega a σ1 = T y se queda; DP ajustado coincide con MC en su meridiano; GHB con a = 0.5 y s = 0 frente al Hoek-Brown clásico; la copia con los mismos parámetros, bit a bit |

STR-03 y STR-30 traen elementos infinitos en un contorno cercano (fase 3): se modelan con el contorno
fijo lejos y la identidad del dominio finito, como en la D3 bis de la spec 001. Con SSR, estas leyes
se validan en la 009: SLP-56 a 58 (Drucker-Prager; **comparación**) y SLP-60 (GHB; referencia
**aproximada**). Los resultados de elementos finitos de dSN (15.0, 35.7, 17.3, 20.5) **no son valor
esperado**: el valor esperado es el de la solución que citan (14.8 y 20.1).

## Fuentes por conseguir

Buscadas en la red el 2026-12-03 (OpenAlex y las páginas de los editores): todas de pago salvo Hoek y
Martin (2014). **La propietaria consiguió ese día** Hoek y Brown (1980), Sharan (2003),
Carranza-Torres (2004), Park y Kim (2006) y Hoek y Martin (2014), que **desbloquean el residual, STR-30
y STR-03**. Las citas y su carpeta, en `Referencias/Bibliografia/00_LEEME.md`. Siguen sin estar, y
ya no bloquean:

1. **Reed, M. B. (1986)**, *IMA J. Appl. Math.* 36(3), 223–245 (el de la ficha de STR-30), y
   **Brown, E. T., Bray, J. W., Ladanyi, B. y Hoek, E. (1983)**, *J. Geotech. Eng.* 109(1), 15–39 (el
   original de las tensiones de Park y Kim): se citan por Park y Kim (2006), como el caso 008 cita
   Prandtl por dSN.
2. **Cox, Eason y Hopkins (1961)**, *Phil. Trans. R. Soc. A* 254(1036), 1–45, y **Chen (1975)**,
   *Limit Analysis and Soil Plasticity*: los originales de 20.1 y de 14.8, citados por dSN.
3. **Ottosen y Ristinmaa (2005)**, *The Mechanics of Constitutive Modeling*, que Clausen cita para el
   Mohr-Coulomb modificado.

## Requisitos no funcionales

- Una ley nueva no debe hacer más lenta la integración de las demás: medida A/B antes de cerrar cada
  parte, como en la spec 001; el Mohr-Coulomb de los casos 002 y 008, con el mismo coste.
  *No se cumple del todo, y la propietaria lo aceptó el 2026-12-04: la llamada por iteración de Rust
  cuesta de un 6 a un 8 % más en el anillo del caso 002 y de un 5 a un 6 % más en la zapata del 008
  (era un 12 % y un 10 %; lo que queda no se pudo atribuir a ninguna operación; changelog v0.0.22).*
- El Mohr-Coulomb de Rust y el de Python se leen lado a lado (spec 001, criterio 4).
- **Se toca `rust/`** (D2): cada parte que lo toca va en una rama corta `dev/…` elegida por la
  propietaria, con la CI en verde en las tres plataformas antes de fusionar (`AGENTS.md`).

## Casos límite

- φ = 0° (Tresca) y ψ = 0°: el vértice no tiene retorno (spec 001); la superficie de tracción sí.
- La esquina entre la superficie de corte y la de tracción (las regiones de Clausen, tabla 5.4).
- Caída a residual dentro de un escalón; residual igual a pico (perfectamente plástico).
- Hoek-Brown con s = 0 (vértice en el origen) y a distinto de 0.5; D en el borde de su rango.
- Tensión hidrostática y estados en tracción (el factor de resistencia sin cociente definido, D10).
- Ley plástica pedida con T3, o Drucker-Prager en axisimetría (RF-10; GHB en axisimetría se admite
  desde la v0.0.22).
- Una fase sin cambios después de una fase plástica (RF-12).
- Un archivo de Slip2D con un criterio que no tiene ley aquí (RF-15).

## Fuera de alcance

- Modelos de la fase 5 (Cam-Clay, endurecimiento, roca diaclasada, anisotropía), salvo el contrato.
- **El modelo de usuario como código externo cargado por el programa** (D1).
- La reducción de resistencia y su regla por ley (009); la conversión a GHB y los criterios de
  taludes (020, D9).
- Juntas y sus leyes (fase 3). Comportamiento no drenado (fase 4).
- La robustez con ψ < φ (011): aquí solo el aviso (RF-13).
- El módulo de Young residual, «reiniciar la plastificación» por fase y la opción «tipo de material
  elástico con criterio» del programa de referencia: sin fuente ni caso (D15).

## Criterios de finalización

- [x] Todos los RF con su test en verde (repasados uno a uno el 2026-12-04: RF-16 no estaba en el
      informe, y se hizo en la v0.0.23; RF-10, modificado con el caso 012)
- [x] Las zapatas corrida y circular dentro de la tolerancia fijada antes de medir, con su estudio de
      malla (casos 009 y 010, en el banco con el motor de la v0.0.22: +1.471 % y +2.074 %)
- [x] STR-03 y STR-30 dentro de la tolerancia fijada antes de medir, con su estudio de malla (casos
      012 y 011, con la simetría axial impuesta y la malla de 128 elementos; los dos estudios,
      enmendados por la propietaria después de medir: el error depende de dónde caen los bordes de
      las celdas, y la de 128 es la primera que cumple caigan donde caigan)
- [x] Cada ley probada en un punto de Gauss contra su fuente y con identidad Python–Rust
- [x] Cada fórmula comprobada contra su fuente original (autor, año, ecuación)
- [x] Los casos 001 a 008, bit a bit (la huella, 60 de 60 con `main` de antes de la spec, con el
      motor de la v0.0.22)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Un changelog por parte registrando qué se encontró; las fichas STR-03 y STR-30 con su
      «Seguimiento»

## Decisiones (2026-12-03)

dSN es de Souza Neto, Perić y Owen (2008); HCC, Hoek, Carranza-Torres y Corkum (2002); las
referencias T05, T07a, D01, D03, I02 y S06 son del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`).

| # | Duda del borrador | Decisión | Por qué |
|---|---|---|---|
| D1 | Contrato: componentes, tangente, estado; el modelo de usuario | **Cuatro componentes** (σxx, σyy, σzz, τxy; en axisimetría r, z, θ, rz), las del motor. **Tangente consistente obligatoria** (la de 3 × 3 en deformación plana y 4 × 4 en axisimetría); la derivada numérica, solo en los tests. **Variables de estado de tamaño fijo por ley**, un vector de float por punto (MC, DP y GHB: la marca de residual; los de la fase 5 tendrán más). La ley devuelve además su **modo** (D11). Cada ley sabe dar **una copia con otros parámetros** (`replace`); qué parámetros y con qué regla reduce el SSR es de la 009. **El modelo de usuario del plan** (cargar código de fuera, T07c §6) **no entra**: el contrato documentado en `docs/motor/leyes.md` es el sitio donde se añade una ley en el código | Seis componentes serían del 3D, fuera del programa. D7 de la 001 descartó la rigidez inicial. Un vector fijo cruza a Rust sin asignar memoria por punto (spec 001, T13). Cargar código externo pide un ABI, una frontera de seguridad y una licencia que ninguna spec ha decidido, y ningún caso lo pide |
| D2 | Nueva: dónde cambia el motor | **La interfaz del motor gana el estado**: `update(start, state, du)` y `integrate(start, state, strains)` devuelven también el estado y el modo; `MATERIAL_COLUMNS` pasa a una tabla de ancho fijo con el tipo de ley y sus parámetros; el estado del final de cada fase pasa a la siguiente (`analysis.py`) y va al `.h5`. **El estado se confirma solo al converger el escalón**: cada iteración integra desde el estado del principio del escalón, como ya hace con las tensiones. Toca `rust/`: **rama corta `dev/leyes-plasticas`** (o la que elija la propietaria) por cada parte que lo toque | Es lo mínimo para que quepa el residual y la fase 5; integrar desde el principio del escalón ya es el esquema del motor (Box 4.2 de dSN), y hace que una iteración fallida no deje un punto marcado |
| D3 | Signo de la superficie de tracción | **f_R = σ1 − T ≤ 0 con σ1 la mayor y tracción positiva**, el «Mohr-Coulomb modificado» de **Clausen (2007), ec. (5.25)**, con flujo asociado en Rankine y no asociado en Mohr-Coulomb, sus nueve regiones (fig. 5.9, tabla 5.4) y su tangente (§5.5.2). Rango: **0 ≤ T < c cot φ** (con T mayor, el vértice de Mohr-Coulomb ya limita la tracción y el corte no actúa: se rechaza, RF-7) | La fuente fija el signo: la más traccionada es σ1, y los manuales que lo escriben sobre σ3 usan otra notación (duda 14 de S06). Es la única integración del corte a tracción con fuente que tenemos |
| D4 | Resistencia a tracción por defecto | **«Sin límite» por defecto** (el Mohr-Coulomb de dSN, el de los casos 002 y 008 y el de OGR Slip2D), escrito en el material y **mostrado con el resultado** (regla 12). Quien quiera tracción nula la escribe (T = 0). *Alternativa*: T = 0 por defecto, como el programa de referencia (D03) | P13 tuvo que poner 100 MPa para reproducir Prandtl y P22 no reprodujo su SRF con el 0 por defecto: el defecto del programa de referencia mueve el número sin decirlo. Sin límite, el resultado coincide con el de las fuentes y con Slip2D; con la regla 12 el usuario ve cuál ha usado |
| D5 | Frágil-plástico: cuándo y cómo cae a residual | **Dentro de la integración del punto**: si el tanteo elástico viola la superficie de pico, la tensión vuelve a la **superficie residual** en ese mismo incremento y el punto queda marcado (D2: confirmado al converger el escalón); una vez marcado usa siempre la residual. Cae **cualquier plastificación de pico, por corte o por tracción** (c, φ y T a sus residuales). La tangente, la consistente de la superficie residual. **Sin fuente del algoritmo**: lo valida la solución cerrada del hueco frágil (Park y Kim 2006, de Brown et al. 1983; y Hoek y Brown 1980 para Hoek-Brown), conseguida el 2026-12-03. La opción del programa de referencia «la rotura por tracción lleva el corte a residual» (D01) queda así siempre activa, sin opción | Ninguna fuente local ni citada da el algoritmo (dSN, Clausen, Cai et al. 2007: solo describen el salto). La solución cerrada del hueco frágil (Park y Kim 2006, §2 y fig. 2) es un pico elástico y una zona plástica toda en residual, que es lo que hace este esquema. Una opción sin fuente y sin caso no cumple la regla 7 |
| D5 bis | Enmienda de D5 (2026-12-04, tras el hallazgo de la T9; decisión de la propietaria) | **La marca la pone el solver, no la ley, y fuera de las iteraciones.** Dentro de un incremento las marcas no cambian: el punto sin marcar es la ley de pico, perfectamente plástica, y el marcado la residual. Al converger, los puntos sin marcar que han acabado en fluencia (han llegado al pico) se marcan **todos a la vez** y **el mismo incremento se resuelve otra vez** desde su principio; así hasta que ninguno fluye. El punto marcado se integra con la ley residual desde la tensión del principio del incremento: esa es la caída. En un modelo de dos dimensiones el resultado frágil **depende de la malla**, y el programa lo dice junto al resultado (regla 12). Los casos del hueco frágil se montan con la simetría axial impuesta (la franja en axisimetría) | Con la caída decidida dentro de las iteraciones el resultado dependía del camino de las iteraciones (changelog v0.0.18, T9): el incremento tiene muchos equilibrios admisibles, y con la carga discretizada se llega a uno u otro por un camino que no es de equilibrio (de Borst 1986, nota de la pág. 27). Con las marcas congeladas cada cálculo es perfectamente plástico, las marcas solo crecen, y donde romper un punto nunca descarga a otro (las coronas de un hueco con simetría axial) el conjunto alcanzado es el menor que la ley admite, sea cual sea el número de escalones (*precisado en la v0.0.22, medido: con la precisión de una celda; el frente del modelo es un borde de celda, y en mallas muy finas cambia en una celda con el número de escalones: changelog v0.0.22*). No hace bien planteado el problema: con ablandamiento el problema incremental no tiene solución única y el resultado no es objetivo al refinar la malla (de Borst 1986, §4.4.2, págs. 67–69, y §6.1, págs. 98–101; Sabet y de Borst 2019; Cai et al. 2007, pág. 264). Sharan (2003, pág. 820) verificó su solución cerrada con un modelo en axisimetría de un solo elemento de espesor, que es el del caso 011 |
| D6 | Dilatancia en residual; ψ < φ | **Un solo ψ**, con **ψ ≤ φ_r** si hay residual (rechazo, RF-7). En GHB, el **mg** del potencial de Clausen (6.13), con 0 ≤ mg ≤ mb y mg ≤ mb_r. **Con ψ < φ (mg < mb), un aviso** con el resultado (el RF-14 de la 011): el resultado puede depender de los escalones y de la malla | dSN exige ψ ≤ φ, y en residual el φ es φ_r. El aviso es lo que pide la 011, y esta spec es la que pone ψ < φ al alcance del usuario |
| D7 | Ajuste de Drucker-Prager | **Por c, φ y ψ, con el ajuste en deformación plana por defecto**, dSN (6.124), el original de Drucker y Prager (1952, ec. 10); el cono exterior (6.122) y el interior (6.123), como opción. El potencial, (6.162)–(6.166). **Perfectamente plástico, sin residual ni corte a tracción** (ninguna fuente da DP con tracción; ningún caso pide su residual). Los η, ξ y η̄ que resultan van con el resultado | Es el único ajuste que reproduce Prandtl en dSN §8.4.3 (15.0 frente a 14.8; el exterior da 35.7 y el interior 17.3), y el que mantiene la carga de colapso de deformación plana. SLP-56 a 58 no dicen el suyo. *Por comprobar en la página*: dSN p. 349 llama «exterior (o de extensión)» al que (6.122) llama de compresión |
| D8 | Hoek-Brown generalizado | **Clausen (2007), cap. 6 y apéndice E**: criterio (6.7) con a cualquiera, en tracción positiva; retornos a la superficie, a la arista y al vértice; tangente (§6.5); potencial (6.13) con mg. **Parámetros: σci, mb, s y a**, o **GSI, mi y D**, que se guardan y se convierten con `ogr_core.materials.calculate_hoek_brown` (HCC ecs. 3–5); la calculadora, para pico y residual. **Tracción: la del criterio**, σt = s σci/mb (Clausen 6.8, HCC 7): **sin opciones de corte** (Hoek y Martin 2014 no está; y el recorte silencioso a T_max de T07a va contra el RF-7). El Hoek-Brown clásico es el GHB con a = 0.5, no una ley aparte | La única integración de GHB con fuente, y para a ≠ 0.5. La conversión de GSI ya está en el núcleo, probada: aquí no se copia. Guardar GSI, mi y D (Slip2D no lo hace) es lo que permite rehacer la cuenta |
| D9 | Conversión a GHB: dónde vive | **A la spec 020**, que ya la tiene abierta frente al Mohr-Coulomb instantáneo (su RF-5). Si se hace, el ajuste es genérico (también para Slip2D) y se pide al núcleo | Su σ3 máxima no está documentada (T07a §8.8), solo la usa la 020 y el núcleo ya tiene la inversión de Balmer |
| D10 | Factor de resistencia (T05) | **Una definición del programa, dicha como tal** (sin fuente): el cociente entre el √J2 que admite la superficie de la ley **con la misma p y el mismo ángulo de Lode** y el √J2 del punto; para MC, de dSN (6.119); para DP, de (6.120); para GHB, de la forma en invariantes de Clausen (a cualquiera, resuelta numéricamente). Con los parámetros del estado del punto (pico o residual), y lo dice. **Sin número** en tracción (más allá de T o del vértice: «tracción», como I02) ni en un estado hidrostático. Se valida con identidades (1 en la superficie, > 1 dentro, invariante ante el cambio de escala de c). *Alternativa*: dejar el factor fuera hasta tener fuente | T05 da S_max/√J2 sin fuente y solo para a = 0.5; ninguna fuente científica local lo define. Una definición basada en la superficie de cada ley se extiende a cualquiera sin inventar una fórmula; lo que no se puede es presentarla como validada |
| D11 | Nueva: el modo de rotura | **Un código por punto con bits** (corte, tracción, residual), ampliable (la 025 añadirá las familias de juntas). Por fase, al `.h5`; en las consultas; en la interpretación, **cruces para el corte y círculos para la tracción** (I02 §11) | Es lo que leen el ingeniero y la 025; un booleano (`plastic`) ya no basta |
| D12 | D6 de la spec 002: T3 y axisimetría | **Se levanta la axisimetría para Mohr-Coulomb**, con la zapata circular de dSN §8.4.4 (D13); dSN trata la componente fuera del plano como tercera principal (SUMC). **DP y GHB en axisimetría y todas con T3, rechazadas** hasta que un caso las valide. ***Enmienda (2026-12-04, v0.0.22, con el «continúa» de la propietaria): GHB en axisimetría queda abierta***, validada por el caso 012 (el hueco frágil de Hoek y Brown 1980 con la simetría axial impuesta, la franja en axisimetría; y el hueco de Carranza-Torres 2004 con a = 0.55). DP en axisimetría y todas con T3 siguen rechazadas | La 024 necesita la axisimetría (CNS-01), y ahora hay un caso con solución publicada. Para T3 no hay caso, y su bloqueo en plasticidad es conocido |
| D13 | Nueva: los casos | **Dos casos nuevos en el motor**, como el 008: `009-prandtl-zapata-c-phi` (la zapata rígida y lisa de dSN §8.4.3, φ = 20°, **asociado**, asiento impuesto; MC y DP en deformación plana frente a 14.8) y `010-zapata-circular-cox` (§8.4.4, axisimetría, MC asociado, frente a 20.1). **Con el `caso.md`, el `esperado.json`, la tolerancia y el estudio de malla escritos antes de medir**, empezando por el 2 % del caso 008. **STR-30 y STR-03** con Park y Kim (2006) y Hoek y Brown (1980): parámetros propios que plastifiquen, fijados antes de medir, y **flujo asociado** en la zona plástica (las tensiones del hueco no dependen de la dilatancia). Los de ψ < φ (dSN con ψ = 10°), medidos y anotados, no como criterio | Son los únicos casos con solución publicada que prueban MC con φ > 0, DP y la axisimetría. Asociados, no dependen de la robustez de la 011 |
| D14 | Hallazgo de la T13 de la 007 | **Decidir «no cambia nada» por los datos de la fase, no por el residuo**: si los elementos activos, las restricciones, los desplazamientos impuestos y las cargas son los de la fase anterior, la fase no se resuelve y el resultado lo dice (como hoy con `NoLoadError`). El suelo `NO_LOAD` sigue para lo demás | Es exacto y no necesita umbral; la alternativa (un umbral con la tolerancia de la fase anterior) mueve qué fases se resuelven según la tolerancia |
| D15 | Nueva: el material en el modelo | **`model.Material` gana la ley** (`elastic`, `mohr_coulomb`, `drucker_prager`, `hoek_brown`) y sus parámetros (MC: c, φ, ψ, T y los residuales; DP: c, φ, ψ y el ajuste; GHB: σci, mb, s, a o GSI, mi, D, mg y los residuales), en kPa y grados; el motor, en radianes, convertido en `translate`. **Formato versión 3**, que lee la 1 y la 2 como elásticos. La operación **`material_set`** (ya existe) gana los argumentos de cada ley. **La importación de Slip2D** trae Mohr-Coulomb (c, φ), Hoek-Brown y GHB (σci, mb, s, a) y dice los que no; **sin E ni ν**, el material sigue incompleto (004, D16). **No entran**: el E residual, reiniciar la plastificación por fase ni el «material elástico con criterio» (D03), sin fuente ni caso | Lo que la 004 (D9) dejó aquí. La huella cambia con cada parámetro, así que los resultados de antes quedan obsoletos |
| D16 | Nueva: cómo partirla | **Tres partes**: **A, v0.0.18**, el contrato, el estado, el Mohr-Coulomb completo (tracción, residual, axisimetría), el hallazgo de la 007 y los casos 009 y 010 (y STR-30, con su fuente), en la rama de D2; **B, v0.0.19**, Drucker-Prager y GHB en el motor (y STR-03, con su fuente), en otra rama; **C, v0.0.20**, el modelo, el archivo, la operación, la importación, el `.h5`, el factor de resistencia, el diálogo, la interpretación y el cierre, en `main` | El contrato tiene que estar antes que las leyes nuevas, y las leyes antes que el modelo. Cada parte queda cerrada, en verde y con su CI |

### Consecuencias en el resto del proyecto

- `engine/interface.py`, `engine/compiled.py`, `rust/src/`: el estado y el modo cruzan la frontera;
  la tabla de materiales cambia de ancho (D2).
- `engine/model.py`: `Material.law` admite las leyes nuevas; `plasticity_not_validated` deja pasar MC
  en axisimetría (D12) y, desde la v0.0.22, GHB.
- `results/store.py`: el estado y el modo por fase; un `.h5` de antes se sigue leyendo (sin modo).
- `model/ogr_file.py`: versión 3 (D15); `model/import_slip2d.py`: la resistencia (RF-15).
- La 009 hereda el contrato y la copia; la 020, la conversión (D9); la 011, el aviso ya hecho (D6); la
  024, la axisimetría de MC y el corte a tracción; la 025, el modo ampliable.
- `plan_de_desarrollo.md`, «Spec 008»: sin el modelo de usuario externo (D1) y sin la conversión (D9).
- `Referencias/Bibliografia/00_LEEME.md`: ordenada por temas y al día (hecho el 2026-12-03).
- Fichas VER-STR-03 y VER-STR-30: su «Seguimiento»; en la de STR-30, la incoherencia encontrada.
