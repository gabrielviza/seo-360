import { useState, type ReactNode } from 'react';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Badge, Card, DataTable, FindingList, Gauge, KPI, ORANGE, PALETTE, Section, Tip, nf, scoreColor } from './ui';

const Chart = ({ h = 260, children }: { h?: number; children: ReactNode }) => <div style={{ height: h }}><ResponsiveContainer>{children as any}</ResponsiveContainer></div>;
const Check = ({ ok, warn, label, detail }: { ok: boolean; warn?: boolean; label: string; detail?: string }) => (
  <div style={{ display: 'grid', gridTemplateColumns: '24px 1fr', gap: 8, padding: '7px 0', borderTop: '1px solid var(--line)', fontSize: 13.5 }}>
    <span style={{ color: ok ? 'var(--green)' : warn ? 'var(--yellow)' : 'var(--red)', fontWeight: 700 }}>{ok ? '✓' : warn ? '!' : '✕'}</span>
    <div>{label}{detail && <div style={{ color: 'var(--muted)', fontSize: 12.5 }}>{detail}</div>}</div>
  </div>
);
const Donut = ({ data, h = 240 }: { data: { name: string; value: number }[]; h?: number }) => (
  <Chart h={h}><PieChart><Pie data={data} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="82%" paddingAngle={2} animationDuration={1000}>{data.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} stroke="none" />)}</Pie><Tooltip content={<Tip />} /><Legend /></PieChart></Chart>
);

function Header({ data, pillar }: { data: any; pillar: any }) {
  const items = data.findings.filter((f: any) => f.pillar === pillar.id);
  const [all, setAll] = useState(false);
  const todo = items.filter((f: any) => f.severity !== 'bien');
  const shown = all ? items : todo.slice(0, 4);
  return (
    <div className="grid g-21">
      <Card title={`${pillar.n}. ${pillar.name}`} sub={pillar.question}>
        <div style={{ margin: '4px 0 12px' }}>{pillar.topics.map((t: string) => <span key={t} className="chip">{t}</span>)}</div>
        <FindingList items={shown} />
        {items.length > shown.length && <button className="btn no-print mt" onClick={() => setAll(true)}>Ver los {items.length} hallazgos (incluye lo que va bien)</button>}
        {all && <button className="btn no-print mt" onClick={() => setAll(false)}>Mostrar solo lo prioritario</button>}
      </Card>
      <Card className="gauge-box"><Gauge value={pillar.score} size={170} label="puntaje del bloque" />
        <div style={{ marginTop: 12, fontSize: 12.5, color: 'var(--muted)' }}>{data.module}</div></Card>
    </div>
  );
}

