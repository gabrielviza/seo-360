"""Recolector: llama a la API REST de DataForSEO y arma el snapshot de una corrida.

Credenciales: variables de entorno DATAFORSEO_LOGIN (o su alias DATAFORSEO_USERNAME) y DATAFORSEO_PASSWORD, o un archivo .env
en la carpeta de trabajo. Son los mismos nombres que usa el MCP oficial de DataForSEO.
Uso:  python -m seo360 collect config/<dominio>.json
Solo librería estándar. Cada llamada cuesta centavos; el recolector hace ~20 consultas por corrida.
"""
import base64
import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import site_checks

from .paths import home
API = "https://api.dataforseo.com/v3"
BIG_DOMAINS_ETV = 500_000  # por encima de esto un dominio se considera portal, no competidor directo
SPAM_WORDS = re.compile(r"(link ?building|backlink|dofollow|pbn|buy backlinks|seo authority|rank first page|premium)", re.I)


def _env():
    f = home() / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Client:
    def __init__(self, raw_dir=None):
        _env()
        login = os.environ.get("DATAFORSEO_LOGIN") or os.environ.get("DATAFORSEO_USERNAME")
        pwd = os.environ.get("DATAFORSEO_PASSWORD")
        if not login or not pwd:
            raise SystemExit("Faltan DATAFORSEO_LOGIN y DATAFORSEO_PASSWORD (variables de entorno o archivo .env).")
        self.auth = "Basic " + base64.b64encode(f"{login}:{pwd}".encode()).decode()
        self.raw_dir = Path(raw_dir) if raw_dir else None
        self.cost = 0.0

    def post(self, path, body, label=None):
        req = urllib.request.Request(f"{API}/{path}", data=json.dumps([body]).encode(), method="POST",
                                     headers={"Authorization": self.auth, "Content-Type": "application/json"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    resp = json.loads(r.read())
                break
            except urllib.error.URLError as e:
                if attempt == 2:
                    print(f"  ✗ {label or path}: {e}")
                    return None
                time.sleep(2)
        self.cost += resp.get("cost") or 0
        task = (resp.get("tasks") or [{}])[0]
        if task.get("status_code") != 20000:
            print(f"  ✗ {label or path}: {task.get('status_message')}")
            return None
        if self.raw_dir:  # copia cruda: nada se pierde aunque cambie el formato del snapshot
            self.raw_dir.mkdir(parents=True, exist_ok=True)
            (self.raw_dir / f"{(label or path).replace('/', '_')}.json").write_text(json.dumps(resp, ensure_ascii=False))
        res = (task.get("result") or [None])[0]
        return res


def _loc(cfg):
    return {"location_name": cfg["location"], "language_code": cfg["language"]}


# ───────── normalizadores (respuesta cruda → forma del snapshot) ─────────
def n_overview(res):
    m = ((res or {}).get("items") or [{}])[0].get("metrics", {}).get("organic", {})
    keys = ["pos_1", "pos_2_3", "pos_4_10", "pos_11_20", "pos_21_30", "pos_31_40", "pos_41_50", "pos_51_60"]
    names = ["1", "2-3", "4-10", "11-20", "21-30", "31-40", "41-50", "51-60"]
    return {"keywords": m.get("count", 0), "etv": round(m.get("etv", 0), 1), "paid_cost": round(m.get("estimated_paid_traffic_cost", 0), 1),
            "is_new": m.get("is_new", 0), "is_up": m.get("is_up", 0), "is_down": m.get("is_down", 0), "is_lost": m.get("is_lost", 0),
            "pos_dist": {n: m.get(k, 0) for k, n in zip(keys, names) if m.get(k)}}


def n_history(res):
    out = []
    for it in (res or {}).get("items") or []:
        o = it.get("metrics", {}).get("organic", {})
        out.append({"month": f"{it['year']}-{it['month']:02d}", "keywords": o.get("count", 0), "etv": round(o.get("etv", 0), 1)})
    return sorted(out, key=lambda x: x["month"])


def n_keywords(res):
    out = []
    for it in (res or {}).get("items") or []:
        k = it["keyword_data"]
        ki = k.get("keyword_info", {})
        s = it["ranked_serp_element"]["serp_item"]
        out.append({"keyword": k["keyword"], "volume": ki.get("search_volume"), "cpc": ki.get("cpc"), "competition": ki.get("competition_level"),
                    "kd": (k.get("keyword_properties") or {}).get("keyword_difficulty"), "intent": (k.get("search_intent_info") or {}).get("main_intent"),
                    "position": s.get("rank_group"), "url": s.get("url"), "etv": round(s.get("etv") or 0, 3)})
    return out


def n_pages(res):
    return [{"url": it["page_address"], "etv": round(it["metrics"]["organic"].get("etv", 0), 1), "keywords": it["metrics"]["organic"].get("count", 0)}
            for it in (res or {}).get("items") or []]


def n_subdomains(res):
    return [{"subdomain": it["subdomain"], "keywords": it["metrics"]["organic"].get("count", 0), "etv": round(it["metrics"]["organic"].get("etv", 0), 1)}
            for it in (res or {}).get("items") or []]


def n_competitors(res, me, direct):
    out = []
    for it in (res or {}).get("items") or []:
        d = it["domain"]
        if d == me:
            continue
        theirs = (it.get("competitor_metrics") or {}).get("organic", {})
        mine = (it.get("metrics") or {}).get("organic", {})
        big = (it.get("full_domain_metrics") or {}).get("organic", {}).get("etv", 0) > BIG_DOMAINS_ETV
        kind = "directo" if (d in direct or d.replace("www.", "") in direct) else ("portal" if big else "otro")
        out.append({"domain": d, "kind": kind, "shared_keywords": it.get("intersections"), "avg_position": round(it.get("avg_position") or 0, 1),
                    "my_etv": round(mine.get("etv", 0), 1), "their_etv": round(theirs.get("etv", 0), 1),
                    "domain_etv": round((it.get("full_domain_metrics") or {}).get("organic", {}).get("etv", 0))})
    return out


NEAR = re.compile(r"(cerca de m[ií]|near me|cercan[oa])", re.I)


def n_gap(res, comp, brand_terms):
    out = []
    for it in (res or {}).get("items") or []:
        k = it["keyword_data"]
        kw = k["keyword"]
        s = it.get("first_domain_serp_element") or {}
        intent = (k.get("search_intent_info") or {}).get("main_intent")
        out.append({"competitor": comp, "keyword": kw, "volume": k["keyword_info"].get("search_volume"), "competitor_position": s.get("rank_group"),
                    "intent": intent, "actionable": intent in ("commercial", "transactional") or bool(NEAR.search(kw))})
    return out


def _tokens(text):
    return {t[:5] for t in re.findall(r"[a-záéíóúñ]{4,}", (text or "").lower())}


def n_ideas(items, seeds=()):
    """Conserva solo ideas que contienen todas las palabras de alguna semilla (la API devuelve temas vecinos como 'clima lima')."""
    seed_sets = [_tokens(x) for x in seeds if _tokens(x)]
    out = []
    for it in items:
        toks = _tokens(it["keyword"])
        if seed_sets and not any(ss <= toks for ss in seed_sets):
            continue
        ki = it.get("keyword_info", {})
        out.append({"keyword": it["keyword"], "volume": ki.get("search_volume"), "cpc": ki.get("cpc"), "competition": ki.get("competition_level"),
                    "intent": (it.get("search_intent_info") or {}).get("main_intent"), "page_type": "Por clasificar", "action": "Asignar una URL según su intención"})
    return out


def n_lighthouse(res, url):
    it = ((res or {}).get("items") or [{}])[0]
    cat, aud = it.get("categories", {}), it.get("audits", {})
    sc = lambda k: round((cat.get(k, {}).get("score") or 0) * 100)
    nv = lambda k: (aud.get(k) or {}).get("numericValue")
    return {"device": (it.get("configSettings") or {}).get("formFactor", "desktop"), "url": url, "performance": sc("performance"), "accessibility": sc("accessibility"),
            "best_practices": sc("best-practices"), "seo": sc("seo"), "lcp_ms": nv("largest-contentful-paint"), "fcp_ms": nv("first-contentful-paint"),
            "cls": nv("cumulative-layout-shift"), "tbt_ms": nv("total-blocking-time"), "ttfb_ms": nv("server-response-time"), "tti_ms": nv("interactive"),
            "redirects_ms": nv("redirects"), "total_bytes": nv("total-byte-weight"), "speed_index_ms": nv("speed-index")}


def n_onpage(res):
    it = ((res or {}).get("items") or [{}])[0]
    m, c = it.get("meta", {}), it.get("checks", {})
    h = m.get("htags", {})
    return {"url": it.get("url"), "score": it.get("onpage_score"), "title": m.get("title"), "title_length": m.get("title_length"),
            "description_length": m.get("description_length"), "canonical": bool(m.get("canonical")), "https": c.get("is_https"),
            "h1_count": len(h.get("h1", [])), "h1": [x.strip() for x in h.get("h1", [])], "word_count": (m.get("content") or {}).get("plain_text_word_count"),
            "images": m.get("images_count"), "scripts": m.get("scripts_count"), "render_blocking": m.get("render_blocking_stylesheets_count"),
            "internal_links": m.get("internal_links_count"), "external_links": m.get("external_links_count"),
            "html_errors": len((it.get("resource_errors") or {}).get("errors", [])), "duplicate_meta": m.get("duplicate_meta_tags", []),
            "low_content_rate": bool(c.get("low_content_rate")), "og_complete": bool((m.get("social_media_tags") or {}).get("og:title")),
            "indexed_param_urls": []}


def n_technologies(res):
    out = []
    names = {"cms": "CMS", "page_builders": "Constructor de páginas", "web_servers": "Servidor", "caching": "Caché", "cdn": "CDN", "databases": "Base de datos",
             "programming_languages": "Lenguaje", "marketing_automation": "Marketing", "security": "Seguridad", "miscellaneous": "Otros", "wordpress_plugins": "Plugins"}
    seen = set()
    it = ((res or {}).get("items") or [{}])[0]
    for group in (it.get("technologies") or {}).values():
        for cat, lst in group.items():
            for n in lst:
                if (cat, n) not in seen and cat != "blogs":
                    seen.add((cat, n)); out.append({"category": names.get(cat, cat.replace("_", " ").title()), "name": n})
    return out


def n_bl_summary(res):
    it = ((res or {}).get("items") or [{}])[0]
    return {"rank": it.get("rank"), "backlinks": it.get("backlinks"), "referring_domains": it.get("referring_domains"),
            "nofollow_domains": it.get("referring_domains_nofollow"), "broken_backlinks": it.get("broken_backlinks"), "broken_pages": it.get("broken_pages"),
            "spam_score": it.get("backlinks_spam_score"), "target_spam_score": (it.get("info") or {}).get("target_spam_score")}


def n_anchors(res, brand_terms):
    out = []
    for it in (res or {}).get("items") or []:
        a = it.get("anchor", "")
        low = a.lower()
        kind = "spam" if SPAM_WORDS.search(a) else ("url" if low.startswith("http") else ("marca" if any(b in low for b in brand_terms) else "genérico"))
        out.append({"anchor": a.strip()[:140], "backlinks": it.get("backlinks"), "domains": it.get("referring_domains"), "spam_score": it.get("backlinks_spam_score"), "kind": kind})
    return out


def n_timeseries(res):
    return [{"month": it["date"][:7], "new": it.get("new_backlinks", 0), "lost": it.get("lost_backlinks", 0)} for it in (res or {}).get("items") or []]


def n_ref_domains(res):
    return [{"domain": it["domain"], "rank": it.get("rank"), "backlinks": it.get("backlinks"), "spam_score": it.get("backlinks_spam_score")} for it in (res or {}).get("items") or []]


def n_serp(res, me_domain):
    out, pack = [], []
    for it in (res or {}).get("items") or []:
        t = it.get("type")
        if t == "local_pack":
            r = it.get("rating") or {}
            mine = me_domain in (it.get("domain") or "")
            pack.append({"name": it.get("title"), "rating": r.get("value"), "reviews": r.get("votes_count"), "address": (it.get("description") or "").split("\n")[0], "is_me": mine})
            out.append({"rank": len(out) + 1, "title": it.get("title"), "type": "local_pack", "is_me": mine})
        elif t == "organic":
            out.append({"rank": len(out) + 1, "title": f"{it.get('domain')}: {it.get('title')}", "type": "organic", "is_me": me_domain in (it.get("domain") or "")})
    return out, pack


def n_youtube(res):
    out = []
    for it in (res or {}).get("items") or []:
        if it.get("type") == "youtube_video":
            out.append({"rank": it["rank_group"], "title": it["title"], "channel": it.get("channel_name"), "views": it.get("views_count"), "age": it.get("publication_date")})
    return out[:10]


# ───────── orquestación ─────────
def collect(cfg_path, raw_root=None):
    cfg = json.load(open(cfg_path))
    me, loc = cfg["domain"], _loc(cfg)
    today = dt.date.today().isoformat()
    cl = Client(raw_dir=(Path(raw_root) if raw_root else home() / "raw" / me / today))
    print(f"Recolectando {me} ({cfg['location']}/{cfg['language']})…")
    snap = {"domain": me, "business_name": cfg.get("business_name"), "location": cfg["location"], "language": cfg["language"], "run_date": today,
            "source": "dataforseo-api", "notes": [], "brand_terms": cfg.get("brand_terms", []), "ignore_queries": cfg.get("ignore_queries", [])}
    if cfg.get("gsc_export"):  # carpeta con la exportación CSV de Search Console → Rendimiento
        from . import gsc
        snap["gsc"] = gsc.load(cfg["gsc_export"])
    L = "dataforseo_labs/google"
    snap["overview"] = n_overview(cl.post(f"{L}/domain_rank_overview/live", {"target": me, **loc}, "domain_rank_overview"))
    snap["history"] = n_history(cl.post(f"{L}/historical_rank_overview/live", {"target": me, **loc}, "historical_rank_overview"))
    snap["keywords"] = n_keywords(cl.post(f"{L}/ranked_keywords/live", {"target": me, **loc, "limit": 1000, "order_by": ["keyword_data.keyword_info.search_volume,desc"]}, "ranked_keywords"))
    snap["pages"] = n_pages(cl.post(f"{L}/relevant_pages/live", {"target": me, **loc, "limit": 50}, "relevant_pages"))
    snap["subdomains"] = n_subdomains(cl.post(f"{L}/subdomains/live", {"target": me, **loc}, "subdomains"))
    snap["competitors"] = n_competitors(cl.post(f"{L}/competitors_domain/live", {"target": me, **loc, "limit": 30}, "competitors_domain"), me, cfg.get("direct_competitors", []))
    gap = []
    for comp in cfg.get("direct_competitors", []):
        gap += n_gap(cl.post(f"{L}/domain_intersection/live", {"target1": comp, "target2": me, "intersections": False, **loc, "limit": 60}, f"gap_{comp}"), comp, cfg.get("brand_terms", []))
    snap["gap"] = gap
    ideas, seen = [], set()
    for seed in cfg.get("seed_keywords", []):  # keyword_suggestions devuelve frases que CONTIENEN la semilla (más relevantes que keyword_ideas)
        res = cl.post(f"{L}/keyword_suggestions/live", {"keyword": seed, **loc, "limit": 30, "filters": [["keyword_info.search_volume", ">", 30]], "order_by": ["keyword_info.search_volume,desc"]}, f"suggestions_{seed}")
        for it in (res or {}).get("items") or []:
            if it["keyword"] not in seen:
                seen.add(it["keyword"]); ideas.append(it)
    snap["keyword_ideas"] = sorted(n_ideas(ideas), key=lambda x: -(x["volume"] or 0))[:40]
    sv = cl.post("keywords_data/google_ads/search_volume/live", {"keywords": cfg.get("seasonality_keywords", []), **loc}, "search_volume")
    if sv and sv.get("items"):
        months = None
        series = {}
        for it in sv["items"]:
            ms = sorted(it.get("monthly_searches") or [], key=lambda m: (m["year"], m["month"]))
            months = [f"{m['year']}-{m['month']:02d}" for m in ms]
            series[it["keyword"]] = [m["search_volume"] for m in ms]
        snap["seasonality"] = {"months": months, "series": series}
    home_url = f"https://{me}/"
    snap["lighthouse"] = n_lighthouse(cl.post("on_page/lighthouse/live/json", {"url": home_url}, "lighthouse"), home_url)
    snap["onpage"] = n_onpage(cl.post("on_page/instant_pages", {"url": home_url}, "instant_pages"))
    snap["technologies"] = n_technologies(cl.post("domain_analytics/technologies/domain_technologies/live", {"target": me}, "technologies"))
    bl = {"summary": n_bl_summary(cl.post("backlinks/summary/live", {"target": me}, "bl_summary"))}
    bl["anchors"] = n_anchors(cl.post("backlinks/anchors/live", {"target": me, "limit": 25, "order_by": ["backlinks,desc"]}, "bl_anchors"), [b.lower() for b in cfg.get("brand_terms", [])] + [me.split(".")[0]])
    today_d = dt.date.today()
    bl["timeseries"] = n_timeseries(cl.post("backlinks/timeseries_new_lost_summary/live", {"target": me, "date_from": (today_d - dt.timedelta(days=365)).isoformat(), "date_to": today_d.isoformat(), "group_range": "month"}, "bl_timeseries"))
    bl["ref_domains"] = [r for r in n_ref_domains(cl.post("backlinks/referring_domains/live", {"target": me, "limit": 30, "order_by": ["rank,desc"]}, "bl_ref_domains")) if (r.get("rank") or 0) > 0][:10]
    bl["link_targets"] = []
    snap["backlinks"] = bl
    serp, pack = n_serp(cl.post("serp/google/organic/live/advanced", {"keyword": cfg["local_query"], "location_name": cfg["location"], "language_code": cfg["language"], "depth": 20}, "serp_local"), me)
    snap["serp"] = serp
    snap["local"] = {"query": cfg["local_query"], "pack": pack, "me_in_pack": any(p["is_me"] for p in pack), "platforms": []}
    snap["serp_features"] = {"people_also_ask": any(i.get("type") == "people_also_ask" for i in (cl.post("serp/google/organic/live/advanced", {"keyword": cfg["local_query"], "location_name": cfg["location"], "language_code": cfg["language"], "depth": 10}, "serp_features") or {}).get("items", [])), "ai_overview_in_paa": False, "local_pack": bool(pack), "query": cfg["local_query"]}
    snap["youtube"] = n_youtube(cl.post("serp/youtube/organic/live/advanced", {"keyword": cfg.get("youtube_query", cfg["domain"]), "location_name": cfg["location"], "language_code": cfg["language"], "block_depth": 15}, "youtube"))
    # IA
    agg = cl.post("ai_optimization/llm_mentions/aggregated_metrics/live", {"target": [{"domain": me}], "location_name": cfg["location"], "language_code": cfg["language"], "platform": "google"}, "llm_mentions")
    tot = (((agg or {}).get("items") or [{}])[0].get("total") or {})
    src = [{"domain": x["key"], "mentions": x["mentions"], "ai_volume": x["ai_search_volume"]} for x in tot.get("sources_domain", [])[:10]]
    first = (tot.get("platform") or [{}])[0]
    blocks, cited = [], []
    for p in cfg.get("ai_prompts", []):
        r = cl.post("ai_optimization/chat_gpt/llm_responses/live", {"user_prompt": p, "model_name": cfg.get("llm_model", "gpt-4o"), "web_search": True}, "chatgpt")
        text, urls = "", []
        for item in ((r or {}).get("items") or []):
            for sec in item.get("sections") or []:
                text += sec.get("text", "")
                urls += [a.get("url", "") for a in sec.get("annotations") or []]
        domains = sorted({re.sub(r"^www\.", "", re.sub(r"https?://([^/?#]+).*", r"\1", u)) for u in urls if u})
        cited += domains
        mine = any(b.lower() in text.lower() for b in cfg.get("brand_terms", [me.split('.')[0]]))
        blocks.append({"topic": p, "mentions_me": mine, "cited": ", ".join(d for d in domains if me in d), "recommended": "(ver respuesta de la IA en raw/)"})
    snap["ai"] = {"google_mentions": first.get("mentions", 0), "ai_search_volume": first.get("ai_search_volume", 0), "sources": src,
                  "chatgpt": {"model": cfg.get("llm_model", "gpt-4o") + " (web)", "prompt": "; ".join(cfg.get("ai_prompts", [])), "blocks": blocks, "cited_domains": sorted(set(cited))}}
    snap["site"] = site_checks.run(me)
    snap["notes"] = ["Corrida automática por API. Plataformas locales (TripAdvisor, Instagram) y 'link_targets' se completan a mano o en la próxima versión."]
    print(f"Listo. Costo aproximado: USD {cl.cost:.3f}")
    out = home() / "snapshots" / me / f"{today}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(snap, open(out, "w"), ensure_ascii=False, indent=1)
    return out
