import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorBox, Loading } from "../components/ui";
import { useAsync } from "../lib/useAsync";

export default function Stats() {
  const { data, error, loading, reload } = useAsync(() => api.stats(), []);
  const byDay = (data?.byDay ?? []).map((d) => ({
    ...d,
    label: d.day ? new Date(d.day + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "",
  }));
  const css = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || undefined;

  return (
    <>
      <div className="page-title"><h1>Stats</h1></div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? <Loading h={90} /> : (
        <div className="numbers">
          <div className="number"><div className="k">Scanned</div><div className="val">{data?.totalScans ?? 0}</div></div>
          <div className="number"><div className="k">Phishing</div><div className="val red">{data?.phishing ?? 0}</div></div>
          <div className="number"><div className="k">Legitimate</div><div className="val green">{data?.legitimate ?? 0}</div></div>
          <div className="number" title="Text-only said legitimate, QShield said phishing"><div className="k">Missed by text-only</div><div className="val">{data?.rescuedByVisual ?? 0}</div></div>
        </div>
      )}
      <h2 style={{ marginBottom: 16 }}>Last 14 days</h2>
      {loading && !data ? <Loading h={280} /> : (
        <div style={{ width: "100%", height: 280 }}>
          <ResponsiveContainer>
            <BarChart data={byDay} margin={{ top: 4, right: 0, left: -28, bottom: 0 }} barCategoryGap="30%">
              <CartesianGrid vertical={false} stroke={css("--border")} />
              <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fill: css("--text-3"), fontSize: 12 }} />
              <YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: css("--text-3"), fontSize: 12 }} />
              <Tooltip cursor={{ fill: css("--subtle") }} contentStyle={{ background: css("--bg"), border: `1px solid ${css("--border")}`, borderRadius: 8, fontSize: 13 }} />
              <Bar dataKey="phishing" name="Phishing" stackId="a" fill={css("--red")} />
              <Bar dataKey="legitimate" name="Legitimate" stackId="a" fill={css("--green")} radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </>
  );
}
