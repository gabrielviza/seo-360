"""Revisiones directas del sitio (sin DataForSEO): robots.txt, sitemap, Schema JSON-LD,
imágenes sin alt y redirecciones. Solo usa la librería estándar."""
import json
import re
import urllib.request
from urllib.parse import urlparse

UA = {"User-Agent": "Mozilla/5.0 (compatible; SEO360/0.1)"}


def _get(url, timeout=20, method="GET"):
    req = urllib.request.Request(url, headers=UA, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.read().decode("utf8", "ignore")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _first_hop(url):
    """Devuelve (status, location) del primer salto sin seguir redirecciones."""
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        r = opener.open(urllib.request.Request(url, headers=UA, method="HEAD"), timeout=15)
        return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")
    except Exception:
        return None, None


def _walk_types(o, found):
    if isinstance(o, dict):
        t = o.get("@type")
        if t:
            found.update(t if isinstance(t, list) else [t])
        for v in o.values():
            _walk_types(v, found)
    elif isinstance(o, list):
        for v in o:
            _walk_types(v, found)


def run(domain):
    base = f"https://{domain}"
    out = {"domain": domain}
    # robots.txt
    try:
        st, _, body = _get(base + "/robots.txt")
        lines = [l.strip() for l in body.splitlines()]
        # Agrupa las reglas por user-agent: solo cuenta como bloqueo total un "Disallow: /" para * o Googlebot
        groups, agents, in_rules = {}, [], False
        for l in lines:
            l = l.split("#", 1)[0].strip()
            if ":" not in l:
                continue
            k, v = [x.strip() for x in l.split(":", 1)]
            k = k.lower()
            if k == "user-agent":
                if in_rules:
                    agents, in_rules = [], False
                agents.append(v)
            elif k in ("allow", "disallow"):
                in_rules = True
                for a in agents:
                    groups.setdefault(a.lower(), []).append((k, v))
        def _blocked(agent):
            rules = groups.get(agent, [])
            return ("disallow", "/") in rules and ("allow", "/") not in rules
        blocks_all = _blocked("*") or _blocked("googlebot")
        ai_bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web", "anthropic-ai", "Google-Extended", "PerplexityBot", "CCBot", "Applebot-Extended", "Bytespider", "meta-externalagent"]
        out["robots"] = {"exists": st == 200, "blocks_all": blocks_all,
                         "ai_blocked": [a for a in ai_bots if _blocked(a.lower())],
                         "sitemaps": [l.split(":", 1)[1].strip() for l in lines if l.lower().startswith("sitemap:")]}
    except Exception as e:
        out["robots"] = {"exists": False, "error": str(e)}
    # sitemap
    sm = {"found": False, "total_urls": 0, "breakdown": {}}
    candidates = (out["robots"].get("sitemaps") or []) + [base + "/sitemap_index.xml", base + "/sitemap.xml"]
    for c in candidates:
        try:
            st, _, xml = _get(c)
            if st != 200:
                continue
            sm["found"], sm["url"] = True, c
            subs = re.findall(r"<sitemap>.*?<loc>(.*?)</loc>", xml, re.S)
            if subs:
                for s in subs:
                    try:
                        _, _, x = _get(s)
                        n = len(re.findall(r"<url>", x))
                        sm["breakdown"][s.rsplit("/", 1)[-1]] = n
                        sm["total_urls"] += n
                    except Exception:
                        sm["breakdown"][s.rsplit("/", 1)[-1]] = None
            else:
                sm["total_urls"] = len(re.findall(r"<url>", xml))
            break
        except Exception:
            continue
    out["sitemap"] = sm
    # home: schema, imágenes, meta robots, lang, viewport
    try:
        st, final, html = _get(base + "/")
        blocks = re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", html, re.S)
        types = set()
        for b in blocks:
            try:
                _walk_types(json.loads(b), types)
            except Exception:
                pass
        imgs = re.findall(r"<img[^>]*>", html)
        no_alt = [i for i in imgs if not re.search(r'alt="[^"]+"', i)]
        out["home"] = {
            "status": st, "final_url": final, "html_bytes": len(html),
            "schema_types": sorted(types), "jsonld_blocks": len(blocks),
            "img_total": len(imgs), "img_without_alt": len(no_alt),
            "lang": (re.findall(r'<html[^>]*lang="([^"]+)"', html) or [None])[0],
            "viewport": "name=\"viewport\"" in html,
            "robots_meta": (re.findall(r'<meta name="robots" content="([^"]*)"', html) or [None])[0],
            "generators": re.findall(r'<meta name="generator" content="([^"]*)"', html),
            "h1_count": len(re.findall(r"<h1[\s>]", html)),
            "has_gtm": "googletagmanager" in html,
            "analytics": [n for n, pat in (("Google Tag Manager", "googletagmanager"), ("Google Analytics", r"gtag\(|google-analytics\.com|G-[A-Z0-9]{6,}"),
                                           ("Microsoft Clarity", "clarity.ms"), ("Meta Pixel", r"fbq\(|connect\.facebook\.net"), ("Plausible", "plausible.io"),
                                           ("Umami", "umami"), ("Hotjar", "hotjar")) if re.search(pat, html)],
            "template_placeholders": sorted(set(re.findall(r"\{\{\s*[\w.\[\]]+\s*\}\}", re.sub(r"<(script|style|template)\b.*?</\1>", "", html, flags=re.S | re.I))))[:6],
            # sameAs cuenta solo si apunta fuera del propio dominio (perfiles sociales, Google, directorios)
            "schema_sameas": sorted({u for b in blocks for m in re.findall(r'"sameAs"\s*:\s*(\[[^\]]*\]|"[^"]*")', b) for u in re.findall(r'https?://[^"\s]+', m)}),
            "schema_has_sameas": any(domain.split(".")[0] not in u.split("/")[2] for b in blocks for m in re.findall(r'"sameAs"\s*:\s*(\[[^\]]*\]|"[^"]*")', b) for u in re.findall(r'https?://[^"\s]+', m)),
            "schema_has_address": any('"address"' in b or '"PostalAddress"' in b for b in blocks),
            "schema_has_logo": any('"logo"' in b for b in blocks),
        }
    except Exception as e:
        out["home"] = {"error": str(e)}
    # redirecciones http → https y www → raíz
    out["redirects"] = {"http": _first_hop(f"http://{domain}/"), "www": _first_hop(f"https://www.{domain}/")}
    return out


if __name__ == "__main__":
    import sys
    print(json.dumps(run(sys.argv[1]), ensure_ascii=False, indent=1))
