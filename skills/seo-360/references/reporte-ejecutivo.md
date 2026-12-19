# Reporte ejecutivo (estilo agencia)

Va aparte del informe técnico. El técnico le dice al equipo **cómo** corregir cada punto; el ejecutivo le dice a quien
decide **dónde estamos, qué nos frena y qué hacer en 90 días**. Lo genera `run.sh ejecutivo <dominio>` (y también
`libre`, `auto` y `run`) en `reports/Reporte-Ejecutivo-SEO-360-<dominio>-<fecha>.html`.

## Estructura (una sección por página al imprimir)
1. **Portada** oscura con el logo, dominio, fecha, «Preparado por @gabriel.viza · Consultor digital», metodología y comunidad.
2. **Resumen en 60 segundos**: anillo con el puntaje 0-100 y su lectura (Buena ≥80, Regular 60-79, Débil 40-59, Crítica <40),
   un párrafo con urgentes/importantes/fortalezas y el bloque más fuerte y más débil, comparación con la corrida anterior,
   y tres tarjetas: lo que va bien · lo que frena el crecimiento · primer paso recomendado.
3. **Indicadores clave** (solo los medidos): clics, impresiones y posición de Search Console; tráfico estimado y palabras
   posicionadas (DataForSEO); velocidad y LCP; mapa de Google; perfil de Google (★ y reseñas); cobertura en ChatGPT;
   dominios que enlazan.
4. **Salud por bloque**: los 8 bloques de M2 con barra y estado. Los bloques sin datos dicen «Sin datos».
5. **Prioridades**: las 7 acciones abiertas más importantes (orden: severidad → impacto → esfuerzo) con «por qué importa»,
   «qué hacer», responsable, esfuerzo, impacto y la lección de M2.
6. **Matriz impacto × esfuerzo**: victorias rápidas · proyectos estratégicos · ajustes menores · para después.
7. **Hoja de ruta 30 · 60 · 90 días**: 30 = urgentes y victorias rápidas; 60 = importantes de esfuerzo bajo/medio; 90 = el resto.
8. **Visibilidad en IA y en el mapa**: tabla de preguntas a ChatGPT (te nombra ✔/✘, a quién recomienda) y el mapa de Google.
9. **Quién hace qué**: tareas abiertas por responsable.
10. **Límites de esta revisión** y **Próximos pasos** (aprobar la hoja de ruta, ejecutar victorias rápidas, repetir en 30 días)
    con el enlace a la comunidad.

## Cómo presentarlo (guion de 5 minutos)
1. Puntaje y lectura en una frase. 2. Lo que ya funciona (genera confianza). 3. Las 3 primeras prioridades en lenguaje
de negocio: clientes, visibilidad, confianza. 4. La matriz: «empezamos por aquí». 5. La hoja de ruta y la fecha de la
próxima medición.

## Al entregarlo
- Ábrelo en el navegador y usa «Imprimir / guardar PDF» (A4, márgenes «Ninguno», con gráficos de fondo).
- No edites las cifras a mano: si algo está mal, corrige el snapshot o el config y vuelve a correr.
- Personalizar textos o colores: `scripts/seo360/export_exec.py` (CSS al inicio de `render`).
