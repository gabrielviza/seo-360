import { Area, AreaChart, CartesianGrid, PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Badge, Card, FindingList, Gauge, KPI, ORANGE, SEV, Section, Tip, nf, scoreColor, scoreLabel } from './ui';

const VCOL: Record<string, string> = { 'Resuelto y verificado': 'var(--green)', 'Parcialmente resuelto': 'var(--yellow)', 'Persiste': 'var(--red)', 'No verificado': 'var(--muted)' };

export default function Executive({ data, go }: { data: any; go: (id: string) => void }) {
  const { snapshot: s, findings, pillars, score } = data;
  const ver = s.site?.verification;
  const by = (sev: string) => findings.filter((f: any) => f.severity === sev);
  const urg = by('urgente'), imp = by('importante'), mej = by('mejora'), ok = by('bien');
  const hist = s.history || [];
  const peak = hist.length ? Math.max(...hist.map((h: any) => h.etv)) : 0;
  const last = hist.length ? hist[hist.length - 1].etv : 0;
  const change = peak ? (last / peak - 1) * 100 : 0;
  const radar = pillars.map((p: any) => ({ name: p.short, score: p.score }));
  const weakest = [...pillars].sort((a: any, b: any) => a.score - b.score)[0];
  const next = findings.filter((f: any) => f.severity !== 'bien').sort((a: any, b: any) => {
    const E: any = { Bajo: 0, Medio: 1, Alto: 2 }, I: any = { Alto: 0, Medio: 1, Bajo: 2 }, S: any = { urgente: 0, importante: 1, mejora: 2 };
    return S[a.severity] - S[b.severity] || I[a.impact] - I[b.impact] || E[a.effort] - E[b.effort];
  }).slice(0, 6);
  const cats: Record<string, string[]> = {};
  (s.technologies || []).forEach((t: any) => { (cats[t.category] ||= []).push(t.name); });

  return (
    <>
      <div className="grid g-hero">
        <Card className="gauge-box">
          <Gauge value={score} size={210} label="de 100" />
          <div className="verdict" style={{ color: scoreColor(score) }}>Salud SEO: {scoreLabel(score)}</div>
          <div className="lead" style={{ marginTop: 6 }}>Promedio de los 8 bloques del Módulo 2 · {s.domain}</div>
        </Card>
        <div className="grid" style={{ gap: 16 }}>
          <Card title="Lectura ejecutiva" sub={`Corrida del ${s.run_date} · Google ${s.location} (${s.language})`}>
            <p className="lead" style={{ margin: '0 0 12px' }}>
              {s.business_name || s.domain} tiene <b style={{ color: 'var(--red)' }}>{urg.length} hallazgo(s) urgente(s)</b>, <b style={{ color: 'var(--amber)' }}>{imp.length} importantes</b> y <b style={{ color: 'var(--yellow)' }}>{mej.length} mejoras</b>;
              ya funcionan bien <b style={{ color: 'var(--green)' }}>{ok.length}</b> aspectos. El bloque más débil es <b>{weakest.name}</b> ({weakest.score}/100).
              {change < -20 && <> El tráfico orgánico estimado está <b style={{ color: 'var(--red)' }}>{nf(Math.abs(change))} % por debajo de su pico</b>.</>}
            </p>
            <div className="grid g4">
              {(['urgente', 'importante', 'mejora', 'bien'] as const).map((k) => (
                <div key={k} className="kpi" style={{ ['--accent' as any]: SEV[k].color }}>
                  <div className="l">{SEV[k].label}</div>
                  <div className="v" style={{ color: SEV[k].color }}>{by(k).length}</div>
                </div>
              ))}
            </div>
          </Card>
          <div className="grid g4">
            <KPI label="Palabras posicionadas" value={s.overview.keywords} note="Top 100 en Google" />
            <KPI label="Tráfico orgánico/mes" value={s.overview.etv} note="Estimado" />
            <KPI label="Dominios que enlazan" value={s.backlinks.summary.referring_domains} accent="#60a5fa" note={s.backlinks.summary.target_spam_score != null ? `Spam propio: ${s.backlinks.summary.target_spam_score}/100` : 'Spam propio: sin dato'} />
            <KPI label="Menciones Google AI" value={s.ai.google_mentions} accent="#a78bfa" note="Visibilidad en IA" />
          </div>
        </div>
      </div>

      <div className="grid g2 mt">
        <Card title="Salud por bloque" sub="Clic en un bloque para ver su detalle">
          {pillars.map((p: any) => (
            <div key={p.id} className="pill-row" onClick={() => go(p.id)}>
              <span>{p.n}. {p.short}</span>
              <div className="pbar"><i style={{ width: `${p.score}%`, background: scoreColor(p.score) }} /></div>
              <b style={{ color: scoreColor(p.score) }}>{p.score}</b>
            </div>
          ))}
        </Card>
        <Card title="Mapa de salud" sub="Cuanto más grande el área, más sano el sitio">
          <div style={{ height: 300 }}>
            <ResponsiveContainer>
              <RadarChart data={radar} outerRadius="78%">
                <PolarGrid stroke="#33333a" /><PolarAngleAxis dataKey="name" tick={{ fill: '#c9c9d0', fontSize: 12 }} />
                <Radar dataKey="score" name="Puntaje" stroke={ORANGE} fill={ORANGE} fillOpacity={0.3} animationDuration={1200} />
                <Tooltip content={<Tip />} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <Section title="Qué corregir primero" hint="Ordenado por gravedad, impacto y esfuerzo" />
      {urg.length > 0 && (
        <div className="grid g3">
          {urg.map((f: any) => (
            <div key={f.key} className="card" style={{ borderColor: 'rgba(239,68,68,.45)' }}>
              <Badge sev="urgente" pulse />
              <h3 style={{ marginTop: 10, fontSize: 16 }}>{f.title}</h3>
              <p className="sub" style={{ margin: '8px 0' }}>{f.evidence}</p>
              <div className="lbl" style={{ fontSize: 11, color: 'var(--muted)', textTransform: 'uppercase' }}>Cómo corregirlo</div>
              <p style={{ margin: '2px 0 10px', fontSize: 13.5 }}>{f.fix}</p>
              <span className="chip">{f.owner}</span><span className="chip">Esfuerzo {f.effort}</span><span className="chip">Impacto {f.impact}</span>
            </div>
          ))}
        </div>
      )}

      {urg.length === 0 && <Card><p className="lead" style={{ margin: 0 }}>✅ No hay hallazgos urgentes abiertos en esta corrida.</p></Card>}

      {ver?.items?.length > 0 && (
        <>
          <Section title="✅ Correcciones verificadas" hint={`Comprobadas con respuestas HTTP actuales · ${ver.checked_at}`} />
          <Card>
            <table className="tbl">
              <thead><tr><th>Punto revisado</th><th>Estado</th><th>Antes</th><th>Ahora</th></tr></thead>
              <tbody>
                {ver.items.map((i: any) => (
                  <tr key={i.key}>
                    <td><b>{i.point}</b></td>
                    <td><span className="chip" style={{ color: VCOL[i.status] || 'var(--text)', borderColor: VCOL[i.status] }}>{i.status}</span></td>
                    <td className="sub">{i.before}</td>
                    <td>{i.after}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <details style={{ marginTop: 12 }}>
              <summary style={{ cursor: 'pointer', fontSize: 13 }}>Evidencia por URL ({ver.matrix.length} pruebas) y tareas de DataForSEO</summary>
              <table className="tbl" style={{ marginTop: 10, fontSize: 12 }}>
                <thead><tr><th>URL de prueba</th><th>Inicial</th><th>Cadena</th><th>Final</th><th>Canonical</th></tr></thead>
                <tbody>
                  {ver.matrix.map((m: any) => (
                    <tr key={m.url}><td style={{ wordBreak: 'break-all' }}>{m.url}</td><td>{m.first_status}</td><td style={{ wordBreak: 'break-all' }}>{m.chain.join(' → ')}</td><td>{m.final_status}</td><td style={{ wordBreak: 'break-all' }}>{m.canonical}</td></tr>
                  ))}
                </tbody>
              </table>
              <p className="sub" style={{ marginTop: 10 }}>Rastreo: {ver.crawl.pages} páginas · todas 200 · canonical público único · {ver.crawl.tech_links} enlaces al prefijo técnico.</p>
              <ul className="sub" style={{ paddingLeft: 18 }}>
                {ver.dataforseo_tasks.map((t: any) => <li key={t.id}><code>{t.endpoint}</code> · {t.id} · {t.result}</li>)}
              </ul>
            </details>
          </Card>
        </>
      )}

      <div className="grid g2 mt">
        <Card title="🟠 Lo que va mal" sub="Importante: afecta resultados">
          <FindingList items={imp} limit={7} />
          {imp.length > 7 && <button className="btn mt" onClick={() => go('tareas')}>Ver las {urg.length + imp.length + mej.length} tareas →</button>}
        </Card>
        <Card title="🟢 Lo que va bien" sub="Proteger y reforzar">
          <FindingList items={ok} limit={9} />
        </Card>
      </div>

      <Section title="Tus primeras 6 tareas" hint="Las de mayor impacto con menor esfuerzo" />
      <div className="grid g3">
        {next.map((f: any, i: number) => (
          <Card key={f.key} className="" >
            <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 8 }}><b style={{ fontSize: 22, color: ORANGE }}>{i + 1}</b><Badge sev={f.severity} /></div>
            <h3 style={{ fontSize: 14.5 }}>{f.title}</h3>
            <p className="sub" style={{ margin: '6px 0 10px' }}>{f.fix}</p>
            <span className="chip">{f.owner}</span><span className="chip">Esfuerzo {f.effort}</span>
          </Card>
        ))}
      </div>

      <div className="grid g-21 mt2">
        <Card title="Tráfico orgánico estimado" sub={`Últimos meses (Google ${s.location})`}>
          <div style={{ height: 250 }}>
            <ResponsiveContainer>
              <AreaChart data={hist.map((h: any) => ({ name: h.month, etv: h.etv }))}>
                <defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={ORANGE} stopOpacity={0.5} /><stop offset="100%" stopColor={ORANGE} stopOpacity={0} /></linearGradient></defs>
                <CartesianGrid vertical={false} /><XAxis dataKey="name" /><YAxis width={48} />
                <Tooltip content={<Tip />} /><Area type="monotone" dataKey="etv" name="Tráfico" stroke={ORANGE} strokeWidth={3} fill="url(#g1)" animationDuration={1400} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Tecnologías de la web" sub="Detectadas automáticamente">
          <p className="sub" style={{ marginTop: -8 }}>Plataforma: <b style={{ color: 'var(--text)' }}>{data.platform.toUpperCase()}</b>. El diagnóstico aplica igual a cualquier plataforma.</p>
          {Object.entries(cats).map(([c, names]) => (
            <div key={c} style={{ marginBottom: 6 }}><div style={{ fontSize: 11, color: 'var(--muted)', textTransform: 'uppercase', letterSpacing: '.05em', marginBottom: 3 }}>{c}</div>{names.map((n) => <span key={n} className="chip on">{n}</span>)}</div>
          ))}
        </Card>
      </div>
    </>
  );
}
