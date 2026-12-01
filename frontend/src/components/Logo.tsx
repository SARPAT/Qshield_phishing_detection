export default function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      <defs>
        <linearGradient id="qs-g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6366f1" />
          <stop offset="1" stopColor="#4338ca" />
        </linearGradient>
      </defs>
      <path d="M16 2 4 7v8c0 7.5 5.1 13.4 12 15 6.9-1.6 12-7.5 12-15V7z" fill="url(#qs-g)" />
      <rect x="10" y="10" width="5" height="5" rx="1" fill="#fff" />
      <rect x="17" y="10" width="5" height="5" rx="1" fill="#fff" opacity=".85" />
      <rect x="10" y="17" width="5" height="5" rx="1" fill="#fff" opacity=".85" />
      <rect x="18" y="18" width="3" height="3" rx=".6" fill="#fff" />
    </svg>
  );
}
