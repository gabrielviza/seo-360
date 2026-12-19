"""Reporte ejecutivo (estilo agencia): una página web autocontenida, lista para imprimir a PDF.

Va aparte del informe técnico (Excel + dashboard). Está escrito para quien decide: dueño, gerente o cliente.
Estructura: portada · resumen en 60 segundos · indicadores · salud por bloque · prioridades · matriz
impacto × esfuerzo · hoja de ruta 30/60/90 · IA y SEO local · quién hace qué · límites · próximos pasos.
Solo librería estándar. Uso: python -m seo360 ejecutivo <dominio>
"""
import base64
import datetime as dt
import html
from collections import Counter

from . import db, findings as F, pipeline
from .paths import home, logo
from .pillars import MODULE, PILLARS

COMMUNITY = "https://www.skool.com/ecosistema-digital-360/about"
AUTHOR = "@gabriel.viza · Consultor digital"
ORANGE, DARK = "#e8622a", "#0d0d0e"
SEV_TXT = {"urgente": "Urgente", "importante": "Importante", "mejora": "Mejora", "bien": "Va bien"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

e = lambda x: html.escape(str(x if x is not None else ""))


def _n(v, dec=0):
    if v is None:
        return "—"
    s = f"{v:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _label(s):
    if s is None:
        return "Sin datos", "#9a9aa3"
    if s >= 80:
        return "Buena", "#16a34a"
    if s >= 60:
        return "Regular", "#ca8a04"
    if s >= 40:
        return "Débil", "#ea580c"
    return "Crítica", "#dc2626"


def _ring(score, size=150):
    lab, col = _label(score)
    r, sw = 60, 14
    c = 2 * 3.14159 * r
    off = c * (1 - (score or 0) / 100)
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 150 150" role="img" aria-label="Puntaje {score} de 100">'
            f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="#ececef" stroke-width="{sw}"/>'
            f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}" transform="rotate(-90 75 75)"/>'
            f'<text x="75" y="82" text-anchor="middle" font-size="40" font-weight="800" fill="{DARK}">{score}</text>'
            f'<text x="75" y="104" text-anchor="middle" font-size="12" fill="#6b6b75">de 100</text></svg>')


def _kpis(snap, items, scores):
    out = []
    g = snap.get("gsc") or {}
    gm = [m for m in g.get("monthly", []) if m.get("days", 0) >= 25] or g.get("monthly", [])
    if gm:
        last = gm[-1]
        out.append(("Clics desde Google", _n(last["clicks"]), f"Search Console · {last['month']}"))
        out.append(("Impresiones en Google", _n(last["impressions"]), "Veces que apareciste"))
        if last.get("position"):
            out.append(("Posición media", _n(last["position"], 1), "Más bajo es mejor"))
    ov = snap.get("overview") or {}
    if ov.get("etv") is not None:
        out.append(("Tráfico orgánico estimado", _n(ov["etv"]), "Visitas/mes (DataForSEO)"))
    if ov.get("keywords") is not None:
        out.append(("Palabras posicionadas", _n(ov["keywords"]), "En el top 100 de Google"))
    lh = snap.get("lighthouse") or {}
    if lh.get("performance") is not None:
        out.append(("Velocidad", f"{round(lh['performance'])}/100", f"Lighthouse {'móvil' if lh.get('device') == 'mobile' else 'escritorio'}"))
    if lh.get("lcp_ms"):
        out.append(("Carga del contenido principal", f"{lh['lcp_ms'] / 1000:.1f} s".replace(".", ","), "LCP · ideal < 2,5 s"))
    loc = snap.get("local") or {}
    gbp = loc.get("gbp") or {}
    if loc.get("pack"):
        out.append(("Mapa de Google", "Sí aparece" if loc.get("me_in_pack") else "No aparece", f"«{loc.get('query')}»"))
    if gbp.get("exists") is False:
        out.append(("Perfil de Google Business", "No existe", "Prioridad para negocios locales"))
    elif gbp.get("exists"):
        rv = f"{str(gbp.get('rating', '—')).replace('.', ',')}★ · {_n(gbp.get('reviews'))} reseñas" if gbp.get("reviews") is not None else "Existe"
        out.append(("Perfil de Google Business", rv, gbp.get("category") or "Google Maps"))
    blocks = ((snap.get("ai") or {}).get("chatgpt") or {}).get("blocks") or []
    if blocks:
        cov = sum(1 for b in blocks if b.get("mentions_me"))
        out.append(("Te recomienda ChatGPT", f"{cov} de {len(blocks)}", "Preguntas de tus clientes"))
    bl = (snap.get("backlinks") or {}).get("summary") or {}
    if bl.get("referring_domains") is not None:
        out.append(("Sitios que te enlazan", _n(bl["referring_domains"]), "Dominios de referencia"))
    return out[:9]


