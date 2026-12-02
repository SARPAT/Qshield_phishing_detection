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
      <div className="page-title">
        <h1>History</h1>
        <span className="spacer" />
        <div className="seg">
          {(["", "phishing", "legitimate"] as const).map((v) => (
            <button key={v} className={verdict === v ? "on" : ""} onClick={() => { setVerdict(v); setPage(0); }}>
              {v === "" ? "All" : v === "phishing" ? "Phishing" : "Legitimate"}
            </button>
          ))}
        </div>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? <Loading h={300} /> : (data?.items?.length ?? 0) === 0 ? (
        <p className="empty">Nothing yet. <Link to="/" style={{ textDecoration: "underline" }}>Scan an email</Link>.</p>
      ) : (
        <div className="table-wrap">
          <table className="t">
            <thead><tr><th>Subject</th><th>From</th><th>Text only</th><th>QShield</th><th className="r">Date</th></tr></thead>
            <tbody>
              {data!.items!.map((s) => (
                <tr key={s.id} className="click" onClick={() => nav(`/scans/${s.id}`)}>
                  <td style={{ maxWidth: 340, overflow: "hidden", textOverflow: "ellipsis" }}>{s.subject || "(no subject)"}</td>
                  <td className="muted" style={{ maxWidth: 240, overflow: "hidden", textOverflow: "ellipsis" }}>{s.sender}</td>
                  <td><Verdict verdict={s.textOnlyVerdict} /></td>
                  <td><Verdict verdict={s.verdict} /> <span className="faint num small">{pct(s.score, 0)}</span></td>
                  <td className="r muted">{when(s.createdAt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pages > 1 && (
        <div className="row" style={{ justifyContent: "flex-end", marginTop: 16 }}>
          <span className="small faint">{page + 1} / {pages}</span>
          <button className="btn sm" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>Previous</button>
          <button className="btn sm" disabled={page + 1 >= pages} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      )}
    </>
  );
}
