# Armar el snapshot con el MCP de DataForSEO

Úsalo cuando el MCP de DataForSEO está conectado y no hay `.env` (configuración del MCP: paso 3 de `assets/guia-instalacion.html`). El snapshot sigue `snapshot-schema.md`. Guarda como `snapshots/<dominio>/<AAAA-MM-DD>.json` y corre `run.sh run <archivo>`.

Las respuestas grandes se guardan solas en un archivo temporal: procésalas con Python (no las leas completas) y conserva solo los campos del snapshot. Usa `limit` razonables (≤100 filas por lista).

| Clave del snapshot | Herramienta MCP | Parámetros típicos | Campos a tomar |
|---|---|---|---|
| `overview` | `dataforseo_labs_google_domain_rank_overview` | `target`, `location_name`, `language_code` | `metrics.organic`: count, etv, estimated_paid_traffic_cost, pos_*, is_new/up/down/lost |
| `history` | `dataforseo_labs_google_historical_rank_overview` | igual | `year`, `month`, `metrics.organic.count/etv` |
| `keywords` | `dataforseo_labs_google_ranked_keywords` | `limit` 100, `order_by` volumen desc | `keyword_data.keyword_info`, `ranked_serp_element.serp_item` (rank_group, url, etv), intent |
| `pages` | `dataforseo_labs_google_relevant_pages` | `limit` 50 | `page_address`, `metrics.organic.etv/count` |
| `subdomains` | `dataforseo_labs_google_subdomains` | — | `subdomain`, `metrics.organic` |
| `competitors` | `dataforseo_labs_google_competitors_domain` | `limit` 30 | `domain`, `intersections`, `avg_position`, `metrics` (tuyo) y `competitor_metrics` (del rival). Marca `kind`: directo / portal / otro |
| `gap` | `dataforseo_labs_google_domain_intersection` | `target1` = competidor, `target2` = tú, `intersections` false | `keyword_data`, `first_domain_serp_element.rank_group`. `actionable`: genérica y no navegacional |
| `keyword_ideas` | `dataforseo_labs_google_keyword_suggestions` (una por semilla) | `limit` 30, volumen > 30 | keyword, volumen, cpc, competition_level, intent |
| `seasonality` | `kw_data_google_ads_search_volume` | `keywords` | `monthly_searches` |
| `lighthouse` | `on_page_lighthouse` | `url` home | categories (×100), audits LCP/FCP/CLS/TBT/TTFB/TTI/redirects/total-byte-weight |
| `onpage` | `on_page_instant_pages` | `url` home | meta.htags, title_length, description_length, scripts_count, checks |
| `technologies` | `domain_analytics_technologies_domain_technologies` | `target` | `technologies` agrupadas |
| `backlinks.summary/anchors/timeseries/ref_domains` | `backlinks_summary`, `backlinks_anchors`, `backlinks_timeseries_new_lost_summary`, `backlinks_referring_domains` | últimos 12 meses | clasifica cada anchor en `kind`: spam / marca / url / genérico |
| `serp`, `local` | `serp_organic_live_advanced` | `keyword` local, `location_name` = país (ciudades pueden fallar) | `type: local_pack` → `local.pack` (rating, reviews); orgánicos → `serp` |
| `youtube` | `serp_youtube_organic_live_advanced` | `keyword` | título, canal, vistas |
| `ai.google_mentions/sources` | `ai_opt_llm_ment_agg_metrics` | `target` dominio, `platform` google | `total.sources_domain`, `ai_search_volume` |
| `ai.chatgpt` | `ai_optimization_llm_response` | `llm_type` chat_gpt, `web_search` true | ¿te nombra?, a quién recomienda, dominios citados (annotations) |
| `site` | — (no es MCP) | `run.sh` no lo expone; usa `python3 -c "import json,seo360.site_checks as s; print(json.dumps(s.run('<dominio>')))"` con `PYTHONPATH=scripts` | robots, sitemap, Schema, alt, redirecciones |

Notas aprendidas:
- La ubicación para `serp_organic_live_advanced` debe ser el país («Peru»), no «Lima,Lima Region,Peru».
- `business_data_business_listings_search` suele devolver cadenas grandes y no sirve para comparar tu ficha; usa el local pack del SERP.
- Google Trends devuelve datos dispersos para términos de poco volumen; usa los volúmenes mensuales de Google Ads para la estacionalidad.
- Anota en `notes` cada fuente que no se pudo consultar.
