export function Verdict({ verdict }: { verdict?: string }) {
  if (!verdict) return <span className="faint">—</span>;
  return <span className={verdict === "phishing" ? "red" : "green"}>{verdict === "phishing" ? "Phishing" : "Legitimate"}</span>;
}

export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div className="alert">
      <span style={{ flex: 1 }}>{error}</span>
      {onRetry && <button className="btn sm" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function Loading({ h = 120 }: { h?: number }) {
  return <div className="skeleton" style={{ height: h }} />;
}
