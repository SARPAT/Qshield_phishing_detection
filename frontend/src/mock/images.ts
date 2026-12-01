import QRCode from "qrcode";

/** Browser-side renderers for the synthetic evasion images used by mock mode (V1..V5). */

function canvas(w: number, h: number) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d")!;
  return { c, ctx };
}

function wrap(ctx: CanvasRenderingContext2D, text: string, maxW: number): string[] {
  const out: string[] = [];
  for (const para of text.split("\n")) {
    let line = "";
    for (const w of para.split(" ")) {
      const t = line ? `${line} ${w}` : w;
      if (ctx.measureText(t).width > maxW && line) {
        out.push(line);
        line = w;
      } else line = t;
    }
    out.push(line);
  }
  return out;
}

/** V1: the lure text rendered into an image, as in E4 (render_lure). */
export function renderLure(title: string, body: string, button: string): string {
  const W = 620;
  const { c, ctx } = canvas(W, 340);
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, W, 340);
  ctx.fillStyle = "#1e3a8a";
  ctx.fillRect(0, 0, W, 64);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 24px Arial, sans-serif";
  ctx.fillText(title, 28, 41);
  ctx.fillStyle = "#111827";
  ctx.font = "18px Arial, sans-serif";
  const lines = wrap(ctx, body, W - 56);
  lines.forEach((l, i) => ctx.fillText(l, 28, 104 + i * 27));
  const by = 104 + lines.length * 27 + 14;
  ctx.fillStyle = "#dc2626";
  ctx.fillRect(28, by, 230, 46);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 18px Arial, sans-serif";
  ctx.fillText(button, 46, by + 29);
  return c.toDataURL("image/png");
}

/** V2 / V3: a QR code image. Inverted uses the paper's colours (E4 Cell). */
export async function renderQr(url: string, inverted: boolean, caption?: string): Promise<string> {
  const qrCanvas = document.createElement("canvas");
  await QRCode.toCanvas(qrCanvas, url, {
    errorCorrectionLevel: "M",
    margin: 4,
    scale: 6,
    color: inverted ? { dark: "#ebe18cff", light: "#192355ff" } : { dark: "#000000ff", light: "#ffffffff" },
  });
  if (!caption) return qrCanvas.toDataURL("image/png");
  const pad = 20;
  const W = qrCanvas.width + pad * 2;
  const { c, ctx } = canvas(W, qrCanvas.height + 64);
  ctx.fillStyle = inverted ? "#192355" : "#ffffff";
  ctx.fillRect(0, 0, c.width, c.height);
  ctx.drawImage(qrCanvas, pad, pad);
  ctx.fillStyle = inverted ? "#ebe18c" : "#111827";
  ctx.font = "bold 16px Arial, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(caption, W / 2, qrCanvas.height + pad + 26);
  return c.toDataURL("image/png");
}

export function loadImageData(src: string): Promise<{ data: ImageData; width: number; height: number } | null> {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      const { ctx } = canvas(img.naturalWidth, img.naturalHeight);
      ctx.drawImage(img, 0, 0);
      try {
        resolve({ data: ctx.getImageData(0, 0, img.naturalWidth, img.naturalHeight), width: img.naturalWidth, height: img.naturalHeight });
      } catch {
        resolve(null);
      }
    };
    img.onerror = () => resolve(null);
    img.src = src;
  });
}

export function fileToDataUrl(file: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result));
    r.onerror = () => reject(r.error);
    r.readAsDataURL(file);
  });
}
