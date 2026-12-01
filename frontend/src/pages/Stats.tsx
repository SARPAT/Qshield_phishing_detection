import { Mail, ShieldAlert, ShieldCheck, Sparkles } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorBox, Loading } from "../components/ui";
import { useAsync } from "../lib/useAsync";

function Kpi({ icon, label, value, sub, color }: { icon: React.ReactNode; label: string; value?: number; sub?: string; color: string }) {
  return (
    <div className="card kpi">
      <div className="label"><span style={{ color }}>{icon}</span>{label}</div>
      <div className="value" style={{ color }}>{value ?? "—"}</div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  );
}

export default function Stats() {
  const { data, error, loading, reload } = useAsync(() => api.stats(), []);
  const total = data?.totalScans ?? 0;
  const share = (n?: number) => (total ? `${Math.round(((n ?? 0) / total) * 100)}% of scans` : "");
  const byDay = (data?.byDay ?? []).map((d) => ({
    ...d,
    label: d.day ? new Date(d.day + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "",
  }));
  const css = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || undefined;

  return (
    <div className="stack">
      <div className="page-head">
        <div>
          <h1>Dashboard</h1>
          <p>Totals across every scan. The headline number is <b>rescued by visual</b>: emails the text-only detector (C1) called legitimate that QShield (C4) flagged.</p>
        </div>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? (
        <div className="grid grid-4">{[0, 1, 2, 3].map((i) => <Loading key={i} h={110} />)}</div>
      ) : (
        <div className="grid grid-4">
          <Kpi icon={<Mail size={16} />} label="Emails scanned" value={data?.totalScans} color="var(--text)" />
          <Kpi icon={<ShieldAlert size={16} />} label="Phishing (C4)" value={data?.phishing} sub={share(data?.phishing)} color="var(--phish)" />
          <Kpi icon={<ShieldCheck size={16} />} label="Legitimate (C4)" value={data?.legitimate} sub={share(data?.legitimate)} color="var(--legit)" />
          <Kpi icon={<Sparkles size={16} />} label="Rescued by visual" value={data?.rescuedByVisual} sub={data?.phishing ? `${Math.round(((data.rescuedByVisual ?? 0) / data.phishing) * 100)}% of phishing caught only by QShield` : undefined} color="var(--rescue)" />
        </div>
      )}
      <section className="card">
        <div className="card-head">
          <div>
            <h2>Verdicts by day</h2>
            <p>QShield (C4) verdicts per day.</p>
          </div>
        </div>
        {loading && !data ? <Loading h={280} /> : byDay.length === 0 ? <div className="empty">No data yet.</div> : (
          <div style={{ width: "100%", height: 300 }}>
            <ResponsiveContainer>
              <BarChart data={byDay} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke={css("--border")} />
                <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fill: css("--muted"), fontSize: 12 }} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: css("--muted"), fontSize: 12 }} />
                <Tooltip
                  cursor={{ fill: css("--surface-2") }}
                  contentStyle={{ background: css("--surface"), border: `1px solid ${css("--border")}`, borderRadius: 10, color: css("--text") }}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: 13 }} />
                <Bar dataKey="phishing" name="Phishing" stackId="a" fill={css("--phish")} maxBarSize={36} />
                <Bar dataKey="legitimate" name="Legitimate" stackId="a" fill={css("--legit")} radius={[6, 6, 0, 0]} maxBarSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
}