/* ───────── 1 · Fundamentos ───────── */
function Fundamentos({ s }: any) {
  const ov = s.overview, site = s.site || {}, sm = site.sitemap || {};
  const dist = Object.entries(ov.pos_dist).map(([k, v]) => ({ name: k, value: v as number }));
  const mov = [{ name: 'Nuevas', value: ov.is_new }, { name: 'Suben', value: ov.is_up }, { name: 'Bajan', value: ov.is_down }, { name: 'Perdidas', value: ov.is_lost }];
  const bd = Object.entries(sm.breakdown || {}).map(([k, v]) => ({ name: k.replace('-sitemap.xml', '').replace('.xml', ''), value: v as number }));
  return (
    <>
      <div className="grid g4 mt">
        <KPI label="Palabras posicionadas" value={ov.keywords} /><KPI label="Tráfico est./mes" value={ov.etv} />
        <KPI label="Valor en Google Ads" value={ov.paid_cost} d={0} suffix=" USD" note="Lo que costaría ese tráfico" accent="#60a5fa" />
        <KPI label="URLs en el sitemap" value={sm.total_urls || 0} accent="#22c55e" note={`${s.pages.length} con tráfico`} />
      </div>
      <div className="grid g2 mt">
        <Card title="Posiciones en Google" sub="Palabras por rango"><Chart><BarChart data={dist}><CartesianGrid vertical={false} /><XAxis dataKey="name" /><YAxis width={30} /><Tooltip content={<Tip />} /><Bar dataKey="value" name="Palabras" fill={ORANGE} radius={[6, 6, 0, 0]} animationDuration={900} /></BarChart></Chart></Card>
        <Card title="Movimiento del mes" sub="Qué cambió frente al mes anterior"><Donut data={mov} /></Card>
      </div>
      <div className="grid g2 mt">
        <Card title="Evolución de tráfico y palabras" sub="Tráfico estimado (naranja) y palabras posicionadas (azul)">
          <Chart><AreaChart data={s.history.map((h: any) => ({ name: h.month, Tráfico: h.etv, Palabras: h.keywords }))}>
            <CartesianGrid vertical={false} /><XAxis dataKey="name" /><YAxis yAxisId="a" width={44} /><YAxis yAxisId="b" orientation="right" width={30} /><Tooltip content={<Tip />} />
            <Area yAxisId="a" type="monotone" dataKey="Tráfico" stroke={ORANGE} fill={ORANGE} fillOpacity={0.2} strokeWidth={3} animationDuration={1300} />
            <Area yAxisId="b" type="monotone" dataKey="Palabras" stroke="#60a5fa" fill="#60a5fa" fillOpacity={0.1} strokeWidth={2} animationDuration={1300} />
          </AreaChart></Chart>
        </Card>
        <Card title="Rastreo e indexación" sub="Revisión directa del sitio">
          <Check ok={!!site.robots?.exists && !site.robots?.blocks_all} label="robots.txt permite rastrear" detail={(site.robots?.sitemaps || []).join(', ')} />
          <Check ok={!!sm.found} label={`Sitemap encontrado (${nf(sm.total_urls)} URLs)`} detail={sm.url} />
          <Check ok={!(site.home?.robots_meta || '').includes('noindex')} label="La home se puede indexar" detail={site.home?.robots_meta} />
          <Check ok={(site.redirects?.http?.[0] || 0) === 301} label="http → https con redirección 301" detail={String(site.redirects?.http?.[1] || '')} />
          <Check ok={false} warn label="Indexación real: conectar Search Console" detail="Es el único dato que confirma qué páginas están indexadas." />
          {bd.length > 0 && <div style={{ marginTop: 10 }}><Chart h={150}><BarChart data={bd} layout="vertical" margin={{ left: 40 }}><XAxis type="number" hide /><YAxis type="category" dataKey="name" width={110} /><Tooltip content={<Tip />} /><Bar dataKey="value" name="URLs" fill="#22c55e" radius={[0, 6, 6, 0]} /></BarChart></Chart></div>}
        </Card>
      </div>
      <Section title="Zero-click: qué ve la persona en Google" hint={`«${s.serp_features?.query || ''}»`} />
      <Card><DataTable pageSize={14} cols={[{ key: 'rank', label: '#', num: true }, { key: 'title', label: 'Resultado', render: (r) => <span style={{ fontWeight: r.is_me ? 700 : 400, color: r.is_me ? ORANGE : undefined }}>{r.title}{r.is_me ? '  ← tú' : ''}</span> }, { key: 'type', label: 'Tipo' }]} rows={s.serp} /></Card>
    </>
  );
}

