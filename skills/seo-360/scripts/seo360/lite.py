"""Escaneo libre: arma el snapshot SIN DataForSEO, para quien recién empieza.

Fuentes (todas gratis):
  - Revisión directa del sitio (robots, sitemap, Schema, alt, redirecciones, rastreadores de IA)   → site_checks
  - Auditoría on-page de la home (title, meta, H1, palabras, Open Graph, canonical, scripts)         → aquí
  - PageSpeed Insights de Google (Lighthouse móvil). Opcional: PAGESPEED_API_KEY en .env              → aquí
  - Search Console exportado (carpeta o .zip de Rendimiento → Exportar)                               → gsc
  - Google Business Profile: los datos que da la persona en el prompt inicial (config["gbp"])
  - ChatGPT: las respuestas que la persona copia de ChatGPT a sus preguntas (config["ai_answers"])

Lo que no mide (palabras clave con volumen, competidores, backlinks, mapa de Google) queda declarado en `notes`
y el bloque sale «sin datos» en el reporte: no se inventa.

Uso: python -m seo360 libre config/<dominio>.json
"""
import datetime as dt
import html as htmllib
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

from . import site_checks
from .paths import home

UA = {"User-Agent": "Mozilla/5.0 (compatible; SEO360/0.2)"}


def _env(name):
    if os.environ.get(name):
        return os.environ[name]
    p = home() / ".env"
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _fetch(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.geturl(), r.read().decode("utf8", "ignore")


def _meta(html, attr, name):
    for tag in re.findall(r"<meta\b[^>]*>", html, re.I):
        if re.search(rf'{attr}\s*=\s*["\']{re.escape(name)}["\']', tag, re.I):
            m = re.search(r'content\s*=\s*["\']([^"\']*)["\']', tag, re.I)
            if m:
                return htmllib.unescape(m.group(1)).strip()
    return None


def onpage(url):
    """Auditoría on-page de una URL con la librería estándar (mismos campos que usa findings.py)."""
    final, html = _fetch(url)
    body = re.sub(r"<(script|style|noscript|template|svg)\b.*?</\1>", " ", html, flags=re.S | re.I)
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", body))
    words = len(re.findall(r"\w{2,}", text))
    title = htmllib.unescape((re.findall(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or [""])[0]).strip()
    desc = _meta(html, "name", "description") or ""
    h1 = [" ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", h)).split()) for h in re.findall(r"<h1\b[^>]*>(.*?)</h1>", html, re.S | re.I)]
    og_need = {"og:title": _meta(html, "property", "og:title"), "og:description": _meta(html, "property", "og:description"),
               "og:image": _meta(html, "property", "og:image"), "twitter:card": _meta(html, "name", "twitter:card")}
    host = urllib.parse.urlparse(final).netloc.replace("www.", "")
    links = re.findall(r'<a\b[^>]*href\s*=\s*["\']([^"\'#]+)', html, re.I)
    ext = [l for l in links if l.startswith("http") and host not in l]
    return {
        "url": final, "score": None, "title": title, "title_length": len(title), "description": desc, "description_length": len(desc),
        "canonical": bool(re.search(r'<link\b[^>]*rel\s*=\s*["\']canonical', html, re.I)), "https": final.startswith("https"),
        "h1_count": len(h1), "h1": h1[:8], "h2_count": len(re.findall(r"<h2\b", html, re.I)), "word_count": words,
        "images": len(re.findall(r"<img\b", html, re.I)), "scripts": len(re.findall(r"<script\b", html, re.I)),
        "internal_links": len(links) - len(ext), "external_links": len(ext), "html_bytes": len(html),
        "low_content_rate": words < 250 and len(html) > 150_000,
        "og_complete": all(og_need.values()), "og_missing": [k for k, v in og_need.items() if not v],
        "indexed_param_urls": [],
    }


