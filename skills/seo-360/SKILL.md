---
name: seo-360
description: >-
  Diagnóstico SEO 360 completo de un sitio web con la metodología de Ecosistema Digital 360 (Módulo 2 · SEO · Gema de la Mente).
  Escanea SEO técnico, on-page, velocidad, Search Console, SEO local y Google Business Profile, visibilidad en ChatGPT (GEO),
  palabras clave, competencia y autoridad; guarda cada corrida en SQLite y entrega DOS reportes: el informe técnico
  (Excel con plan de tareas + dashboard web) y el reporte ejecutivo estilo agencia (HTML listo para PDF).
  Úsala siempre que pidan auditar, diagnosticar, escanear, revisar o reportar el SEO de un dominio o tienda (WordPress,
  Shopify, Astro, Wix u otra), medir si ChatGPT recomienda el negocio, revisar SEO local o el perfil de Google, analizar
  competencia o keyword gap, preparar un reporte SEO para un cliente o jefe, o actualizar y comparar el reporte de un
  cliente, aunque no mencionen «SEO 360» ni DataForSEO. Funciona con o sin DataForSEO y con o sin Search Console.
license: Propietaria · Ecosistema Digital 360
metadata:
  version: "2.0.0"
  autor: "Gabriel Viza · @gabriel.viza · Consultor digital"
  comunidad: "https://www.skool.com/ecosistema-digital-360/about"
---

# SEO 360

Convierte una revisión directa del sitio (y, si existen, los datos de DataForSEO y Search Console) en un diagnóstico
accionable, ordenado por los 8 bloques del Módulo 2 de la comunidad. Cada corrida queda guardada en SQLite para
repetirla y compararla mes a mes.

## Qué entrega (siempre los dos)
1. **Informe técnico** para el equipo: Excel (`reports/Reporte-SEO-360-<dominio>-<fecha>.xlsx`) con «Resumen gerencial»,
   «Plan de tareas» (qué corregir, quién, cómo en su plataforma) y una pestaña por bloque. Con DataForSEO, además el
   dashboard web (`web/`, Astro + React) con tablero de tareas.
2. **Reporte ejecutivo** para quien decide, estilo agencia (`reports/Reporte-Ejecutivo-SEO-360-<dominio>-<fecha>.html`):
   portada, resumen en 60 segundos, indicadores, salud por bloque, 7 prioridades con su porqué, matriz impacto × esfuerzo,
   hoja de ruta 30/60/90, IA y mapa, quién hace qué, límites y próximos pasos. Se abre en el navegador y se guarda como
   PDF con el botón «Imprimir / guardar PDF». Estructura detallada: `references/reporte-ejecutivo.md`.

## Reglas fijas
- Todo entregable lleva el logo, el enlace https://www.skool.com/ecosistema-digital-360/about y la firma
  «@gabriel.viza · Consultor digital». El código ya lo incluye: no lo quites.
- Primero lo gerencial, después el detalle. Cada hallazgo cita su lección del Módulo 2 («bloque › tema»).
- No inventes datos. Lo que no se pudo medir va en «Límites» y el bloque sale «sin datos» (no se califica ni promedia).
- Nunca pidas, escribas ni muestres credenciales (DataForSEO, Google). No abras ni imprimas `.env`, `~/.claude.json` ni
  `~/.codex/config.toml`. Si alguien pega una clave en el chat, avísale que la regenere.
- Los «4 pilares» de GEO no están definidos en este material: no inventes su definición.
- Español neutro. El diagnóstico no depende de la plataforma (WordPress, Shopify, Astro, Wix u otra).

## Cómo ejecutar
`SKILL_DIR` es la carpeta de este SKILL.md (en Claude Code, `${CLAUDE_SKILL_DIR}`). El comando trabaja en la carpeta
actual (o en `SEO360_HOME`):

```bash
"$SKILL_DIR/scripts/run.sh" <comando> ...
```
Si falta openpyxl, el script lo dice y da el comando para crear `.venv` en la carpeta de trabajo (luego lo usa solo).

| Comando | Qué hace |
|---|---|
| `init [carpeta]` | Crea la carpeta de trabajo: `config/`, `.env.example`, dashboard `web/`, logo |
| `libre config/<dominio>.json` | **Escaneo libre, sin DataForSEO**: sitio + PageSpeed + Search Console + GBP + ChatGPT → Excel + ejecutivo |
| `auto config/<dominio>.json` | Con DataForSEO por API (`.env`): recolecta todo → Excel + dashboard + ejecutivo |
| `run <snapshot.json>` | Guarda un snapshot ya armado (modo MCP) → Excel + dashboard + ejecutivo |
| `ejecutivo <dominio>` | Solo el reporte ejecutivo de la última corrida |
| `report <dominio>` / `web <dominio>` | Solo el Excel / solo los datos del dashboard |
| `status <dominio>` · `mark <dominio> <clave> <estado>` | Corridas guardadas · estado de una tarea (abierto, en curso, hecho) |