/* ───────── 2 · Palabras clave ───────── */
function Keywords({ s }: any) {
  const ideas = [...s.keyword_ideas].sort((a: any, b: any) => b.volume - a.volume);
  const compColor: any = { LOW: '#22c55e', MEDIUM: '#eab308', HIGH: '#ef4444' };
  const intent: Record<string, number> = {}; s.keywords.forEach((k: any) => { const i = k.intent || 'sin dato'; intent[i] = (intent[i] || 0) + 1; });
  const se = s.seasonality;
  const sdata = se ? se.months.map((m: string, i: number) => Object.fromEntries([['name', m], ...Object.entries(se.series).map(([k, v]: any) => [k, v[i]])])) : [];
  const quick = s.keywords.filter((k: any) => k.position >= 4 && k.position <= 20 && k.volume >= 300 && k.intent !== 'navigational');
  const gap = s.gap.filter((g: any) => g.actionable);
  return (
    <>
      <div className="grid g2 mt">
        <Card title="Ideas objetivo por volumen" sub="Color = competencia (verde baja, amarillo media, rojo alta)">
          <Chart h={340}><BarChart data={ideas} layout="vertical" margin={{ left: 120 }}><CartesianGrid horizontal={false} /><XAxis type="number" /><YAxis type="category" dataKey="keyword" width={170} tick={{ fontSize: 11.5 }} /><Tooltip content={<Tip />} />
            <Bar dataKey="volume" name="Búsquedas/mes" radius={[0, 6, 6, 0]} animationDuration={1000}>{ideas.map((k: any, i: number) => <Cell key={i} fill={compColor[k.competition] || ORANGE} />)}</Bar></BarChart></Chart>
        </Card>
        <Card title="Intención de búsqueda" sub="De las palabras por las que ya apareces"><Donut h={340} data={Object.entries(intent).map(([name, value]) => ({ name, value }))} /></Card>
      </div>
      {se && <Card className="mt" title="Estacionalidad" sub={`Búsquedas mensuales en ${s.location} (Google Ads)`}><Chart h={280}><LineChart data={sdata}><CartesianGrid vertical={false} /><XAxis dataKey="name" /><YAxis width={44} /><Tooltip content={<Tip />} /><Legend />
        {Object.keys(se.series).map((k, i) => <Line key={k} type="monotone" dataKey={k} stroke={PALETTE[i]} strokeWidth={3} dot={false} animationDuration={1400} />)}</LineChart></Chart></Card>}
      <Section title="Victorias rápidas" hint="Posiciones 4-20 con volumen ≥ 300: están a un paso del top 3" />
      <Card><DataTable cols={[{ key: 'keyword', label: 'Palabra' }, { key: 'volume', label: 'Volumen', num: true, bar: 5000 }, { key: 'position', label: 'Posición', num: true }, { key: 'intent', label: 'Intención' }, { key: 'url', label: 'URL', sort: false }]} rows={quick} /></Card>
      <Section title="Keyword gap" hint="Donde ganan competidores directos y tú no (solo genéricas)" />
      <Card><DataTable cols={[{ key: 'keyword', label: 'Palabra' }, { key: 'volume', label: 'Volumen', num: true, bar: 40500 }, { key: 'competitor', label: 'Competidor' }, { key: 'competitor_position', label: 'Su posición', num: true }, { key: 'intent', label: 'Intención' }]} rows={gap} /></Card>
      <Section title="Todas las palabras posicionadas" />
      <Card><DataTable search={['keyword', 'url']} pageSize={15} cols={[{ key: 'keyword', label: 'Palabra' }, { key: 'volume', label: 'Volumen', num: true, bar: 50000 }, { key: 'position', label: 'Pos.', num: true, render: (r) => <span style={{ color: r.position <= 3 ? 'var(--green)' : r.position <= 10 ? 'var(--yellow)' : undefined, fontWeight: 600 }}>{r.position}</span> }, { key: 'etv', label: 'Tráfico', num: true, render: (r) => nf(r.etv, 1) }, { key: 'intent', label: 'Intención' }, { key: 'url', label: 'URL', sort: false }]} rows={s.keywords} /></Card>
    </>
  );
}

/* ───────── 3 · Arquitectura ───────── */
function Arquitectura({ s }: any) {
  const pages = s.pages.map((p: any) => ({ ...p, name: p.url.replace('https://' + s.domain, '') || '/' }));
  const sm = s.site?.sitemap || {};
  const bd = Object.entries(sm.breakdown || {}).map(([k, v]) => ({ name: k.replace('-sitemap.xml', '').replace('.xml', ''), value: v as number }));
  return (
    <>
      <div className="grid g3 mt">
        <KPI label="URLs en el sitemap" value={sm.total_urls || 0} /><KPI label="URLs con tráfico" value={pages.length} accent="#22c55e" />
        <KPI label="Cobertura" value={sm.total_urls ? (pages.length / sm.total_urls) * 100 : 0} suffix=" %" accent="#eab308" note="URLs que atraen visitas" />
      </div>
      <div className="grid g2 mt">
        <Card title="¿Quién concentra el tráfico?" sub="Participación por página"><Donut data={pages.map((p: any) => ({ name: p.name.length > 30 ? p.name.slice(0, 30) + '…' : p.name, value: p.etv }))} /></Card>
        <Card title="Estructura del sitio" sub="URLs por tipo de contenido (sitemap)"><Chart><BarChart data={bd}><CartesianGrid vertical={false} /><XAxis dataKey="name" /><YAxis width={30} /><Tooltip content={<Tip />} /><Bar dataKey="value" name="URLs" fill="#60a5fa" radius={[6, 6, 0, 0]} animationDuration={900} /></BarChart></Chart></Card>
      </div>
      <Section title="Páginas con tráfico orgánico" />
      <Card><DataTable cols={[{ key: 'url', label: 'URL' }, { key: 'etv', label: 'Tráfico est.', num: true, bar: 700, render: (r) => nf(r.etv, 1) }, { key: 'keywords', label: 'Palabras', num: true }]} rows={s.pages} /></Card>
    </>
  );
}

