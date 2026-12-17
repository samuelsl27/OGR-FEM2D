# Pedido a OGR-Core: las reglas del agua sin proyecto (OGR FEM2D, spec 010, D2)

> De la sesión de OGR FEM2D, 2026-12-06, con el OK de la propietaria. Para la sesión de OGR-Core,
> a través de la propietaria. En OGR FEM2D no se copia nada de esto, y en Slip2D no se toca nada.
> Si no ha llegado cuando la parte B de la spec 010 lo necesite (v0.0.32), la parte B se para y se
> dice.

## Lo que se encontró

OGR FEM2D v0.0.30 fija `ogr_core` v0.2.22. Su spec 010 calcula la presión intersticial en cada punto
de integración con los métodos del núcleo, con el mismo significado que en OGR Slip2D (P07):
ninguno, nivel freático, línea piezométrica con Hu propio o automático, Ru, constante y rejilla.
Calcula también el agua embalsada y el peso saturado.

**Las funciones que tienen esas reglas leen un proyecto de Slip2D**, y el modelo de FEM2D es otro:

| Función | Lo que pide |
|---|---|
| `hydraulic.pore_pressure.pore_pressure_at(project, point, material, ground_surface_y, …)` | `ogr_core.project.Project` (sus contornos, `settings.groundwater`, `water_pressure_grid`) y `ogr_core.materials.Material` |
| `hydraulic.ponded_water.ponded_water_level_at(project, x)`, `ponded_depth_at` | `Project` |
| `hydraulic.water_surfaces.water_table_y_at(project, x)`, `resolve_water_surface(project, …)` | `Project` |
| `pore_pressure._auto_hu_at(polyline, x)` | Sin proyecto, pero **privada** |
| `loads.overburden._column_weight(project, …)` (σv de Ru) | `Project` y sus regiones; **privada** |

Sin proyecto, y FEM2D ya las puede usar: `interp_y_on_polyline`, `WaterPressureGrid` y
`ogr_core.interpolation`.

## Lo que se pide

Una capa pública **con datos explícitos y sin proyecto**, con las reglas que hoy están dentro de esas
funciones. **`pore_pressure_at(project, …)` y las demás pasarían a llamarla, dando los mismos bits**,
así que Slip2D no tendría que cambiar nada. El nombre y la forma los decide OGR-Core. Lo que FEM2D
necesita es esto:

1. **u en un punto, para un material**, dados:
   - el método;
   - la polilínea de su superficie, que la elige quien llama;
   - Hu (propio, por defecto del proyecto o automático);
   - ru y el σv de la columna, que **calcula quien llama** con sus propias regiones;
   - la profundidad de agua embalsada sobre el punto;
   - u constante;
   - la rejilla (`WaterPressureGrid`), su tipo de valor y «usar la rejilla»;
   - la cota del nivel freático más alto sobre x, para recortar la rejilla;
   - γw.

   Tiene que devolver u, **o decir que la superficie no cubre esa x** (hoy
   `water_surface_defined_at`), para que el programa se niegue a calcular en lugar de dar u = 0. La
   precedencia de la rejilla, el recorte por el nivel freático, el corte de la succión y Hu acotado
   a [0, 1], los de hoy.
2. **`auto_hu(polyline, x)` pública.** FEM2D cita como su fuente, además, Duncan, Wright y Brandon
   (2014), *Soil Strength and Slope Stability*, 2.ª ed., ec. (7.15), pág. 126: con filtración paralela
   al talud, u = γw hw cos² β. Para el docstring del núcleo, si os sirve: hoy cita solo la
   documentación del programa de referencia.
3. **Qué superficies embalsan y a qué nivel**, sobre una lista de polilíneas: solo los niveles
   freáticos, el más alto sobre x (`PONDING_BOUNDARY_TYPES`). El caso de la filtración por elementos
   finitos no hace falta ahora (fase 4 de FEM2D).
4. **El peso de una banda**: γ o γsat según esté bajo algún nivel freático y el material lo pida
   (`Material.gamma_at`, criterio 2 de `water_surfaces.py`), con valores explícitos.

FEM2D calcula por su cuenta **la columna de suelo sobre un punto** (sus contornos tienen arcos y sus
regiones son suyas) y la pasa como σv. Es la misma columna que usa su tensión inicial gravitatoria
con la superficie real.

## Cómo se comprobará en FEM2D

Las identidades de la spec 010 (D16) y un censo:

- el método de cada material da en FEM2D la misma u que `pore_pressure_at` en un proyecto de Slip2D
  con la misma geometría (el caso 005 de Slip2D, SLP-12);
- cada opción mueve el número (regla 7).

Se fija la etiqueta nueva en un commit propio, y la fila de FEM2D en `docs/consumidores.md` la
corrige OGR-Core.
