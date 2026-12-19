import { useCallback, useEffect, useState } from 'react';
import { scoreColor } from './ui';
import Executive from './Executive';
import Tasks from './Tasks';
import Pillars from './Pillars';
import History from './History';
import MetaPlan from './MetaPlan';

const hashTab = () => (typeof location !== 'undefined' && location.hash.slice(1)) || 'resumen';

export default function Dashboard() {
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string>('');
  const [tab, setTab] = useState(hashTab());
  const [live, setLive] = useState(false);
  const [stamp, setStamp] = useState<Date | null>(null);

  const load = useCallback(async () => {
    const dom = new URLSearchParams(location.search).get('d');
    const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
    const file = dom ? `${base}data/${dom}.json` : `${base}data/report.json`;
    try {
      const r = await fetch(`${file}?t=${Date.now()}`);
      if (!r.ok) throw new Error(`${r.status}`);
      setData(await r.json());
      setStamp(new Date());
      setErr('');
    } catch (e: any) {
      setErr(`No se pudo cargar ${file} (${e.message}). Genera los datos con: python -m seo360 web <dominio>`);
    }
  }, []);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { const h = () => setTab(hashTab()); window.addEventListener('hashchange', h); return () => window.removeEventListener('hashchange', h); }, []);
  useEffect(() => { if (!live) return; const t = setInterval(load, 60_000); return () => clearInterval(t); }, [live, load]);
  useEffect(() => { window.scrollTo({ top: 0 }); }, [tab]);

  if (err) return <div className="wrap" style={{ padding: '80px 0' }}><div className="callout">{err}</div></div>;
  if (!data) return <div className="wrap" style={{ padding: '80px 0', color: 'var(--muted)' }}>Cargando reporte…</div>;

  const snap = data.snapshot;
  const tabs = [
    { id: 'resumen', label: 'Resumen gerencial' },
    { id: 'tareas', label: 'Plan de tareas', badge: data.findings.filter((f: any) => f.severity !== 'bien').length },
    ...(snap.onpage?.meta_plan?.rows?.length ? [{ id: 'metas', label: 'Títulos y metas', badge: snap.onpage.meta_plan.rows.length }] : []),
    ...data.pillars.map((p: any) => ({ id: p.id, label: `${p.n}. ${p.short}`, score: p.score })),
    { id: 'historial', label: 'Historial' },
  ];
  const go = (id: string) => { location.hash = id; };
  const pillar = data.pillars.find((p: any) => p.id === tab);

  return (
    <>
      <header className="top">
        <div className="wrap">
          <div className="top-row">
            <div className="brand">
              <img src={`${import.meta.env.BASE_URL.replace(/\/?$/, '/')}logo.png`} alt="Ecosistema Digital 360" />
              <div className="dom"><b>{snap.business_name || snap.domain}</b>{snap.domain} · corrida {snap.run_date}</div>
            </div>
            <div className="top-actions">
              <label className="no-print" style={{ fontSize: 12.5, color: 'var(--muted)', display: 'flex', gap: 6, alignItems: 'center' }}>
                <input type="checkbox" checked={live} onChange={(e) => setLive(e.target.checked)} /> En vivo
              </label>
              <button className="btn" onClick={load} title={stamp ? `Actualizado ${stamp.toLocaleTimeString()}` : ''}>↻ Actualizar</button>
              {!import.meta.env.PUBLIC_SHARE && <button className="btn primary" onClick={() => window.print()}>Imprimir / PDF</button>}
            </div>
          </div>
          <nav className="tabs">
            {tabs.map((t: any) => (
              <button key={t.id} className={`tab ${tab === t.id ? 'on' : ''}`} onClick={() => go(t.id)}>
                {t.score !== undefined && <span className="dot" style={{ background: scoreColor(t.score) }} />}
                {t.label}{t.badge ? <span className="chip" style={{ margin: 0 }}>{t.badge}</span> : null}
              </button>
            ))}
          </nav>
        </div>
      </header>
      <main className="wrap">
        <div className="view" key={tab}>
          {tab === 'resumen' && <Executive data={data} go={go} />}
          {tab === 'tareas' && <Tasks data={data} />}
          {pillar && <Pillars data={data} pillar={pillar} />}
          {tab === 'metas' && <MetaPlan data={data} />}
          {tab === 'historial' && <History data={data} />}
          {!['resumen', 'tareas', 'metas', 'historial'].includes(tab) && !pillar && <Executive data={data} go={go} />}
        </div>
      </main>
      <footer className="foot">
        <div className="wrap row">
          <div>{data.module} · Datos: DataForSEO + revisión directa del sitio. Las cifras de tráfico son estimaciones.</div>
          <div><a href={data.community} target="_blank" rel="noreferrer">Únete a la comunidad Ecosistema Digital 360 →</a> · {data.author}</div>
        </div>
      </footer>
    </>
  );
}
