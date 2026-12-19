import { useEffect, useRef, useState, type ReactNode } from 'react';

export const SEV: Record<string, { label: string; color: string; cls: string }> = {
  urgente: { label: 'Urgente', color: '#ef4444', cls: 's-urgente' },
  importante: { label: 'Importante', color: '#f59e0b', cls: 's-importante' },
  mejora: { label: 'Mejora', color: '#eab308', cls: 's-mejora' },
  bien: { label: 'Va bien', color: '#22c55e', cls: 's-bien' },
};
export const ORANGE = '#e8622a';
export const PALETTE = ['#e8622a', '#60a5fa', '#22c55e', '#eab308', '#a78bfa', '#f472b6', '#2dd4bf', '#94a3b8'];

export const nf = (n: any, d = 0) => (n === null || n === undefined || isNaN(n) ? '—' : Number(n).toLocaleString('es-PE', { maximumFractionDigits: d, minimumFractionDigits: d }));
export const scoreColor = (s: number) => (s >= 80 ? '#22c55e' : s >= 60 ? '#eab308' : s >= 40 ? '#f59e0b' : '#ef4444');
export const scoreLabel = (s: number) => (s >= 80 ? 'Buena' : s >= 60 ? 'Regular' : s >= 40 ? 'Débil' : 'Crítica');

export function useCountUp(target: number, ms = 1000) {
  const [v, setV] = useState(0);
  useEffect(() => {
    if (typeof target !== 'number' || isNaN(target)) return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) { setV(target); return; }
    let raf = 0; const t0 = performance.now();
    const tick = (t: number) => {
      const p = Math.max(0, Math.min(1, (t - t0) / ms)); // el primer cuadro de rAF puede ser anterior a t0
      setV(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, ms]);
  return v;
}

export function CountUp({ value, d = 0, suffix = '' }: { value: number; d?: number; suffix?: string }) {
  const v = useCountUp(value);
  return <>{nf(v, d)}{suffix}</>;
}

export function KPI({ label, value, d = 0, suffix = '', note, accent }: { label: string; value: number; d?: number; suffix?: string; note?: ReactNode; accent?: string }) {
  return (
    <div className="kpi" style={{ ['--accent' as any]: accent || ORANGE }}>
      <div className="l">{label}</div>
      <div className="v"><CountUp value={value} d={d} suffix={suffix} /></div>
      {note && <div className="n">{note}</div>}
    </div>
  );
}

export function Badge({ sev, pulse }: { sev: string; pulse?: boolean }) {
  const s = SEV[sev];
  return <span className={`badge ${s.cls} ${pulse && sev === 'urgente' ? 'pulse' : ''}`}>● {s.label}</span>;
}

/** Anillo animado 0-100 */
export function Gauge({ value, size = 180, label, stroke = 14 }: { value: number; size?: number; label?: string; stroke?: number }) {
  const [on, setOn] = useState(false);
  useEffect(() => { const t = setTimeout(() => setOn(true), 80); return () => clearTimeout(t); }, []);
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, col = scoreColor(value);
  const shown = useCountUp(value, 1100);
  return (
    <div style={{ position: 'relative', width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#26262a" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={col} strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={on ? c * (1 - value / 100) : c} style={{ transition: 'stroke-dashoffset 1.2s cubic-bezier(.2,.8,.2,1)' }} />
      </svg>
      <div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ fontSize: size * 0.27, fontWeight: 800, lineHeight: 1, color: col, fontVariantNumeric: 'tabular-nums' }}>{Math.round(shown)}</div>
        {label && <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 4 }}>{label}</div>}
      </div>
    </div>
  );
}

export function Card({ title, sub, children, className = '', right }: { title?: string; sub?: string; children: ReactNode; className?: string; right?: ReactNode }) {
  return (
    <div className={`card ${className}`}>
      {(title || right) && (
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, alignItems: 'start' }}>
          <div>{title && <h3>{title}</h3>}{sub && <div className="sub">{sub}</div>}</div>{right}
        </div>
      )}
      {children}
    </div>
  );
}

export function Section({ title, hint }: { title: string; hint?: string }) {
  return <div className="sec-title"><h2>{title}</h2>{hint && <span>{hint}</span>}</div>;
}

