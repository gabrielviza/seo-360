import { useEffect, useMemo, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Badge, Card, ORANGE, PALETTE, SEV, Tip } from './ui';

const STATUS = ['abierto', 'en curso', 'hecho'];
const PLATFORMS: Record<string, string> = { wordpress: 'WordPress', shopify: 'Shopify', astro: 'Astro', otro: 'Otra plataforma' };

export default function Tasks({ data }: { data: any }) {
  const dom = data.snapshot.domain;
  const all = data.findings.filter((f: any) => f.severity !== 'bien');
  const [owner, setOwner] = useState('Todos');
  const [sev, setSev] = useState('Todas');
  const [pillar, setPillar] = useState('Todos');
  const [q, setQ] = useState('');
  const [hideDone, setHideDone] = useState(false);
  const [plat, setPlat] = useState(data.platform);
  const [status, setStatus] = useState<Record<string, string>>({});
  const [copied, setCopied] = useState('');

  useEffect(() => { try { setStatus(JSON.parse(localStorage.getItem(`seo360:${dom}`) || '{}')); } catch {} }, [dom]);
  const setSt = (k: string, v: string) => { const n = { ...status, [k]: v }; setStatus(n); try { localStorage.setItem(`seo360:${dom}`, JSON.stringify(n)); } catch {} };
  const st = (f: any) => status[f.key] || (f.status === 'hecho' || f.status === 'en curso' ? f.status : 'abierto');

  const owners = useMemo(() => ['Todos', ...Array.from(new Set<string>(all.map((f: any) => f.owner)))], [all]);
  const list = all.filter((f: any) =>
    (owner === 'Todos' || f.owner === owner) && (sev === 'Todas' || f.severity === sev) && (pillar === 'Todos' || f.pillar === pillar) &&
    (!hideDone || st(f) !== 'hecho') && (!q || (f.title + f.evidence + f.fix).toLowerCase().includes(q.toLowerCase())));
  const byOwner = owners.slice(1).map((o) => ({ name: o, n: all.filter((f: any) => f.owner === o).length }));
  const done = all.filter((f: any) => st(f) === 'hecho').length;

  const md = (f: any) => `### ${f.title}\n- **Prioridad:** ${SEV[f.severity].label} · **Responsable:** ${f.owner} · **Esfuerzo:** ${f.effort} · **Impacto:** ${f.impact}\n- **Qué pasa:** ${f.evidence}\n- **Por qué importa:** ${f.why}\n- **Cómo corregirlo:** ${f.fix}\n${f.platform_fix?.[plat] ? `- **En ${PLATFORMS[plat]}:** ${f.platform_fix[plat]}\n` : ''}- **Dominio:** ${dom}`;
  const copy = async (f: any) => { try { await navigator.clipboard.writeText(md(f)); setCopied(f.key); setTimeout(() => setCopied(''), 1500); } catch {} };
  const csv = () => {
    const rows = [['Prioridad', 'Bloque', 'Tarea', 'Evidencia', 'Cómo corregirlo', `En ${PLATFORMS[plat]}`, 'Responsable', 'Esfuerzo', 'Impacto', 'Estado']].concat(
      list.map((f: any) => [SEV[f.severity].label, f.pillar, f.title, f.evidence, f.fix, f.platform_fix?.[plat] || '', f.owner, f.effort, f.impact, st(f)]));
    const body = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob(['﻿' + body], { type: 'text/csv;charset=utf-8' }));
    a.download = `tareas-seo-${dom}.csv`; a.click();
  };

  return (
    <>
      <div className="grid g-21">
        <Card title="Plan de tareas para el equipo" sub="Pensado para diseño, desarrollo y contenido: cada tarea dice qué pasa, por qué importa, cómo corregirla y en qué plataforma.">
          <div style={{ display: 'flex', gap: 14, alignItems: 'center', flexWrap: 'wrap' }}>
            <div className="pbar" style={{ flex: 1, minWidth: 180 }}><i style={{ width: `${(done / all.length) * 100}%`, background: '#22c55e' }} /></div>
            <b>{done} de {all.length} hechas</b>
          </div>
          <div className="no-print" style={{ fontSize: 12, color: 'var(--muted)', marginTop: 8 }}>El estado se guarda en este navegador. Para guardarlo en la base de datos usa <code>python -m seo360 mark {dom} &lt;clave&gt; hecho</code>.</div>
        </Card>
        <Card title="Tareas por responsable">
          <div style={{ height: 150 }}>
            <ResponsiveContainer><BarChart data={byOwner} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid horizontal={false} /><XAxis type="number" hide /><YAxis type="category" dataKey="name" width={120} />
              <Tooltip content={<Tip />} /><Bar dataKey="n" name="Tareas" radius={[0, 6, 6, 0]} animationDuration={900}>{byOwner.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Bar>
            </BarChart></ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="no-print mt" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
        <input type="search" placeholder="Buscar tarea…" value={q} onChange={(e) => setQ(e.target.value)} style={{ width: 220 }} />
        <select value={owner} onChange={(e) => setOwner(e.target.value)}>{owners.map((o) => <option key={o}>{o}</option>)}</select>
        <select value={sev} onChange={(e) => setSev(e.target.value)}><option>Todas</option>{['urgente', 'importante', 'mejora'].map((s) => <option key={s} value={s}>{SEV[s].label}</option>)}</select>
        <select value={pillar} onChange={(e) => setPillar(e.target.value)}><option value="Todos">Todos los bloques</option>{data.pillars.map((p: any) => <option key={p.id} value={p.id}>{p.n}. {p.short}</option>)}</select>
        <select value={plat} onChange={(e) => setPlat(e.target.value)} title="Instrucciones por plataforma">{Object.entries(PLATFORMS).map(([k, v]) => <option key={k} value={k}>Cómo en {v}</option>)}</select>
        <label style={{ fontSize: 13, color: 'var(--muted)' }}><input type="checkbox" checked={hideDone} onChange={(e) => setHideDone(e.target.checked)} /> Ocultar hechas</label>
        {!import.meta.env.PUBLIC_SHARE && <button className="btn" style={{ marginLeft: 'auto' }} onClick={csv}>Descargar CSV</button>}
      </div>

      <div className="flist mt">
        {list.map((f: any) => (
          <details key={f.key} className="task" style={{ ['--c' as any]: SEV[f.severity].color, opacity: st(f) === 'hecho' ? 0.55 : 1 }}>
            <summary>
              <Badge sev={f.severity} />
              <div><div style={{ fontWeight: 600 }}>{f.title}</div><div style={{ color: 'var(--muted)', fontSize: 12.5, marginTop: 2 }}>{data.pillars.find((p: any) => p.id === f.pillar)?.short} · {f.owner} · Esfuerzo {f.effort} · Impacto {f.impact}</div></div>
              <select className="no-print" value={st(f)} onClick={(e) => e.stopPropagation()} onChange={(e) => setSt(f.key, e.target.value)}>{STATUS.map((s) => <option key={s}>{s}</option>)}</select>
            </summary>
            <div className="body">
              <div><div className="lbl">Qué pasa</div>{f.evidence}</div>
              {f.why && <div><div className="lbl">Por qué importa</div>{f.why}</div>}
              <div><div className="lbl">Cómo corregirlo</div>{f.fix}</div>
              {f.platform_fix?.[plat] && <div><div className="lbl">En {PLATFORMS[plat]}</div><div className="code">{f.platform_fix[plat]}</div></div>}
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="chip">Lección: {f.lesson}</span><span className="chip">clave: {f.key}</span>
                <button className="btn no-print" style={{ marginLeft: 'auto' }} onClick={() => copy(f)}>{copied === f.key ? '¡Copiado!' : 'Copiar como ticket'}</button>
              </div>
            </div>
          </details>
        ))}
        {!list.length && <Card><span style={{ color: 'var(--muted)' }}>No hay tareas con esos filtros.</span></Card>}
      </div>
    </>
  );
}