/* ───────── 4 · On-page ───────── */
function OnPage({ s }: any) {
  const op = s.onpage || {}, hm = s.site?.home || {};
  const alt = hm.img_total ? (hm.img_without_alt / hm.img_total) * 100 : 0;
  const comp = s.competitors.map((c: any) => ({ name: c.domain, 'Tu tráfico': c.my_etv, 'Tráfico del rival': c.their_etv }));
  return (
    <>
      <div className="grid g2 mt">
        <Card title="Auditoría de la home" sub={op.url}>
          <Check ok={op.h1_count === 1} warn={op.h1_count > 1} label={`${op.h1_count} H1 en la página`} detail={(op.h1 || []).join(' | ')} />
          <Check ok={op.title_length >= 30 && op.title_length <= 60} warn label={`Title de ${op.title_length} caracteres`} detail={op.title} />
          <Check ok={op.description_length >= 70 && op.description_length <= 160} warn label={`Meta descripción de ${op.description_length} caracteres`} />
          <Check ok={op.word_count >= 300} label={`${nf(op.word_count)} palabras`} />
          <Check ok={alt <= 10} warn={alt <= 30} label={`${hm.img_without_alt} de ${hm.img_total} imágenes sin alt (${nf(alt)} %)`} />
          <Check ok={!!op.og_complete} label="Datos para compartir en redes (Open Graph)" />
          <Check ok={!op.low_content_rate} warn label="Relación texto / código" />
        </Card>
        <Card title="Competencia en tus mismas búsquedas" sub="Tráfico estimado en las palabras que comparten"><Chart h={330}><BarChart data={comp} layout="vertical" margin={{ left: 60 }}><CartesianGrid horizontal={false} /><XAxis type="number" /><YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 11.5 }} /><Tooltip content={<Tip />} /><Legend />
          <Bar dataKey="Tu tráfico" fill={ORANGE} radius={[0, 4, 4, 0]} animationDuration={900} /><Bar dataKey="Tráfico del rival" fill="#60a5fa" radius={[0, 4, 4, 0]} animationDuration={900} /></BarChart></Chart></Card>
      </div>
      <Section title="Quién es quién" hint="Directos: compiten por tu cliente. Portales: compiten por la posición." />
      <Card><DataTable cols={[{ key: 'domain', label: 'Dominio' }, { key: 'kind', label: 'Tipo', render: (r) => <span className="chip" style={{ margin: 0 }}>{r.kind}</span> }, { key: 'shared_keywords', label: 'Palabras en común', num: true }, { key: 'avg_position', label: 'Pos. media rival', num: true, render: (r) => nf(r.avg_position, 1) }, { key: 'my_etv', label: 'Tu tráfico', num: true, render: (r) => nf(r.my_etv) }, { key: 'their_etv', label: 'Su tráfico', num: true, render: (r) => nf(r.their_etv) }, { key: 'w', label: 'Quién gana', sort: false, render: (r) => r.my_etv >= r.their_etv ? <Badge sev="bien" /> : <span className="badge s-importante">Rival</span> }]} rows={s.competitors} /></Card>
    </>
  );
}

