import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { Verdict as V } from "../api/types";
import { ErrorBox, Loading, Verdict } from "../components/ui";
import { pct, when } from "../lib/format";
import { useAsync } from "../lib/useAsync";

const SIZE = 15;

export default function History() {
  const nav = useNavigate();
  const [page, setPage] = useState(0);
  const [verdict, setVerdict] = useState<V | "">("");
  const { data, error, loading, reload } = useAsync(() => api.scans({ page, size: SIZE, verdict: verdict || undefined }), [page, verdict]);
  const total = data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / SIZE));

  return (
    <>
      <div className="row" style={{ alignItems: "flex-end", gap: 24, marginBottom: 32 }}>
        <div className="stack" style={{ gap: 14 }}>
          <span className="eyebrow">Log</span>
          <h1>Scan history</h1>
          <p className="lede">Every email scanned, newest first. <span className="mark">Highlighted</span> rows are emails a text-only filter would have let through.</p>
        </div>
        <span className="spacer" />
        <div className="seg" role="tablist">
          {(["", "phishing", "legitimate"] as const).map((v) => (
            <button key={v} className={verdict === v ? "on" : ""} onClick={() => { setVerdict(v); setPage(0); }}>
              {v === "" ? "All" : v === "phishing" ? "Phishing" : "Legitimate"}
            </button>
          ))}
        </div>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? <Loading h={320} /> : (data?.items?.length ?? 0) === 0 ? (
        <p className="empty">No scans yet. <Link to="/">Scan an email</Link> to start.</p>
      ) : (
        <div className="table-wrap">
          <table className="bt">
            <thead>
              <tr><th>When</th><th>Subject</th><th>From</th><th>Source</th><th>Text-only · C1</th><th>QShield · C4</th><th className="r">Score</th></tr>
            </thead>
            <tbody>
              {data!.items!.map((s) => {
                const rescued = s.textOnlyVerdict === "legitimate" && s.verdict === "phishing";
                return (
                  <tr key={s.id} className="click" onClick={() => nav(`/scans/${s.id}`)}>
                    <td className="n faint">{when(s.createdAt)}</td>
                    <td style={{ maxWidth: 320, overflow: "hidden", textOverflow: "ellipsis" }}>
                      <Link to={`/scans/${s.id}`} onClick={(e) => e.stopPropagation()} style={{ fontWeight: 500 }}>{s.subject || "(no subject)"}</Link>
                    </td>
                    <td className="n faint" style={{ maxWidth: 230, overflow: "hidden", textOverflow: "ellipsis", fontSize: 12.5 }}>{s.sender}</td>
                    <td className="n faint" style={{ fontSize: 12 }}>{s.source}</td>
                    <td><Verdict verdict={s.textOnlyVerdict} /></td>
                    <td>
                      <Verdict verdict={s.verdict} />
                      {rescued && <span className="mark mono" style={{ fontSize: 10.5, marginLeft: 10, letterSpacing: ".08em" }}>RESCUED</span>}
                    </td>
                    <td className="n r">{pct(s.score)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <div className="row" style={{ justifyContent: "flex-end", marginTop: 18 }}>
        <span className="eyebrow">{total} scans · page {page + 1}/{pages}</span>
        <button className="btn btn-sm btn-ghost" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>← Prev</button>
        <button className="btn btn-sm btn-ghost" disabled={page + 1 >= pages} onClick={() => setPage((p) => p + 1)}>Next →</button>
      </div>
    </>
  );
}
