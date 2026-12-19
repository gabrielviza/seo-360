# Formato del snapshot (una corrida)

Un archivo JSON por dominio y fecha en `snapshots/<dominio>/<AAAA-MM-DD>.json`. Ejemplo completo:
`snapshots/terruacafe.com/2026-10-01.json`. Todos los bloques son opcionales; los hallazgos que dependen de un
bloque ausente simplemente no se generan.

| Clave | Contenido |
|---|---|
| `domain`, `business_name`, `location`, `language`, `run_date`, `source` | Identidad de la corrida |
| `overview` | `keywords`, `etv`, `paid_cost`, `is_new/up/down/lost`, `pos_dist` (rango → cantidad) |
| `history` | `[{month, keywords, etv}]` |
| `keywords` | `[{keyword, volume, cpc, competition, kd, intent, position, url, etv}]` |
| `pages`, `subdomains` | Tráfico por página / subdominio |
| `competitors` | `[{domain, kind(directo/portal/otro), shared_keywords, avg_position, my_etv, their_etv, domain_etv}]` |
| `gap` | `[{competitor, keyword, volume, competitor_position, intent, actionable}]` |
| `keyword_ideas` | `[{keyword, volume, cpc, competition, intent, page_type, action}]` |
| `seasonality` | `{months: [...], series: {keyword: [volúmenes]}}` |
| `lighthouse` | puntajes 0-100 + `lcp_ms, fcp_ms, cls, tbt_ms, ttfb_ms, tti_ms, redirects_ms, total_bytes` |
| `onpage` | Auditoría de la home (H1, title, meta, palabras, scripts…) |
| `technologies` | `[{category, name}]` |
| `site` | Salida de `seo360.site_checks.run()` (robots, sitemap, Schema, alt, redirecciones) |
| `backlinks` | `summary`, `anchors` (con `kind`: spam/marca/url/genérico), `timeseries`, `ref_domains`, `link_targets` |
| `local` | `query`, `pack` (mapa de Google), `me_in_pack`, `platforms` |
| `ai` | `google_mentions`, `ai_search_volume`, `sources`, `chatgpt{model,prompt,blocks,cited_domains}` |
| `serp`, `serp_features`, `youtube`, `notes` | SERP en vivo, señales de zero-click, videos, límites de la corrida |