/* ───────── 5 · Técnico ───────── */
function Tecnico({ s }: any) {
  const lh = s.lighthouse || {}, hm = s.site?.home || {}, op = s.onpage || {};
  const cwv = [
    { l: 'LCP · contenido principal', v: lh.lcp_ms / 1000, max: 2.5, bad: 4, u: ' s', d: 1 }, { l: 'FCP · primer contenido', v: lh.fcp_ms / 1000, max: 1.8, bad: 3, u: ' s', d: 1 },
    { l: 'CLS · estabilidad visual', v: lh.cls, max: 0.1, bad: 0.25, u: '', d: 3 }, { l: 'TBT · bloqueo', v: lh.tbt_ms, max: 200, bad: 600, u: ' ms', d: 0 },
    { l: 'Respuesta del servidor', v: lh.ttfb_ms, max: 600, bad: 1800, u: ' ms', d: 0 }, { l: 'Tiempo interactivo', v: lh.tti_ms / 1000, max: 3.8, bad: 7.3, u: ' s', d: 1 },
    { l: 'Redirecciones', v: lh.redirects_ms / 1000, max: 0.5, bad: 1.5, u: ' s', d: 1 }, { l: 'Peso de la página', v: lh.total_bytes / 1e6, max: 3, bad: 6, u: ' MB', d: 1 },
  ];
  const expect = ['Organization', 'LocalBusiness', 'Product', 'BreadcrumbList', 'FAQPage'];
  const have = new Set([...(hm.schema_types || [])]);
  const cats: Record<string, string[]> = {}; (s.technologies || []).forEach((t: any) => { (cats[t.category] ||= []).push(t.name); });
  return (
    <>
      <div className="grid g4 mt">
        {[['Rendimiento', lh.performance], ['Accesibilidad', lh.accessibility], ['Buenas prácticas', lh.best_practices], ['SEO', lh.seo]].map(([l, v]: any) => (
          <Card key={l} className="gauge-box"><Gauge value={v} size={140} stroke={12} /><div style={{ marginTop: 8, fontWeight: 600 }}>{l}</div><div style={{ fontSize: 12, color: 'var(--muted)' }}>Lighthouse · {lh.device === 'desktop' ? 'escritorio' : 'móvil'}</div></Card>
        ))}
      </div>
      <div className="grid g2 mt">
        <Card title="Core Web Vitals y carga" sub="Verde = dentro de la meta · amarillo = mejorable · rojo = lento">
          {cwv.map((m) => {
            const col = m.v <= m.max ? '#22c55e' : m.v <= m.bad ? '#eab308' : '#ef4444';
            return (
              <div key={m.l} style={{ padding: '7px 0', borderTop: '1px solid var(--line)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13.5 }}><span>{m.l}</span><b style={{ color: col }}>{nf(m.v, m.d)}{m.u} <span style={{ color: 'var(--muted)', fontWeight: 400 }}>(meta ≤ {m.max}{m.u})</span></b></div>
                <div className="pbar" style={{ marginTop: 5, height: 6 }}><i style={{ width: `${Math.min(100, (m.v / m.bad) * 100)}%`, background: col }} /></div>
              </div>);
          })}
        </Card>
        <div className="grid" style={{ gap: 16, alignContent: 'start' }}>
          <Card title="Schema (JSON-LD) en la home" sub="Lo que declaras y lo que falta para resultados enriquecidos y las IAs">
            {expect.map((t) => <span key={t} className={`chip ${have.has(t) ? 'on' : ''}`} style={{ opacity: have.has(t) ? 1 : 0.6 }}>{have.has(t) ? '✓' : '✕'} {t}</span>)}
            <div className="sub" style={{ marginTop: 6 }}>Solo se revisó la home.</div>
          </Card>
          <Card title="Chequeos técnicos">
            <Check ok={(s.site?.redirects?.http?.[0]) === 301} label="Redirección http → https" />
            <Check ok={!!hm.viewport} label="Viewport móvil" /><Check ok={!!hm.lang} label={`Idioma declarado (${hm.lang})`} />
            <Check ok={!op.html_errors} warn label={`${op.html_errors || 0} errores de HTML`} />
            <Check ok={!(op.duplicate_meta || []).length} warn label="Sin metas duplicadas" detail={(op.duplicate_meta || []).join(', ')} />
            <Check ok={(op.scripts || 0) <= 30} warn label={`${op.scripts} scripts`} />
          </Card>
        </div>
      </div>
      <Section title="Tecnologías del sitio" hint="Detectadas con DataForSEO y revisión del HTML" />
      <Card>{Object.entries(cats).map(([c, names]) => <div key={c} style={{ display: 'grid', gridTemplateColumns: '170px 1fr', padding: '6px 0', borderTop: '1px solid var(--line)' }}><span style={{ color: 'var(--muted)', fontSize: 12.5 }}>{c}</span><div>{names.map((n) => <span key={n} className="chip on">{n}</span>)}</div></div>)}</Card>
    </>
  );
}

/* ───────── 6 · Local ───────── */
function Local({ s }: any) {
  const lc = s.local, pack = lc.pack;
  return (
    <>
      <div className="grid g2 mt">
        <Card title={`Mapa de Google: «${lc.query}»`} sub="Quién aparece en el pack local">
          <Chart h={240}><BarChart data={pack}><CartesianGrid vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 11 }} /><YAxis width={40} /><Tooltip content={<Tip />} /><Bar dataKey="reviews" name="Reseñas" fill="#60a5fa" radius={[6, 6, 0, 0]} animationDuration={900} /></BarChart></Chart>
          <div style={{ marginTop: 12 }}>{lc.me_in_pack ? <Badge sev="bien" /> : <div className="callout">Tu negocio <b>no aparece</b> en el mapa para esta búsqueda.</div>}</div>
        </Card>
        <Card title="Competidores del mapa">
          <DataTable cols={[{ key: 'name', label: 'Negocio' }, { key: 'rating', label: 'Rating', num: true, render: (r) => `★ ${r.rating}` }, { key: 'reviews', label: 'Reseñas', num: true, bar: 1000 }, { key: 'address', label: 'Dirección' }]} rows={pack} />
        </Card>
      </div>
      <Section title="Presencia en otras plataformas" />
      <div className="grid g4">{lc.platforms.map((p: any) => <Card key={p.name} title={p.name}><div style={{ fontSize: 13.5, color: 'var(--muted)' }}>{p.status}</div></Card>)}</div>
    </>
  );
}