## Flujo de una corrida

### 1. Prompt inicial (entrevista corta)
Si la persona pegó el prompt de `references/prompt-inicial.md`, toma los datos de ahí. Si no, pregúntale solo lo que
no puedas inferir, en un único mensaje:
- Dominio, nombre del negocio, ciudad y país, idioma, qué vende (una línea).
- ¿Atiende en un lugar físico o zona (negocio local) o solo en línea?
- Búsqueda local principal (p. ej. «dentista en Miraflores»).
- Google Business Profile: ¿tiene? Si sí, nombre como sale en Maps, categoría, valoración y número de reseñas.
- 2-3 competidores (opcional).
- 3 preguntas que un cliente le haría a ChatGPT para encontrar su negocio, y **lo que ChatGPT responde** a cada una
  (la persona las pregunta en ChatGPT y pega las respuestas). Si no las tiene, ofrécele el texto de las preguntas para
  que las copie y siga sin ellas.
- Search Console (opcional): si tiene acceso, que exporte Rendimiento → Exportar → Descargar CSV (o ZIP) y te dé la ruta.
  Si no tiene, **sigue sin él**: no es obligatorio. Cómo exportar: `references/search-console.md`.

### 2. Preparar la carpeta y el config
Si no existe `config/`, ejecuta `init`. Crea `config/<dominio>.json` desde `config/ejemplo.com.json` (con DataForSEO) o
`config/libre.ejemplo.json` (escaneo libre). Campos y ejemplos: `references/prompt-inicial.md`. Las respuestas de
ChatGPT van en `ai_answers`; la carpeta o ZIP de Search Console en `gsc_export`; el perfil de Google en `gbp`.

### 3. Elegir cómo conseguir los datos
- **A. Escaneo libre** (no requiere cuentas): `libre`. Mide rastreo, indexación básica, Schema, on-page, velocidad
  (PageSpeed Insights), Search Console si lo dieron, perfil de Google y ChatGPT con lo que la persona aportó. Si
  PageSpeed devuelve 429, pide `PAGESPEED_API_KEY` en `.env` (gratis) o que copie los puntajes de pagespeed.web.dev en
  `pagespeed` del config. Detalle: `references/escaneo-libre.md`.
- **B. DataForSEO por API** (más completo, repetible): si hay `.env` con `DATAFORSEO_LOGIN` y `DATAFORSEO_PASSWORD`, `auto`.
  Añade palabras clave con volumen, competidores, keyword gap, backlinks, mapa de Google, Google AI y ChatGPT automático.
- **C. MCP de DataForSEO** (si sus herramientas están conectadas y no hay `.env`): `references/mcp-mode.md`. Arma el
  snapshot, añade `gsc` con `python -m seo360.gsc <carpeta>` si hay exportación, y corre `run`.
- **Demo**: `run assets/example/terruacafe.com-2026-10-01.json`.

Complementa con lo que puedas verificar tú mismo y anótalo en `notes` del snapshot (nunca como dato medido si no lo es):
por ejemplo, si con búsqueda web confirmas que el perfil de Google existe.

### 4. Revisar antes de entregar
Abre el Excel (pestaña «Resumen gerencial») y el reporte ejecutivo. Confirma que los hallazgos urgentes tengan evidencia
real, que los números coincidan con el snapshot y que los «Límites» digan qué faltó. Con DataForSEO, levanta el
dashboard (`cd web && npm install && npm run dev`).

### 5. Entregar
- Rutas del Excel y del reporte ejecutivo (y cómo guardarlo en PDF: abrir en el navegador → «Imprimir / guardar PDF»).
- Resumen de 5 líneas: puntaje, urgentes, lo que va bien, las 3 primeras tareas y qué ganaría el negocio.
- Límites de la corrida y qué sumar en la próxima (Search Console, DataForSEO, respuestas de ChatGPT).

## Corridas siguientes
Repite con el mismo dominio. La base conserva el historial; Excel, dashboard y ejecutivo comparan con la corrida anterior.
Una tarea marcada «hecho» que reaparece pasa a «reabierto».

## Los 8 bloques y sus reglas
`references/modulo-m2.md` explica cada bloque y sus claves de hallazgo. Las reglas viven en `scripts/seo360/findings.py`:
bloque, tema de M2, severidad, evidencia, por qué importa, solución por plataforma (`wordpress`, `shopify`, `astro`,
`otro`), responsable, esfuerzo e impacto. Un hallazgo sin evidencia o sin solución no ayuda al equipo.

## Límites conocidos
- El escaneo libre revisa la home a fondo y el sitemap completo, pero no rastrea todas las URLs.
- El mapa de Google (local pack) y las menciones en Google AI solo se miden con DataForSEO.
- Sin Search Console, el tráfico es estimado (DataForSEO) o no se mide (escaneo libre).
