import type { ReactNode } from "react";
import { pct } from "../lib/format";

export function Verdict({ verdict, short }: { verdict?: string; short?: boolean }) {
  if (!verdict) return <span className="verdict-word faint">—</span>;
  const label = verdict === "phishing" ? (short ? "Phish" : "Phishing") : short ? "Safe" : "Legitimate";
  return <span className={`verdict-word v-${verdict}`}>{label}</span>;
}

export function Meter({ value, threshold = 0.5, applicable = true }: { value?: number | null; threshold?: number; applicable?: boolean }) {
  const ok = applicable && value != null;
  const v = ok ? value! : 0;
  const color = !ok ? "var(--na)" : v >= threshold ? "var(--red)" : "var(--green)";
  return (
    <div className="meter" role="meter" aria-valuenow={v} aria-valuemin={0} aria-valuemax={1}>
      <i style={{ width: `${ok ? Math.max(v * 100, 1.5) : 0}%`, background: color }} />
      <span className="thr" style={{ left: `${threshold * 100}%` }} />
    </div>
  );
}

/** Score with an inline micro-bar, for table cells. */
export function CellScore({ value, applicable = true, threshold = 0.5 }: { value?: number | null; applicable?: boolean; threshold?: number }) {
  if (!applicable || value == null) return <span className="faint" title="No input for this segment (not the same as 0)">n/a</span>;
  return (
    <>
      {pct(value)}
      <span className="cell-bar"><i style={{ width: `${value * 100}%`, background: value >= threshold ? "var(--red)" : "var(--green)" }} /></span>
    </>
  );
}

export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div className="alert">
      <span style={{ flex: 1 }}>{error}</span>
      {onRetry && <button className="btn btn-sm" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function Loading({ h = 120 }: { h?: number }) {
  return <div className="skeleton" style={{ height: h }} />;
}

export function SectionHead({ idx, title, aside, id }: { idx: string; title: string; aside?: ReactNode; id?: string }) {
  return (
    <div className="section-head" id={id}>
      <span className="idx">{idx}</span>
      <h2>{title}</h2>
      {aside && <span className="aside">{aside}</span>}
    </div>
  );
}
