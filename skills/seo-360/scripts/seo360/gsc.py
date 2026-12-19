"""Lee una exportación de Search Console (Rendimiento → Exportar → CSV) y la resume para el snapshot.

La carpeta exportada trae Consultas.csv, Páginas.csv, Gráfico.csv, Dispositivos.csv, Países.csv y
Filtros.csv (o sus nombres en inglés: Queries, Pages, Chart, Devices, Countries, Filters).
Solo usa la librería estándar. Uso: python -m seo360.gsc <carpeta> > gsc.json
"""
import csv
import json
import os
import re
import sys
from collections import OrderedDict

FILES = {
    "queries": ("Consultas.csv", "Queries.csv"),
    "pages": ("Páginas.csv", "Pages.csv"),
    "chart": ("Gráfico.csv", "Chart.csv"),
    "devices": ("Dispositivos.csv", "Devices.csv"),
    "countries": ("Países.csv", "Countries.csv"),
    "filters": ("Filtros.csv", "Filters.csv"),
    "appearance": ("Aparición en búsquedas.csv", "Search appearance.csv"),
}


def _read(folder, key):
    for name in FILES[key]:
        p = os.path.join(folder, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8-sig") as f:
                return list(csv.reader(f))
    return []


def _num(s):
    s = (s or "").strip().replace("%", "")
    try:
        return float(s.replace(",", "")) if "." in s or "," not in s else float(s.replace(",", "."))
    except ValueError:
        return None


def _rows(table):
    """Convierte [cabecera, filas...] en dicts {name, clicks, impressions, ctr, position}."""
    out = []
    for r in table[1:]:
        if len(r) < 5:
            continue
        name = " ".join(r[0].split())
        c, i, ctr, p = (_num(x) for x in r[1:5])
        out.append({"name": name, "clicks": int(c or 0), "impressions": int(i or 0), "ctr": (ctr or 0) / 100, "position": p})
    return out


def _unzip(path):
    """Search Console entrega un .zip: se extrae junto al archivo (carpeta con el mismo nombre)."""
    import zipfile
    dest = os.path.splitext(path)[0]
    with zipfile.ZipFile(path) as z:
        z.extractall(dest)
    subs = [os.path.join(dest, d) for d in os.listdir(dest) if os.path.isdir(os.path.join(dest, d))]
    return subs[0] if len(subs) == 1 and not any(n.endswith(".csv") for n in os.listdir(dest)) else dest


def load(folder):
    if str(folder).lower().endswith(".zip"):
        folder = _unzip(folder)
    if not any(_read(folder, k) for k in ("queries", "pages", "chart")):
        raise ValueError(f"no encontré Consultas.csv / Páginas.csv / Gráfico.csv en {folder}")
    chart = _rows(_read(folder, "chart"))
    monthly = OrderedDict()
    for d in chart:
        m = monthly.setdefault(d["name"][:7], {"month": d["name"][:7], "days": 0, "clicks": 0, "impressions": 0, "_pos": 0.0})
        m["days"] += 1
        m["clicks"] += d["clicks"]
        m["impressions"] += d["impressions"]
        m["_pos"] += (d["position"] or 0) * d["impressions"]
    months = []
    for m in monthly.values():
        m["position"] = round(m.pop("_pos") / m["impressions"], 1) if m["impressions"] else None
        months.append(m)
    filters = {r[0]: r[1] for r in _read(folder, "filters")[1:] if len(r) >= 2}
    queries, pages = _rows(_read(folder, "queries")), _rows(_read(folder, "pages"))
    return {
        "source": "Search Console (exportación CSV)",
        "period": filters.get("Fecha") or filters.get("Date"),
        "search_type": filters.get("Tipo de búsqueda") or filters.get("Search type"),
        "first_day": chart[0]["name"] if chart else None,
        "last_day": chart[-1]["name"] if chart else None,
        "totals": {"clicks": sum(d["clicks"] for d in chart), "impressions": sum(d["impressions"] for d in chart)},
        "monthly": months,
        "queries": queries,
        "pages": pages,
        "devices": _rows(_read(folder, "devices")),
        "countries": _rows(_read(folder, "countries"))[:15],
        "appearance": _rows(_read(folder, "appearance")),
    }


def url_variants(pages, domain):
    """Agrupa las URLs con impresiones que son copias o restos de otra (http, www, barra final,
    #fragmentos, subdominios, archivos, rutas con parámetros .php). Devuelve {grupo: {urls, impressions, clicks, examples}}."""
    groups = OrderedDict((k, {"urls": 0, "impressions": 0, "clicks": 0, "examples": []}) for k in
                         ("http", "www", "barra final duplicada", "fragmento #", "subdominio", "archivo", "script .php con parámetros"))
    seen = {}
    dom = re.escape(domain)
    for p in pages:
        u = p["name"]
        key = re.sub(r"^https?://(www\.)?", "", u).split("#")[0].rstrip("/")
        seen.setdefault(key, []).append(p)

    def put(g, p):
        G = groups[g]
        G["urls"] += 1
        G["impressions"] += p["impressions"]
        G["clicks"] += p["clicks"]
        if len(G["examples"]) < 3:
            G["examples"].append(p["name"])

    for p in pages:
        u = p["name"]
        if u.startswith("http://"):
            put("http", p)
        if re.match(rf"https?://www\.{dom}", u):
            put("www", p)
        if "#" in u:
            put("fragmento #", p)
        if re.match(rf"https?://(?!www\.)[^/]+\.{dom}", u):
            put("subdominio", p)
        if re.search(r"\.(pdf|docx?|xlsx?)$", u, re.I):
            put("archivo", p)
        if re.search(r"\.php\?", u):
            put("script .php con parámetros", p)
    for key, ps in seen.items():
        vs = [q for q in ps if "#" not in q["name"]]
        if any(q["name"].endswith("/") for q in vs) and any(not q["name"].endswith("/") for q in vs):
            # se cuenta la página una vez, con la suma de lo que reparten sus versiones
            put("barra final duplicada", {"name": " y ".join(sorted({q["name"] for q in vs}, key=len)[:2]),
                                          "impressions": sum(q["impressions"] for q in vs), "clicks": sum(q["clicks"] for q in vs)})
    return {k: v for k, v in groups.items() if v["urls"]}


if __name__ == "__main__":
    print(json.dumps(load(sys.argv[1]), ensure_ascii=False, indent=1))