export function Tip({ active, payload, label, unit = '' }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="tip">
      <b>{label ?? payload[0].payload?.name}</b>
      {payload.map((p: any, i: number) => (
        <div key={i}><span style={{ color: p.color || p.fill }}>●</span> {p.name}: {nf(p.value, p.value % 1 ? 1 : 0)}{unit}</div>
      ))}
    </div>
  );
}

export type Col = { key: string; label: string; num?: boolean; render?: (row: any) => ReactNode; bar?: number; sort?: boolean };

export function DataTable({ cols, rows, search, pageSize = 12, empty = 'Sin datos' }: { cols: Col[]; rows: any[]; search?: string[]; pageSize?: number; empty?: string }) {
  const [q, setQ] = useState('');
  const [sort, setSort] = useState<{ k: string; dir: number } | null>(null);
  const [page, setPage] = useState(0);
  let list = rows;
  if (q && search) list = list.filter((r) => search.some((k) => String(r[k] ?? '').toLowerCase().includes(q.toLowerCase())));
  if (sort) list = [...list].sort((a, b) => ((a[sort.k] ?? -Infinity) > (b[sort.k] ?? -Infinity) ? 1 : -1) * sort.dir);
  const pages = Math.max(1, Math.ceil(list.length / pageSize));
  const cur = Math.min(page, pages - 1);
  const view = list.slice(cur * pageSize, cur * pageSize + pageSize);
  return (
    <div>
      {search && <div className="no-print" style={{ marginBottom: 10 }}><input type="search" placeholder="Buscar…" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} style={{ width: 240 }} /></div>}
      <div className="tbl-wrap">
        <table>
          <thead><tr>{cols.map((c) => (
            <th key={c.key} className={`${c.num ? 'num' : ''} ${c.sort !== false ? 'sortable' : ''}`} onClick={() => c.sort !== false && setSort(sort?.k === c.key ? { k: c.key, dir: -sort.dir } : { k: c.key, dir: -1 })}>
              {c.label}{sort?.k === c.key ? (sort.dir > 0 ? ' ▲' : ' ▼') : ''}
            </th>))}</tr></thead>
          <tbody>
            {view.map((r, i) => (
              <tr key={i}>{cols.map((c) => (
                <td key={c.key} className={c.num ? 'num' : ''}>
                  {c.bar ? <div className="bar-cell" style={{ justifyContent: c.num ? 'flex-end' : 'flex-start' }}><span>{c.render ? c.render(r) : nf(r[c.key])}</span><i style={{ width: Math.max(2, ((r[c.key] || 0) / c.bar) * 60) }} /></div> : c.render ? c.render(r) : (r[c.key] ?? '—')}
                </td>))}</tr>))}
            {!view.length && <tr><td colSpan={cols.length} style={{ color: 'var(--muted)' }}>{empty}</td></tr>}
          </tbody>
        </table>
      </div>
      {pages > 1 && (
        <div className="no-print" style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 10, fontSize: 12.5, color: 'var(--muted)' }}>
          <button className="btn" disabled={cur === 0} onClick={() => setPage(cur - 1)}>←</button>
          <span>{cur + 1} / {pages} · {list.length} filas</span>
          <button className="btn" disabled={cur >= pages - 1} onClick={() => setPage(cur + 1)}>→</button>
        </div>
      )}
    </div>
  );
}

export function FindingList({ items, limit }: { items: any[]; limit?: number }) {
  const list = limit ? items.slice(0, limit) : items;
  return (
    <div className="flist">
      {list.map((f) => (
        <div key={f.key} className="fitem" style={{ ['--c' as any]: SEV[f.severity].color }}>
          <div className="t">{f.title}</div>
          {f.evidence && <div className="e">{f.evidence}</div>}
          <div className="meta"><Badge sev={f.severity} />{f.severity !== 'bien' && <span className="chip">{f.owner}</span>}<span className="chip">{f.topic}</span></div>
        </div>
      ))}
      {!list.length && <div style={{ color: 'var(--muted)', fontSize: 13 }}>Nada por mostrar.</div>}
    </div>
  );
}
