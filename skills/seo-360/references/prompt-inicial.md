# Prompt inicial (lo que pega el alumno)

El alumno copia este bloque, lo completa y lo pega en Claude Code. Todo lo marcado «opcional» se puede dejar vacío.

```text
Usa la habilidad seo-360 y haz el diagnóstico SEO 360 completo de mi sitio.

DATOS DEL NEGOCIO
- Sitio web: https://
- Nombre del negocio:
- Ciudad y país:
- Idioma del sitio: español
- Qué vendo (una línea):
- ¿Atiendo en un local o zona (negocio local) o solo en línea?:
- Búsqueda local principal (cómo me buscarían en Google Maps):
- Competidores (2-3 webs, opcional):

GOOGLE BUSINESS PROFILE
- ¿Tengo perfil en Google Maps? (sí / no):
- Si sí: nombre como aparece, categoría, valoración (★) y número de reseñas:

CHATGPT (pregunta esto en ChatGPT y pega lo que responde)
1. Pregunta: ¿Cuáles son los mejores [lo que vendo] en [ciudad]?
   Respuesta de ChatGPT:
2. Pregunta: ¿Dónde puedo [comprar / contratar] [producto o servicio] en [ciudad]?
   Respuesta de ChatGPT:
3. Pregunta: [una pregunta propia de mis clientes]
   Respuesta de ChatGPT:

SEARCH CONSOLE (opcional)
- Ruta de la exportación (carpeta o .zip de Rendimiento → Exportar → Descargar CSV), o «no tengo»:

QUÉ QUIERO RECIBIR
- Informe técnico (Excel con plan de tareas) y reporte ejecutivo (para presentar al dueño o cliente).
```

## Cómo pasa cada dato al config

| Dato del prompt | Clave en `config/<dominio>.json` |
|---|---|
| Sitio web | `domain` (sin https ni barra final) |
| Nombre, ciudad/país, idioma | `business_name`, `location` (país en inglés para DataForSEO: «Peru», «Mexico», «Colombia»), `language` («es») |
| Marca | `brand_terms`: variantes del nombre, sin y con tilde |
| Solo en línea | `online_only: true` (no se exige perfil de Google ni Schema LocalBusiness) |
| Búsqueda local | `local_query` |
| Competidores | `direct_competitors` (dominios) |
| Perfil de Google | `gbp`: `{"exists": true, "name": "...", "category": "...", "rating": 4.6, "reviews": 32}` o `{"exists": false}` |
| Respuestas de ChatGPT | `ai_answers`: `[{"prompt": "...", "answer": "..."}]` (pega el texto completo; los enlaces que ChatGPT cite cuentan como fuentes) |
| Search Console | `gsc_export`: ruta a la carpeta o al .zip |
| PageSpeed a mano (si la API falla) | `pagespeed`: `{"performance": 62, "accessibility": 88, "best_practices": 96, "seo": 92, "lcp_s": 4.1, "cls": 0.02}` |
| Con DataForSEO | además `seed_keywords`, `seasonality_keywords`, `youtube_query`, `ai_prompts` (solo las preguntas), `llm_model` |

Ejemplo completo del escaneo libre: `config/libre.ejemplo.json` (lo crea `init`).

## Si falta algo
- Sin respuestas de ChatGPT: entrega las 3 preguntas listas para copiar y sigue; el bloque GEO se mide con el Schema
  (entidad, sameAs) y los rastreadores de IA permitidos en robots.txt.
- Sin Search Console: sigue; queda en «Límites».
- Sin perfil de Google y negocio local: el reporte lo marca como urgente con los pasos para crearlo.