def _quadrants(open_items):
    q = {"Victorias rápidas": [], "Proyectos estratégicos": [], "Ajustes menores": [], "Para después": []}
    for i in open_items:
        hi, lo = i["impact"] in ("Alto",), i["effort"] == "Bajo"
        mid_imp = i["impact"] == "Medio"
        if hi and lo:
            q["Victorias rápidas"].append(i)
        elif hi:
            q["Proyectos estratégicos"].append(i)
        elif lo or mid_imp:
            q["Ajustes menores"].append(i)
        else:
            q["Para después"].append(i)
    return q


def _roadmap(open_items):
    used, plan = set(), {"30": [], "60": [], "90": []}
    for i in open_items:
        if i["severity"] == "urgente" or (i["effort"] == "Bajo" and i["impact"] == "Alto"):
            plan["30"].append(i); used.add(i["key"])
    for i in open_items:
        if i["key"] in used:
            continue
        if i["severity"] == "importante" and i["effort"] != "Alto":
            plan["60"].append(i); used.add(i["key"])
    for i in open_items:
        if i["key"] not in used:
            plan["90"].append(i)
    return {k: v[:7] for k, v in plan.items()}


def render(snap, items, scores, runs=None):
    dom = snap["domain"]
    name = snap.get("business_name") or dom
    total = F.overall(scores)
    lab, col = _label(total)
    items = F.priority_sorted(items)
    open_items = [i for i in items if i["severity"] != "bien"]
    good = [i for i in items if i["severity"] == "bien"]
    sev = Counter(i["severity"] for i in items)
    measured = [p for p in PILLARS if scores.get(p["id"]) is not None]
    best = max(measured, key=lambda p: scores[p["id"]]) if measured else None
    worst = min(measured, key=lambda p: scores[p["id"]]) if measured else None
    lg = logo()
    logo_tag = f'<img src="data:image/png;base64,{base64.b64encode(lg.read_bytes()).decode()}" alt="Ecosistema Digital 360">' if lg else "<b>Ecosistema Digital 360</b>"
    src = {"dataforseo-api": "DataForSEO (API)", "escaneo-libre": "Escaneo libre (sitio + PageSpeed + datos del negocio)"}.get(snap.get("source"), snap.get("source") or "—")
    prev = runs[-2] if runs and len(runs) > 1 else None

    summary = (f"<b>{e(name)}</b> tiene hoy una salud SEO <b style='color:{col}'>{lab.lower()}</b> ({total}/100). "
               f"Encontramos <b>{sev['urgente']}</b> problema(s) urgente(s), <b>{sev['importante']}</b> importante(s) y "
               f"<b>{sev['bien']}</b> aspecto(s) que ya funcionan.")
    if best and worst and best is not worst:
        summary += f" El bloque más sólido es <b>{e(best['name'])}</b> ({scores[best['id']]}/100) y el que más frena es <b>{e(worst['name'])}</b> ({scores[worst['id']]}/100)."
    if prev and prev.get("score") is not None:
        d = total - prev["score"]
        summary += f" Frente a la revisión del {_date(prev['run_date'])}, el puntaje {'subió' if d > 0 else 'bajó' if d < 0 else 'se mantuvo'}{f' {abs(d)} puntos' if d else ''}."

    def li(rows, empty):
        return "".join(f"<li>{e(r['title'])}</li>" for r in rows) or f"<li class='muted'>{empty}</li>"

    first = open_items[0] if open_items else None
    kpis = "".join(f"<div class='kpi'><span>{e(k)}</span><b>{e(v)}</b><small>{e(n)}</small></div>" for k, v, n in _kpis(snap, items, scores))

    bars = ""
    for p in PILLARS:
        s = scores.get(p["id"])
        pl, pc = _label(s)
        w = s if s is not None else 0
        bars += (f"<div class='bar'><div class='bl'><b>{p['n']}. {e(p['name'])}</b><small>{e(p['question'])}</small></div>"
                 f"<div class='bt'><i style='width:{w}%;background:{pc}'></i></div><div class='bv' style='color:{pc}'>{s if s is not None else '—'}<small>{pl}</small></div></div>")

    prio = ""
    for n, i in enumerate(open_items[:7], 1):
        prio += (f"<div class='prio'><div class='pn'>{n}</div><div class='pb'><div class='pt'><span class='sev s-{i['severity']}'>{SEV_TXT[i['severity']]}</span> <b>{e(i['title'])}</b></div>"
                 + (f"<p><b>Por qué importa:</b> {e(i['why'])}</p>" if i.get("why") else "")
                 + (f"<p><b>Qué hacer:</b> {e(i['fix'])}</p>" if i.get("fix") else "")
                 + f"<div class='meta'>Responsable: <b>{e(i['owner'])}</b> · Esfuerzo: <b>{e(i['effort'])}</b> · Impacto: <b>{e(i['impact'])}</b><br><span class='lesson'>Lección: {e(i['lesson'])}</span></div></div></div>")

    quad = "".join(f"<div class='quad q{n}'><h4>{k}</h4><ul>{li(v[:6], 'Nada en este cuadrante')}</ul></div>" for n, (k, v) in enumerate(_quadrants(open_items).items()))
    rm = _roadmap(open_items)
    road = "".join(f"<div class='step'><div class='when'>{d} días</div><h4>{t}</h4><ul>{li(rm[d], 'Sin tareas asignadas')}</ul></div>"
                   for d, t in (("30", "Corregir lo urgente y ganar rápido"), ("60", "Construir la base"), ("90", "Crecer y consolidar")))

    # IA y local
    extra = ""
    blocks = ((snap.get("ai") or {}).get("chatgpt") or {}).get("blocks") or []
    if blocks:
        rows = "".join(f"<tr><td>{e(b['topic'])}</td><td class='c'>{'✔' if b.get('mentions_me') else '✘'}</td><td>{e(b.get('recommended'))}</td></tr>" for b in blocks)
        extra += f"<h3>¿ChatGPT te recomienda?</h3><table><tr><th>Pregunta de un cliente</th><th>Te nombra</th><th>A quién recomienda</th></tr>{rows}</table>"
    loc = snap.get("local") or {}
    if loc.get("pack"):
        rows = "".join(f"<tr><td>{e(p.get('name'))}</td><td class='c'>{e(p.get('rating'))}</td><td class='c'>{_n(p.get('reviews'))}</td></tr>" for p in loc["pack"][:5])
        extra += f"<h3>Mapa de Google · «{e(loc.get('query'))}»</h3><table><tr><th>Negocio en el mapa</th><th>Valoración</th><th>Reseñas</th></tr>{rows}</table>"
    loc_items = [i for i in items if i["pillar"] in ("local", "geo")]
    if loc_items and not extra:
        extra = "<ul>" + "".join(f"<li><span class='sev s-{i['severity']}'>{SEV_TXT[i['severity']]}</span> {e(i['title'])}</li>" for i in loc_items[:8]) + "</ul>"
    extra_sec = f"<section class='page'><h2>Visibilidad en IA y en el mapa</h2><p class='lead'>Cada vez más clientes deciden con la respuesta de ChatGPT o con el mapa de Google, antes de entrar a una web.</p>{extra}</section>" if extra else ""

    owners = Counter(i["owner"] for i in open_items)
    team = "".join(f"<tr><td>{e(o)}</td><td class='c'>{c}</td><td>{e('; '.join(x['title'] for x in open_items if x['owner'] == o)[:180])}</td></tr>" for o, c in owners.most_common())
    notes = "".join(f"<li>{e(x)}</li>" for x in (snap.get("notes") or [])) or "<li>Sin límites declarados.</li>"
    nomeasure = [p["name"] for p in PILLARS if scores.get(p["id"]) is None]
    if nomeasure:
        notes += f"<li>Bloques sin datos en esta corrida (no se califican ni se promedian): {e(', '.join(nomeasure))}.</li>"

    css = f"""
*{{box-sizing:border-box}} body{{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#1c1c21;background:#e9e9ec;line-height:1.5;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.page{{background:#fff;max-width:900px;margin:24px auto;padding:48px 56px;border-radius:14px;box-shadow:0 4px 30px rgba(0,0,0,.08);page-break-after:always}}
.cover{{background:{DARK};color:#f2f2f3;min-height:1100px;display:flex;flex-direction:column;justify-content:space-between;position:relative;overflow:hidden}}
.cover:before{{content:"";position:absolute;right:-180px;top:-180px;width:520px;height:520px;border-radius:50%;border:70px solid {ORANGE};opacity:.9}}
.cover img{{height:64px;position:relative}} .cover h1{{font-size:54px;line-height:1.05;margin:0 0 12px;letter-spacing:-1px}} .cover h1 em{{color:{ORANGE};font-style:normal}}
.cover .dom{{font-size:22px;color:#cfcfd4}} .cover .foot{{border-top:1px solid #2a2a2e;padding-top:20px;font-size:14px;color:#9a9aa3;display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}}
.cover .foot b{{color:#fff}} .cover a{{color:{ORANGE}}} .tag{{display:inline-block;background:{ORANGE};color:#fff;font-weight:700;font-size:12px;letter-spacing:1px;text-transform:uppercase;padding:6px 12px;border-radius:999px;margin-bottom:22px}}
h2{{font-size:28px;margin:0 0 6px;letter-spacing:-.5px}} h2:after{{content:"";display:block;width:56px;height:4px;background:{ORANGE};border-radius:4px;margin-top:10px}}
h3{{font-size:18px;margin:28px 0 10px}} h4{{margin:0 0 8px;font-size:15px}} .lead{{color:#55555f;margin:14px 0 22px}} .muted{{color:#8a8a94}}
.hero{{display:grid;grid-template-columns:170px 1fr;gap:28px;align-items:center;margin:22px 0}} .verdict{{font-weight:800;font-size:20px;margin-bottom:6px}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:10px}} .card{{border:1px solid #ececef;border-radius:12px;padding:16px;font-size:14px}} .card h4{{font-size:13px;text-transform:uppercase;letter-spacing:.6px}}
.card ul{{margin:0;padding-left:18px}} .card.ok{{border-top:4px solid #16a34a}} .card.ko{{border-top:4px solid #dc2626}} .card.go{{border-top:4px solid {ORANGE};background:#fff7f2}}
.kpis{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:18px}} .kpi{{background:#f6f6f7;border-radius:12px;padding:14px 16px}} .kpi span{{display:block;font-size:12px;color:#6b6b75;text-transform:uppercase;letter-spacing:.5px}}
.kpi b{{display:block;font-size:24px;margin:2px 0;color:{DARK}}} .kpi small{{color:#8a8a94;font-size:12px}}
.bar{{display:grid;grid-template-columns:1fr 220px 70px;gap:14px;align-items:center;padding:10px 0;border-bottom:1px solid #f0f0f2}} .bl small{{display:block;color:#7a7a84;font-size:12px}}
.bt{{height:10px;background:#efeff1;border-radius:99px;overflow:hidden}} .bt i{{display:block;height:100%;border-radius:99px}} .bv{{font-weight:800;font-size:20px;text-align:right}} .bv small{{display:block;font-size:11px;font-weight:600}}
.prio{{display:grid;grid-template-columns:40px 1fr;gap:14px;padding:16px 0;border-bottom:1px solid #f0f0f2;page-break-inside:avoid}} .pn{{width:34px;height:34px;border-radius:50%;background:{DARK};color:#fff;display:grid;place-items:center;font-weight:800}}
.pb p{{margin:6px 0;font-size:14px}} .pt{{font-size:16px}} .meta{{font-size:12px;color:#6b6b75;margin-top:6px}} .lesson{{color:{ORANGE}}}
.sev{{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;vertical-align:middle}} .s-urgente{{background:#fee2e2;color:#b91c1c}} .s-importante{{background:#ffedd5;color:#c2410c}} .s-mejora{{background:#fef9c3;color:#854d0e}} .s-bien{{background:#dcfce7;color:#166534}}
.matrix{{display:grid;grid-template-columns:1fr 1fr;gap:12px}} .quad{{border-radius:12px;padding:16px;font-size:14px;min-height:150px}} .quad ul{{margin:0;padding-left:18px}}
.q0{{background:#fff1ea;border:2px solid {ORANGE}}} .q1{{background:#f6f6f7}} .q2{{background:#f6f6f7}} .q3{{background:#fafafa;color:#6b6b75}} .axis{{font-size:12px;color:#7a7a84;margin:8px 0 0}}
.road{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}} .step{{border:1px solid #ececef;border-radius:12px;padding:16px;font-size:14px}} .step ul{{margin:0;padding-left:18px}}
.when{{display:inline-block;background:{DARK};color:#fff;font-weight:800;border-radius:8px;padding:4px 10px;margin-bottom:10px}}
table{{width:100%;border-collapse:collapse;font-size:14px;margin-top:6px}} th{{text-align:left;background:{DARK};color:#fff;padding:9px 10px;font-weight:600}} td{{padding:9px 10px;border-bottom:1px solid #f0f0f2;vertical-align:top}} td.c{{text-align:center}}
.cta{{background:{DARK};color:#f2f2f3;border-radius:14px;padding:28px;margin-top:26px}} .cta a{{color:{ORANGE};font-weight:700}} .cta h3{{margin-top:0;color:#fff}}
.sign{{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-top:26px;font-size:13px;color:#6b6b75;border-top:1px solid #ececef;padding-top:16px}} .sign img{{height:34px;background:{DARK};padding:6px 10px;border-radius:8px}}
.print{{position:fixed;right:20px;bottom:20px;background:{ORANGE};color:#fff;border:0;border-radius:999px;padding:12px 20px;font-weight:700;cursor:pointer;box-shadow:0 6px 20px rgba(232,98,42,.4)}}
@media print{{body{{background:#fff}} .page{{margin:0;border-radius:0;box-shadow:none;max-width:none}} .print{{display:none}} @page{{size:A4;margin:0}}}}
@media (max-width:760px){{.page{{padding:28px 22px}} .cards,.kpis,.road,.matrix{{grid-template-columns:1fr}} .hero{{grid-template-columns:1fr}} .bar{{grid-template-columns:1fr 90px 54px}} .cover h1{{font-size:38px}}}}
"""
    sign = f"<div class='sign'>{logo_tag}<span>{AUTHOR} · <a href='{COMMUNITY}'>Comunidad Ecosistema Digital 360</a></span></div>"
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reporte ejecutivo SEO 360 · {e(name)}</title><style>{css}</style></head><body>
<button class="print" onclick="window.print()">Imprimir / guardar PDF</button>
<section class="page cover"><div>{logo_tag}</div>
<div><span class="tag">Reporte ejecutivo</span><h1>Diagnóstico<br><em>SEO 360</em></h1><div class="dom">{e(name)} · {e(dom)}</div>
<p style="max-width:520px;color:#b5b5bc;margin-top:18px">Dónde está el sitio hoy, qué lo frena y qué hacer en los próximos 90 días para conseguir más clientes desde Google, el mapa y las IAs.</p></div>
<div class="foot"><div>Fecha<br><b>{_date(snap['run_date'])}</b></div><div>Preparado por<br><b>{AUTHOR}</b></div><div>Metodología<br><b>{e(MODULE)}</b></div><div>Comunidad<br><a href="{COMMUNITY}">skool.com/ecosistema-digital-360</a></div></div></section>

