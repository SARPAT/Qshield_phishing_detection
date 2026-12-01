import { ChevronLeft, ChevronRight, Inbox } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { Verdict } from "../api/types";
import { ErrorBox, Loading, RescuedPill, VerdictPill } from "../components/ui";
import { pct, when } from "../lib/format";
import { useAsync } from "../lib/useAsync";

const SIZE = 15;

export default function History() {
  const nav = useNavigate();
  const [page, setPage] = useState(0);
  const [verdict, setVerdict] = useState<Verdict | "">("");
  const { data, error, loading, reload } = useAsync(() => api.scans({ page, size: SIZE, verdict: verdict || undefined }), [page, verdict]);
  const total = data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / SIZE));

  return (
    <div className="stack">
      <div className="page-head">
        <div>
          <h1>Scan history</h1>
          <p>Every email scanned, newest first. “Rescued by visual” marks emails a text-only filter would have let through.</p>
        </div>
        <div className="tabs" role="tablist">
          {(["", "phishing", "legitimate"] as const).map((v) => (
            <button key={v} className={verdict === v ? "on" : ""} onClick={() => { setVerdict(v); setPage(0); }}>
              {v === "" ? "All" : v === "phishing" ? "Phishing" : "Legitimate"}
            </button>
          ))}
        </div>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      <section className="card" style={{ padding: 0 }}>
        {loading && !data ? (
          <div style={{ padding: 20 }}><Loading h={260} /></div>
        ) : (data?.items?.length ?? 0) === 0 ? (
          <div className="empty"><Inbox size={34} strokeWidth={1.4} /><p>No scans yet. <Link to="/">Scan an email</Link> to get started.</p></div>
        ) : (
          <div className="table-wrap">
            <table className="t">
              <thead>
                <tr><th>When</th><th>Subject</th><th>Sender</th><th>Source</th><th>Text-only (C1)</th><th>QShield (C4)</th><th className="num">Score</th></tr>
              </thead>
              <tbody>
                {data!.items!.map((s) => (
                  <tr key={s.id} className="click" onClick={() => nav(`/scans/${s.id}`)}>
                    <td className="muted">{when(s.createdAt)}</td>
                    <td style={{ maxWidth: 320, overflow: "hidden", textOverflow: "ellipsis" }}>
                      <Link to={`/scans/${s.id}`} onClick={(e) => e.stopPropagation()}>{s.subject || "(no subject)"}</Link>
                    </td>
                    <td className="muted" style={{ maxWidth: 220, overflow: "hidden", textOverflow: "ellipsis" }}>{s.sender}</td>
                    <td><span className="pill">{s.source}</span></td>
                    <td><VerdictPill verdict={s.textOnlyVerdict} /></td>
                    <td className="row" style={{ flexWrap: "nowrap" }}>
                      <VerdictPill verdict={s.verdict} />
                      {s.textOnlyVerdict === "legitimate" && s.verdict === "phishing" && <RescuedPill />}
                    </td>
                    <td className="num">{pct(s.score)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <div className="row" style={{ justifyContent: "flex-end" }}>
        <span className="small muted">{total} scan{total === 1 ? "" : "s"} · page {page + 1} of {pages}</span>
        <button className="btn btn-sm" disabled={page === 0} onClick={() => setPage((p) => p - 1)} aria-label="Previous page"><ChevronLeft size={15} /></button>
        <button className="btn btn-sm" disabled={page + 1 >= pages} onClick={() => setPage((p) => p + 1)} aria-label="Next page"><ChevronRight size={15} /></button>
      </div>
    </div>
  );
}
