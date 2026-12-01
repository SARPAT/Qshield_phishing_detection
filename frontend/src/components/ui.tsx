import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";
import { pct } from "../lib/format";

export function VerdictPill({ verdict, label }: { verdict?: string; label?: string }) {
  if (!verdict) return <span className="pill">—</span>;
  const Icon = verdict === "phishing" ? ShieldAlert : ShieldCheck;
  return (
    <span className={`pill ${verdict}`}>
      <Icon size={13} /> {label ?? (verdict === "phishing" ? "Phishing" : "Legitimate")}
    </span>
  );
}

export function RescuedPill() {
  return (
    <span className="pill rescue" title="Text-only (C1) said legitimate; QShield (C4) caught it">
      <AlertTriangle size={13} /> Rescued by visual
    </span>
  );
}

export function ScoreBar({ value, threshold = 0.5, applicable = true }: { value?: number | null; threshold?: number; applicable?: boolean }) {
  const v = applicable && value != null ? value : 0;
  const color = !applicable || value == null ? "var(--na)" : v >= threshold ? "var(--phish)" : "var(--legit)";
  return (
    <div className="bar" role="meter" aria-valuenow={v} aria-valuemin={0} aria-valuemax={1}>
      <i style={{ width: `${Math.max(v * 100, applicable && value != null ? 2 : 0)}%`, background: color }} />
      <span className="thr" style={{ left: `${threshold * 100}%` }} title={`threshold ${threshold}`} />
    </div>
  );
}

export function SegRow({ label, value, applicable = true, threshold = 0.5 }: { label: ReactNode; value?: number | null; applicable?: boolean; threshold?: number }) {
  return (
    <div className="seg-row">
      <span className="muted">{label}</span>
      <ScoreBar value={value} applicable={applicable} threshold={threshold} />
      <span className="v">{applicable && value != null ? pct(value) : <span className="faint" title="No input for this segment (not the same as 0)">n/a</span>}</span>
    </div>
  );
}

export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div className="alert error row">
      <AlertTriangle size={16} /> <span style={{ flex: 1 }}>{error}</span>
      {onRetry && <button className="btn btn-sm" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function Loading({ h = 120 }: { h?: number }) {
  return <div className="skeleton" style={{ height: h }} />;
}
