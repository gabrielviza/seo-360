import { useMemo, useState } from 'react';
import { Card, DataTable, KPI, Section, nf } from './ui';

const PRI: Record<string, string> = { Alta: 's-urgente', Media: 's-importante', Baja: 's-mejora' };
const len = (s: string, max: number) => <span style={{ color: (s || '').length > max ? '#ef4444' : 'var(--muted)', fontSize: 12 }}>{(s || '').length} car.</span>;

export default function MetaPlan({ data }: { data: any }) {
  const mp = data.snapshot.onpage?.meta_plan || { rows: [] };
  const dom = data.snapshot.domain;
  const kinds = useMemo(() => ['Todos', ...Array.from(new Set<string>(mp.rows.map((r: any) => r.kind)))], [mp.rows]);
  const [kind, setKind] = useState('Todos');
  const [copied, setCopied] = useState('');
  const order: Record<string, number> = { Alta: 0, Media: 1, Baja: 2 };
  const rows = mp.rows.filter((r: any) => kind === 'Todos' || r.kind === kind).sort((a: any, b: any) => order[a.priority] - order[b.priority]);
  const copy = async (id: string, text: string) => { try { await navigator.clipboard.writeText(text); setCopied(id); setTimeout(() => setCopied(''), 1200); } catch {} };
  const Copy = ({ id, text }: { id: string; text: string }) => <button className="btn no-print" style={{ padding: '2px 8px', fontSize: 11.5, marginLeft: 6 }} onClick={() => copy(id, text)}>{copied === id ? 'Copiado' : 'Copiar'}</button>;
  const csv = () => {
    const head = ['Prioridad', 'Tipo', 'URL', 'Palabra clave objetivo', 'Búsquedas/mes', 'Título actual', 'Título SEO propuesto', 'Meta descripción propuesta', 'Notas'];
    const body = [head].concat(rows.map((r: any) => [r.priority, r.kind, r.url, r.kw, r.vol ?? 'sin dato', r.title_now, r.title, r.desc, r.notes]))
      .map((r) => r.map((c: any) => `"${String(c ?? '').replace(/"/g, '""')}"`).join(',')).join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob(['﻿' + body], { type: 'text/csv;charset=utf-8' }));
    a.download = `titulos-metas-${dom}.csv`; a.click();
  };
  return (
    <>
      <Section title="Títulos, meta descripciones y palabra clave objetivo" hint={`Una palabra clave por URL · texto listo para copiar en ${mp.tool || 'el plugin SEO'}`} />
      <div className="grid g4 mt">
        <KPI label="URLs del sitemap" value={mp.rows.length} />
        <KPI label="Título actual de más de 60 caracteres" value={mp.rows.filter((r: any) => (r.title_now || '').length > 60).length} accent="#ef4444" />
        <KPI label="Sin meta descripción útil" value={mp.rows.filter((r: any) => (r.desc_now || '').length < 70).length} accent="#f59e0b" />
        <KPI label="Páginas sin H1" value={mp.rows.filter((r: any) => r.h1_ok === false).length} accent="#f59e0b" />
      </div>
      <Card className="mt" title="Cómo usarlo">
        <ul style={{ margin: 0, paddingLeft: 18, lineHeight: 1.6, fontSize: 13.5 }}>{(mp.how || []).map((h: string, i: number) => <li key={i}>{h}</li>)}</ul>
      </Card>
      <Card className="mt" title="Propuesta por URL" right={
        <div className="no-print" style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {kinds.map((k) => <button key={k} className={`btn ${kind === k ? 'primary' : ''}`} onClick={() => setKind(k)}>{k}</button>)}
          {!import.meta.env.PUBLIC_SHARE && <button className="btn" onClick={csv}>Descargar CSV</button>}
        </div>}>
        <DataTable pageSize={10} search={['url', 'kw', 'title', 'title_now']} rows={rows} cols={[
          { key: 'priority', label: 'Prioridad', render: (r) => <span className={`badge ${PRI[r.priority]}`}>{r.priority}</span> },
          { key: 'url', label: 'Página', sort: false, render: (r) => <div style={{ minWidth: 150, maxWidth: 220 }}><span className="chip" style={{ margin: 0 }}>{r.kind}</span><div style={{ fontSize: 12, wordBreak: 'break-word', marginTop: 4 }}><a href={r.url} target="_blank" rel="noreferrer">{r.url.replace(`https://${dom}`, '') || '/'}</a></div></div> },
          { key: 'kw', label: 'Palabra clave', render: (r) => <div style={{ minWidth: 130 }}><b>{r.kw}</b><div style={{ fontSize: 12, color: 'var(--muted)' }}>{r.vol ? `${nf(r.vol)} búsquedas/mes` : 'sin dato de volumen'}</div>{r.related && <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 3 }}>{r.related}</div>}</div> },
          { key: 'title', label: 'Título', sort: false, render: (r) => <div style={{ minWidth: 240 }}><div style={{ fontSize: 12, color: 'var(--muted)', textDecoration: 'line-through' }}>{r.title_now || '(vacío)'}</div><div style={{ marginTop: 4 }}><b>{r.title}</b></div>{len(r.title, 60)}<Copy id={r.url + 't'} text={r.title} /></div> },
          { key: 'desc', label: 'Meta descripción propuesta', sort: false, render: (r) => <div style={{ minWidth: 260 }}>{r.desc}<div>{len(r.desc, 160)}<Copy id={r.url + 'd'} text={r.desc} /></div></div> },
          { key: 'notes', label: 'Problema actual y notas', sort: false, render: (r) => <div style={{ minWidth: 200, fontSize: 12.5, color: 'var(--muted)' }}>{r.notes}</div> },
        ]} />
      </Card>
      {mp.global?.length > 0 && <>
        <Section title={`Ajustes globales en ${mp.tool || 'el plugin SEO'}`} hint="Se hacen una vez y corrigen muchas páginas a la vez" />
        <div className="grid g2 mt">{mp.global.map((g: any, i: number) => (
          <Card key={i} title={g.where}><div style={{ fontSize: 13.5 }}>{g.what}</div><div style={{ fontSize: 12.5, color: 'var(--muted)', marginTop: 8 }}>Por qué: {g.why}</div></Card>))}</div>
      </>}
    </>
  );
}
