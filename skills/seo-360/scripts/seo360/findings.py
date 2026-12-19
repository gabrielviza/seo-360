"""Motor de diagnóstico: convierte los datos de una corrida en hallazgos accionables.

Cada hallazgo dice QUÉ pasa, POR QUÉ importa, CÓMO se corrige (según la plataforma:
WordPress, Shopify, Astro u otra), QUIÉN lo corrige y en qué lección de M2 se aprende.
Las reglas no dependen de la tecnología del sitio: miran datos de Google, del HTML y de la IA.
"""
import re
import unicodedata

from .pillars import MODULE, PENALTY, PILLARS, PILLAR_BY_ID

PLATFORMS = ("wordpress", "shopify", "astro", "otro")


def _norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def detect_platform(snap):
    names = " ".join(t["name"].lower() for t in snap.get("technologies", []))
    gens = " ".join((snap.get("site") or {}).get("home", {}).get("generators", []) or []).lower()
    blob = names + " " + gens
    if "shopify" in blob:
        return "shopify"
    if "wordpress" in blob or "woocommerce" in blob or "elementor" in blob:
        return "wordpress"
    if "astro" in blob:
        return "astro"
    return "otro"


def _fmt(n, d=0):
    return f"{n:,.{d}f}".replace(",", ".") if isinstance(n, (int, float)) else str(n)


class _Builder:
    def __init__(self, snap):
        self.snap = snap
        self.items = []

    def add(self, key, pillar, topic, severity, title, evidence, why="", fix="", owner="SEO", effort="Medio", impact="Medio", platform_fix=None):
        self.items.append({
            "key": key, "pillar": pillar, "topic": topic, "severity": severity, "title": title, "evidence": evidence,
            "why": why, "fix": fix, "platform_fix": platform_fix or {}, "owner": owner, "effort": effort, "impact": impact,
            "lesson": f"{MODULE} › {PILLAR_BY_ID[pillar]['name']} › {topic}",
        })