def pagespeed(url, strategy="mobile"):
    """Lighthouse vía PageSpeed Insights (gratis). Devuelve el bloque `lighthouse` del snapshot o None."""
    q = [("url", url), ("strategy", strategy), ("locale", "es")] + [("category", c) for c in ("performance", "accessibility", "best-practices", "seo")]
    key = _env("PAGESPEED_API_KEY")
    if key:
        q.append(("key", key))
    api = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + urllib.parse.urlencode(q)
    with urllib.request.urlopen(urllib.request.Request(api, headers=UA), timeout=120) as r:
        lr = json.loads(r.read().decode("utf8")).get("lighthouseResult") or {}
    cat, aud = lr.get("categories", {}), lr.get("audits", {})
    sc = lambda k: round((cat.get(k, {}).get("score") or 0) * 100)
    nv = lambda k: (aud.get(k) or {}).get("numericValue")
    return {"device": strategy, "url": url, "source": "PageSpeed Insights", "performance": sc("performance"), "accessibility": sc("accessibility"),
            "best_practices": sc("best-practices"), "seo": sc("seo"), "lcp_ms": nv("largest-contentful-paint"), "fcp_ms": nv("first-contentful-paint"),
            "cls": nv("cumulative-layout-shift"), "tbt_ms": nv("total-blocking-time"), "ttfb_ms": nv("server-response-time"), "tti_ms": nv("interactive"),
            "redirects_ms": nv("redirects"), "total_bytes": nv("total-byte-weight"), "speed_index_ms": nv("speed-index")}


def _domain_of(u):
    return re.sub(r"^www\.", "", urllib.parse.urlparse(u if "//" in u else "https://" + u).netloc.lower())


def _recommended(answer):
    """Nombres que la IA destaca: negritas **así** o encabezados de lista numerada."""
    names = re.findall(r"\*\*([^*\n]{2,60})\*\*", answer)
    if not names:
        names = [m.strip(" :–-") for m in re.findall(r"^\s*\d+[.)]\s*([^\n:–-]{2,60})", answer, re.M)]
    out = []
    for n in names:
        n = n.strip(" :.")
        if n and n.lower() not in (x.lower() for x in out):
            out.append(n)
    return out[:8]


def chatgpt_blocks(cfg, me):
    """Convierte las respuestas copiadas de ChatGPT en el bloque `ai` del snapshot."""
    answers = list(cfg.get("ai_answers") or [])
    folder = cfg.get("ai_answers_dir")
    if folder and Path(folder).is_dir():  # un .txt o .md por pregunta: primera línea = pregunta, resto = respuesta
        for f in sorted(Path(folder).glob("*.[tm][xd]*")):
            lines = f.read_text(encoding="utf8").strip().splitlines()
            if lines:
                answers.append({"prompt": lines[0].lstrip("# ").strip(), "answer": "\n".join(lines[1:])})
    if not answers:
        return None
    terms = [t.lower() for t in (cfg.get("brand_terms") or [])] + [me.split(".")[0].lower()]
    blocks, cited = [], []
    for a in answers:
        text = a.get("answer") or ""
        urls = re.findall(r"https?://[^\s)\]>\"']+", text) + re.findall(r"\b(?:[a-z0-9-]+\.)+(?:com|pe|co|mx|es|cl|ar|org|net|io|app|com\.\w\w)\b", text.lower())
        doms = sorted({_domain_of(u) for u in urls if u})
        cited += doms
        rec = a.get("recommended") or _recommended(text)
        rec = rec if isinstance(rec, str) else ", ".join(rec)
        blocks.append({"topic": a.get("prompt", "").strip(), "mentions_me": any(t and t in text.lower() for t in terms),
                       "cited": ", ".join(d for d in doms if me.split(".")[0] in d), "recommended": rec or "(sin nombres claros en la respuesta)"})
    return {"google_mentions": 0, "ai_search_volume": 0, "sources": [],
            "chatgpt": {"model": cfg.get("llm_model", "ChatGPT") + " (respuesta copiada por la persona)", "prompt": "; ".join(b["topic"] for b in blocks),
                        "blocks": blocks, "cited_domains": sorted(set(cited))}}