<section class="page"><h2>Resumen en 60 segundos</h2>
<div class="hero">{_ring(total)}<div><div class="verdict" style="color:{col}">Salud SEO: {lab}</div><p style="margin:0">{summary}</p></div></div>
<div class="cards"><div class="card ok"><h4>Lo que va bien</h4><ul>{li(good[:3], 'Aún no hay fortalezas medidas')}</ul></div>
<div class="card ko"><h4>Lo que frena el crecimiento</h4><ul>{li(open_items[:3], 'Sin problemas abiertos')}</ul></div>
<div class="card go"><h4>Primer paso recomendado</h4>{f"<p style='margin:0'><b>{e(first['title'])}</b><br>{e(first['fix'])}</p>" if first else "<p>Mantener y medir cada mes.</p>"}</div></div>
<h3>Indicadores clave</h3><div class="kpis">{kpis or "<p class='muted'>Sin indicadores medidos.</p>"}</div>{sign}</section>

<section class="page"><h2>Salud por bloque</h2><p class="lead">El diagnóstico sigue los 8 bloques del Módulo 2. Cada bloque parte de 100 y resta por cada problema abierto (urgente −20, importante −10, mejora −4).</p>{bars}</section>

<section class="page"><h2>Prioridades</h2><p class="lead">Las acciones con más impacto en el negocio, ordenadas por urgencia, impacto y esfuerzo. El detalle técnico y las instrucciones paso a paso están en el informe técnico (Excel y dashboard).</p>{prio or "<p>No hay problemas abiertos.</p>"}</section>

