# Escaneo libre (sin DataForSEO)

Para quien no tiene cuenta de DataForSEO. Solo necesita Python 3. Comando: `run.sh libre config/<dominio>.json`.

## Qué mide y de dónde sale

| Bloque M2 | Qué revisa | Fuente |
|---|---|---|
| 1 Fundamentos | robots.txt, bloqueo a Google, sitemap y número de URLs, meta robots, analítica instalada | Sitio |
| 2 Palabras clave | Búsquedas reales, CTR bajo en primera página, búsquedas a un paso del top 10, marca | Search Console (si lo dieron) |
| 3 Arquitectura | URLs del sitemap que reciben clics, estructura de tienda | Sitio + Search Console |
| 4 On-Page | H1, palabras, imágenes sin alt, Open Graph, texto de plantilla | Home |
| 5 Técnico | Title y meta, Schema JSON-LD, Core Web Vitals (LCP, CLS, TBT), rendimiento móvil, http→https, www, versiones de URL | Sitio + PageSpeed + Search Console |
| 6 Local | Perfil de Google: existe, categoría, ★ y reseñas; Schema LocalBusiness | Datos del prompt + sitio |
| 7 GEO | ¿ChatGPT te nombra?, a quién recomienda, fuentes citadas; entidad (Organization + sameAs); rastreadores de IA bloqueados | Respuestas pegadas + sitio |
| 8 Autoridad | — (sin datos) | Requiere DataForSEO |

Los bloques sin ningún dato salen «Sin datos» y no cuentan en el puntaje general.

## PageSpeed Insights
La API es gratuita. Sin clave, Google limita las consultas y en una sala con muchas personas en la misma red suele
responder 429. Soluciones:
1. Crear una clave gratis: Google Cloud Console → crear proyecto → «APIs y servicios» → habilitar «PageSpeed Insights API»
   → «Credenciales» → «Crear credenciales» → «Clave de API». Ponerla en `.env` como `PAGESPEED_API_KEY=...` (la persona
   la escribe; tú no la ves).
2. O abrir https://pagespeed.web.dev, analizar la home en «Móvil» y copiar los 4 puntajes y el LCP en `pagespeed` del config.

## Qué no hace
No estima tráfico, no lista palabras clave con volumen, no compara competidores, no mide backlinks ni el mapa de Google.
Para eso: DataForSEO (modo API o MCP). La siguiente corrida con DataForSEO se suma al historial del mismo dominio.

## Comprobar el perfil de Google sin DataForSEO
Si la persona no sabe si tiene perfil, pídele que busque el nombre del negocio en Google Maps. Si tienes búsqueda web,
puedes buscar «<nombre> <ciudad>» y anotar lo que veas en `notes`, pero el dato de `gbp` lo confirma la persona.
