# OGR FEM2D v0.0.154

**Spec 037, parte E (T15 a T17): la deformada, la ventana de gráficos y la fase de referencia.**
Sin cambios en el cálculo ni en el archivo.

## Lo hecho

- **La deformada (D12)**, en Ver de la interpretación: **Malla deformada**, **Contornos sobre la
  deformada** y **Escala de deformación…** (automática: el mayor desplazamiento dibujado como el 5 %
  del modelo, como los vectores; o la escrita). La leyenda dice el factor, si es automático o
  escrito, y el mayor desplazamiento. **Por elemento**, como decidió la propietaria: cada elemento
  se dibuja con sus propios nudos en x + f u, por la misma transformación isoparamétrica del
  dibujo, así que **las copias de un nudo en una junta conforme se separan** f veces su salto.
  Operación nueva `results_deformed`, y `results_field` con `deformed` y `scale`.
- **La ventana de gráficos (D13)**: todos los gráficos del programa (consultas, curva del SSR,
  revestimientos, bulones, juntas, sostenimiento, historias, espectro, laboratorio, funciones de
  tiempo y estadística) pasan por `gui/charts.py`, con la barra de navegación de matplotlib (zoom a
  una ventana, desplazar, atrás y adelante, los límites y los rótulos de los ejes en sus opciones,
  guardar), la rejilla, **Guardar imagen** (PNG o SVG) y **Copiar** o **Exportar los datos**
  (CSV, punto decimal). Una consulta a lo largo de una línea o de un contorno se dibuja **en todas
  las fases a la vez** (Gráfico en todas las fases…). Escrita aquí y para proponer a OGR-GUI (D18).
- **La fase de referencia (D14)**, en Resultados > Fase de referencia…: los contornos, las consultas
  y la deformada dan **la diferencia con la fase elegida**. Se toma en los desplazamientos nodales y
  en las tensiones y deformaciones recuperadas en los nudos **antes** de calcular la magnitud, así
  que |u| es el del desplazamiento entre las dos fases y una tensión principal la del cambio de
  tensión; solo en los elementos activos en las dos. Es una vista de resultados más
  (`queries.Difference`), así que toda consulta y todo dibujo la usan sin cambiar. La leyenda y la
  cabecera de la consulta lo dicen. `results_field` y `results_query` con `reference`.

## Lo encontrado

- **XFEM**: los resultados guardan las copias del enriquecimiento como nudos (615 frente a 560 en
  la columna de la spec 031), pero los elementos de la malla guardada solo usan los originales; el
  dibujo de los campos ya pintaba así cada elemento cortado entero. Por eso **la deformada no abre
  una junta XFEM**: abrirla exige subdividir los elementos cortados por sus caras. La leyenda lo
  dice; queda para la propietaria.
- **La casilla de la rejilla no apagaba nada**: matplotlib vuelve a encender la rejilla si recibe
  propiedades de línea junto con `False` (`grid(False, alpha=…)`). Lo encontró su test (regla 7);
  apagarla se pide ahora sin propiedades.
- **Lo que no tiene diferencia se rechaza por su nombre**, no se dibuja callado: un factor de
  seguridad (la diferencia de dos factores no es el factor de nada), las magnitudes del flujo y del
  calor (van en sus propios triángulos), un tanteo del SSR, una muestra o un estadístico, y el rango
  de todas las fases (con una referencia vale el de la fase dibujada o uno escrito; elegir la
  referencia lo cambia solo).

## Los tests

`tests/test_interpret_v0154.py`, contra identidades: cada nudo de la malla deformada en x + f u con
u leído por las consultas; el factor automático lleva el mayor desplazamiento al 5 % del tamaño de
la malla; la primera esquina de cada elemento de los contornos deformados es su nudo en x + f u, y
los valores no cambian; en la junta conforme de la columna de la spec 031 las dos copias de un nudo
se separan f veces su salto; el flujo no se deforma; Δu_x y Δu_y son la resta de las dos fases y
|Δu| = hypot(Δu_x, Δu_y); en elasticidad, la segunda mitad de la carga mueve la faja como la
primera; el campo de la diferencia es la resta y su rango, el de sus valores; el rango de todas las
fases y el factor de seguridad, rechazados; los datos del gráfico vuelven a los mismos números, la
imagen se escribe en PNG y en SVG y la rejilla se apaga y se enciende; y en la ventana de
interpretación, la malla deformada, los contornos con el factor automático y con el escrito, la
leyenda, la referencia en los contornos, en la consulta y en el gráfico de todas las fases.

## La suite

**2787 de 2788** (`--jobs 8`). Falló otra vez `test_gui_ssr_progress_v0028::test_during_the_ssr`,
ahora con el mensaje que se le puso en el commit anterior: `('done', None)`. **La hipótesis de la
cola queda descartada**: el trabajo no estaba en `queued`, había **terminado** (`done`) sin que la
ventana oyera ningún progreso, así que el cálculo entero (la fase y el SSR) acabó antes del primer
sondeo del test, o el sondeo no llegó en todo ese tiempo. Sin corregir: falta saber cuál de las dos,
y es de la propietaria decidir si se sigue.

## Después del commit: el test del SSR, investigado (a petición de la propietaria)

- El test dice ahora, si falla, además del estado y el último progreso, cuánto duró el trabajo,
  cuánto el bucle, cuántas vueltas dio y la más lenta: lo que falta para saber si el cálculo acabó
  antes del primer sondeo o si el bucle se quedó parado.
- **No se reproduce fuera de la suite**: 25 repeticiones seguidas en un proceso, con la suite entera
  corriendo a la vez, pasaron todas (3,1 a 3,7 s cada una). La suite instrumentada (2788 tests)
  tampoco lo reprodujo: pasó.
- **El equipo estaba cargado por otros programas**, y eso explica los fallos de recursos de estos
  días (WinError 1450 en el caso 069, la primera apertura del caso 005 en 1,2 s y, en esta suite,
  un `MemoryError` al reservar 5 MiB en `test_the_reference_takes_it_too`): había **16 procesos
  huérfanos de `multiprocessing` de un Python 3.12** (el de `uv`, no el de este proyecto) del 14 de
  diciembre, sin padre, con 24,8 GB de memoria comprometida, y mientras corría la suite **la suite
  de OGR-SupraBlock** estaba en marcha con su propio grupo de procesos; además, una docena de
  servidores MCP de OGR Slip2D. Ninguno es de esta sesión: no se han cerrado.