<section class="page"><h2>Matriz impacto × esfuerzo</h2><p class="lead">Empieza por las victorias rápidas: alto impacto y poco esfuerzo.</p><div class="matrix">{quad}</div>
<p class="axis">Arriba: impacto alto · Izquierda: esfuerzo bajo.</p>
<h2 style="margin-top:36px">Hoja de ruta 30 · 60 · 90 días</h2><p class="lead">Un plan realista para el equipo.</p><div class="road">{road}</div></section>
{extra_sec}
<section class="page"><h2>Quién hace qué</h2><p class="lead">Tareas abiertas por responsable. Cada persona encuentra sus instrucciones en el tablero de tareas del dashboard.</p>
<table><tr><th>Responsable</th><th>Tareas</th><th>Incluye</th></tr>{team or "<tr><td colspan=3>Sin tareas abiertas.</td></tr>"}</table>
<h3>Límites de esta revisión</h3><ul style="font-size:14px">{notes}</ul><p style="font-size:13px;color:#6b6b75">Fuente de datos: {e(src)}. No se inventan datos: lo que no se pudo medir se declara aquí.</p>
<div class="cta"><h3>Próximos pasos</h3><ol style="margin:0;padding-left:20px"><li>Aprobar la hoja de ruta y asignar responsables esta semana.</li><li>Ejecutar las victorias rápidas en los primeros 30 días.</li><li>Repetir el diagnóstico SEO 360 en 30 días para medir el avance.</li></ol>
<p style="margin-bottom:0">Aprende a corregir cada punto en la comunidad: <a href="{COMMUNITY}">Ecosistema Digital 360</a></p></div>{sign}</section>
</body></html>"""


def build(con, domain, out=None):
    runs = db.runs_for(con, domain)
    run = runs[-1]
    snap = db.load_run(con, run["id"])
    items = pipeline.load_findings(con, run["id"])
    scores = {k: (round(v) if v is not None else None) for k, v in pipeline.load_scores(con, run["id"]).items()}
    page = render(snap, items, scores, pipeline.history_of_runs(con, domain))
    path = out or home() / "reports" / f"Reporte-Ejecutivo-SEO-360-{domain}-{snap['run_date']}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf8")
    return path