/* ───────── 7 · GEO ───────── */
function Geo({ s }: any) {
  const ai = s.ai, ch = ai.chatgpt || {}, blocks = ch.blocks || [];
  const cov = blocks.filter((b: any) => b.mentions_me).length;
  const src = (ai.sources || []).map((x: any) => ({ name: x.domain.replace('www.', ''), value: x.mentions }));
  return (
    <>
      <div className="grid g3 mt">
        <KPI label="Menciones en Google AI" value={ai.google_mentions} accent="#a78bfa" /><KPI label="Volumen IA asociado" value={ai.ai_search_volume} accent="#60a5fa" />
        <KPI label="Cobertura en ChatGPT" value={blocks.length ? (cov / blocks.length) * 100 : 0} suffix=" %" note={`${cov} de ${blocks.length} preguntas te mencionan`} accent={cov === blocks.length ? '#22c55e' : '#eab308'} />
      </div>
      <Section title="¿Qué responde ChatGPT?" hint={ch.model} />
      <Card><div style={{ fontSize: 13.5, color: 'var(--muted)', marginBottom: 12 }}>Pregunta: «{ch.prompt}»</div>
        <div className="grid g2">{blocks.map((b: any, i: number) => (
          <div key={i} className="fitem" style={{ ['--c' as any]: b.mentions_me ? '#22c55e' : '#f59e0b' }}>
            <div className="t">{b.topic}</div>
            <div style={{ margin: '6px 0' }}>{b.mentions_me ? <span className="badge s-bien">✓ Te menciona</span> : <span className="badge s-importante">✕ No te menciona</span>}</div>
            <div className="e"><b style={{ color: 'var(--text)' }}>Recomienda:</b> {b.recommended}</div>
            {b.cited && <div className="e">Fuente citada: {b.cited}</div>}
          </div>))}</div>
        <div style={{ marginTop: 14 }}><div className="sub">Fuentes que la IA cita en la respuesta</div>{(ch.cited_domains || []).map((d: string) => <span key={d} className="chip">{d}</span>)}</div>
      </Card>
      <Card className="mt" title="Fuentes citadas junto a tu dominio en Google AI" sub="Menciones"><Chart h={300}><BarChart data={src} layout="vertical" margin={{ left: 60 }}><CartesianGrid horizontal={false} /><XAxis type="number" /><YAxis type="category" dataKey="name" width={140} /><Tooltip content={<Tip />} /><Bar dataKey="value" name="Menciones" fill="#a78bfa" radius={[0, 6, 6, 0]} animationDuration={900} /></BarChart></Chart></Card>
    </>
  );
}

