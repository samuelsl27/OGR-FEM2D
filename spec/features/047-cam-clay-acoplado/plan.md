# Plan — Spec 047, Cam-Clay con la consolidación acoplada

> **Borrador del 2026-12-17**, con las decisiones propuestas D1–D7 de `spec.md` (sin el OK de la propietaria). El
> qué y el porqué, en la spec; aquí, el cómo.

P&Z es Potts y Zdravković (1999), *Theory*; Z&T, Zienkiewicz y Taylor (2000), vol. 1. Convenio del motor: tracción
positiva, p positiva en compresión, σ = σ′ − p m (regla 10).

## Formulación

No hay fórmula nueva. La fase acoplada es la de la 019 (Z&T §19.3; `docs/motor/consolidacion.md`):

    filas de u:  f_int(σ′) − Q (pₙ + Δp) = f_ext(tₙ₊₁)
    filas de p:  −[Qᵀ Δu + S Δp + Δt H (pₙ + θ Δp)] = 0

con σ′ y su tangente K_T de Cam-Clay modificado (023; P&Z ecs. 7.35–7.40, 7.51). Si esa tangente no es simétrica
(la elástica depende de p′), el sistema tampoco lo es; la fase acoplada ya se resuelve con SuperLU, que pivota
(019, D1). T1 lo mira.

### Las referencias de la validación (D3)

- **El no drenado**: P&Z (VII.29)–(VII.30), ya programadas en `cam_clay.undrained_q` (el banco de la 023).
- **Terzaghi en el límite**: con K = v₀ p′₀/κ y G (dado o de ν), Eoed = K + 4G/3 y cv = k Eoed/γw. La serie de
  `terzaghi.py` da pₑ/q y U. El error esperado es del orden de q/p′₀, porque K cambia con p′. T1 lo estima con
  la propia ley en un punto antes de fijar la tolerancia.

## Módulos

| Qué | Archivos |
|---|---|
| La negativa | `engine/model.py` (la regla `cam_clay` del acoplamiento) y, si la repite, `model/model.py` |
| Los tests | `tests/test_cam_clay_engine_v0098.py` y `tests/test_cam_clay_model_v0099.py` (la negativa pasa a exigir el cálculo); un test nuevo del acoplamiento con Cam-Clay |
| El caso | `validacion/casos/0NN-…` (número al abrirla), con `caso.md` y `esperado.json` escritos antes de medir |
| La ayuda | `docs/motor/consolidacion.md`, `docs/motor/leyes.md` y la ayuda de la ventana (lo que dice la negativa hoy) |
| El cierre | `spec/pendientes.md` (023-03) |

## El orden

1. T1: el prototipo con la negativa quitada en memoria: el instante no drenado, k = 0 y la columna de Terzaghi;
   las dos variantes; cuántos escalones pide.
2. Quitar la negativa; los tests que la exigían pasan a exigir el cálculo.
3. El caso y sus tolerancias, escritos antes de medir.
4. La ayuda y el cierre.

## Riesgos

- **La convergencia sin búsqueda lineal** (019, D12) con la elástica no lineal: puede pedir escalones pequeños. T1
  lo mide (D5).
- **El lado seco** en una carga no drenada de una arcilla muy sobreconsolidada: ablandamiento y dependencia de la
  malla (023, D12). La columna de Terzaghi se elige en la zona elástica para no entrar ahí.
- **Terzaghi solo vale en el límite**: si el error no baja con q/p′₀ como se espera, se para y se reporta
  (regla 6).
