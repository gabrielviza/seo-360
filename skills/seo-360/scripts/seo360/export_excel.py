"""Excel del reporte SEO 360: vista gerencial primero y luego una pestaña por bloque del Módulo 2."""
import sys
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import findings as F
from . import pipeline
from .pillars import MODULE, PILLARS, PILLAR_BY_ID

from .paths import home, logo

LOGO = logo()
COMMUNITY = "https://www.skool.com/ecosistema-digital-360/about"
DARK, ORANGE, LIGHT, GREY = "111111", "E8622A", "FBEDE5", "F3F3F3"
SEV_COLOR = {"urgente": ("C00000", "FDE7E7"), "importante": ("C55A11", "FDEBDD"), "mejora": ("9C7A00", "FFF6D6"), "bien": ("2E7D32", "E6F4E7")}
SEV_LABEL = {"urgente": "● Urgente", "importante": "● Importante", "mejora": "● Mejora", "bien": "● Va bien"}
thin = Side(style="thin", color="D9D9D9")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
ARIAL = "Arial"


def fnt(**k):
    k.setdefault("name", ARIAL)
    k.setdefault("size", 10)
    return Font(**k)


def lines(text, width):
    text = str(text or "")
    return max(1, sum(1 + len(p) // max(1, width) for p in text.split("\n")))


class Sheet:
    def __init__(self, wb, name, title, subtitle, snap, ncols, tab=ORANGE):
        self.ws = ws = wb.create_sheet(name[:31])
        self.n = ncols
        ws.sheet_properties.tabColor = tab
        ws.sheet_view.showGridLines = False
        for r in (1, 2, 3):
            for c in range(1, ncols + 1):
                ws.cell(r, c).fill = PatternFill("solid", fgColor=DARK)
        ws.row_dimensions[1].height = 24
        ws.row_dimensions[2].height = 22
        ws.row_dimensions[3].height = 18
        if LOGO:
            img = XLImage(str(LOGO))
            img.width, img.height = 250, 49
            ws.add_image(img, "A1")
        ws.cell(1, 4, title).font = fnt(size=16, bold=True, color="FFFFFF")
        ws.cell(2, 4, subtitle).font = fnt(color="BBBBBB")
        ws.cell(3, 4, f"{snap['domain']} · {snap.get('location', '')} ({snap.get('language', '')}) · Corrida {snap['run_date']} · {MODULE}").font = fnt(size=9, color="BBBBBB")
        for c in range(1, ncols + 1):
            ws.cell(4, c).fill = PatternFill("solid", fgColor=ORANGE)
        ws.row_dimensions[4].height = 4
        self.r = 6

    def section(self, text):
        for c in range(1, self.n + 1):
            self.ws.cell(self.r, c).fill = PatternFill("solid", fgColor=LIGHT)
        self.ws.cell(self.r, 1, text).font = fnt(size=11, bold=True, color=ORANGE)
        self.r += 1

    def note(self, text, bold=False, height=None, color="444444"):
        ws = self.ws
        ws.merge_cells(start_row=self.r, start_column=1, end_row=self.r, end_column=self.n)
        c = ws.cell(self.r, 1, text)
        c.font = fnt(italic=not bold, bold=bold, color=color)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[self.r].height = height or 14 * lines(text, 14 * self.n)
        self.r += 1

    def table(self, headers, rows, fmts=None, wrap=(), merge_last=None, height=None, sev_col=None):
        ws = self.ws
        for j, h in enumerate(headers):
            c = ws.cell(self.r, 1 + j, h)
            c.font = fnt(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=DARK)
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = BORDER
        ws.row_dimensions[self.r].height = 28
        first = self.r + 1
        for i, row in enumerate(rows):
            rr = first + i
            maxl = 1
            for j, v in enumerate(row):
                c = ws.cell(rr, 1 + j, v)
                c.font = fnt()
                c.border = BORDER
                if i % 2:
                    c.fill = PatternFill("solid", fgColor=GREY)
                if fmts and j < len(fmts) and fmts[j]:
                    c.number_format = fmts[j]
                c.alignment = Alignment(vertical="top", wrap_text=(j in wrap))
                if j in wrap:
                    maxl = max(maxl, lines(v, (ws.column_dimensions[get_column_letter(1 + j)].width or 12) * 1.05))
            if merge_last and len(row) < self.n:
                ws.merge_cells(start_row=rr, start_column=len(row), end_row=rr, end_column=self.n)
            ws.row_dimensions[rr].height = height or max(15, 13 * maxl)
            if sev_col is not None:
                sev = row[sev_col]
                key = next((k for k, v in SEV_LABEL.items() if v == sev), None)
                if key:
                    cc = ws.cell(rr, 1 + sev_col)
                    cc.font = fnt(bold=True, color=SEV_COLOR[key][0])
                    cc.fill = PatternFill("solid", fgColor=SEV_COLOR[key][1])
        self.r = first + len(rows)
        return first, self.r - 1

    def widths(self, ws_list):
        for i, w in enumerate(ws_list, 1):
            self.ws.column_dimensions[get_column_letter(i)].width = w

    def gap(self, n=1):
        self.r += n

    def finish(self):
        ws = self.ws
        self.r += 1
        for rr in (self.r, self.r + 1):
            for c in range(1, self.n + 1):
                ws.cell(rr, c).fill = PatternFill("solid", fgColor=DARK)
        ws.cell(self.r, 1, "Únete a la comunidad Ecosistema Digital 360 →  " + COMMUNITY).font = fnt(bold=True, color=ORANGE, underline="single")
        ws.cell(self.r, 1).hyperlink = COMMUNITY
        ws.cell(self.r + 1, 1, "@gabriel.viza · Consultor digital").font = fnt(color="FFFFFF")
        ws.freeze_panes = "A5"


def _bar(ws, title, cats, vals, anchor, w=14, h=7.5, horizontal=False, color=ORANGE):
    ch = BarChart()
    ch.type = "bar" if horizontal else "col"
    ch.title = title
    ch.style = 10
    ch.height, ch.width = h, w
    ch.add_data(vals, titles_from_data=True)
    ch.set_categories(cats)
    ch.legend = None
    ch.series[0].graphicalProperties.solidFill = color
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showVal = True
    ws.add_chart(ch, anchor)


def _fix_for(item, platform):
    pf = item.get("platform_fix") or {}
    return pf.get(platform) or pf.get("otro") or ""


def build(con, domain, run_id=None, out=None):
    runs = __import__("seo360.db", fromlist=["db"]).runs_for(con, domain)
    run = next((r for r in runs if r["id"] == run_id), runs[-1]) if run_id else runs[-1]
    rid = run["id"]
    from . import db as dbm
    snap = dbm.load_run(con, rid)
    items = pipeline.load_findings(con, rid)
    scores = pipeline.load_scores(con, rid)
    total = F.overall(scores)
    platform = F.detect_platform(snap)
    hist_runs = pipeline.history_of_runs(con, domain)
    by_pillar = defaultdict(list)
    for i in items:
        by_pillar[i["pillar"]].append(i)
    sev_count = Counter(i["severity"] for i in items)
    wb = Workbook()
    wb.remove(wb.active)

    # ═════════ RESUMEN GERENCIAL ═════════
    s = Sheet(wb, "Resumen gerencial", f"Resumen gerencial · {snap.get('business_name') or domain}",
              "En qué estamos bien, en qué estamos mal y qué corregir primero", snap, 8, tab=DARK)
    ws = s.ws
    s.widths([30, 14, 14, 44, 20, 14, 14, 14])
    s.section("Salud SEO general")
    label = "Buena" if total >= 80 else ("Regular" if total >= 60 else "Crítica")
    ws.cell(s.r, 1, "Puntaje de salud SEO").font = fnt(bold=True, size=12)
    c = ws.cell(s.r, 2, total)
    c.font = fnt(bold=True, size=26, color=ORANGE)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.merge_cells(start_row=s.r, start_column=2, end_row=s.r + 1, end_column=2)
    ws.cell(s.r, 3, f"/ 100 · {label}").font = fnt(bold=True, size=12)
    ws.cell(s.r + 1, 1, "Cada hallazgo abierto resta puntos a su bloque (urgente −20, importante −10, mejora −4); el general es el promedio de los 8 bloques.").font = fnt(italic=True, size=9, color="666666")
    ws.row_dimensions[s.r].height = 30
    s.r += 3
    s.table(["Semáforo", "Cantidad"], [("● Urgente", sev_count["urgente"]), ("● Importante", sev_count["importante"]), ("● Mejora", sev_count["mejora"]), ("● Va bien", sev_count["bien"])], sev_col=0)
    s.gap()
    s.section("Salud por bloque del Módulo 2")
    prow = []
    for p in PILLARS:
        sc = scores.get(p["id"])
        st = "Sin datos" if sc is None else "● Va bien" if sc >= 80 else ("● Mejora" if sc >= 60 else ("● Importante" if sc >= 40 else "● Urgente"))
        sc = "—" if sc is None else sc
        its = by_pillar[p["id"]]
        prow.append((f"{p['n']}. {p['name']}", sc, st, p["question"], sum(1 for i in its if i["severity"] == "urgente"), sum(1 for i in its if i["severity"] in ("importante", "mejora")), sum(1 for i in its if i["severity"] == "bien")))
    a, b = s.table(["Bloque", "Puntaje", "Estado", "Pregunta que responde", "Urgentes", "Por mejorar", "Va bien"], prow, wrap=(0, 3), sev_col=2)
    _bar(ws, "Puntaje por bloque (0-100)", Reference(ws, min_col=1, min_row=a, max_row=b), Reference(ws, min_col=2, min_row=a - 1, max_row=b), f"A{s.r + 1}", w=26, h=8, horizontal=True)
    s.r += 18
    s.section("KPIs del dominio")
    ov, lh, bl = snap.get("overview") or {}, snap.get("lighthouse") or {}, (snap.get("backlinks") or {}).get("summary") or {}
    hist = snap.get("history") or []
    chg = (hist[-1]["etv"] / max(h["etv"] for h in hist) - 1) if hist and max(h["etv"] for h in hist) else None
    gm = [m for m in (snap.get("gsc") or {}).get("monthly", []) if m["days"] >= 25]
    if gm:
        best = max(m["clicks"] for m in gm)
        traffic_rows = [(f"Clics de Google · {gm[-1]['month']}", gm[-1]["clicks"], "", f"Search Console (real); impresiones: {gm[-1]['impressions']:,}".replace(",", ".")),
                        ("Variación vs. mejor mes", gm[-1]["clicks"] / best - 1 if best else 0, "", f"Clics frente al mejor mes ({best})")]
    else:
        traffic_rows = [("Tráfico orgánico estimado/mes", ov.get("etv"), "", "Estimación; confirmar con Search Console" if ov else "Requiere DataForSEO o Search Console"),
                        ("Variación vs. mejor mes", chg, "", "Negativo = cayó desde el pico")]
    s.table(["Indicador", "Valor", "", "Lectura"], [
        ("Palabras posicionadas (Google)", ov.get("keywords"), "", "Total top 100" if ov else "Requiere DataForSEO"),
        *traffic_rows,
        ("Lighthouse · Rendimiento", lh.get("performance"), "", "De 100 (" + ("móvil" if lh.get("device") == "mobile" else "escritorio") + ")"),
        ("Lighthouse · SEO", lh.get("seo"), "", "De 100"),
        ("Dominios que enlazan", bl.get("referring_domains"), "", ""),
        ("Menciones en Google AI", (snap.get("ai") or {}).get("google_mentions") or None, "", "Visibilidad en IA"),
    ], fmts=[None, "#,##0.##", None, None])
    # formato % para la fila de variación
    for rr in range(s.r - 7, s.r):
        if ws.cell(rr, 1).value == "Variación vs. mejor mes":
            ws.cell(rr, 2).number_format = "0.0%"
    s.gap()
    s.section("🔴 Corregir primero (urgente)")
    urg = F.priority_sorted([i for i in items if i["severity"] == "urgente"])
    if urg:
        s.table(["Qué corregir", "Bloque", "Responsable", "Evidencia", "Cómo corregirlo"], [(i["title"], PILLAR_BY_ID[i["pillar"]]["short"], i["owner"], i["evidence"], i["fix"]) for i in urg], wrap=(0, 3, 4), merge_last=False)
    else:
        s.note("No hay hallazgos urgentes.", bold=True)
    s.gap()
    ver = (snap.get("site") or {}).get("verification") or {}
    if ver.get("items"):
        s.section(f"✅ Correcciones verificadas · {ver['checked_at'][:10]}")
        s.table(["Punto revisado", "Estado", "Ahora (evidencia nueva)"],
                [(i["point"], i["status"], i["after"]) for i in ver["items"]], wrap=(0, 1, 2), merge_last=True)
        s.note("Resuelto y verificado = comprobado con respuestas HTTP actuales y retirado de las incidencias activas. La evidencia por URL está en la pestaña «Verificación».", height=30)
        s.gap()
    s.section("🟠 Lo que va mal (importante)")
    imp = F.priority_sorted([i for i in items if i["severity"] == "importante"])
    s.table(["Qué corregir", "Bloque", "Responsable", "Evidencia", "Esfuerzo"], [(i["title"], PILLAR_BY_ID[i["pillar"]]["short"], i["owner"], i["evidence"], i["effort"]) for i in imp], wrap=(0, 3))
    s.gap()
    s.section("🟢 Lo que va bien")
    good = [i for i in items if i["severity"] == "bien"]
    s.table(["Logro", "Bloque", "", "Dato"], [(i["title"], PILLAR_BY_ID[i["pillar"]]["short"], "", i["evidence"]) for i in good], wrap=(0, 3))
    s.gap()
    s.section("Tecnologías de la página web")
    cats = defaultdict(list)
    for t in snap.get("technologies") or []:
        cats[t["category"]].append(t["name"])
    s.table(["Categoría", "Tecnología"], [(k, ", ".join(v)) for k, v in cats.items()], wrap=(1,), merge_last=True)
    s.note(f"Plataforma detectada: {platform.upper()}. Las instrucciones por plataforma aparecen en la pestaña «Plan de tareas». El diagnóstico aplica igual a WordPress, Shopify, Astro u otra.", height=30)
    if len(hist_runs) > 1:
        s.gap()
        s.section("Cambio frente a la corrida anterior")
        pr, cu = hist_runs[-2], hist_runs[-1]
        s.table(["Indicador", "Anterior", "Actual", "Cambio"], [
            ("Puntaje de salud", pr["score"], cu["score"], (cu["score"] or 0) - (pr["score"] or 0)),
            ("Hallazgos urgentes", pr["urgent"], cu["urgent"], cu["urgent"] - pr["urgent"]),
            ("Tráfico estimado", pr["etv"], cu["etv"], (cu["etv"] or 0) - (pr["etv"] or 0)),
            ("Backlinks", pr["backlinks"], cu["backlinks"], (cu["backlinks"] or 0) - (pr["backlinks"] or 0))], fmts=[None, "#,##0", "#,##0", "+#,##0;-#,##0;0"])
    s.finish()

    # ═════════ VERIFICACIÓN ═════════
    if ver.get("items"):
        v = Sheet(wb, "Verificación", f"Verificación de correcciones · {ver['checked_at']}", "Respuesta inicial sin seguir redirecciones, cadena completa, destino, canonical y meta robots", snap, 8, tab="2E7D32")
        v.widths([44, 12, 58, 44, 10, 8, 40, 16])
        v.section("Estado por punto")
        v.table(["Punto revisado", "Estado", "Antes", "Ahora"], [(i["point"], i["status"], i["before"], i["after"]) for i in ver["items"]], wrap=(0, 1, 2, 3), merge_last=True)
        v.gap()
        v.section("Evidencia por URL")
        v.table(["URL de prueba", "Código inicial", "Cadena (código y Location)", "Destino final", "Código final", "Saltos", "Canonical", "Meta robots"],
                [(m["url"], m["first_status"], " → ".join(m["chain"]), m["final_url"], m["final_status"], m["hops"], m["canonical"], m["robots"]) for m in ver["matrix"]], wrap=(0, 2, 3, 6))
        v.gap()
        cr = ver.get("crawl") or {}
        v.note(f"Rastreo completo: {cr.get('pages')} páginas · todas 200: {'sí' if cr.get('all_200') else 'no'} · canonical único https público: {'sí' if cr.get('canonical_ok') else 'no'} · enlaces al prefijo técnico: {cr.get('tech_links')}.", bold=True)
        v.gap()
        v.section("Tareas de DataForSEO de esta corrida")
        v.table(["Endpoint", "Identificador de tarea", "URL", "Resultado"], [(t["endpoint"], t["id"], t["url"], t["result"]) for t in ver.get("dataforseo_tasks", [])], wrap=(0, 1, 2, 3), merge_last=True)
        v.note(ver.get("method", ""), height=30)
        v.finish()

    # ═════════ PLAN DE TAREAS ═════════
    t = Sheet(wb, "Plan de tareas", "Plan de tareas para el equipo", "Qué corregir, quién lo hace y cómo (según la plataforma del sitio)", snap, 11, tab="C00000")
    t.widths([13, 16, 36, 50, 46, 44, 16, 10, 10, 36, 12])
    t.section(f"Todas las tareas abiertas · plataforma detectada: {platform.upper()} · ordenadas por prioridad")
    todo = F.priority_sorted([i for i in items if i["severity"] != "bien"])
    rows = [(SEV_LABEL[i["severity"]], PILLAR_BY_ID[i["pillar"]]["short"], i["title"], i["evidence"] + ("\nPor qué importa: " + i["why"] if i["why"] else ""), i["fix"],
             _fix_for(i, platform), i["owner"], i["effort"], i["impact"], i["lesson"], i["status"]) for i in todo]
    t.widths([13, 16, 36, 50, 46, 44, 16, 10, 10, 36, 12])
    a, b = t.table(["Prioridad", "Bloque M2", "Qué corregir", "Evidencia y por qué importa", "Cómo corregirlo", f"Cómo en {platform}", "Responsable", "Esfuerzo", "Impacto", "Lección M2", "Estado"], rows, wrap=(2, 3, 4, 5, 9), sev_col=0)
    dv = DataValidation(type="list", formula1='"abierto,en curso,hecho,reabierto"', allow_blank=True)
    t.ws.add_data_validation(dv)
    dv.add(f"K{a}:K{b}")
    t.ws.auto_filter.ref = f"A{a-1}:K{b}"
    t.gap()
    t.section("Tareas por responsable")
    own = Counter(i["owner"] for i in todo)
    t.table(["Responsable", "Tareas"], list(own.most_common()))
    t.finish()

    # ═════════ TÍTULOS Y METAS (opcional) ═════════
    mp = (snap.get("onpage") or {}).get("meta_plan") or {}
    if mp.get("rows"):
        m = Sheet(wb, "Títulos y metas", "Títulos, meta descripciones y palabra clave objetivo",
                  "Una palabra clave por URL · texto listo para copiar en " + (mp.get("tool") or "el plugin SEO"), snap, 13, tab="2E7D32")
        m.widths([12, 11, 34, 26, 12, 30, 38, 9, 42, 9, 50, 9, 38])
        m.section("Cómo usar esta pestaña")
        for n_ in mp.get("how", []):
            m.note("• " + n_)
        m.gap()
        kinds = Counter(r["kind"] for r in mp["rows"])
        m.section("Estado actual por tipo de página")
        st_rows = []
        for kd in kinds:
            rs = [r for r in mp["rows"] if r["kind"] == kd]
            st_rows.append((kd, len(rs), sum(1 for r in rs if len(r.get("title_now") or "") > 60), sum(1 for r in rs if len(r.get("desc_now") or "") < 70), sum(1 for r in rs if not r.get("h1_ok", True))))
        m.table(["Tipo", "URLs", "Título actual > 60", "Sin meta descripción útil", "Sin H1"], st_rows)
        m.gap()
        m.section("Propuesta por URL (ordenada por prioridad)")
        order = {"Alta": 0, "Media": 1, "Baja": 2}
        rows_ = sorted(mp["rows"], key=lambda r: (order.get(r["priority"], 9), r["kind"] != "Home", r["kind"]))
        a, b = m.table(["Prioridad", "Tipo", "URL", "Palabra clave objetivo", "Búsquedas/mes", "Términos relacionados (búsquedas/mes)", "Título actual", "Largo", "Título SEO propuesto", "Largo", "Meta descripción propuesta", "Largo", "Problema actual y notas"],
                       [(r["priority"], r["kind"], r["url"], r["kw"], r.get("vol"), r.get("related") or "", r.get("title_now") or "(vacío)", None, r["title"], None, r["desc"], None, r.get("notes") or "") for r in rows_],
                       fmts=[None, None, None, None, "#,##0"], wrap=(2, 3, 5, 6, 8, 10, 12))
        for rr in range(a, b + 1):
            for col, src, lim in ((8, "G", 60), (10, "I", 60), (12, "K", 160)):
                c = m.ws.cell(rr, col, f"=LEN({src}{rr})")
                c.alignment = Alignment(horizontal="center", vertical="top")
            pr = m.ws.cell(rr, 1)
            key = {"Alta": "urgente", "Media": "importante", "Baja": "mejora"}.get(pr.value)
            if key:
                pr.font = fnt(bold=True, color=SEV_COLOR[key][0])
                pr.fill = PatternFill("solid", fgColor=SEV_COLOR[key][1])
            if m.ws.cell(rr, 5).value is None:
                m.ws.cell(rr, 5, "sin dato").font = fnt(italic=True, color="888888")
        m.ws.auto_filter.ref = f"A{a-1}:M{b}"
        if mp.get("global"):
            m.gap()
            m.section("Ajustes globales en " + (mp.get("tool") or "el plugin SEO"))
            for g in mp["global"]:
                m.note(f"{g['where']}: {g['what']}", bold=True)
                m.note("Por qué: " + g["why"])
        m.finish()

    def head(sheet, pid):
        p = PILLAR_BY_ID[pid]
        sheet.section((f"Puntaje del bloque: {scores[pid]}/100" if scores.get(pid) is not None else "Bloque sin datos en esta corrida") + f" · {p['question']}")
        sheet.note("Temas del módulo: " + " · ".join(p["topics"]))
        its = F.priority_sorted(by_pillar[pid])
        sheet.table(["Estado", "Hallazgo", "Evidencia", "Cómo corregirlo", "Responsable", "Lección"],
                    [(SEV_LABEL[i["severity"]], i["title"], i["evidence"], i["fix"], i["owner"], i["topic"]) for i in its], wrap=(1, 2, 3, 5), sev_col=0)
        sheet.gap()

    # Cada pestaña de bloque se arma por separado: si a la corrida le faltan datos (p. ej. escaneo libre
    # sin DataForSEO), esa pestaña se reemplaza por la lista de hallazgos y una nota, y el resto del Excel sigue.
    site = snap.get("site") or {}  # datos compartidos por varias pestañas de bloque
    sm = site.get("sitemap") or {}
    op = snap.get("onpage") or {}

    def _fallback(name, title, pid):
        if name in wb.sheetnames:
            idx = wb.sheetnames.index(name)
            wb.remove(wb[name])
        else:
            idx = len(wb.sheetnames)
        fb = Sheet(wb, name, title, "Bloque con datos parciales en esta corrida", snap, 6)
        fb.widths([16, 38, 56, 44, 16, 26])
        if pid:
            head(fb, pid)
        fb.note("Para el detalle completo de este bloque (palabras clave, competidores, backlinks, mapa de Google) corre SEO 360 con DataForSEO (modo API o MCP) o añade la exportación de Search Console.", height=30)
        if not pid:
            fb.section("Límites de esta corrida")
            for n_ in snap.get("notes", []):
                fb.note("• " + n_)
        fb.finish()
        wb.move_sheet(wb[name], offset=idx - wb.sheetnames.index(name))

    # ═════════ 1 FUNDAMENTOS ═════════
    def _sheet_fundamentos():
        f = Sheet(wb, "1 Fundamentos", "1 · Fundamentos y mindset", "Crawl, Index, Rank y zero-click", snap, 8)
        f.widths([16, 38, 56, 44, 16, 26, 14, 14])
        head(f, "fundamentos")
        f.section("Resumen del dominio en Google")
        f.table(["Indicador", "Valor"], [("Keywords posicionadas", ov["keywords"]), ("Tráfico orgánico estimado/mes", ov["etv"]), ("Valor en Google Ads (USD/mes)", ov["paid_cost"]),
                                        ("Nuevas", ov["is_new"]), ("Suben", ov["is_up"]), ("Bajan", ov["is_down"]), ("Perdidas", ov["is_lost"])], fmts=[None, "#,##0.0"])
        f.gap()
        f.section("Distribución de posiciones")
        a, b = f.table(["Rango", "Keywords", "% del total"], [(k, v, None) for k, v in ov["pos_dist"].items()], fmts=[None, "0", "0.0%"])
        for rr in range(a, b + 1):
            f.ws.cell(rr, 3, f"=B{rr}/SUM($B${a}:$B${b})").number_format = "0.0%"
        _bar(f.ws, "Keywords por rango de posición", Reference(f.ws, min_col=1, min_row=a, max_row=b), Reference(f.ws, min_col=2, min_row=a - 1, max_row=b), f"E{a - 2}", w=16, h=7)
        f.r = max(f.r, a + 14)
        f.section("Evolución histórica (tráfico estimado)")
        a, b = f.table(["Mes", "Keywords", "Tráfico est. (ETV)", "Variación"], [(h["month"], h["keywords"], h["etv"], None) for h in hist], fmts=[None, "0", "#,##0", "0.0%"])
        for rr in range(a + 1, b + 1):
            f.ws.cell(rr, 4, f"=C{rr}/C{rr-1}-1").number_format = "0.0%"
        lc = LineChart()
        lc.title, lc.height, lc.width, lc.style = "Tráfico estimado por mes", 7, 16, 12
        lc.add_data(Reference(f.ws, min_col=3, min_row=a - 1, max_row=b), titles_from_data=True)
        lc.set_categories(Reference(f.ws, min_col=1, min_row=a, max_row=b))
        lc.legend = None
        lc.series[0].graphicalProperties.line.solidFill = ORANGE
        lc.series[0].graphicalProperties.line.width = 32000
        f.ws.add_chart(lc, f"F{a - 2}")
        f.r = max(f.r, a + 14)
        f.section("Rastreo e indexación (revisión directa del sitio)")
        site = snap.get("site") or {}
        sm = site.get("sitemap") or {}
        rows = [("robots.txt", "Existe y permite rastrear" if (site.get("robots") or {}).get("exists") and not (site.get("robots") or {}).get("blocks_all") else "Revisar"),
                ("Sitemap", f"{sm.get('total_urls', 0)} URLs · " + ", ".join(f"{k.replace('-sitemap.xml', '').replace('.xml', '')}: {v}" for k, v in (sm.get('breakdown') or {}).items()))]
        f.table(["Elemento", "Resultado"], rows, wrap=(1,), merge_last=True)
        f.gap()
        f.finish()

    try:
        _sheet_fundamentos()
    except Exception as ex:
        print(f"aviso: pestaña {'1 Fundamentos'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('1 Fundamentos', '1 · Fundamentos y mindset', 'fundamentos')

    # ═════════ 2 PALABRAS CLAVE ═════════
    def _sheet_keywords():
        k = Sheet(wb, "2 Palabras clave", "2 · Investigación de palabras clave", "Intención, sweet spot, agrupación y gap", snap, 9)
        k.widths([34, 12, 12, 14, 18, 36, 14, 14, 36])
        head_cols = 9
        head(k, "keywords")
        k.section("Oportunidades: ideas objetivo (volumen, CPC, competencia e intención)")
        ideas = snap["keyword_ideas"]
        a, b = k.table(["Keyword", "Volumen/mes", "CPC (USD)", "Competencia", "Intención", "Acción", "Tipo de página"], [(i["keyword"], i["volume"], i["cpc"], i["competition"], i["intent"], i["action"], i["page_type"]) for i in ideas], fmts=[None, "#,##0", "0.00", None, None, None, None], wrap=(5,))
        k.ws.cell(b + 1, 1, "Volumen total").font = fnt(bold=True)
        k.ws.cell(b + 1, 2, f"=SUM(B{a}:B{b})").number_format = "#,##0"
        k.r = b + 3
        k.section("Victorias rápidas: posiciones 4-20 con volumen ≥ 300 (excluye marcas ajenas)")
        qw = sorted([x for x in snap["keywords"] if x["position"] and 4 <= x["position"] <= 20 and (x["volume"] or 0) >= 300 and x["intent"] != "navigational"], key=lambda x: -x["volume"])
        k.table(["Keyword", "Volumen", "Posición", "Tráfico est.", "Intención", "URL"], [(x["keyword"], x["volume"], x["position"], x["etv"], x["intent"], x["url"]) for x in qw], fmts=[None, "#,##0", "0", "#,##0.0", None, None], wrap=(5,))
        k.gap()
        k.section("Intención de búsqueda de lo que ya posicionas")
        ic = Counter()
        for x in snap["keywords"]:
            ic[x["intent"] or "sin dato"] += 1
        a, b = k.table(["Intención", "Keywords"], list(ic.most_common()))
        pie = PieChart()
        pie.title, pie.height, pie.width = "Keywords por intención", 7, 12
        pie.add_data(Reference(k.ws, min_col=2, min_row=a - 1, max_row=b), titles_from_data=True)
        pie.set_categories(Reference(k.ws, min_col=1, min_row=a, max_row=b))
        pie.dataLabels = DataLabelList()
        pie.dataLabels.showPercent = True
        k.ws.add_chart(pie, f"D{a - 2}")
        k.r = max(k.r, a + 14)
        k.section("Keyword gap: donde ganan competidores directos y tú no")
        k.table(["Competidor", "Keyword", "Volumen", "Pos. competidor", "Intención", "¿Accionable?"], [(g["competitor"], g["keyword"], g["volume"], g["competitor_position"], g["intent"], "Sí" if g["actionable"] else "No (marca ajena)") for g in snap["gap"] if g["actionable"]] +
                [(g["competitor"], g["keyword"], g["volume"], g["competitor_position"], g["intent"], "No (marca ajena)") for g in snap["gap"][:20] if not g["actionable"]], fmts=[None, None, "#,##0", "0", None, None])
        k.gap()
        se = snap.get("seasonality")
        if se:
            k.section(f"Estacionalidad (búsquedas mensuales en {snap.get('location') or 'el país'})")
            names = list(se["series"].keys())
            a, b = k.table(["Mes"] + names, [[m] + [se["series"][n][i] for n in names] for i, m in enumerate(se["months"])], fmts=[None] + ["#,##0"] * len(names))
            lc = LineChart()
            lc.title, lc.height, lc.width = "Estacionalidad", 7.5, 18
            lc.add_data(Reference(k.ws, min_col=2, max_col=1 + len(names), min_row=a - 1, max_row=b), titles_from_data=True)
            lc.set_categories(Reference(k.ws, min_col=1, min_row=a, max_row=b))
            k.ws.add_chart(lc, f"F{a - 2}")
            k.r = max(k.r, a + 16)
        k.section("Todas las keywords posicionadas")
        k.table(["Keyword", "Volumen", "Posición", "Tráfico est.", "Intención", "URL"], [(x["keyword"], x["volume"], x["position"], x["etv"], x["intent"], x["url"]) for x in sorted(snap["keywords"], key=lambda x: -(x["volume"] or 0))], fmts=[None, "#,##0", "0", "#,##0.0", None, None])
        k.finish()

    try:
        _sheet_keywords()
    except Exception as ex:
        print(f"aviso: pestaña {'2 Palabras clave'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('2 Palabras clave', '2 · Investigación de palabras clave', 'keywords')

    # ═════════ 3 ARQUITECTURA ═════════
    def _sheet_arquitectura():
        ar = Sheet(wb, "3 Arquitectura", "3 · Arquitectura web", "Una URL por intención, canibalización y jerarquía", snap, 7)
        ar.widths([60, 14, 12, 50, 16, 24, 12])
        head(ar, "arquitectura")
        ar.section("Páginas con tráfico orgánico")
        tot = sum(p["etv"] for p in snap["pages"]) or 1
        a, b = ar.table(["URL", "Tráfico est.", "Keywords", "% del tráfico"], [(p["url"], p["etv"], p["keywords"], None) for p in snap["pages"]], fmts=[None, "#,##0.0", "0", "0.0%"], wrap=(0,))
        for rr in range(a, b + 1):
            ar.ws.cell(rr, 4, f"=B{rr}/SUM($B${a}:$B${b})").number_format = "0.0%"
        ar.gap()
        ar.section("Estructura del sitio (sitemap)")
        if sm.get("breakdown"):
            a, b = ar.table(["Tipo de contenido", "URLs"], [(kk.replace("-sitemap.xml", "").replace(".xml", ""), v) for kk, v in sm["breakdown"].items()])
            ar.ws.cell(b + 1, 1, "Total").font = fnt(bold=True)
            ar.ws.cell(b + 1, 2, f"=SUM(B{a}:B{b})")
            ar.r = b + 3
        ar.note(f"URLs en el sitemap: {sm.get('total_urls', 'n/d')} · URLs con keywords posicionadas: {len(snap['pages'])}.")
        ar.finish()

    try:
        _sheet_arquitectura()
    except Exception as ex:
        print(f"aviso: pestaña {'3 Arquitectura'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('3 Arquitectura', '3 · Arquitectura web', 'arquitectura')

    # ═════════ 4 ON-PAGE ═════════
    def _sheet_onpage():
        o = Sheet(wb, "4 On-Page", "4 · Optimización on-page y contenido", "Competencia, encabezados, copy e intención", snap, 6)
        o.widths([44, 20, 18, 18, 50, 20])
        head(o, "onpage")
        op = snap["onpage"] or {}
        o.section("Auditoría de la home")
        o.table(["Elemento", "Valor"], [("Puntaje on-page (DataForSEO)", op.get("score")), ("Title", op.get("title")), ("Largo del title", op.get("title_length")), ("Largo de la meta descripción", op.get("description_length")),
                                      ("H1 encontrados", op.get("h1_count")), ("Palabras", op.get("word_count")), ("Enlaces internos / externos", f"{op.get('internal_links')} / {op.get('external_links')}"),
                                      ("Imágenes (HTML)", f"{(site.get('home') or {}).get('img_total')} · sin alt: {(site.get('home') or {}).get('img_without_alt')}")], wrap=(1,))
        o.gap()
        o.section("Análisis de competencia: quién aparece en tus mismas búsquedas")
        comp = snap["competitors"]
        a, b = o.table(["Dominio", "Tipo", "Keywords en común", "Posición media del rival", "Tu tráfico est.", "Su tráfico est."], [(c["domain"], c["kind"], c["shared_keywords"], c["avg_position"], c["my_etv"], c["their_etv"]) for c in comp], fmts=[None, None, "0", "0.0", "#,##0", "#,##0"])
        bc = BarChart()
        bc.type, bc.title, bc.height, bc.width = "bar", "Tu tráfico vs. el del rival en keywords compartidas", 8, 18
        bc.add_data(Reference(o.ws, min_col=5, max_col=6, min_row=a - 1, max_row=b), titles_from_data=True)
        bc.set_categories(Reference(o.ws, min_col=1, min_row=a, max_row=b))
        o.ws.add_chart(bc, f"H{a - 2}")
        o.r = max(o.r, a + 17)
        o.section("SERP: qué aparece para tu búsqueda principal")
        o.table(["#", "Resultado", "Tipo", "¿Eres tú?"], [(x["rank"], x["title"], x["type"], "Sí" if x["is_me"] else "") for x in snap["serp"]], wrap=(1,))
        o.finish()

    try:
        _sheet_onpage()
    except Exception as ex:
        print(f"aviso: pestaña {'4 On-Page'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('4 On-Page', '4 · Optimización on-page y contenido', 'onpage')

    # ═════════ 5 TÉCNICO ═════════
    def _sheet_tecnico():
        te = Sheet(wb, "5 SEO técnico", "5 · SEO técnico", "Meta tags, Schema, WPO, robots/sitemap e indexación", snap, 6)
        te.widths([44, 18, 14, 54, 16, 22])
        head(te, "tecnico")
        te.section("Lighthouse")
        a, b = te.table(["Categoría", "Puntaje"], [("Rendimiento", lh.get("performance")), ("Accesibilidad", lh.get("accessibility")), ("Buenas prácticas", lh.get("best_practices")), ("SEO", lh.get("seo"))], fmts=[None, "0"])
        _bar(te.ws, "Lighthouse (0-100)", Reference(te.ws, min_col=1, min_row=a, max_row=b), Reference(te.ws, min_col=2, min_row=a - 1, max_row=b), f"D{a - 2}", w=14, h=6.5)
        te.r = max(te.r, a + 11)
        te.section("Core Web Vitals y carga")
        te.table(["Métrica", "Valor", "Meta", "Lectura"], [
            ("LCP (s)", (lh.get("lcp_ms") or 0) / 1000, "≤ 2,5", "Contenido principal"), ("FCP (s)", (lh.get("fcp_ms") or 0) / 1000, "≤ 1,8", "Primer contenido"),
            ("CLS", lh.get("cls"), "≤ 0,1", "Estabilidad visual"), ("TBT (ms)", lh.get("tbt_ms"), "≤ 200", "Bloqueo del hilo principal"),
            ("Respuesta del servidor (ms)", lh.get("ttfb_ms"), "≤ 600", ""), ("Interactivo (s)", (lh.get("tti_ms") or 0) / 1000, "≤ 3,8", ""),
            ("Redirecciones (s)", (lh.get("redirects_ms") or 0) / 1000, "≈ 0", ""), ("Peso total (MB)", (lh.get("total_bytes") or 0) / 1e6, "≤ 3", "")], fmts=[None, "0.0##"])
        te.gap()
        te.section("Schema, sitemap y robots (revisión directa)")
        hm = site.get("home") or {}
        te.table(["Elemento", "Resultado"], [("Tipos de Schema (JSON-LD) en la home", ", ".join(hm.get("schema_types") or []) or "ninguno"), ("sameAs / logo / dirección en Schema", f"{hm.get('schema_has_sameas')} / {hm.get('schema_has_logo')} / {hm.get('schema_has_address')}"),
                                          ("Meta robots", hm.get("robots_meta")), ("Idioma / viewport", f"{hm.get('lang')} / {hm.get('viewport')}"),
                                          ("http → https", str((site.get("redirects") or {}).get("http"))), ("www → raíz", str((site.get("redirects") or {}).get("www")))], wrap=(1,), merge_last=True)
        te.gap()
        te.section("Tecnologías detectadas")
        te.table(["Categoría", "Tecnología"], [(t_["category"], t_["name"]) for t_ in snap["technologies"]])
        te.finish()

    try:
        _sheet_tecnico()
    except Exception as ex:
        print(f"aviso: pestaña {'5 SEO técnico'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('5 SEO técnico', '5 · SEO técnico', 'tecnico')

    # ═════════ 6 LOCAL ═════════
    def _sheet_local():
        lo = Sheet(wb, "6 SEO local", "6 · SEO local", "Mapa de Google, reseñas, NAP y directorios", snap, 6)
        lo.widths([36, 12, 12, 34, 14, 26])
        head(lo, "local")
        loc = snap["local"]
        lo.section(f"Mapa de Google para «{loc.get('query')}»")
        rows = [(p["name"], p["rating"], p["reviews"], p["address"], "Sí" if p["is_me"] else "") for p in loc["pack"]]
        if not loc.get("me_in_pack"):
            rows.append((f"{snap.get('business_name') or domain} (tu negocio)", None, None, "", "No aparece"))
        a, b = lo.table(["Negocio", "Rating", "Reseñas", "Dirección", "¿Eres tú?"], rows, fmts=[None, "0.0", "#,##0"], wrap=(3,))
        lo.gap()
        lo.section("Otras plataformas")
        lo.table(["Plataforma", "Estado"], [(p["name"], p["status"]) for p in loc.get("platforms", [])], wrap=(1,), merge_last=True)
        lo.finish()

    try:
        _sheet_local()
    except Exception as ex:
        print(f"aviso: pestaña {'6 SEO local'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('6 SEO local', '6 · SEO local', 'local')

    # ═════════ 7 GEO ═════════
    def _sheet_geo():
        g = Sheet(wb, "7 GEO · IA", "7 · GEO · visibilidad en IA", "Google AI y respuestas de ChatGPT", snap, 6)
        g.widths([46, 18, 26, 50, 14, 14])
        head(g, "geo")
        ai = snap["ai"]
        g.section("Menciones en Google AI")
        g.table(["Indicador", "Valor"], [("Menciones del dominio", ai.get("google_mentions")), ("Volumen de búsqueda IA asociado", ai.get("ai_search_volume"))], fmts=[None, "#,##0"])
        g.gap()
        g.section("Fuentes citadas junto a tu dominio")
        a, b = g.table(["Dominio", "Menciones", "Volumen IA"], [(x["domain"], x["mentions"], x["ai_volume"]) for x in ai.get("sources", [])], fmts=[None, "0", "#,##0"])
        g.gap()
        ch = ai.get("chatgpt") or {}
        g.section(f"ChatGPT ({ch.get('model')})")
        g.note("Pregunta: " + (ch.get("prompt") or ""), height=30)
        g.table(["Tema de la respuesta", "¿Te menciona?", "Fuente citada", "A quién recomienda"], [(x["topic"], "Sí" if x["mentions_me"] else "No", x["cited"], x["recommended"]) for x in ch.get("blocks", [])], wrap=(0, 3), height=62)
        g.note("Fuentes que la IA cita en su respuesta: " + ", ".join(ch.get("cited_domains") or []), height=30)
        g.finish()

    try:
        _sheet_geo()
    except Exception as ex:
        print(f"aviso: pestaña {'7 GEO · IA'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('7 GEO · IA', '7 · GEO · visibilidad en IA', 'geo')

    # ═════════ 8 AUTORIDAD ═════════
    def _sheet_autoridad():
        au = Sheet(wb, "8 Autoridad", "8 · Autoridad y off-page", "Backlinks, anchors, spam y oportunidades de PR", snap, 6)
        au.widths([60, 14, 14, 14, 16, 22])
        head(au, "autoridad")
        au.section("Resumen del perfil de enlaces")
        au.table(["Indicador", "Valor"], [("Rank del dominio", bl.get("rank")), ("Backlinks totales", bl.get("backlinks")), ("Dominios que enlazan", bl.get("referring_domains")), ("Dominios nofollow", bl.get("nofollow_domains")),
                                         ("Backlinks rotos / páginas rotas", f"{bl.get('broken_backlinks')} / {bl.get('broken_pages')}"), ("Spam score del perfil", bl.get("spam_score")), ("Spam score propio", bl.get("target_spam_score"))], fmts=[None, "#,##0"])
        au.gap()
        au.section("Anchors más usados")
        a, b = au.table(["Anchor", "Backlinks", "Dominios", "Spam score", "Tipo"], [(x["anchor"], x["backlinks"], x["domains"], x["spam_score"], x["kind"]) for x in snap["backlinks"]["anchors"]], fmts=[None, "#,##0", "#,##0", "0", None], wrap=(0,))
        au.ws.cell(b + 1, 1, "Total backlinks listados").font = fnt(bold=True)
        au.ws.cell(b + 1, 2, f"=SUM(B{a}:B{b})")
        au.ws.cell(b + 2, 1, "% spam").font = fnt(bold=True)
        au.ws.cell(b + 2, 2, f'=SUMIF(E{a}:E{b},"spam",B{a}:B{b})/B{b+1}').number_format = "0.0%"
        au.r = b + 4
        au.section("Backlinks nuevos y perdidos por mes")
        ts = snap["backlinks"]["timeseries"]
        a, b = au.table(["Mes", "Nuevos", "Perdidos", "Neto"], [(x["month"], x["new"], x["lost"], None) for x in ts], fmts=[None, "0", "0", "0"])
        for rr in range(a, b + 1):
            au.ws.cell(rr, 4, f"=B{rr}-C{rr}")
        bc = BarChart()
        bc.type, bc.title, bc.height, bc.width = "col", "Backlinks nuevos y perdidos", 7.5, 16
        bc.add_data(Reference(au.ws, min_col=2, max_col=3, min_row=a - 1, max_row=b), titles_from_data=True)
        bc.set_categories(Reference(au.ws, min_col=1, min_row=a, max_row=b))
        au.ws.add_chart(bc, f"F{a - 2}")
        au.r = max(au.r, a + 16)
        tg = snap["backlinks"].get("link_targets") or []
        if tg:
            au.section("Sitios donde pedir mención (guías y medios que ya posicionan)")
            au.table(["Sitio"], [(x,) for x in tg])
        if snap["backlinks"].get("link_gap_note"):
            au.note(snap["backlinks"]["link_gap_note"])
        au.finish()

    try:
        _sheet_autoridad()
    except Exception as ex:
        print(f"aviso: pestaña {'8 Autoridad'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('8 Autoridad', '8 · Autoridad y off-page', 'autoridad')

    # ═════════ EXTRAS ═════════
    def _sheet_extras():
        ex = Sheet(wb, "Extras", "Extras · contenido en video y e-commerce", "YouTube y notas de la corrida", snap, 5)
        ex.widths([8, 70, 24, 14, 18])
        ex.section("YouTube: quién posiciona para tu tema")
        ex.table(["#", "Video", "Canal", "Vistas", "Antigüedad"], [(y["rank"], y["title"], y["channel"], y["views"], y["age"]) for y in snap.get("youtube", [])], fmts=[None, None, None, "#,##0"], wrap=(1,))
        ex.gap()
        ex.section("Límites de esta corrida")
        for n_ in snap.get("notes", []):
            ex.note("• " + n_)
        ex.finish()

    try:
        _sheet_extras()
    except Exception as ex:
        print(f"aviso: pestaña {'Extras'} con datos parciales ({type(ex).__name__}: {ex})", file=sys.stderr)
        _fallback('Extras', 'Extras · contenido en video y e-commerce', None)

    # ═════════ HISTORIAL ═════════
    hs = Sheet(wb, "Historial", "Historial de corridas", "Reporte reproducible: cada corrida queda guardada en la base SQLite", snap, 10, tab=DARK)
    hs.widths([14, 12, 12, 12, 14, 14, 12, 12, 12, 24])
    hs.section("Evolución de las corridas guardadas")
    a, b = hs.table(["Corrida", "Puntaje", "Urgentes", "Importantes", "Keywords", "Tráfico est.", "Backlinks", "Dom. que enlazan", "Perf. Lighthouse", "Fuente"],
                    [(h["run_date"], h["score"], h["urgent"], h["important"], h["keywords"], h["etv"], h["backlinks"], h["referring_domains"], h["performance"], h["source"]) for h in hist_runs], fmts=[None, "0", "0", "0", "0", "#,##0", "#,##0", "#,##0", "0"])
    hs.gap()
    hs.note("Con cada nueva corrida (python -m seo360 run …) este historial crece. Los datos viven en db/seo360.db y se pueden consultar con cualquier visor de SQLite.", height=30)
    hs.finish()

    wb.calculation.fullCalcOnLoad = True
    out = Path(out or home() / "reports" / f"Reporte-SEO-360-{domain}-{snap['run_date']}.xlsx")
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out))
    return out