/* ───────── 8 · Autoridad ───────── */
function Autoridad({ s }: any) {
  const b = s.backlinks, sm = b.summary;
  const kinds: Record<string, number> = {}; b.anchors.forEach((a: any) => { kinds[a.kind] = (kinds[a.kind] || 0) + a.backlinks; });
  const tot = Object.values(kinds).reduce((a, c) => a + c, 0), spam = kinds.spam || 0;
  return (
    <>
      <div className="grid g4 mt">
        <KPI label="Rank del dominio" value={sm.rank} /><KPI label="Backlinks" value={sm.backlinks} accent="#60a5fa" /><KPI label="Dominios que enlazan" value={sm.referring_domains} accent="#60a5fa" />
        <KPI label="Enlaces spam" value={tot ? (spam / tot) * 100 : 0} suffix=" %" accent="#ef4444" note={`Spam score del perfil ${sm.spam_score}/100 · propio ${sm.target_spam_score}`} />
      </div>
      <div className="grid g2 mt">
        <Card title="Backlinks nuevos y perdidos" sub="Por mes — el pico final es la oleada de spam"><Chart><BarChart data={b.timeseries.map((t: any) => ({ name: t.month, Nuevos: t.new, Perdidos: t.lost }))}><CartesianGrid vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 11 }} /><YAxis width={36} /><Tooltip content={<Tip />} /><Legend />
          <Bar dataKey="Nuevos" fill="#22c55e" radius={[4, 4, 0, 0]} animationDuration={1000} /><Bar dataKey="Perdidos" fill="#ef4444" radius={[4, 4, 0, 0]} animationDuration={1000} /></BarChart></Chart></Card>
        <Card title="Tipo de enlaces según su anchor" sub="Cuántos backlinks hay de cada tipo"><Donut data={Object.entries(kinds).map(([name, value]) => ({ name, value }))} /></Card>
      </div>
      <Section title="Anchors más usados" />
      <Card><DataTable cols={[{ key: 'anchor', label: 'Anchor' }, { key: 'backlinks', label: 'Backlinks', num: true, bar: 180 }, { key: 'domains', label: 'Dominios', num: true }, { key: 'spam_score', label: 'Spam', num: true }, { key: 'kind', label: 'Tipo', render: (r) => <span className={`badge ${r.kind === 'spam' ? 's-urgente' : 's-bien'}`}>{r.kind}</span> }]} rows={b.anchors} /></Card>
      <div className="grid g2 mt">
        <Card title="Dónde pedir una mención" sub="Guías y medios que ya aparecen en tu búsqueda principal">{(b.link_targets || []).map((t: string) => <span key={t} className="chip on">{t}</span>)}<p className="sub" style={{ marginTop: 10 }}>{b.link_gap_note}</p></Card>
        <Card title="Dominios con autoridad que enlazan"><DataTable cols={[{ key: 'domain', label: 'Dominio' }, { key: 'rank', label: 'Rank', num: true }, { key: 'backlinks', label: 'Enlaces', num: true }, { key: 'spam_score', label: 'Spam', num: true }]} rows={b.ref_domains} /></Card>
      </div>
    </>
  );
}

export default function Pillars({ data, pillar }: { data: any; pillar: any }) {
  const s = data.snapshot;
  const map: any = { fundamentos: Fundamentos, keywords: Keywords, arquitectura: Arquitectura, onpage: OnPage, tecnico: Tecnico, local: Local, geo: Geo, autoridad: Autoridad };
  const View = map[pillar.id];
  return <><Header data={data} pillar={pillar} />{View && <View s={s} />}</>;
}