def generate(snap, prev=None):
    b = _Builder(snap)
    brand = _norm(snap.get("business_name") or snap["domain"].split(".")[0]).replace(" ", "")
    ov, lh, op = snap.get("overview") or {}, snap.get("lighthouse") or {}, snap.get("onpage") or {}
    site = snap.get("site") or {}
    home = site.get("home") or {}
    bl = (snap.get("backlinks") or {}).get("summary") or {}
    kws, pages = snap.get("keywords", []), snap.get("pages", [])

    # ───────── 1 · FUNDAMENTOS ─────────
    robots, sm = site.get("robots") or {}, site.get("sitemap") or {}
    if robots.get("blocks_all") or "noindex" in (home.get("robots_meta") or "").lower():
        b.add("fund-crawl", "fundamentos", "Búsqueda: Crawl, Index, Rank", "urgente", "El sitio bloquea a Google",
              "robots.txt o la etiqueta meta robots impiden rastrear/indexar.", "Si Google no rastrea, no hay posicionamiento.",
              "Quitar 'Disallow: /' y 'noindex' de producción.", "Desarrollo", "Bajo", "Alto")
    elif robots.get("exists") and sm.get("found"):
        b.add("fund-crawl", "fundamentos", "Búsqueda: Crawl, Index, Rank", "bien", "Google puede rastrear el sitio",
              f"robots.txt permite el rastreo y declara el sitemap; el sitemap lista {_fmt(sm.get('total_urls', 0))} URLs.")
    else:
        b.add("fund-crawl", "fundamentos", "Búsqueda: Crawl, Index, Rank", "importante", "Falta robots.txt o sitemap",
              f"robots.txt: {'sí' if robots.get('exists') else 'no'}; sitemap: {'sí' if sm.get('found') else 'no'}.",
              "Sin sitemap Google descubre las páginas más despacio.", "Publicar /robots.txt con la línea Sitemap y un sitemap.xml.", "Desarrollo", "Bajo", "Medio",
              {"wordpress": "Activa el sitemap de Yoast, Rank Math o el nativo de WordPress.", "shopify": "Shopify genera /sitemap.xml solo; revisa que el tema no bloquee rutas.",
               "astro": "Instala @astrojs/sitemap y declara `site` en astro.config.", "otro": "Genera sitemap.xml y añádelo a robots.txt."})
    n_urls, n_rank_pages = sm.get("total_urls") or 0, len(pages)
    gsc = snap.get("gsc") or {}
    if not gsc.get("monthly"):
        b.add("fund-index", "fundamentos", "Indexación (Search Console)", "mejora", "Verificar indexación en Search Console",
              f"El sitemap lista {_fmt(n_urls)} URLs y " + (f"solo {n_rank_pages} páginas aparecen con tráfico orgánico" if n_rank_pages else "ninguna aparece con tráfico orgánico medible") + ". DataForSEO no ve qué páginas están indexadas.",
              "No sabemos cuántas URLs Google realmente indexó ni por qué.", "Conectar Search Console, revisar 'Páginas' (indexadas vs. no indexadas) y enviar el sitemap.",
              "SEO", "Bajo", "Alto")
    if not kws and not ov.get("keywords") and not (snap.get("history") or []):
        b.add("fund-visibility", "fundamentos", "Búsqueda: Crawl, Index, Rank", "importante", "Sin visibilidad orgánica medible en Google",
              "DataForSEO Labs no registra palabras posicionadas, páginas con tráfico ni historial para el dominio en este país. Es la base contra la que se medirá todo avance.",
              "Si el sitio no posiciona para ninguna búsqueda genérica, hoy depende de la marca, las redes y el boca a boca para que lo encuentren.",
              "Confirmar en Search Console (Rendimiento) qué consultas dan impresiones; asignar una URL por intención (ver bloque 3) y repetir la corrida cada mes.", "SEO", "Medio", "Alto")
    if "analytics" in home and not home["analytics"]:
        b.add("fund-analytics", "fundamentos", "Zero-Click y Atribución", "importante", "No hay analítica instalada en la home",
              "No se detectó Google Analytics, Tag Manager, Clarity, Meta Pixel ni similares en el HTML de la home.",
              "Sin medición no se sabe de dónde llegan los contactos ni qué páginas convierten, y no se puede atribuir el trabajo SEO.",
              "Instalar GA4 (o la herramienta que prefieran), conectar Search Console y medir clics a WhatsApp, formularios y cotizaciones como conversiones.", "Desarrollo", "Bajo", "Alto",
              {"wordpress": "Site Kit de Google o la etiqueta de GA4 en el plugin SEO.", "shopify": "Canales de ventas → Google & YouTube, o Preferencias → Google Analytics.",
               "astro": "Añade la etiqueta de GA4 en el layout (<head>) y dispara eventos en los botones de contacto.", "otro": "Pega la etiqueta de GA4 en <head> y crea eventos para los botones de contacto."})
    idx = site.get("indexed") or {}
    if idx and n_urls and (idx.get("count") or 0) < n_urls * 0.5:
        b.add("fund-indexed", "fundamentos", "Indexación (Search Console)", "urgente" if (idx.get("count") or 0) <= 1 else "importante",
              f"Google solo muestra {idx.get('count') or 0} de {_fmt(n_urls)} URLs del sitemap",
              f"La búsqueda «{idx.get('query')}» devuelve {idx.get('count') or 0} resultado(s)" + (f": {', '.join(idx.get('urls') or [])}" if idx.get("urls") else "") + f". El sitemap lista {_fmt(n_urls)} URLs. {idx.get('note', '')}".rstrip(),
              "Una página que no está en el índice no puede posicionar: ni las entradas ni las categorías están compitiendo hoy en Google.",
              "Verificar la propiedad en Search Console, enviar el sitemap, pedir indexación de la home, las categorías y las entradas más recientes, y revisar el informe «Páginas» para ver el motivo de exclusión.",
              "SEO", "Bajo", "Alto",
              {"wordpress": "Rank Math → Ajustes generales → Herramientas para webmasters (verificación de Search Console) y activar Instant Indexing (IndexNow). Confirmar que Ajustes → Lectura no tenga marcada «Disuadir a los motores de búsqueda».",
               "otro": "Verificar el dominio en Search Console y enviar el sitemap."})
    gsc_brand = []
    if gsc.get("queries"):
        terms = [_norm(t).replace(" ", "") for t in (snap.get("brand_terms") or [])] + [brand]
        gsc_brand = [q for q in gsc["queries"] if _norm(q["name"]).replace(" ", "") in terms and q["impressions"] >= 20]
    bs = {} if gsc_brand else (snap.get("brand_serp") or {})
    if gsc_brand:
        imp = sum(q["impressions"] for q in gsc_brand)
        pos = sum((q["position"] or 0) * q["impressions"] for q in gsc_brand) / imp
        detail = "; ".join(f"«{q['name']}»: puesto {q['position']:.1f}, {_fmt(q['impressions'])} impresiones, {_fmt(q['clicks'])} clics" for q in sorted(gsc_brand, key=lambda q: -q["impressions"])[:3])
        if pos > 3:
            b.add("fund-brand", "fundamentos", "Búsqueda: Crawl, Index, Rank", "importante", "La marca no sale primera cuando la buscan",
                  f"Search Console ({gsc.get('period') or 'periodo exportado'}): posición media {pos:.1f} en las búsquedas del nombre. {detail}. Lo que ve cada persona varía por ubicación e historial; esta es la media real.",
                  "Quien ya conoce la marca y la busca debería encontrarla de primera. Con un nombre que comparte búsqueda con otro lugar u otra empresa (homónimo), Google necesita señales claras de qué entidad es cada una.",
                  "Usar el nombre de marca escrito igual en el título de la home, el H1, el Schema Organization (name + alternateName + sameAs a las redes) y los perfiles sociales; perfil de empresa en Google con el mismo nombre; menciones externas con el nombre completo.", "SEO", "Bajo", "Alto")
        else:
            b.add("fund-brand", "fundamentos", "Búsqueda: Crawl, Index, Rank", "bien", "La marca sale primera cuando la buscan", f"Search Console: posición media {pos:.1f}. {detail}.")
    checked = bs.get("organic_checked") or bs.get("depth", 10)
    if bs and not bs.get("position") and bs.get("alt_position"):
        # La búsqueda en vivo no lo encontró, pero otra fuente (DataForSEO Labs, búsqueda manual) sí: resultado inestable, no ausencia
        b.add("fund-brand", "fundamentos", "Búsqueda: Crawl, Index, Rank", "mejora", "La posición del sitio para su marca es inestable",
              f"En «{bs.get('query')}» la búsqueda en vivo sin historial no lo encontró entre los primeros {checked} resultados orgánicos, pero otras mediciones lo ponen en el puesto {bs.get('alt_position')}; {bs.get('note', '')}".rstrip("; ") + ".",
              "Google muestra resultados distintos según ubicación, dispositivo e historial. Con un nombre que comparte búsqueda con un lugar turístico (homónimo), el puesto puede variar de un usuario a otro.",
              "Confirmar la posición media real en Search Console (Rendimiento → Consultas → la marca). Reforzar la marca: nombre igual en el título de la home, el H1, el Schema Organization (name + alternateName + sameAs) y los perfiles sociales; menciones externas con el nombre completo.", "SEO", "Bajo", "Medio")
    elif bs and not bs.get("position"):
        b.add("fund-brand", "fundamentos", "Búsqueda: Crawl, Index, Rank", "importante", "El sitio no aparece al buscar su propia marca",
              f"En «{bs.get('query')}» el dominio no figura entre los primeros {checked} resultados orgánicos; {bs.get('note', 'comparte la marca con otros negocios')}.",
              "Quien ya conoce la marca y la busca no la encuentra. Con homónimos, Google necesita señales claras de qué entidad es cada una.",
              "Usar el nombre de marca escrito igual en el título de la home, el H1, el Schema Organization (name + alternateName + sameAs a las redes) y los perfiles sociales; conseguir menciones externas con el nombre completo.", "SEO", "Bajo", "Alto",
              {"wordpress": "Rank Math → Títulos y metas → Local SEO: tipo «Organización», nombre, logo y perfiles sociales; título de la portada con la marca al inicio."})
    elif bs and not bs.get("is_home"):
        b.add("fund-brand", "fundamentos", "Búsqueda: Crawl, Index, Rank", "mejora", "La búsqueda de la marca no devuelve la home",
              f"En «{bs.get('query')}» el sitio sale en el puesto {bs.get('position')} con {bs.get('url')}, no con la página principal; {bs.get('note', 'comparte la marca con otros negocios')}.",
              "Quien ya busca la marca debería llegar a la home. Si hay homónimos, Google necesita señales claras de qué entidad es cada uno.",
              "Reforzar la home como página de marca: título con el nombre + qué hace + ciudad, enlaces internos hacia ella, perfil de Google completo y menciones externas con el nombre completo.", "SEO", "Bajo", "Medio")
    hist = snap.get("history") or []
    gm = [m for m in gsc.get("monthly") or [] if m["days"] >= 25]
    if len(gm) >= 6:
        peak = max(gm, key=lambda m: m["clicks"])
        last = gm[-1]
        # caída fuerte: un mes con menos del 30 % de las impresiones medias de los 3 anteriores
        crash = next((m for k, m in enumerate(gm) if k >= 3 and m["impressions"] < 0.3 * sum(x["impressions"] for x in gm[k-3:k]) / 3), None)
        prev3, last3 = gm[-6:-3], gm[-3:]
        imp_trend = sum(m["impressions"] for m in last3) / max(1, sum(m["impressions"] for m in prev3)) - 1
        pos_trend = (last3[-1]["position"] or 0) - (min(m["position"] or 99 for m in gm[-6:]))
        tail = f"Últimos 3 meses frente a los 3 anteriores: impresiones {imp_trend*100:+.0f} %."
        ev = (f"Search Console mes a mes: pico de {_fmt(peak['clicks'])} clics en {peak['month']}; último mes completo ({last['month']}): {_fmt(last['clicks'])} clics, "
              f"{_fmt(last['impressions'])} impresiones, posición media {last['position']}. " + tail)
        if crash:
            k = gm.index(crash)
            base = sum(x["impressions"] for x in gm[k-3:k]) / 3
            low = min(gm[k:k+3], key=lambda m: m["clicks"])
            ev = (f"En {crash['month']} las impresiones cayeron a {_fmt(crash['impressions'])} (venían de ~{_fmt(base)} al mes, −{(1-crash['impressions']/base)*100:.0f} %) y los clics tocaron fondo en {low['month']} ({_fmt(low['clicks'])}). "
                  f"Desde entonces se recuperó: {last['month']} cerró con {_fmt(last['clicks'])} clics y {_fmt(last['impressions'])} impresiones (pico histórico de clics: {_fmt(peak['clicks'])} en {peak['month']}). ") + tail
        if pos_trend >= 3:
            ev += f" Ojo: la posición media empeoró {pos_trend:.1f} puestos en los últimos meses."
        sev = "urgente" if (crash and gm.index(crash) >= len(gm) - 3) or last["clicks"] < 0.5 * peak["clicks"] else ("importante" if crash or pos_trend >= 3 else "bien")
        title = {"urgente": "El tráfico orgánico cayó con fuerza", "importante": "El sitio se recuperó de una caída, pero vuelve a perder posiciones" if crash and pos_trend >= 3 else "El sitio tuvo una caída fuerte en Google", "bien": "Tráfico de Google estable o creciendo"}[sev]
        b.add("fund-trend", "fundamentos", "Búsqueda: Crawl, Index, Rank", sev, title, ev,
              "Una caída así suele venir de un cambio del sitio (migración, URLs nuevas, redirecciones) o de una actualización de Google; si la causa sigue activa, la recuperación no se sostiene.",
              "Cruzar las fechas de la caída con los cambios del sitio; en Search Console comparar páginas y consultas entre el mes previo y el de la caída; corregir primero los hallazgos técnicos de redirecciones e indexación.", "SEO", "Medio", "Alto")
    elif len(hist) >= 3:
        peak = max(hist, key=lambda h: h["etv"])
        last = hist[-1]["etv"]
        drop = 1 - last / peak["etv"] if peak["etv"] else 0
        if drop >= 0.4:
            b.add("fund-trend", "fundamentos", "Búsqueda: Crawl, Index, Rank", "urgente", "El tráfico orgánico cayó con fuerza",
                  f"Tráfico estimado de {_fmt(peak['etv'])} ({peak['month']}) a {_fmt(last)} ({hist[-1]['month']}): −{drop*100:.0f} %.",
                  "Se están perdiendo posiciones en palabras que traían visitas.",
                  "Cruzar con Search Console: qué consultas y páginas bajaron; revisar cambios del sitio y actualizaciones de Google.", "SEO", "Medio", "Alto")
        elif drop >= 0.2:
            b.add("fund-trend", "fundamentos", "Búsqueda: Crawl, Index, Rank", "importante", "Tráfico por debajo de su mejor momento",
                  f"−{drop*100:.0f} % frente al pico de {peak['month']}.", "", "Revisar qué keywords perdieron posición.", "SEO", "Medio", "Medio")
        elif peak["etv"] >= 10:  # con menos de 10 visitas estimadas al mes no hay tendencia que celebrar
            b.add("fund-trend", "fundamentos", "Búsqueda: Crawl, Index, Rank", "bien", "Tráfico estable o creciendo", f"Variación frente al pico: −{drop*100:.0f} %.")
    aud = snap.get("audience") or {}
    if aud.get("evidence"):
        b.add("fund-audience", "fundamentos", "SEO vs GEO (IA)", aud.get("severity", "importante"),
              f"El contenido atrae a {aud.get('reader', 'otro público')} y el negocio vende a {aud.get('buyer', 'otro cliente')}",
              aud["evidence"], aud.get("why", "El tráfico que llega no es el que compra: sube la cifra de visitas, pero no los contactos."),
              aud.get("fix", ""), "SEO", "Medio", "Alto")
    feat = snap.get("serp_features") or {}
    if feat.get("people_also_ask") or feat.get("ai_overview_in_paa"):
        b.add("fund-zeroclick", "fundamentos", "Zero-Click y Atribución", "mejora", "La SERP responde sin clic: hay que ser la fuente citada",
              f"Para «{feat.get('query', 'tu keyword principal')}» Google muestra {'mapa, ' if feat.get('local_pack') else ''}'Otras preguntas' y respuestas con IA.",
              "Parte de las búsquedas ya no genera clic; la marca debe aparecer dentro de la respuesta.",
              "Responder preguntas frecuentes con respuestas cortas y claras, y medir menciones además de clics.", "Contenido", "Medio", "Medio")

    # ───────── 2 · PALABRAS CLAVE ─────────
    top3 = [k for k in kws if k["position"] and k["position"] <= 3]
    if gsc.get("queries"):  # posición media real de Google en lugar de la estimación
        top3 = [{"keyword": q["name"], "position": round(q["position"], 1), "volume": q["impressions"]} for q in gsc["queries"]
                if q["position"] and q["position"] <= 3 and q["impressions"] >= 20]
    if top3:
        b.add("kw-top3", "keywords", "Validación (Keyword Sweet Spot)", "bien", f"{len(top3)} palabras en el top 3",
              "Ej.: " + ", ".join(f"«{k['keyword']}» (pos. {k['position']})" for k in sorted(top3, key=lambda x: -(x['volume'] or 0))[:3]) + ".")
    quick = [k for k in kws if k["position"] and 4 <= k["position"] <= 20 and (k["volume"] or 0) >= 300
             and k["intent"] != "navigational"]
    if quick:
        tot = sum(k["volume"] for k in quick)
        b.add("kw-quickwins", "keywords", "Validación (Keyword Sweet Spot)", "importante", f"{len(quick)} victoria{'s' if len(quick) > 1 else ''} rápida{'s' if len(quick) > 1 else ''} (posiciones 4-20)",
              "Ej.: " + ", ".join(f"«{k['keyword']}» ({_fmt(k['volume'])}/mes, pos. {k['position']})" for k in sorted(quick, key=lambda x: -x['volume'])[:4]) + f". Volumen conjunto: {_fmt(tot)}/mes.",
              "Están cerca del top 3, donde se concentra la mayoría de los clics.", "Reforzar título, H1 y contenido de la URL que posiciona, y añadir enlaces internos.", "Contenido", "Bajo", "Alto")
    other_brand = [k for k in kws if k["intent"] == "navigational" and brand not in _norm(k["keyword"]).replace(" ", "")]
    if kws and len(other_brand) / len(kws) >= 0.3:
        b.add("kw-brandmix", "keywords", "Tipos de intención", "mejora", "Mucho tráfico viene de marcas ajenas",
              f"{len(other_brand)} de {len(kws)} palabras posicionadas son nombres de otros negocios (intención navegacional).",
              "Esas visitas buscan a otro negocio y casi no convierten.", "Priorizar palabras genéricas y transaccionales; no medir éxito por estas.", "SEO", "Bajo", "Medio")
    sweet = []
    ranked_top10 = {_norm(k["keyword"]) for k in kws if k["position"] and k["position"] <= 10}
    for i in snap.get("keyword_ideas", []):
        if (i["volume"] or 0) >= 100 and i["competition"] in ("LOW", "MEDIUM") and _norm(i["keyword"]) not in ranked_top10 and i["page_type"] != "Marca":
            sweet.append(i)
    if sweet:
        b.add("kw-sweet", "keywords", "Validación (Keyword Sweet Spot)", "mejora", f"{len(sweet)} palabras 'sweet spot' sin atacar",
              "Ej.: " + ", ".join(f"«{i['keyword']}» ({_fmt(i['volume'])}/mes)" for i in sweet[:4]) + ".",
              "Tienen volumen y competencia baja o media.", "Agruparlas por intención y asignar una URL a cada grupo.", "Contenido", "Medio", "Medio")
    for n, tg in enumerate(snap.get("term_gap", [])):
        if tg.get("site_mentions", 0) == 0 and (tg.get("market_volume") or 0) >= 2 * (tg.get("site_volume") or 0):
            b.add(f"kw-vocab-{n}" if n else "kw-vocab", "keywords", "Tipos de intención", "importante",
                  f"El sitio dice «{tg['site_term']}» y el mercado busca «{tg['market_term']}»",
                  f"«{tg['market_term']} {tg.get('product', '')}»: {_fmt(tg['market_volume'])}/mes frente a «{tg['site_term']} {tg.get('product', '')}»: {_fmt(tg['site_volume'])}/mes. "
                  f"La palabra «{tg['market_term']}» aparece {tg.get('site_mentions', 0)} veces en las páginas revisadas.".replace("  ", " "),
                  "Google conecta sinónimos, pero la página que usa la palabra exacta de la gente gana relevancia, aparece resaltada en el resultado y coincide con lo que los competidores escriben.",
                  f"Usar «{tg['market_term']}» en títulos, H1, descripciones, textos de categoría, alt de imágenes y preguntas frecuentes; mantener «{tg['site_term']}» como variante.", "Contenido", "Bajo", "Alto")
    act = [g for g in snap.get("gap", []) if g.get("actionable")]
    if act:
        seen, uniq = set(), []
        for g in sorted(act, key=lambda x: -(x["volume"] or 0)):
            if g["keyword"] not in seen:
                seen.add(g["keyword"]); uniq.append(g)
        b.add("kw-gap", "keywords", "Clustering y Agrupación", "importante", f"{len(uniq)} palabras donde ganan los competidores y tú no",
              "Ej.: " + ", ".join(f"«{g['keyword']}» ({_fmt(g['volume'])}/mes)" for g in uniq[:4]) + ".",
              "Son búsquedas genéricas que ya capturan competidores directos.", "Crear o ampliar páginas para esas intenciones (por zona, producto o necesidad).", "Contenido", "Medio", "Alto")

    # Search Console: consultas con muchas impresiones y pocos clics
    ign = [_norm(x) for x in (snap.get("ignore_queries") or [])]
    gq = [q for q in (gsc.get("queries") or []) if q["position"] and not any(i in _norm(q["name"]) for i in ign)]
    low_ctr = sorted([q for q in gq if q["position"] <= 10 and q["impressions"] >= 200 and q["ctr"] < 0.03], key=lambda q: -q["impressions"])
    if low_ctr:
        lost = sum(q["impressions"] for q in low_ctr)
        b.add("kw-gsc-ctr", "keywords", "Validación (Keyword Sweet Spot)", "importante", f"{len(low_ctr)} búsquedas en primera página casi no reciben clics",
              "Search Console: " + "; ".join(f"«{q['name']}» puesto {q['position']:.1f}, {_fmt(q['impressions'])} impresiones, CTR {q['ctr']*100:.1f} %" for q in low_ctr[:6]) + f". Entre todas suman {_fmt(lost)} impresiones.",
              "Google ya muestra el sitio, pero el título y la descripción no convencen o el resultado queda debajo de anuncios, videos y la respuesta de IA. Subir el CTR es la mejora más rápida: no hay que ganar posiciones.",
              "Reescribir título y meta descripción de la página que sale en cada consulta (precio desde, duración, salida desde el país del cliente, beneficio concreto); añadir Schema de producto/oferta con precio y reseñas para ganar estrellas en el resultado.", "SEO", "Bajo", "Alto")
    near = sorted([q for q in gq if 8 < q["position"] <= 20 and q["impressions"] >= 150], key=lambda q: -q["impressions"])
    if near:
        b.add("kw-gsc-near", "keywords", "Validación (Keyword Sweet Spot)", "importante", f"{len(near)} búsquedas están a un paso de la primera página",
              "Search Console (puesto 8–20 con 150+ impresiones): " + "; ".join(f"«{q['name']}» puesto {q['position']:.1f}, {_fmt(q['impressions'])} impresiones" for q in near[:8]) + ".",
              "Pasar del puesto 12 al 5 multiplica los clics: la segunda página casi no recibe visitas.",
              "Asignar a cada consulta una página principal (ver bloque 3), reforzar su contenido con lo que preguntan (precio, días, qué incluye), y enlazarla desde el blog y la home con ese texto.", "SEO", "Medio", "Alto")

    # ───────── 3 · ARQUITECTURA ─────────
    total_etv = sum(p["etv"] for p in pages) or 0
    if pages and total_etv:
        top = max(pages, key=lambda p: p["etv"])
        share = top["etv"] / total_etv
        if share >= 0.7:
            b.add("arq-concentration", "arquitectura", "Una URL por intención", "importante", "Todo el tráfico depende de una sola página",
                  f"{top['url']} concentra {share*100:.0f} % del tráfico orgánico estimado.",
                  "Si esa página cae, cae el negocio; y una sola URL no puede cubrir todas las intenciones.",
                  "Crear una URL propia por intención: categorías, productos, servicios, zonas y artículos.", "Contenido", "Alto", "Alto")
    if sm.get("found") and 0 < n_urls <= 3:
        b.add("arq-singlepage", "arquitectura", "Una URL por intención", "importante", "El sitio es de una sola página",
              f"El sitemap lista {_fmt(n_urls)} URL: servicios, páginas web, redes sociales y preguntas viven como secciones (#anclas) de la home.",
              "Una sola URL no puede posicionar varias intenciones a la vez ni recibir enlaces a un servicio concreto.",
              "Crear una URL propia por servicio y por tipo de entidad (p. ej. páginas web para cooperativas, manejo de redes para fondos de empleados) y una de preguntas frecuentes.",
              "Contenido", "Medio", "Alto",
              {"wordpress": "Crea páginas en WordPress con Elementor, una por servicio, y enlázalas desde el menú.", "shopify": "Crea páginas desde Online Store → Pages y enlázalas en la navegación.",
               "astro": "Añade una ruta en src/pages por servicio y enlázala en el layout.", "otro": "Publica una URL por servicio y añádelas al sitemap."})
    nuevos = [i for i in snap.get("keyword_ideas", []) if str(i.get("page_type", "")).startswith("Servicio nuevo") and (i.get("volume") or 0) >= 50]
    if nuevos:
        b.add("arq-services", "arquitectura", "Una URL por intención", "importante", f"{len(nuevos)} servicios con búsquedas y sin URL propia",
              "; ".join(f"«{i['keyword']}» ({_fmt(i['volume'])}/mes)" for i in sorted(nuevos, key=lambda x: -(x['volume'] or 0))[:5]) + f". El sitio publica {_fmt(n_urls)} URLs.",
              "Un servicio que solo se menciona dentro de otra página (o en el Schema) no puede posicionar ni recibir enlaces propios.",
              "Crear una página por servicio con su propia propuesta, casos, preguntas frecuentes y llamada a la acción; enlazarlas desde el menú y la home.", "Contenido", "Medio", "Alto",
              {"wordpress": "Crea una página por servicio (Elementor) y súmala al menú; define la palabra objetivo en el plugin SEO.", "shopify": "Online Store → Pages (una por servicio) y enlázalas en la navegación.",
               "astro": "Añade una ruta en src/pages por servicio y enlázala en el layout y el sitemap.", "otro": "Publica una URL por servicio y añádela al sitemap."})
    cats = [i for i in snap.get("keyword_ideas", []) if str(i.get("page_type", "")).startswith("Categoría nueva") and (i.get("volume") or 0) >= 50]
    if cats:
        b.add("arq-categories", "arquitectura", "Estructura transaccional", "importante", f"{len(cats)} categorías con búsquedas y sin URL propia",
              "; ".join(f"«{i['keyword']}» ({_fmt(i['volume'])}/mes)" for i in sorted(cats, key=lambda x: -(x['volume'] or 0))[:5]) + f". El sitio publica {_fmt(n_urls)} URLs y todos los productos cuelgan de un único catálogo.",
              f"Quien busca «{max(cats, key=lambda x: x['volume'] or 0)['keyword']}» quiere ver solo esa categoría; un catálogo único no puede posicionar cada modelo ni recibir enlaces propios.",
              "Crear una página de categoría por tipo de producto y por modelo, con H1 propio, texto breve, productos filtrados y enlace desde el menú; los competidores que posicionan ya lo hacen así.", "Contenido", "Medio", "Alto",
              {"wordpress": "WooCommerce → Productos → Categorías (una por modelo) y añádelas al menú.", "shopify": "Colecciones (manuales o automáticas por etiqueta de modelo) y enlázalas en la navegación.",
               "astro": "Ruta dinámica src/pages/catalogo/[modelo].astro con generación estática.", "otro": "Ruta /catalogo/<modelo> que filtre productos, con su propio title, H1 y canonical."})
    if n_urls and gsc.get("pages"):
        clicked = {re.sub(r"^https?://(www\.)?", "", x["name"]).split("#")[0].rstrip("/") for x in gsc["pages"] if x["clicks"] > 0 and snap["domain"] in x["name"]}
        n_rank_pages = len(clicked)
    if n_urls and (pages or gsc.get("pages")):
        pct = n_rank_pages / n_urls
        if pct < 0.2:
            b.add("arq-coverage", "arquitectura", "Sitios y jerarquía de niveles", "importante", "Casi ninguna URL del sitio posiciona",
                  f"Solo {n_rank_pages} de {_fmt(n_urls)} URLs del sitemap ({pct*100:.0f} %) " + ("recibieron al menos un clic de Google en el periodo de Search Console." if gsc.get("pages") else "aparecen con palabras clave."),
                  "Hay contenido publicado que Google no está usando para atraer visitas.", "Revisar páginas sin keyword objetivo: optimizarlas, fusionarlas o quitarlas.", "SEO", "Medio", "Medio")
    mism = []
    for pg in pages:
        slug = _norm(pg["url"].rstrip("/").rsplit("/", 1)[-1].replace("-", " "))
        if not slug or pg["url"].rstrip("/").count("/") <= 2:
            continue
        for k in kws:
            kwn = _norm(k["keyword"])
            if (k["volume"] or 0) >= 500 and k["url"].rstrip("/").count("/") <= 2 and all(t in kwn.split() for t in slug.split()):
                mism.append((k, pg))
    if mism:
        k, pg = max(mism, key=lambda x: x[0]["volume"])
        b.add("arq-cannibal", "arquitectura", "Prevención de canibalización", "importante", "La URL equivocada posiciona (intención sin URL propia)",
              f"«{k['keyword']}» ({_fmt(k['volume'])}/mes) posiciona la home, aunque existe {pg['url']} dedicada a ese tema y casi no recibe tráfico ({_fmt(pg['etv'], 1)}).",
              "Dos URLs compiten por la misma intención; Google elige la menos adecuada.",
              "Dejar una URL por intención: reforzar la página dedicada con contenido y enlaces internos, y quitar de la home el exceso de ese tema.", "SEO", "Medio", "Alto")
    legacy = op.get("legacy_urls") or []
    if legacy:
        b.add("arq-legacy", "arquitectura", "Sitios y jerarquía de niveles", "importante",
              f"{len(legacy)} URLs antiguas o de prueba siguen indexables",
              "; ".join(f"{l['url'].replace('https://' + snap['domain'], '') or '/'} ({l['issue']})" for l in legacy[:8]) + (f"; y {len(legacy) - 8} más (ver pestaña «Títulos y metas»)." if len(legacy) > 8 else "."),
              "Google sigue mostrando páginas de la web anterior (con títulos, precios y promesas que ya no son los actuales) y las mezcla con las nuevas; la búsqueda de marca y las IAs toman esos textos viejos.",
              "Decidir URL por URL: redirigir (301) a la página nueva equivalente, marcar noindex si debe existir (legales, eventos) o eliminar con 410 si no aporta. Quitar del sitemap lo que no se quiera indexar.",
              "SEO", "Medio", "Alto",
              {"wordpress": "Rank Math → Redirecciones (301/410) y, en cada página, Rank Math → Avanzado → Robots: noindex. Vaciar la papelera de páginas («__trashed»).",
               "otro": "Reglas 301/410 en el servidor y meta robots noindex donde corresponda."})
    for n, cl in enumerate(op.get("clusters") or []):
        b.add(f"arq-cluster-{n}" if n else "arq-cluster", "arquitectura", "Prevención de canibalización", "importante" if (cl.get("vol") or 0) >= 300 else "mejora",
              f"{len(cl['urls'])} entradas compiten por «{cl['kw']}»",
              f"{cl['topic']}: " + ", ".join(u.replace('https://' + snap['domain'], '') for u in cl["urls"]) + f". Búsquedas de «{cl['kw']}»: {_fmt(cl.get('vol')) if cl.get('vol') else 'sin dato'}/mes.",
              "Varias páginas flojas sobre el mismo tema se reparten las señales y ninguna llega al top 10; Google suele elegir la menos adecuada.",
              cl.get("action") or "Fusionar en una sola guía completa y actualizada, redirigir (301) las demás a ella y enlazarla desde las páginas del negocio.",
              "Contenido", "Medio", "Alto" if (cl.get("vol") or 0) >= 300 else "Medio",
              {"wordpress": "Copiar lo útil a la URL elegida, pasar las demás a borrador y crear la redirección 301 en Rank Math → Redirecciones."})
    sm_bd = sm.get("breakdown") or {}
    if any("product" in k for k in sm_bd) and any("cat" in k for k in sm_bd):
        b.add("arq-transaccional", "arquitectura", "Estructura transaccional", "bien", "Hay estructura de tienda con productos y categorías",
              "El sitemap incluye " + ", ".join(f"{k.replace('-sitemap.xml', '').replace('.xml', '')}: {v}" for k, v in sm_bd.items() if v is not None) + ".")

    # ───────── 4 · ON-PAGE ─────────
    h1n = op.get("h1_count", home.get("h1_count"))
    if h1n == 1:
        b.add("op-h1", "onpage", "Estructura H1, H2, H3", "bien", "La home tiene un solo H1", "Estructura de encabezados correcta.")
    elif h1n and h1n > 1:
        b.add("op-h1", "onpage", "Estructura H1, H2, H3", "importante" if h1n > 5 else "mejora", f"La home tiene {h1n} H1",
              "H1: " + " | ".join(f"«{h}»" for h in (op.get("h1") or [])) + ".", "Mezcla varias intenciones y diluye el tema principal de la página." + (" Con tantos H1 (p. ej. precios marcados como título) Google no distingue cuál es el tema." if h1n > 5 else ""),
              "Dejar un solo H1 con la propuesta principal y bajar los demás a H2 (nombres de producto) o a texto simple (precios).", "Diseño", "Bajo", "Medio",
              {"wordpress": "En el constructor de páginas (Elementor, WPBakery…) cambia la etiqueta del título o del precio de H1 a H2/H3 o a texto simple.", "shopify": "Edita la sección del tema (Liquid) y deja un único <h1>.",
               "astro": "Revisa el layout y los componentes: un solo <h1> por página.", "otro": "Cambia la etiqueta <h1> sobrante por <h2>."})
    elif h1n == 0:
        b.add("op-h1", "onpage", "Estructura H1, H2, H3", "importante", "La home no tiene H1", "", "El H1 le dice a Google y a las personas de qué trata la página.",
              "Añadir un H1 claro con la palabra clave principal.", "Diseño", "Bajo", "Medio")
    img_total, img_noalt = home.get("img_total"), home.get("img_without_alt")
    if img_total:
        pct = img_noalt / img_total
        if pct > 0.1:
            site_alt = op.get("img_noalt_site")
            b.add("op-alt", "onpage", "Satisfacción de intención de búsqueda", "importante", "Imágenes sin texto alternativo",
                  f"{img_noalt} de {img_total} imágenes de la home ({pct*100:.0f} %) no tienen atributo alt."
                  + (f" En todo el sitio: {_fmt(site_alt[0])} de {_fmt(site_alt[1])} ({site_alt[0] / site_alt[1] * 100:.0f} %) en las {len(op.get('pages_audit') or [])} URLs revisadas." if site_alt and site_alt[1] else ""),
                  "Pierdes tráfico de Google Imágenes y accesibilidad; las IAs entienden menos la página.", "Describir cada imagen en el alt (qué muestra, con la palabra clave si aplica).", "Contenido", "Bajo", "Medio",
                  {"wordpress": "Biblioteca de medios → rellena 'Texto alternativo'; en Elementor, el campo del widget Imagen.", "shopify": "Productos → Medios → 'Editar texto alternativo'.",
                   "astro": "Añade la prop alt a cada <Image/> o <img>.", "otro": "Añade alt=\"...\" a cada <img>."})
        else:
            b.add("op-alt", "onpage", "Satisfacción de intención de búsqueda", "bien", "Imágenes con alt", f"{img_total - img_noalt} de {img_total} imágenes con texto alternativo.")
    wc = op.get("word_count")
    if wc is not None:
        if wc < 300:
            b.add("op-words", "onpage", "Satisfacción de intención de búsqueda", "importante", "Contenido muy corto en la home", f"{wc} palabras.", "", "Ampliar con información que responda las dudas del cliente.", "Contenido", "Medio", "Medio")
        else:
            b.add("op-words", "onpage", "Copywriting y voz de marca", "bien", "La home tiene contenido suficiente", f"{_fmt(wc)} palabras.")
    if op.get("low_content_rate"):
        b.add("op-code", "onpage", "Optimización para extracción con IA", "mejora", "Mucho código para poco texto", f"{_fmt(home.get('html_bytes') or 0)} bytes de HTML para {wc} palabras.",
              "Un HTML pesado dificulta que buscadores e IAs extraigan el contenido.", "Reducir el marcado de los constructores visuales y mover estilos/scripts fuera del HTML.", "Desarrollo", "Medio", "Bajo")
    if home.get("template_placeholders"):
        b.add("op-placeholder", "onpage", "Estructura H1, H2, H3", "mejora", "Texto de plantilla sin reemplazar en el HTML",
              "El HTML de la home contiene marcadores como " + ", ".join(f"«{x}»" for x in home["template_placeholders"][:3]) + " (en atributos del diseño y también como texto, p. ej. dentro de un H3).",
              "Google y las IAs leen el HTML tal como llega: ven el marcador en lugar del título del servicio.",
              "Generar el HTML final con los textos ya sustituidos (pre-render / SSR) o quitar la plantilla del HTML que se sirve. Revisar con «Ver código fuente».", "Desarrollo", "Bajo", "Medio")
    ee = op.get("eeat") or {}
    if ee.get("ymyl_posts"):
        b.add("op-eeat", "onpage", "Copywriting y voz de marca", "importante" if not ee.get("expert_review") else "mejora",
              f"{ee['ymyl_posts']} entradas tratan temas de salud sin respaldo profesional visible",
              ee.get("evidence", ""),
              "Google exige más experiencia y confianza en temas de salud (YMYL): textos sin autoría sanitaria ni fuentes pierden posiciones y restan credibilidad a toda la marca. "
              + (ee.get("legal") or ""),
              ee.get("fix") or "Revisar cada entrada de salud: quitar promesas de curar o prevenir enfermedades, añadir aviso «no sustituye el consejo médico», fuentes y una revisión firmada por un profesional sanitario; las que no se puedan respaldar, pasarlas a noindex o eliminarlas.",
              "Contenido", "Medio", "Alto",
              {"wordpress": "Editar la entrada y su autor (Usuarios → Perfil: biografía y credenciales); Rank Math → Schema → Artículo con «reviewedBy». Para retirar: Rank Math → Avanzado → Robots: noindex."})
    tax = op.get("taxonomy") or {}
    if tax.get("categories"):
        b.add("op-taxonomy", "onpage", "Satisfacción de intención de búsqueda", "mejora",
              f"{tax.get('without_desc', 0)} de {tax['categories']} categorías sin descripción" + (f" y {tax['uncategorized']} entradas en «Sin categorizar»" if tax.get("uncategorized") else ""),
              tax.get("evidence", ""),
              "Las categorías son las páginas que agrupan el contenido por tema: vacías o duplicadas, no posicionan y confunden la navegación.",
              tax.get("fix", "Dejar pocas categorías por tema del negocio, con texto propio, y asignar cada entrada a una sola."), "Contenido", "Bajo", "Medio",
              {"wordpress": "Entradas → Categorías: fusionar, escribir la descripción y borrar las vacías; Entradas → edición masiva para reasignar."})
    if op.get("og_complete"):
        b.add("op-og", "onpage", "Satisfacción de intención de búsqueda", "bien", "Datos para compartir en redes completos", "Open Graph y Twitter Card presentes.")
    elif op.get("og_complete") is False:
        b.add("op-og", "onpage", "Satisfacción de intención de búsqueda", "mejora", "Al compartir la home en redes no se ve imagen",
              "Faltan en la home: " + ", ".join(op.get("og_missing") or ["og:image"]) + ".",
              "Los enlaces que se comparten por WhatsApp, Instagram o Facebook salen sin imagen y reciben menos clics.",
              "Añadir una imagen 1200×630 como og:image (y como twitter:image) en la home y en el catálogo.", "Diseño", "Bajo", "Medio",
              {"wordpress": "Yoast/Rank Math → Social: sube la imagen predeterminada.", "shopify": "Preferencias → Imagen para compartir en redes sociales.",
               "astro": "Añade <meta property=\"og:image\"> en el layout.", "otro": "Añade og:image y twitter:image en <head>."})

    # ───────── 5 · TÉCNICO ─────────
    tl = op.get("title_length")
    if tl:
        if 30 <= tl <= 60 and 70 <= (op.get("description_length") or 0) <= 160:
            b.add("tec-meta", "tecnico", "Meta Title y Meta Descripción", "bien", "Title y meta descripción con buen largo", f"Title {tl} y descripción {op.get('description_length')} caracteres. «{op.get('title')}».")
        else:
            b.add("tec-meta", "tecnico", "Meta Title y Meta Descripción", "mejora", "Title o meta descripción fuera del largo ideal", f"Title {tl} y descripción {op.get('description_length')} caracteres.", "Google los recorta.", "Title 30-60, descripción 70-160 caracteres.", "Contenido", "Bajo", "Medio")
    types = set(home.get("schema_types") or [])
    site_types = set(op.get("schema_types_site") or [])  # tipos vistos en el resto de URLs revisadas
    expected, have = [], []
    is_local = bool((snap.get("local") or {}).get("pack") or (snap.get("local") or {}).get("platforms") or ((snap.get("local") or {}).get("gbp") or {}).get("exists")) and not (snap.get("local") or {}).get("online_first")
    if is_local and not types & {"LocalBusiness", "CafeOrCoffeeShop", "Restaurant", "FoodEstablishment", "Store"}:
        expected.append("LocalBusiness (o el subtipo que describa al negocio, p. ej. Store) con dirección, horario y teléfono")
    if any("product" in k for k in sm_bd) and "Product" not in types | site_types:
        expected.append("Product con precio y disponibilidad")
    expected += op.get("schema_gaps") or []  # huecos detectados al revisar fichas y categorías
    if "BreadcrumbList" not in types | site_types:
        expected.append("BreadcrumbList")
    if "FAQPage" not in types:
        expected.append("FAQPage en la página de preguntas frecuentes")
    if home.get("jsonld_blocks") is not None:
        if expected:
            b.add("tec-schema", "tecnico", "Schema Markup (JSON-LD)", "importante", "Schema incompleto",
                  (f"La home declara solo {', '.join(sorted(types))}. Falta: " if types else "La home no declara ningún Schema. Falta: ") + "; ".join(expected) + (f". Fichas y categorías revisadas: {', '.join(sorted(site_types - types))}." if site_types - types else ". (Solo se revisó la home.)"),
                  "El Schema ayuda a obtener resultados enriquecidos, aparecer en el mapa y ser entendido por las IAs.",
                  "Añadir JSON-LD de los tipos que faltan y validarlo en el Rich Results Test.", "Desarrollo", "Medio", "Alto",
                  {"wordpress": "Yoast/Rank Math → Schema; para LocalBusiness usa Rank Math o Schema Pro; Woo ya trae Product.", "shopify": "Productos ya incluyen Product; añade LocalBusiness/FAQ en theme.liquid.",
                   "astro": "Inyecta <script type=\"application/ld+json\"> en el layout y valida.", "otro": "Pega JSON-LD en <head> y valida con Rich Results Test."})
        else:
            b.add("tec-schema", "tecnico", "Schema Markup (JSON-LD)", "bien", "Schema completo", f"Tipos: {', '.join(sorted(types))}.")
    lang, want = (home.get("lang") or "").lower(), (snap.get("language") or "").lower()
    if lang and want and not lang.startswith(want):
        b.add("tec-lang", "tecnico", "Indexación (Search Console)", "importante", f"El sitio se declara en «{home['lang']}» y está escrito en «{want}»",
              f"<html lang=\"{home['lang']}\"> en la home" + (f" y en las {op['lang_pages']} URLs revisadas" if op.get("lang_pages") else "") + f"; el Schema repite inLanguage «{home['lang']}».",
              "El idioma declarado ayuda a Google a mostrar la página al público correcto (y a los lectores de pantalla a leerla bien); declarar otro idioma resta relevancia en el país objetivo.",
              f"Cambiar el idioma del sitio a {want}-ES (o el del país objetivo).", "Desarrollo", "Bajo", "Medio",
              {"wordpress": "Ajustes → Generales → Idioma del sitio: Español (o es_ES). Si se usa un plugin multilenguaje, revisar el idioma por defecto.",
               "otro": "Cambiar el atributo lang de <html> en la plantilla."})
    org = home.get("schema_org_name")
    if org and brand not in _norm(org).replace(" ", ""):
        b.add("tec-schema-name", "tecnico", "Schema Markup (JSON-LD)", "mejora", "El Schema presenta la razón social, no la marca",
              f"Organization.name = «{org}»" + (f"; la home se declara como «Article» con autor «{home['schema_author']}»" if home.get("schema_author") else "") + ".",
              "Google y las IAs construyen la ficha de la marca con estos datos: deben ver «" + (snap.get("business_name") or brand) + "» como nombre principal.",
              "Organization.name = marca, legalName = razón social, alternateName, logo, sameAs a redes y dirección; la home como WebPage sin autor.", "Desarrollo", "Bajo", "Medio",
              {"wordpress": "Rank Math → Títulos y metas → Local SEO: nombre = marca; la razón social va en el campo de nombre legal (o en un Schema personalizado). En la portada, Rank Math → Schema: quitar «Artículo»."})
    for sd in site.get("subdomains") or []:
        b.add(f"tec-sub-{_norm(sd['host']).replace(' ', '')}", "tecnico", "Sitemaps y Robots.txt", "mejora", f"{sd['host']} es un sitio aparte",
              sd.get("evidence", ""), sd.get("why", "Google trata cada subdominio casi como un sitio distinto: la autoridad y el enlazado no se comparten del todo."),
              sd.get("fix", "Enlazarlo desde el menú del dominio principal, unificar la marca y el Schema, y revisar sus títulos y metas con el mismo criterio."), "SEO", "Medio", "Medio")
    www = (site.get("redirects") or {}).get("www") or [None]
    www_idx = site.get("www_indexed") or {}
    pa = op.get("pages_audit") or []
    no_canon = [p for p in pa if not p.get("canonical")]
    if no_canon:
        home_missing = any(p["url"].rstrip("/") == f"https://{snap['domain']}" for p in no_canon)
        b.add("tec-canonical", "tecnico", "Indexación (Search Console)", "importante" if home_missing else "mejora",
              f"{len(no_canon)} de {len(pa)} páginas revisadas no declaran canonical",
              "Sin <link rel=\"canonical\">: " + ", ".join(p["url"].replace(f"https://{snap['domain']}", "") or "/" for p in no_canon[:6]) + ".",
              "El canonical le dice a Google cuál es la dirección oficial de cada página; sin él, versiones con www, con parámetros o con barra final compiten entre sí.",
              "Añadir un canonical autorreferente en todas las páginas indexables, apuntando a la versión elegida (con o sin www, https).", "Desarrollo", "Bajo", "Alto",
              {"wordpress": "Yoast/Rank Math lo añaden solos; revisa que ningún plugin lo desactive.", "shopify": "El tema debe incluir {{ canonical_url }} en theme.liquid.",
               "astro": "En el layout: <link rel=\"canonical\" href={new URL(Astro.url.pathname, Astro.site)} />.", "otro": "Next.js: `alternates.canonical` en `metadata` de cada ruta; en otros stacks, etiqueta <link rel=\"canonical\"> en <head>."})
    if www[0] == 200 and home.get("status") == 200 and not str(home.get("final_url") or "").startswith(f"https://www.{snap['domain']}"):
        b.add("tec-www", "tecnico", "Indexación (Search Console)", "importante" if www_idx else "mejora", "«www» y la versión sin «www» responden ambas",
              f"https://www.{snap['domain']}/ devuelve 200 en lugar de redirigir a https://{snap['domain']}/. "
              + (f"Google ya muestra la versión con www en «{www_idx.get('query')}» (puesto {www_idx.get('position')}), mientras el sitemap y los enlaces usan la versión sin www. " if www_idx else "")
              + ("La home declara canonical, lo que limita el daño." if op.get("canonical") else "Sin canonical."),
              "Dos direcciones con el mismo contenido dividen enlaces y señales.", "Redirigir (301) una versión a la otra y mantener el canonical apuntando a la elegida.", "Desarrollo", "Bajo", "Medio",
              {"wordpress": "Ajustes → Generales: misma URL en ambas; redirección 301 desde .htaccess o el plugin de caché.", "shopify": "Dominios → Redirigir a dominio principal.",
               "astro": "Redirección 301 en el hosting (Netlify/Vercel/Cloudflare).", "otro": "Regla 301 en el servidor (nginx: return 301)."})
    http_hop = (site.get("redirects") or {}).get("http") or [None]
    if http_hop[0] == 200 and home.get("status") == 200:
        www_hop = (site.get("redirects") or {}).get("www") or [None, None]
        b.add("tec-https", "tecnico", "Indexación (Search Console)", "importante", "La versión http:// no redirige a https://",
              f"http://{snap['domain']}/ responde 200 con el mismo contenido en lugar de redirigir (301) a https://"
              + (f"; además https://www.{snap['domain']}/ redirige con {www_hop[0]} a {www_hop[1]} (a http, no a https)" if www_hop[0] in (301, 302) and str(www_hop[1] or "").startswith("http:") else "")
              + ". El canonical apunta a https, lo que limita el daño, pero cada enlace a la versión http divide señales y abre una versión sin cifrar.",
              "Dos versiones accesibles del mismo sitio reparten enlaces y obligan a Google a elegir; la versión http además muestra «No seguro» en el navegador.",
              "Redirigir (301) todo http:// y www a https://dominio/ en un solo salto, y mantener HSTS.", "Desarrollo", "Bajo", "Alto",
              {"otro": "Laravel/Nginx: `return 301 https://dominio$request_uri;` en el server block de puerto 80 y en el de www; o `URL::forceScheme('https')` + middleware de redirección. En hosting con panel: activar «Forzar HTTPS».",
               "wordpress": "Ajustes → Generales con https y redirección 301 en .htaccess o el plugin de caché.", "astro": "Redirección 301 en el hosting.", "shopify": "Shopify fuerza HTTPS solo; revisar el dominio principal."})
    hl = site.get("hreflang") or {}
    if hl.get("broken"):
        b.add("tec-hreflang", "tecnico", "Indexación (Search Console)", "importante", f"{_fmt(hl['broken'])} enlaces hreflang apuntan a páginas que no existen",
              hl.get("evidence", ""),
              "Si la versión alternativa devuelve 404, Google descarta el grupo hreflang de esa página y puede mostrar a un colombiano el sitio de otro país (o ninguno). Además esos enlaces rotos aparecen como backlinks rotos.",
              hl.get("fix", "Emitir hreflang solo cuando la versión equivalente exista en el otro dominio (comprobarlo en la base de datos) y que cada versión enlace de vuelta a las demás."),
              "Desarrollo", "Medio", "Alto",
              {"otro": "Laravel: generar las etiquetas hreflang desde una tabla de equivalencias (slug por país) y omitir el país que no tenga la entrada publicada; x-default solo en páginas que existan en todos."})
    smm = site.get("sitemap_missing") or []
    if smm:
        smn = site.get("sitemap_missing_note") or {}  # textos propios del sitio; si faltan, se usan los de la corrida original
        b.add("tec-sitemap-missing", "tecnico", "Sitemaps y Robots.txt", "importante" if len(smm) >= 5 else "mejora",
              f"{len(smm)} páginas indexables no están en el sitemap",
              smn.get("where", "Enlazadas desde la home, /paquetes o /blog") + ", responden 200 e index, pero el sitemap no las lista: " + ", ".join(u.replace("https://" + snap["domain"], "").replace("https://www." + snap["domain"], "") for u in smm[:8]) + (f" y {len(smm) - 8} más." if len(smm) > 8 else "."),
              smn.get("why", "El sitemap le dice a Google qué URLs importan; las que faltan se descubren tarde y tienen menos prioridad de rastreo. Aquí son productos que se venden (tours de un día, caminatas) y el índice del blog."),
              smn.get("fix", "Generar el sitemap desde la base de datos con todos los tours publicados (sin filtrar por tipo), el índice del blog y sus categorías; reenviarlo en Search Console."), "Desarrollo", "Bajo", "Alto",
              smn.get("platform_fix") or {"otro": "Laravel: spatie/laravel-sitemap recorriendo todos los modelos publicados (paquetes, full days, treks, artículos) y regenerándolo al publicar."})
    multi_h1 = [p for p in pa if (p.get("h1_count") or 0) > 1]
    if len(multi_h1) >= 3:
        b.add("op-h1-pages", "onpage", "Estructura H1, H2, H3", "importante" if len(multi_h1) / len(pa) >= 0.25 else "mejora",
              f"{len(multi_h1)} de {len(pa)} páginas tienen 2 o más H1",
              "Ej.: " + "; ".join(p["url"].replace("https://" + snap["domain"], "") for p in multi_h1[:4]) + ". " + (op.get("h1_note") or ""),
              "Dos H1 casi iguales repiten el tema y desordenan la jerarquía que leen Google y las IAs.",
              "Dejar un único H1 por página (el titular del artículo) y convertir el otro en H2 o en texto del encabezado visual.", "Desarrollo", "Bajo", "Medio",
              {"otro": "Revisar la plantilla Blade del artículo: el título se pinta en el hero y otra vez en el cuerpo; dejar <h1> solo en uno."})
    dups = op.get("duplicate_meta_groups") or []
    if dups:
        n_dup = sum(len(d["urls"]) for d in dups)
        b.add("tec-dup-meta", "tecnico", "Meta Title y Meta Descripción", "mejora", f"{n_dup} páginas comparten título o meta descripción",
              "; ".join(f"{d['field']} repetido en {len(d['urls'])} URLs ({', '.join(u.replace('https://' + snap['domain'], '') for u in d['urls'][:3])}{'…' if len(d['urls']) > 3 else ''})" for d in dups[:4]) + ".",
              "Títulos o descripciones idénticos hacen que Google no distinga las páginas y reescriba el resultado; en páginas legales con título comercial, además confunden.",
              "Escribir título y descripción propios por página (ver pestaña «Títulos y metas»).", "Contenido", "Bajo", "Medio")
    # Search Console: copias y restos de URLs que Google sigue mostrando
    if gsc.get("pages"):
        from .gsc import url_variants
        var = url_variants(gsc["pages"], snap["domain"])
        if var:
            label = {"barra final duplicada": "páginas con y sin barra final"}
            ver = site.get("verification") or {}
            var_ev = "Search Console, páginas con impresiones: " + "; ".join(f"{label.get(k, k)}: {v['urls']} {'páginas' if k in label else 'URLs'} ({_fmt(v['impressions'])} impresiones, {_fmt(v['clicks'])} clics), p. ej. {v['examples'][0]}" for k, v in var.items()) + "."
            if ver.get("redirects_ok"):
                b.add("tec-gsc-variants", "tecnico", "Indexación (Search Console)", "mejora", "Google todavía guarda versiones viejas de las URLs (ya redirigen)",
                      f"Las variantes http, www, barra final y carpeta técnica ya responden 301 a la URL pública (verificado el {ver['checked_at'][:10]}). "
                      + var_ev + " Son datos de Search Console hasta el 30/11/2026, anteriores al arreglo: no se verificó si Google ya las retiró.",
                      "Google tarda semanas en procesar los 301; mientras tanto puede seguir mostrando una versión vieja. Quedan además los archivos internos y las URLs basura, que no dependen de esas redirecciones.",
                      "Exportar Search Console → Páginas dentro de 2-4 semanas y comprobar que las variantes bajan; inspeccionar 2-3 URLs técnicas con «Inspección de URLs». Quitar de Google los archivos internos (PDF de licencias) con X-Robots-Tag: noindex y devolver 410 a las URLs basura (dan*.php, hoy 404).",
                      "SEO", "Bajo", "Medio")
            else:
                b.add("tec-gsc-variants", "tecnico", "Indexación (Search Console)", "importante", "Google reparte las páginas entre varias versiones de su URL",
                      var_ev,
                      "Cada versión compite con la original y reparte su fuerza: la misma página aparece con http y https, con y sin barra final o en subdominios. Google elige a veces la copia equivocada.",
                      "Una sola versión por página: 301 de http, www y barra final hacia la URL canónica; los subdominios que no se usan, 301 a su dominio real; quitar de Google los archivos internos (PDF de licencias) con noindex por cabecera X-Robots-Tag; devolver 410 a las URLs basura. Luego validar en Search Console → Páginas.",
                      "Desarrollo", "Medio", "Alto")
        tags = [x for x in gsc["pages"] if re.search(r"/(tag|etiqueta|etiquetas)/", x["name"])]
        tag_imp, tag_clk = sum(x["impressions"] for x in tags), sum(x["clicks"] for x in tags)
        if len(tags) >= 10 and tag_clk <= max(2, 0.01 * tag_imp):
            b.add("tec-gsc-tags", "tecnico", "Indexación (Search Console)", "mejora", f"{len(tags)} páginas de etiqueta salen en Google y no traen clics",
                  f"Search Console: {_fmt(tag_imp)} impresiones y {_fmt(tag_clk)} clics en páginas /tag/, p. ej. {tags[0]['name']}.",
                  "Son listados casi vacíos que compiten con los artículos y paquetes por las mismas búsquedas.",
                  "Poner noindex,follow en las páginas de etiqueta y sacarlas del sitemap; si una etiqueta tiene demanda real, convertirla en una categoría con texto propio.", "Desarrollo", "Bajo", "Medio")
    rc = site.get("redirect_chains") or {}
    if rc.get("multi"):
        b.add("tec-redirect-chains", "tecnico", "Indexación (Search Console)", "mejora", f"{len(rc['multi'])} combinaciones de URL necesitan dos redirecciones",
              "Terminan bien, sin bucles ni más de dos saltos, pero pasan por un paso intermedio: " + "; ".join(f"{x['url']} → " + " → ".join(x["chain"]) for x in rc["multi"][:3]) + ".",
              "Cada salto extra retrasa la carga y diluye un poco la señal del enlace. Afecta sobre todo a enlaces viejos con www o barra final.",
              "Unificar las reglas para que la variante www/http con barra final o carpeta técnica vaya en un solo 301 a la URL https final (calcular el destino limpio antes de redirigir). Es una optimización: el fallo de la copia interna ya está corregido.",
              "Desarrollo", "Bajo", "Bajo",
              {"otro": "En public_html/.htaccess, mover la regla de la carpeta técnica y la de barra final antes de la de HTTPS/www y que todas redirijan a https://%{HTTP_HOST sin www}/ruta-limpia en un solo paso."})
    sd = rc.get("subdomain") or {}
    if sd.get("chain") and any(c.startswith("302") for c in sd["chain"]):
        b.add("tec-subdomain-302", "tecnico", "Indexación (Search Console)", "mejora", "Un subdominio redirige con 302 y pasa por http",
              f"{sd['url']} → " + " → ".join(sd["chain"]) + ". Search Console lo tenía con impresiones (ver variantes de URL).",
              "Un 302 es temporal: Google puede conservar el subdominio en el índice. El paso por http es un salto extra sin cifrar.",
              "301 directo del subdominio al destino que corresponda (el sitio del país o la misma ruta en https://" + snap["domain"] + "), en un solo salto y por https.",
              "Desarrollo", "Bajo", "Bajo")
    rl = site.get("redirect_leak") or {}
    if rl.get("examples"):
        b.add("tec-redirect-leak", "tecnico", "Indexación (Search Console)", "urgente", "Las redirecciones llevan a una copia interna del sitio",
              f"{rl.get('rule', '')} Ejemplos: " + "; ".join(f"{a} → {z}" for a, z in rl["examples"][:3]) + f". {rl.get('evidence', '')}".rstrip(),
              "Google ve dos sitios iguales: el público y una copia en una carpeta técnica que se declara canónica e indexable. La página que más vende pierde fuerza y sus enlaces internos llevan a la copia.",
              rl.get("fix", "Corregir la regla de redirección para que use la URL pública, y redirigir con 301 toda la carpeta interna a la ruta pública equivalente."), "Desarrollo", "Bajo", "Alto")
    long_title = [p for p in pa if (p.get("title_length") or 0) > 60]
    if long_title:
        b.add("tec-title-pages", "tecnico", "Meta Title y Meta Descripción", "importante" if len(long_title) / len(pa) >= 0.5 else "mejora",
              f"{len(long_title)} de {len(pa)} páginas con título SEO de más de 60 caracteres",
              "Google los corta en el resultado. Los más largos: " + "; ".join(f"{p['url'].replace('https://' + snap['domain'], '') or '/'} ({p['title_length']})" for p in sorted(long_title, key=lambda x: -x["title_length"])[:4]) + ".",
              "El título es lo primero que se lee en Google; si se corta, se pierde la palabra clave o el gancho y baja el porcentaje de clics.",
              "Escribir un título SEO de 50-60 caracteres con la palabra clave al inicio; el titular largo puede quedarse como H1 del artículo.", "Contenido", "Medio", "Alto",
              {"wordpress": "Rank Math → Editar snippet en cada entrada (título SEO distinto del H1). En Títulos y metas → Entradas, quitar el sufijo del sitio de la plantilla si los titulares son largos.",
               "shopify": "Vista previa en buscadores → Título de la página.", "astro": "Prop `title` del layout distinta del H1.", "otro": "Etiqueta <title> independiente del H1."})
    if robots.get("ai_blocked"):
        b.add("geo-robots-ai", "geo", "Los 4 pilares", "mejora", "robots.txt bloquea rastreadores de IA",
              "Bloqueados: " + ", ".join(robots["ai_blocked"]) + ".",
              "Un medio gana visibilidad cuando los asistentes de IA lo citan como fuente; bloquear sus rastreadores reduce esa posibilidad. Es una decisión editorial válida, pero debe ser consciente.",
              "Decidir la política: si se quiere aparecer citado en respuestas de IA, permitir los rastreadores de búsqueda y dejar bloqueados solo los de entrenamiento.", "SEO", "Bajo", "Medio",
              {"wordpress": "Si el sitio pasa por Cloudflare: Seguridad → Bots → «Bloquear bots de IA» / robots.txt gestionado. Ajustarlo ahí, no en WordPress."})
    weak_meta = [p for p in pa if (p.get("desc_len") or 0) < 70]
    if weak_meta:
        b.add("tec-meta-pages", "tecnico", "Meta Title y Meta Descripción", "importante" if len(weak_meta) / len(pa) >= 0.5 else "mejora",
              f"{len(weak_meta)} de {len(pa)} páginas revisadas sin meta descripción útil",
              "; ".join(f"{p['url'].replace('https://' + snap['domain'], '') or '/'} ({'sin descripción' if not p.get('desc_len') else str(p['desc_len']) + ' caracteres'})" for p in weak_meta[:6]) + ".",
              "Sin descripción Google improvisa el texto del resultado; una descripción clara con el producto, el precio y la entrega sube el porcentaje de clics.",
              "Escribir una meta descripción de 70-160 caracteres por página (en productos: nombre + material/protección + precio + envío). Si hay muchos productos, generarla con una plantilla.", "Contenido", "Bajo", "Medio",
              {"wordpress": "Rank Math/Yoast → plantilla de descripción para productos y páginas.", "shopify": "Productos → Vista previa en buscadores → Descripción.",
               "astro": "Añade `description` como prop del layout y alimenta cada página.", "otro": "Next.js: `generateMetadata` con `description` por producto."})
    if not lh:
        b.add("tec-nolh", "tecnico", "WPO (Velocidad y Core Web Vitals)", "importante", "Velocidad y Core Web Vitals sin medir",
              "Esta corrida no pudo ejecutar Lighthouse, así que no hay puntajes de rendimiento, LCP, CLS ni peso total.",
              "La velocidad influye en el ranking y en las ventas; sin medida no se sabe si es un problema.", "Correr PageSpeed Insights (móvil y escritorio) y repetir la corrida con Lighthouse.", "SEO", "Bajo", "Alto")
    if lh:
        if lh.get("seo") is not None and lh["seo"] >= 90:
            b.add("tec-lhseo", "tecnico", "Indexación (Search Console)", "bien", f"Lighthouse SEO {int(lh['seo'])}/100", "Pasa las auditorías SEO básicas.")
        perf = lh.get("performance")
        if perf is not None:
            if perf >= 90:
                b.add("tec-perf", "tecnico", "WPO (Velocidad y Core Web Vitals)", "bien", f"Rendimiento {int(perf)}/100", "Velocidad en el rango recomendado.")
            else:
                sev = "urgente" if perf < 50 else ("importante" if perf < 75 else "mejora")
                b.add("tec-perf", "tecnico", "WPO (Velocidad y Core Web Vitals)", sev, f"Rendimiento {int(perf)}/100 ({lh.get('device', 'escritorio')})",
                      f"LCP {(lh.get('lcp_ms') or 0)/1000:.1f} s, " + (f"TBT {int(lh['tbt_ms'])} ms, " if lh.get('tbt_ms') is not None else "") + f"interactivo {(lh.get('tti_ms') or 0)/1000:.1f} s.",
                      "La velocidad influye en el ranking y en las ventas.", "Atacar primero peso de imágenes, scripts y redirecciones (ver hallazgos siguientes).", "Desarrollo", "Medio", "Alto")
        lcp = lh.get("lcp_ms")
        if lcp is not None:
            if lcp <= 2500:
                b.add("tec-lcp", "tecnico", "WPO (Velocidad y Core Web Vitals)", "bien", f"LCP {lcp/1000:.1f} s", "Dentro del umbral bueno (≤ 2,5 s).")
            else:
                b.add("tec-lcp", "tecnico", "WPO (Velocidad y Core Web Vitals)", "urgente" if lcp > 4000 else "mejora", f"LCP de {lcp/1000:.1f} s (meta ≤ 2,5 s)",
                      "El elemento principal tarda en pintarse.", "Core Web Vital que Google usa como señal de experiencia.",
                      "Comprimir y precargar la imagen principal, usar WebP/AVIF y eliminar lo que bloquee el render.", "Desarrollo", "Medio", "Alto",
                      {"wordpress": "Plugin de caché/imágenes (LiteSpeed, WP Rocket, Imagify): WebP, lazy-load, precarga del LCP.", "shopify": "Usa imágenes del CDN de Shopify con tamaños responsivos y revisa apps que añaden JS.",
                       "astro": "Usa <Image/> de astro:assets y precarga la imagen del hero.", "otro": "Servir imágenes en WebP/AVIF con width/height y <link rel=preload> al LCP."})
        if lh.get("cls") is not None and lh["cls"] <= 0.1:
            b.add("tec-cls", "tecnico", "WPO (Velocidad y Core Web Vitals)", "bien", f"CLS {lh['cls']:.3f}", "Sin saltos de diseño.")
        tb = lh.get("total_bytes")
        if tb and tb > 3_000_000:
            b.add("tec-weight", "tecnico", "WPO (Velocidad y Core Web Vitals)", "importante", f"La página pesa {tb/1_000_000:.1f} MB",
                  "El ideal está por debajo de 2-3 MB." + (" Lo más pesado: " + "; ".join(f"{h['url'].rsplit('/', 1)[-1]} ({h['bytes']/1_000_000:.1f} MB)" for h in lh["heaviest"][:3]) + "." if lh.get("heaviest") else ""), "Más peso = más lento en móvil y más abandono.", "Comprimir imágenes, convertir a WebP/AVIF, diferir video y lazy-load.", "Desarrollo", "Medio", "Alto",
                  {"wordpress": "Optimiza la biblioteca de medios con un plugin de imágenes; desactiva sliders/animaciones pesadas.", "shopify": "Reduce imágenes de hero y banners; revisa apps.",
                   "astro": "Usa astro:assets; carga video bajo demanda.", "otro": "Comprime imágenes y carga video/iframes bajo demanda."})
        scripts = op.get("scripts")
        if scripts and scripts > 30:
            b.add("tec-scripts", "tecnico", "WPO (Velocidad y Core Web Vitals)", "mejora", f"{scripts} scripts en la home", f"Interactivo en {(lh.get('tti_ms') or 0)/1000:.1f} s; {op.get('render_blocking', 0)} recurso(s) bloquean el render.",
                  "Cada script suma tiempo de carga.", "Quitar scripts que no se usan, diferir los de terceros (chat, mapas, pixeles) y cargar CSS crítico en línea.", "Desarrollo", "Medio", "Medio",
                  {"wordpress": "Plugin de optimización (Perfmatters, Asset CleanUp) para descargar scripts por página.", "shopify": "Elimina apps que no uses; prueba una a una.",
                   "astro": "Revisa islas client:* y usa client:visible.", "otro": "Aplica defer/async y elimina etiquetas duplicadas."})
        red = lh.get("redirects_ms")
        if red and red > 500:
            hops = site.get("redirects") or {}
            b.add("tec-redirect", "tecnico", "WPO (Velocidad y Core Web Vitals)", "mejora", f"Redirecciones que suman {red/1000:.1f} s",
                  f"Lighthouse mide el tiempo; revisión directa: http→https {hops.get('http', ['?'])[0]} y www→raíz {hops.get('www', ['?'])[0]} (un salto cada una).",
                  "Cada salto retrasa el inicio de carga.", "Unificar la URL canónica y enlazar siempre a la versión final (https, sin www o con www).", "Desarrollo", "Bajo", "Medio")
        if lh.get("best_practices") is not None and lh["best_practices"] < 90:
            b.add("tec-bp", "tecnico", "WPO (Velocidad y Core Web Vitals)", "mejora", f"Buenas prácticas {int(lh['best_practices'])}/100", "Errores de consola, recursos inseguros o librerías antiguas.",
                  "Señal de calidad técnica general.", "Abrir DevTools → Consola y corregir lo que reporte; actualizar plugins/librerías.", "Desarrollo", "Medio", "Bajo")
        if lh.get("accessibility") is not None and lh["accessibility"] < 90:
            b.add("tec-a11y", "tecnico", "WPO (Velocidad y Core Web Vitals)", "mejora", f"Accesibilidad {int(lh['accessibility'])}/100", "Contraste, etiquetas y textos alternativos.",
                  "Mejora la experiencia y reduce riesgos legales.", "Corregir contraste de color, alt de imágenes y etiquetas de formularios.", "Diseño", "Medio", "Bajo")
        if lh.get("device") == "desktop":
            b.add("tec-mobile", "tecnico", "WPO (Velocidad y Core Web Vitals)", "importante", "Falta medir la versión móvil",
                  "Esta corrida solo ejecutó Lighthouse en escritorio.", "Google indexa primero la versión móvil.", "Repetir Lighthouse con emulación móvil en la próxima corrida.", "SEO", "Bajo", "Alto")
    if op.get("html_errors"):
        b.add("tec-html", "tecnico", "Indexación (Search Console)", "mejora", f"{op['html_errors']} errores de HTML en la home", "Atributos mal cerrados.", "Pueden confundir a los rastreadores.", "Validar el HTML y corregir las etiquetas rotas.", "Desarrollo", "Bajo", "Bajo")
    if op.get("indexed_param_urls"):
        b.add("tec-param", "tecnico", "Indexación (Search Console)", "mejora", "URLs con parámetros en Google", "Aparecen URLs con " + ", ".join(op["indexed_param_urls"]) + ".",
              "Duplican la home en el índice.", "Confirmar rel=canonical y excluir parámetros en Search Console.", "SEO", "Bajo", "Bajo")
    gens = [g for g in home.get("generators", []) if re.search(r"\d", g)]
    if gens:
        b.add("tec-generator", "tecnico", "Indexación (Search Console)", "mejora", "El sitio publica las versiones de su software", " / ".join(gens)[:140],
              "Facilita ataques dirigidos a versiones con fallos.", "Ocultar la etiqueta generator.", "Desarrollo", "Bajo", "Bajo",
              {"wordpress": "remove_action('wp_head','wp_generator'); y desactiva el generator de Elementor en Ajustes → Avanzado.", "shopify": "No aplica.", "astro": "Quita la etiqueta generator del layout.", "otro": "Eliminar <meta name=\"generator\">."})

    # ───────── 6 · LOCAL ─────────
    loc = snap.get("local") or {}
    no_gbp = (loc.get("gbp") or {}).get("exists") is False  # sin perfil, «no apareces en el mapa» se explica con loc-gbp-missing
    if loc.get("pack"):
        if no_gbp:
            pass
        elif not loc.get("me_in_pack"):
            b.add("loc-pack", "local", "Google Business Profile (GBP)", "urgente", "No apareces en el mapa de Google",
                  f"En «{loc.get('query')}» el mapa muestra a " + ", ".join(f"{p['name']} ({p['reviews']} reseñas, {p['rating']})" for p in loc['pack']) + ".",
                  "El mapa es el primer resultado y capta clics antes que la web.",
                  "Completar el perfil: categoría principal, descripción con la palabra clave, productos, fotos, publicaciones semanales y pedir reseñas.", "Marketing local", "Bajo", "Alto")
        else:
            b.add("loc-pack", "local", "Google Business Profile (GBP)", "bien", "Apareces en el mapa", f"Presente en «{loc.get('query')}».")
        avg_rev = sum(p["reviews"] for p in loc["pack"]) / len(loc["pack"])
        rev_title = "Reseñas: los del mapa tienen cientos" if avg_rev >= 100 else f"Reseñas: el mapa promedia {_fmt(avg_rev)}, aún se puede alcanzar"
        b.add("loc-reviews", "local", "Gestión de reseñas y flujo", "importante", rev_title,
              f"Promedio del mapa: {_fmt(avg_rev)} reseñas. Tus reseñas de Google no se midieron en esta corrida.", "Las reseñas pesan mucho para entrar y mantenerse en el mapa.",
              "Crear un flujo: QR en caja o en la entrega, mensaje por WhatsApp tras la compra y responder todas las reseñas.", "Marketing local", "Bajo", "Alto")
    gbp = loc.get("gbp") or {}
    if gbp.get("exists") is False and not loc.get("online_first"):
        b.add("loc-gbp-missing", "local", "Google Business Profile (GBP)", "urgente", "El negocio no tiene perfil de Google Business",
              "Según los datos de la corrida, no existe un perfil de Google Business Profile para la marca." + (f" {gbp['note']}" if gbp.get("note") else "")
              + (f" En «{loc.get('query')}» el mapa muestra a " + ", ".join(f"{p['name']} ({p['reviews']} reseñas, {p['rating']})" for p in loc['pack'][:3]) + "." if loc.get("pack") else (f" Búsqueda local principal: «{loc['query']}»." if loc.get("query") else "")),
              "Sin perfil no hay forma de aparecer en el mapa de Google ni en las respuestas locales de las IAs, que leen ese perfil.",
              "Crear el perfil en business.google.com: nombre exacto de la marca, categoría principal correcta, dirección o área de servicio, horario, teléfono, web, 10 fotos reales y la primera publicación. Verificarlo y pedir las primeras 10 reseñas.",
              "Marketing local", "Bajo", "Alto")
    elif gbp.get("exists") and gbp.get("reviews") is not None and gbp["reviews"] < 20 and (gbp.get("rating") is None or gbp["rating"] >= 4.0):
        b.add("loc-gbp-reviews", "local", "Gestión de reseñas y flujo", "importante", f"El perfil de Google tiene solo {gbp['reviews']} reseñas",
              f"«{gbp.get('name') or snap.get('business_name') or snap['domain']}»" + (f": {str(gbp['rating']).replace('.', ',')}★" if gbp.get("rating") is not None else "") + f" con {gbp['reviews']} reseñas.",
              "La cantidad y frescura de las reseñas pesa para entrar al mapa y es lo primero que mira un cliente nuevo.",
              "Flujo de reseñas: enlace corto o QR tras cada venta o servicio, mensaje por WhatsApp a los clientes satisfechos y respuesta a todas las reseñas. Meta: 20 reseñas en 60 días.",
              "Marketing local", "Bajo", "Alto")
    elif gbp.get("exists") and (gbp.get("rating") or 0) >= 4.5 and (gbp.get("reviews") or 0) >= 20:
        b.add("loc-gbp-ok", "local", "Gestión de reseñas y flujo", "bien", "Perfil de Google con buena reputación",
              f"{str(gbp['rating']).replace('.', ',')}★ con {gbp['reviews']} reseñas.")
    if gbp.get("exists") and gbp.get("category_mismatch"):
        b.add("loc-gbp", "local", "Categorías y áreas de servicio", "importante", "El perfil de Google existe pero con la categoría equivocada",
              f"Google muestra el perfil como «{gbp.get('category')}»" + (f" (dirección: {gbp['address']})" if gbp.get("address") else "") + f"; debería ser «{gbp.get('expected_category')}».",
              "La categoría principal es la señal más fuerte para entrar al mapa; con otra categoría el perfil no compite en estas búsquedas.",
              "Entrar al perfil de Google Business → Editar perfil → Categoría principal: " + str(gbp.get("expected_category")) + ". Añadir categorías secundarias, servicios, descripción con la palabra clave, fotos y pedir reseñas.", "Marketing local", "Bajo", "Alto")
    if gbp.get("exists") and gbp.get("rating") is not None and gbp["rating"] < 4.0:
        b.add("loc-gbp-rating", "local", "Gestión de reseñas y flujo", "importante", f"El perfil de Google tiene {str(gbp['rating']).replace('.', ',')}★ con {gbp.get('reviews', 0)} reseñas",
              f"Al buscar la marca, Google muestra el panel «{gbp.get('name', '')}» con {str(gbp['rating']).replace('.', ',')} sobre 5 ({gbp.get('reviews', 0)} reseñas)." + (" " + gbp["note"] if gbp.get("note") else ""),
              "Es lo primero que ve un centro que investiga la marca antes de invertir; con pocas reseñas, cada valoración baja pesa mucho.",
              "Pedir reseña a los centros clientes satisfechos (enlace directo tras la formación o la entrega), responder todas las reseñas y completar el perfil.", "Marketing local", "Bajo", "Alto")
    for pl in loc.get("platforms", []):
        if pl["name"].lower() == "tripadvisor" and "1" in pl["status"][:6]:
            b.add("loc-citas", "local", "Citas en directorios locales", "bien", "Líder en TripAdvisor", pl["status"] + ".")
    if loc.get("platforms"):
        b.add("loc-nap", "local", "NAP (Name, Address, Phone)", "mejora", "Verificar que el NAP sea idéntico en todas partes",
              "No se pudo comparar automáticamente nombre, dirección y teléfono entre web, Google, TripAdvisor y redes.", "Datos distintos confunden a Google y a las IAs.",
              "Usar exactamente el mismo nombre, dirección y teléfono en web, Google, directorios y redes. Añadir dirección al Schema.", "Marketing local", "Bajo", "Medio")
    for pg in pages:
        if any(x in pg["url"] for x in ("miraflores", "lima", "cerca")) and pg["etv"] < 50 and pg["url"].count("/") > 3:
            b.add("loc-landing", "local", "Categorías y áreas de servicio", "mejora", "La página local casi no recibe tráfico", f"{pg['url']}: {_fmt(pg['etv'], 1)} visitas estimadas/mes.",
                  "Una landing local fuerte refuerza el mapa y la web.", "Optimizarla: dirección, cómo llegar, horario, mapa, reseñas y preguntas frecuentes.", "Contenido", "Medio", "Medio")
            break

    # ───────── 7 · GEO ─────────
    ai = snap.get("ai") or {}
    chat = ai.get("chatgpt") or {}
    blocks = chat.get("blocks") or []
    for i, blk in enumerate(blocks):
        if blk["mentions_me"]:
            pos = [x.strip() for x in blk["recommended"].split(",")]
            at = next((n + 1 for n, x in enumerate(pos) if brand[:5] in _norm(x).replace(" ", "")), None)
            b.add(f"geo-block-{i}", "geo", "Métricas GEO", "bien", f"ChatGPT te recomienda: {blk['topic'][:1].lower() + blk['topic'][1:]}",
                  f"Aparece{(' en el lugar ' + str(at) + ' de ' + str(len(pos))) if at else ''}; fuente citada: {blk['cited'] or 's/d'}.")
        else:
            b.add(f"geo-block-{i}", "geo", "Métricas GEO", "importante", f"ChatGPT no te recomienda: {blk['topic'][:1].lower() + blk['topic'][1:]}",
                  "Recomienda a: " + blk["recommended"] + ".", "Cada vez más personas deciden con la respuesta de la IA.",
                  "Aparecer en las guías que la IA cita, publicar datos concretos (dirección, horario, precios, origen) y obtener menciones externas.", "Relaciones públicas", "Medio", "Alto")
    if blocks:
        cov = sum(1 for x in blocks if x["mentions_me"])
        b.add("geo-coverage", "geo", "Métricas GEO", "mejora" if cov < len(blocks) else "bien", f"Cobertura en ChatGPT: {cov} de {len(blocks)} preguntas",
              "Mide en cuántas respuestas de IA para tus búsquedas clave eres mencionado.", "", "Repetir cada corrida con las mismas preguntas para ver la evolución.", "SEO", "Bajo", "Medio")
    if ai.get("google_mentions"):
        b.add("geo-google", "geo", "Métricas GEO", "bien", f"{ai['google_mentions']} menciones en Google AI",
              f"Volumen de búsqueda IA asociado: {_fmt(ai.get('ai_search_volume'))}.")
    cited = chat.get("cited_domains") or []
    mine = [c for c in cited if snap["domain"].split(".")[0] in c]
    if cited and mine:
        b.add("geo-cited", "geo", "Autoridad de entidad (Knowledge Graph)", "mejora", f"La IA cita tu sitio junto a {len(cited) - len(mine)} fuentes ajenas",
              f"Fuentes citadas: {', '.join(cited)[:200]}.",
              "Ser fuente citada es la base del GEO; las fuentes ajenas (reseñas, catálogos, marketplaces) también moldean la respuesta.", "Mantener actualizadas las páginas citadas y conseguir presencia en las fuentes externas que la IA usa.", "Relaciones públicas", "Medio", "Medio")
    elif cited:
        b.add("geo-cited", "geo", "Autoridad de entidad (Knowledge Graph)", "importante", "La IA cita guías ajenas, no tu sitio",
              f"De {len(cited)} fuentes citadas en la respuesta, {len(mine)} es tuya. Las otras: {', '.join(c for c in cited if c not in mine)[:120]}.",
              "Las IAs construyen la respuesta desde fuentes que consideran autoridad.", "Pedir inclusión en esas guías y reforzar tus páginas con datos verificables.", "Relaciones públicas", "Medio", "Alto")
    broken = ai.get("cited_broken") or []
    if broken:
        b.add("geo-broken", "geo", "Los 4 pilares", "importante", f"La IA cita {len(broken)} página(s) tuya(s) que ya no existen",
              "; ".join(f"{x['url']} → {x['status']} ({x['note']})" for x in broken) + ".",
              "La IA sigue respondiendo con datos de esas páginas (precios, condiciones) y envía a quien pregunta a un error 404: se pierde el contacto y la información puede estar desactualizada.",
              "Redirigir (301) cada URL a la página nueva equivalente o volver a publicarla con datos actuales; para el precio, una página propia con lo que incluye la inversión.", "SEO", "Bajo", "Alto",
              {"wordpress": "Rank Math → Redirecciones: 301 de la URL antigua a la nueva."})
    if home.get("schema_has_sameas"):
        b.add("geo-entity", "geo", "Autoridad de entidad (Knowledge Graph)", "bien", "La marca está declarada como entidad (Organization con sameAs)", "Enlaza sus perfiles oficiales desde el Schema.")
    elif home.get("jsonld_blocks") is not None:
        b.add("geo-entity", "geo", "Autoridad de entidad (Knowledge Graph)", "mejora", "Falta declarar la marca como entidad",
              ("El sameAs del Schema solo apunta al propio sitio (" + ", ".join(home["schema_sameas"]) + "); no enlaza redes ni perfiles externos.") if home.get("schema_sameas") else "El Schema no incluye sameAs.", "Ayuda a Google e IAs a unir tu marca con tus perfiles.",
              "Añadir Organization con sameAs a Instagram, Google, TripAdvisor, etc.", "Desarrollo", "Bajo", "Medio")
    for n, hm in enumerate(ai.get("homonyms") or []):
        b.add(f"geo-homonym-{n}" if n else "geo-homonym", "geo", "Autoridad de entidad (Knowledge Graph)", "importante",
              f"La IA confunde la marca con «{hm['name']}» ({hm['domain']})",
              hm.get("evidence", ""),
              "Si la IA presenta a otro negocio con el mismo nombre, parte de quienes preguntan terminan en un sitio ajeno (o caído) y la marca pierde la recomendación.",
              hm.get("fix", "Usar un nombre de entidad inequívoco en todo el sitio y el Schema (name + alternateName + sameAs), y conseguir menciones externas con ese nombre completo."),
              "SEO", "Bajo", "Alto")
    if "FAQPage" not in types and any(c for c in (chat.get("blocks") or []) if "faq" in (c.get("cited") or "").lower()):
        b.add("geo-faq", "geo", "Los 4 pilares", "mejora", "Tu FAQ ya es la página que cita la IA: dale Schema FAQPage",
              "La IA cita la página de preguntas frecuentes del sitio, pero sin Schema FAQPage.", "Refuerza la extracción de respuestas.", "Añadir FAQPage y respuestas cortas de 40-60 palabras.", "Contenido", "Bajo", "Medio")

    # ───────── 8 · AUTORIDAD ─────────
    ba = (snap.get("backlinks") or {}).get("anchors") or []
    tot_bl = sum(a["backlinks"] for a in ba) or 0
    spam_bl = sum(a["backlinks"] for a in ba if a.get("kind") == "spam")
    ts = (snap.get("backlinks") or {}).get("timeseries") or []
    if tot_bl and spam_bl / tot_bl >= 0.3:
        spike = ""
        if len(ts) >= 4:
            last, prior = ts[-1]["new"], sum(t["new"] for t in ts[:-1]) / (len(ts) - 1)
            if prior and last > 5 * prior:
                spike = f" Último mes: {last} enlaces nuevos frente a {prior:.0f} de promedio."
        b.add("aut-spam", "autoridad", "Evitar PBNs y spam", "urgente", "Oleada de backlinks spam",
              f"{spam_bl} de {tot_bl} enlaces ({spam_bl/tot_bl*100:.0f} %) usan anchors de venta de enlaces / PBN desde dominios descartables.{spike}",
              "No los pediste: pueden ser un ataque o una campaña de enlaces basura; si crece, daña la confianza del dominio.",
              "No comprar ni responder. Monitorear cada corrida, revisar Search Console (acciones manuales) y preparar un archivo de disavow si sigue creciendo.", "SEO", "Medio", "Alto")
    if bl.get("target_spam_score") is not None and bl["target_spam_score"] >= 40:
        b.add("aut-targetspam", "autoridad", "Evitar PBNs y spam", "importante", f"El propio dominio tiene un spam score alto ({bl['target_spam_score']}/100)",
              f"DataForSEO asigna {bl['target_spam_score']}/100 al dominio; el promedio de sus enlaces es {bl.get('spam_score', 's/d')}/100.",
              "Es una estimación (no un dato de Google) que sube con enlaces basura, páginas de baja calidad y señales de sitio abandonado; conviene bajarla antes de pedir enlaces a medios.",
              "Limpiar páginas antiguas sin valor, preparar disavow de los dominios de venta de enlaces y sumar enlaces de calidad del sector.", "SEO", "Medio", "Medio")
    if bl.get("target_spam_score") is not None and bl["target_spam_score"] <= 5:
        b.add("aut-clean", "autoridad", "Evitar PBNs y spam", "bien", "El dominio en sí está limpio", f"Spam score propio {bl['target_spam_score']}/100.")
    rd = (snap.get("backlinks") or {}).get("ref_domains") or []
    if rd and bl.get("backlinks") and bl.get("referring_domains", 0) > 1:
        top = max(rd, key=lambda r: r.get("backlinks") or 0)
        share = (top.get("backlinks") or 0) / bl["backlinks"]
        if share >= 0.6:
            b.add("aut-concentration", "autoridad", "Backlinks de calidad", "importante", "Casi todos los enlaces vienen de un solo dominio",
                  f"{top['domain']} aporta {_fmt(top['backlinks'])} de {_fmt(bl['backlinks'])} enlaces ({share*100:.0f} %) y solo cuenta como 1 de {_fmt(bl['referring_domains'])} dominios.",
                  "Lo que mide Google es la variedad de sitios distintos que recomiendan; miles de enlaces repetidos desde un mismo pie de página valen poco más que uno.",
                  "No contar esos enlaces como autoridad. Conseguir enlaces de sitios distintos (guías del rubro, directorios, medios, clientes en su texto y no solo en el pie) y vigilar el dominio que concentra el volumen.", "Relaciones públicas", "Alto", "Alto")
    spam_d, chk = bl.get("spam_domains"), bl.get("domains_checked")
    if spam_d and chk and spam_d / chk >= 0.4:
        b.add("aut-spamdomains", "autoridad", "Evitar PBNs y spam", "importante", f"{spam_d} de {chk} dominios revisados que enlazan son spam",
              "Dominios con puntaje de spam de 50 o más que enlazan con imágenes sin texto o anchors de venta de enlaces / servicios SEO" + (f"; el spam score propio del dominio sigue bajo ({bl['target_spam_score']}/100)." if bl.get("target_spam_score") is not None else "."),
              "No los pediste: diluyen el perfil de enlaces y, si crecen, pueden dañar la confianza del dominio.",
              "No responder ni comprar. Monitorear cada corrida, revisar Search Console (acciones manuales) y preparar un disavow solo si siguen creciendo.", "SEO", "Medio", "Medio")
    own = (snap.get("backlinks") or {}).get("own_network") or {}
    if own.get("backlinks") and bl.get("backlinks") and own["backlinks"] / bl["backlinks"] >= 0.6:
        b.add("aut-network", "autoridad", "Backlinks de calidad", "importante", "Casi toda la autoridad viene de la propia red de sitios",
              f"{_fmt(own['backlinks'])} de {_fmt(bl['backlinks'])} enlaces ({own['backlinks'] / bl['backlinks'] * 100:.0f} %) salen de {len(own.get('domains') or [])} dominios de la misma empresa: {', '.join(own.get('domains') or [])}. "
              + (own.get("note") or ""),
              "Google no cuenta los enlaces entre sitios de un mismo dueño (y menos las etiquetas hreflang) como recomendaciones externas; el «rank» que muestran las herramientas sobrestima la autoridad real.",
              "Medir la autoridad sin la red propia y conseguir enlaces editoriales de fuera: medios de viajes colombianos, blogs de viajeros, alianzas con aerolíneas o agencias minoristas, PromPerú, directorios de turismo con RNT.",
              "Relaciones públicas", "Alto", "Alto")
    good =[r for r in rd if (r.get("rank") or 0) >= 30 and (r.get("spam_score") or 0) < 30 and not r.get("own")]
    if bl.get("referring_domains") and len(good) < 5:
        b.add("aut-quality", "autoridad", "Backlinks de calidad", "importante", "Faltan enlaces de calidad",
              f"Entre los {_fmt(bl['referring_domains'])} dominios que enlazan, solo {len(good)} tiene buena autoridad y bajo spam.",
              "Pocos enlaces buenos pesan más que cientos de basura.", "Conseguir menciones en guías, medios y asociaciones del rubro.", "Relaciones públicas", "Alto", "Alto")
    tg = (snap.get("backlinks") or {}).get("link_targets") or []
    if tg:
        b.add("aut-targets", "autoridad", "Digital PR y menciones en medios", "mejora", "Lista de sitios donde pedir mención", ", ".join(tg) + ".",
              "Son las páginas que Google y las IAs ya muestran en tu búsqueda principal.", "Contactar con una propuesta útil: muestra, entrevista, dato exclusivo o evento.", "Relaciones públicas", "Medio", "Alto")
    if bl.get("broken_pages"):
        b.add("aut-broken", "autoridad", "Backlinks de calidad", "mejora", f"{bl['broken_pages']} páginas rotas con enlaces entrantes", "URLs que reciben enlaces pero responden con error.",
              "Se pierde la autoridad de esos enlaces.", "Redirigir (301) cada URL rota a la página equivalente.", "Desarrollo", "Bajo", "Medio",
              {"wordpress": "Plugin Redirection o Rank Math → Redirecciones.", "shopify": "Navegación → Redirecciones de URL.", "astro": "Configura `redirects` en astro.config o en el hosting.", "otro": "Regla 301 en el servidor."})
    return b.items


def score(items):
    """Puntaje 0-100 por bloque: empieza en 100 y resta por cada hallazgo abierto.
    Un bloque sin ningún hallazgo (ni bueno ni malo) no se midió: queda en None («sin datos»), no en 100."""
    out = {}
    for p in PILLARS:
        mine = [i for i in items if i["pillar"] == p["id"]]
        out[p["id"]] = max(0, 100 - sum(PENALTY[i["severity"]] for i in mine)) if mine else None
    return out


def overall(scores):
    vals = [v for v in scores.values() if v is not None]
    return round(sum(vals) / len(vals)) if vals else 0


ORDER = {"urgente": 0, "importante": 1, "mejora": 2, "bien": 3}
EFFORT = {"Bajo": 0, "Medio": 1, "Alto": 2}
IMPACT = {"Alto": 0, "Medio": 1, "Bajo": 2}


def priority_sorted(items):
    return sorted(items, key=lambda i: (ORDER[i["severity"]], IMPACT[i["impact"]], EFFORT[i["effort"]]))
