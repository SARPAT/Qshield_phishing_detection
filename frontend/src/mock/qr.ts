import jsQR from "jsqr";
import { halfBlockToBitmap } from "../lib/halfblock";

export interface QrHit {
  payload: string;
  bbox: number[][];
}

/**
 * Mock stand-ins for the two image decoders in the paper.
 * "pyzbar" mode does not try the inverted image, so it fails on inverted-colour
 * codes (E3: 0.0%); "zxing-cpp" mode tries both polarities (E3: 100%).
 */
export function decodeImageData(img: ImageData, decoder: "pyzbar" | "zxing-cpp"): QrHit[] {
  const res = jsQR(img.data, img.width, img.height, {
    inversionAttempts: decoder === "pyzbar" ? "dontInvert" : "attemptBoth",
  });
  if (!res) return [];
  const l = res.location;
  const pts = [l.topLeftCorner, l.topRightCorner, l.bottomRightCorner, l.bottomLeftCorner];
  return [{ payload: res.data, bbox: pts.map((p) => [Math.round(p.x), Math.round(p.y)]) }];
}

/** QShield's text path: half-block characters -> clean bitmap -> standard decode. */
export function decodeHalfBlockText(txt: string): string | null {
  const bits = halfBlockToBitmap(txt);
  const box = 6, pad = 24;
  const h = bits.length, w = bits[0]?.length ?? 0;
  const W = w * box + pad * 2, H = h * box + pad * 2;
  const data = new Uint8ClampedArray(W * H * 4).fill(255);
  for (let r = 0; r < h; r++)
    for (let c = 0; c < w; c++)
      if (bits[r][c])
        for (let y = 0; y < box; y++)
          for (let x = 0; x < box; x++) {
            const i = ((pad + r * box + y) * W + pad + c * box + x) * 4;
            data[i] = data[i + 1] = data[i + 2] = 0;
          }
  const res = jsQR(data, W, H, { inversionAttempts: "dontInvert" });
  return res?.data ?? null;
}
