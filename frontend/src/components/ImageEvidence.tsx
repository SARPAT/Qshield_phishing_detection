import { useState } from "react";
import type { DecodedQr } from "../api/types";

/** An email image with decoded-QR bounding boxes drawn over it (bbox = 4 corner points, image pixels). */
export default function ImageEvidence({ src, qrs, alt }: { src: string; qrs: DecodedQr[]; alt: string }) {
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  const [failed, setFailed] = useState(false);
  if (failed || !src) return <div className="alert small">Image not available</div>;
  return (
    <div className="evidence-img">
      <img src={src} alt={alt} onLoad={(e) => setSize({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })} onError={() => setFailed(true)} />
      {size && (
        <svg viewBox={`0 0 ${size.w} ${size.h}`} preserveAspectRatio="none">
          {qrs.filter((q) => q.bbox && q.bbox.length >= 3).map((q, i) => {
            const pts = q.bbox!.map((p) => p.join(",")).join(" ");
            const [x, y] = q.bbox![0];
            const fs = Math.max(12, size.w / 28);
            return (
              <g key={i}>
                <polygon points={pts} fill="rgba(79,70,229,.12)" stroke="#6366f1" strokeWidth={Math.max(2, size.w / 160)} strokeLinejoin="round" />
                <rect x={x} y={Math.max(0, y - fs * 1.5)} width={fs * 6.2} height={fs * 1.4} rx={fs * 0.3} fill="#4f46e5" />
                <text x={x + fs * 0.4} y={Math.max(0, y - fs * 1.5) + fs * 1.02} fill="#fff" fontSize={fs} fontFamily="Inter, sans-serif" fontWeight={600}>
                  QR · {q.decoder}
                </text>
              </g>
            );
          })}
        </svg>
      )}
    </div>
  );
}
