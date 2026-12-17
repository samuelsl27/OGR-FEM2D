# Plan — Spec 044, longitud de arco y la meseta de colapso

> **Borrador del 2026-12-17**, con D1–D17 de `spec.md`, **sin el OK de la propietaria**. El qué y el porqué, en la
> spec; aquí, el cómo: las fórmulas con su fuente, los módulos, el orden y los riesgos. Si T0 o la medida de T1 cambian
> una decisión, este plan se rehace antes de programar.

dSN es de Souza Neto, Perić y Owen (2008; página = PDF − 25); Cr91, Crisfield (1991, vol. 1; página = PDF − 15). El
texto extraído de los dos pierde símbolos: **cada ecuación se comprueba en la imagen de su página en T1** antes de
programarla. Convenio del motor: tracción positiva (regla 10).

## Formulación

### El residuo con λ incógnita (D3, D4)

dSN (4.107)–(4.108), págs. 107–108: Δλ = λ_{n+1} − λ_n, y r(u_{n+1}, Δλ) = f_int(u_{n+1}) − (λ_n + Δλ) f̄_ext = 0.

Con las fases en totales (regla 10) y la carga no proporcional de Cr91 (9.45), pág. 289 (una parte fija y otra que se
escala):

    f_ext(λ) = f_inicio + λ (f_final − f_inicio),    λ de 0 a 1 dentro de la fase

La parte fija es el estado al empezar la fase, y f̄_ext = f_final − f_inicio es lo que hoy se reparte en escalones,
con la carga de la excavación dentro. **Los desplazamientos impuestos** de la fase también se escalan con λ. Cómo
entran en δū **está por deducir en T1**: Cr91 (pág. 282) remite a su «vector de carga efectivo» del §2.2.5, que no se
ha leído.

### La restricción cilíndrica (D3)

dSN (4.110), pág. 108: Δuᵀ Δu = l², sobre los grados de libertad libres.

### Cada iteración (dSN, Box 4.4, pág. 109; ecs. 4.113–4.119, págs. 110–111)

    δu* = −K_T⁻¹ r            (4.114)   la corrección de Newton con λ fija
    δū  =  K_T⁻¹ f̄_ext        (4.115)   la solución tangente
    δu  =  δu* + δλ δū        (4.113)

δλ es la raíz de a δλ² + b δλ + c = 0 (4.116), con (4.117):

    a = δūᵀ δū
    b = 2 (Δu⁽ᵏ⁻¹⁾ + δu*)ᵀ δū
    c = (Δu⁽ᵏ⁻¹⁾ + δu*)ᵀ (Δu⁽ᵏ⁻¹⁾ + δu*) − l²

La raíz, la que da el mayor (Δu⁽ᵏ⁻¹⁾ + δu* + δλ δū)ᵀ Δu⁽ᵏ⁻¹⁾ (4.118), y Δλ⁽ᵏ⁾ = Δλ⁽ᵏ⁻¹⁾ + δλ⁽ᵏ⁾ (4.119). Los dos
sistemas, con la misma factorización de K_T: el solver de hoy, con dos lados derechos.

### El predictor (dSN 4.120–4.123, págs. 111–112)

δλ⁽¹⁾ = ± l / √(δūᵀ δū) (4.120), con el signo de la trayectoria secante, sign(Δu_nᵀ δū) (4.123), donde Δu_n es el
incremento convergido anterior. En el primer incremento de la fase no hay Δu_n: se propone el signo +, porque la fase
empieza cargando. **Es una regla propia**, y se dice así.

### La longitud (D8)

- La inicial: dSN (5.4), pág. 122, a partir de un primer Δλ₀ dado y de la solución tangente inicial.
- El máximo: l_max = p l₀, dSN (5.5), pág. 123.
- Tras cada incremento: Cr91 (9.41), pág. 287, la (9.40) del tamaño automático aplicada a la longitud, con n = 1/2
  y las iteraciones deseadas I_d. Es la regla que ya usa `Automatic`.
- Si un incremento falla: l a la mitad, desde el último estado convergido (dSN §5.4.3 y Fig. 5.3, pág. 122). Una
  cuadrática sin raíces reales es uno de los fallos («no roots for arc-length equation», Fig. 5.3).

### El final de la fase (D5)

- **λ que pasa de 1**: el último incremento se rehace con λ = 1 como dato, es decir, con el Newton de hoy desde el
  estado anterior. Así los totales son los de siempre.
- **λ que llega a un máximo**: λ_max es el mayor λ convergido. Tras él siguen N incrementos, o hasta que λ baje de una
  fracción de λ_max (D7). La fase termina «en colapso» con el último estado convergido.

## Módulos

| Parte | Archivos |
|---|---|
| T1 | `spec/features/044-…/comprobaciones/prototipo_arco.py` (la referencia parcheada en memoria, como la 038) y su `.txt` |
| A, el motor | `engine/reference/solver.py` (una función propia para la fase con longitud de arco, llamada desde `solve_stage`; `Increment` con la norma; `StageResult` con λ_max y el colapso), `engine/model.py` (`Stage` con la opción y sus parámetros; las negativas de D12) |
| B, el modelo y la ventana | `model/model.py` (`SolverSettings`: los parámetros), `model/stages.py` (la opción de la fase), `model/edit.py`, `model/translate.py`, `api/ops/analysis.py` y la operación de las fases, `gui/dialogs/solver_settings.py`, el diálogo de la fase, `gui/i18n/`, `results/` y el formato del `.h5` (`docs/resultados/formato.md`), `report/`, `docs/modelo/formato.md` |
| C, la validación | `validacion/casos/0NN-…` (Prandtl con presión hasta el colapso), los tests de la identidad del post-pico, `docs/motor/convergencia.md`, `spec/pendientes.md` |

Rust no cambia (D15): el bucle es de Python y común a las dos variantes.

## Riesgos

- **Que la longitud de arco no resuelva la meseta** (D2). Es lo más probable, por lo que midió la 011: allí la
  tangente no es singular, y con el asiento impuesto no hay punto límite. Por eso T1 va antes que nada.
- **Sin búsqueda lineal** (D9) puede no converger lo que hoy converge con ella. La primera fase del 008 no pasaba sin
  ella. T1 lo mide con la presión.
- **El signo del predictor en plasticidad perfecta**: en la meseta, δū puede ser casi ortogonal al incremento
  anterior, y el signo de (4.123) se vuelve frágil. dSN no trata ese caso. Si T1 lo ve, se para y se reporta.
- **La escala de la restricción**: Δuᵀ Δu mezcla todos los grados de libertad. En un mecanismo local, el arco lo
  manda el desplazamiento del mecanismo, que es lo que se busca, pero l₀ depende de las unidades del modelo. La
  longitud inicial por (5.4) lo evita, porque sale de un Δλ₀.
- **El `.h5`**: campos nuevos en las fases (λ_max, colapso) y en los incrementos (la norma). Sube la versión del
  formato, con la lectura de los archivos viejos.
- **El rehacer en λ = 1** (D5) añade un incremento con carga como dato al final. Si ese no converge, la fase falla como
  hoy, con `reached` igual al último λ.
