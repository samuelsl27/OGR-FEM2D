# Spec NNN — [Nombre de la funcionalidad]

> Plantilla que combina la de OGR Slip2D y la guía SDD (requisitos en notación EARS). Solo el **qué**
> y el **porqué**; el cómo va en `plan.md`.

## Contexto y objetivo

[Qué problema resuelve para el ingeniero y por qué merece la pena. Un párrafo. Si no cabe, la
función es demasiado grande: divídela.]

## Usuarios / actores

[Quién lo usa: ingeniero, investigador, docente, agente vía MCP…]

## Historias de usuario

- H1: Como [rol] quiero [acción] para [beneficio].

## Requisitos funcionales (EARS)

- RF-1: CUANDO [evento], EL SISTEMA [respuesta].
- RF-2: SI [condición no deseada], ENTONCES EL SISTEMA [respuesta].
- RF-3: MIENTRAS [estado], EL SISTEMA [respuesta].
- RF-4: EL SISTEMA [comportamiento permanente].

## Validación numérica

[Contra qué **referencia externa** se valida: caso (`validacion/casos/NNN-…`), solución analítica o
identidad, con autor y año. Si no hay cálculo, «no aplica» — pero piénsalo dos veces.]

## Requisitos no funcionales

[Solo los que apliquen: rendimiento, plataformas, idioma…]

## Casos límite

[Vacíos, datos corruptos, malla degenerada, no convergencia, unidades…]

## Fuera de alcance

[Qué NO hace esta iteración, para que no crezca sola. Al abrir la spec, buscar en
`spec/pendientes.md` lo que ya estaba anotado de su área y decir cuáles recoge; al cerrarla, añadir allí
lo que quede fuera (qué, por qué, de qué depende, lo que ya hay, qué casos lo piden, dónde está anotado) y
marcar «resuelto» lo que resuelva.]

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] Caso(s) de validación dentro de tolerancia
- [ ] Todo texto nuevo con traducción española
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; lo resuelto de allí, marcado
- [ ] Toda acción nueva en un menú
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] [duda]
