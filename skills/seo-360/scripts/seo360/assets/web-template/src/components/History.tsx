import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Card, DataTable, PALETTE, Section, Tip } from './ui';

export default function History({ data }: { data: any }) {
  const runs = data.runs;
  const pts = runs.map((r: any) => ({ name: r.run_date, Puntaje: r.score, ...Object.fromEntries(data.pillars.map((p: any) => [p.short, r.pillars?.[p.id]])) }));
  return (
    <>
      <Card title="Reporte reproducible" sub="Cada corrida se guarda en una base SQLite local (db/seo360.db). Nada se pierde: el historial permite comparar mes a mes y ver si las correcciones funcionaron.">
        <div style={{ height: 300 }}>
          <ResponsiveContainer><LineChart data={pts}><CartesianGrid vertical={false} /><XAxis dataKey="name" /><YAxis domain={[0, 100]} width={34} /><Tooltip content={<Tip />} /><Legend />
            <Line type="monotone" dataKey="Puntaje" stroke="#e8622a" strokeWidth={4} dot={{ r: 5 }} animationDuration={1200} />
            {data.pillars.map((p: any, i: number) => <Line key={p.id} type="monotone" dataKey={p.short} stroke={PALETTE[(i + 1) % PALETTE.length]} strokeWidth={1.5} dot={false} strokeOpacity={0.5} />)}
          </LineChart></ResponsiveContainer>
        </div>
        {runs.length < 2 && <div className="callout" style={{ marginTop: 12 }}>Hay una sola corrida guardada. Con la siguiente (<code>python -m seo360 run …</code>) aquí verás la tendencia.</div>}
      </Card>
      <Section title="Corridas guardadas" />
      <Card><DataTable cols={[{ key: 'run_date', label: 'Corrida' }, { key: 'score', label: 'Puntaje', num: true }, { key: 'urgent', label: 'Urgentes', num: true }, { key: 'important', label: 'Importantes', num: true }, { key: 'keywords', label: 'Palabras', num: true }, { key: 'etv', label: 'Tráfico est.', num: true }, { key: 'backlinks', label: 'Backlinks', num: true }, { key: 'performance', label: 'Perf.', num: true }, { key: 'source', label: 'Fuente' }]} rows={[...runs].reverse()} /></Card>
    </>
  );
}
