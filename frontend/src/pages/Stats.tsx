import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorBox, Loading, SectionHead } from "../components/ui";
import { useAsync } from "../lib/useAsync";

export default function Stats() {
  const { data, error, loading, reload } = useAsync(() => api.stats(), []);
  const total = data?.totalScans ?? 0;
  const share = (n?: number) => (total ? `${Math.round(((n ?? 0) / total) * 100)}% of all scans` : "");
  const byDay = (data?.byDay ?? []).map((d) => ({
    ...d,
    label: d.day ? new Date(d.day + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "",
  }));
  const css = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || undefined;
  const rescuedShare = data?.phishing ? Math.round(((data.rescuedByVisual ?? 0) / data.phishing) * 100) : 0;

  return (
    <>
      <div className="stack" style={{ gap: 14, marginBottom: 36 }}>
        <span className="eyebrow">Overview</span>
        <h1>{data ? <><span className="mark">{rescuedShare}%</span> of phishing caught only by QShield.</> : "Overview"}</h1>
        <p className="lede">Across every scan, the share of phishing emails that the text-only detector (C1) called legitimate and QShield (C4) flagged.</p>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? <Loading h={140} /> : (
        <div className="figures">
          <div className="figure"><span className="eyebrow">Emails scanned</span><span className="big">{data?.totalScans ?? "—"}</span><span className="what">uploads, composed emails and demo samples</span></div>
          <div className="figure"><span className="eyebrow">Phishing · C4</span><span className="big v-phishing">{data?.phishing ?? "—"}</span><span className="what">{share(data?.phishing)}</span></div>
          <div className="figure"><span className="eyebrow">Legitimate · C4</span><span className="big v-legitimate">{data?.legitimate ?? "—"}</span><span className="what">{share(data?.legitimate)}</span></div>
          <div className="figure"><span className="eyebrow">Rescued by visual</span><span className="big"><span className="mark">{data?.rescuedByVisual ?? "—"}</span></span><span className="what">C1 said legitimate, C4 said phishing</span></div>
        </div>
      )}
      <section className="section">
        <SectionHead idx="01" title="Verdicts by day" aside={<><span style={{ color: "var(--red)" }}>■</span> phishing &nbsp; <span style={{ color: "var(--green)" }}>■</span> legitimate</>} />
        {loading && !data ? <Loading h={300} /> : byDay.length === 0 ? <p className="empty">No data yet.</p> : (
          <div style={{ width: "100%", height: 320 }}>
            <ResponsiveContainer>
              <BarChart data={byDay} margin={{ top: 8, right: 0, left: -24, bottom: 0 }} barCategoryGap="28%">
                <CartesianGrid vertical={false} stroke={css("--rule")} />
                <XAxis dataKey="label" tickLine={false} axisLine={{ stroke: css("--ink") }} tick={{ fill: css("--ink-3"), fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: css("--ink-3"), fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                <Tooltip
                  cursor={{ fill: css("--sunk") }}
                  contentStyle={{ background: css("--panel"), border: `1px solid ${css("--ink")}`, borderRadius: 0, color: css("--ink"), fontFamily: "IBM Plex Mono", fontSize: 12 }}
                />
                <Bar dataKey="phishing" name="Phishing" stackId="a" fill={css("--red")} />
                <Bar dataKey="legitimate" name="Legitimate" stackId="a" fill={css("--green")} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </>
  );
}
