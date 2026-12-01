/** A QR finder pattern: the thing QShield looks for. */
export default function Logo({ size = 20 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" aria-hidden>
      <rect x="1" y="1" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" />
      <rect x="6" y="6" width="8" height="8" fill="currentColor" />
    </svg>
  );
}