def collect(cfg_path):
    cfg = json.load(open(cfg_path))
    me = cfg["domain"].replace("https://", "").replace("http://", "").strip("/")
    today = dt.date.today().isoformat()
    print(f"Escaneo libre de {me} (sin DataForSEO)…")
    snap = {"domain": me, "business_name": cfg.get("business_name"), "location": cfg.get("location"), "language": cfg.get("language", "es"),
            "run_date": today, "source": "escaneo-libre", "brand_terms": cfg.get("brand_terms", []), "ignore_queries": cfg.get("ignore_queries", []), "notes": []}
    notes = snap["notes"]
    print("  · revisando robots, sitemap, Schema e imágenes…")
    snap["site"] = site_checks.run(me)
    try:
        print("  · auditoría on-page de la home…")
        snap["onpage"] = onpage(f"https://{me}/")
    except Exception as e:
        notes.append(f"No se pudo leer la home para la auditoría on-page ({e}).")
    try:
        print("  · PageSpeed Insights móvil (puede tardar 30-60 s)…")
        snap["lighthouse"] = pagespeed(f"https://{me}/")
    except Exception as e:
        man = cfg.get("pagespeed") or {}
        if man.get("performance") is not None:  # puntajes copiados a mano desde pagespeed.web.dev
            snap["lighthouse"] = {"device": "mobile", "url": f"https://{me}/", "source": "pagespeed.web.dev (copiado a mano)",
                                  "performance": man.get("performance"), "accessibility": man.get("accessibility"), "best_practices": man.get("best_practices"),
                                  "seo": man.get("seo"), "lcp_ms": (man["lcp_s"] * 1000) if man.get("lcp_s") else None, "cls": man.get("cls"),
                                  "tbt_ms": man.get("tbt_ms"), "fcp_ms": (man["fcp_s"] * 1000) if man.get("fcp_s") else None}
        else:
            notes.append(f"PageSpeed Insights no respondió ({e}). Añade PAGESPEED_API_KEY en .env (gratis en Google Cloud) o copia los puntajes de pagespeed.web.dev en el config («pagespeed»).")
    if cfg.get("gsc_export"):
        from . import gsc
        try:
            snap["gsc"] = gsc.load(cfg["gsc_export"])
            print("  · Search Console cargado:", snap["gsc"].get("period") or "")
        except Exception as e:
            notes.append(f"No se pudo leer la exportación de Search Console ({e}).")
    else:
        notes.append("Sin Search Console: clics, impresiones y posición real no se midieron (opcional; ver cómo exportarlo en el README).")
    gbp = cfg.get("gbp") or {}
    local_q = cfg.get("local_query")
    if gbp or local_q:
        snap["local"] = {"query": local_q, "pack": [], "me_in_pack": None, "platforms": cfg.get("local_platforms", []), "gbp": gbp,
                         "online_first": bool(cfg.get("online_only"))}
        if not cfg.get("local_pack"):
            notes.append("El mapa de Google (local pack) no se consultó en el escaneo libre: revísalo a mano buscando «" + (local_q or "tu búsqueda local") + "».")
        else:
            snap["local"]["pack"] = cfg["local_pack"]
            snap["local"]["me_in_pack"] = any(p.get("is_me") for p in cfg["local_pack"])
    ai = chatgpt_blocks(cfg, me)
    if ai:
        snap["ai"] = ai
    else:
        notes.append("Sin respuestas de ChatGPT: copia en el prompt lo que ChatGPT responde a tus 3 preguntas para medir el bloque GEO.")
    notes.append("Escaneo libre: palabras clave con volumen, competidores, backlinks y tráfico estimado requieren DataForSEO (modo API o MCP).")
    out = home() / "snapshots" / me / f"{today}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(snap, open(out, "w"), ensure_ascii=False, indent=1)
    return out
