import { useState } from "react";
import type { DecodedQr } from "../api/types";

/** Email image with decoded-QR bounding boxes (bbox = 4 corner points in image pixels). */
export default function ImageEvidence({ src, qrs, alt }: { src: string; qrs: DecodedQr[]; alt: string }) {
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  const [failed, setFailed] = useState(false);
  if (failed || !src) return <span className="small faint">Image not available</span>;
  return (
    <div className="evidence-img">
      <img src={src} alt={alt} onLoad={(e) => setSize({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })} onError={() => setFailed(true)} />
      {size && (
        <svg viewBox={`0 0 ${size.w} ${size.h}`} preserveAspectRatio="none">
          {qrs.filter((q) => q.bbox && q.bbox.length >= 3).map((q, i) => (
            <polygon key={i} points={q.bbox!.map((p) => p.join(",")).join(" ")} fill="none" stroke="#ef4444" strokeWidth={Math.max(3, size.w / 120)} strokeLinejoin="round" />
          ))}
        </svg>
      )}
    </div>
  );
}
