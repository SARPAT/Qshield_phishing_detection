import QRCode from "qrcode";

/**
 * Unicode half-block QR, exactly as in the paper's V4 variant (E3/E4 cells):
 * qrcode ECC M, 4-module quiet zone, two module rows per text line,
 * (top, bottom) -> "█" | "▀" | "▄" | " ".
 */
export function encodeHalfBlock(text: string): string {
  const qr = QRCode.create(text, { errorCorrectionLevel: "M" });
  const n = qr.modules.size;
  const border = 4;
  const size = n + border * 2;
  const dark = (r: number, c: number) => {
    const rr = r - border, cc = c - border;
    return rr >= 0 && cc >= 0 && rr < n && cc < n && qr.modules.get(rr, cc) === 1;
  };
  const rows = size % 2 ? size + 1 : size;
  const lines: string[] = [];
  for (let r = 0; r < rows; r += 2) {
    let line = "";
    for (let c = 0; c < size; c++) {
      const a = r < size && dark(r, c), b = r + 1 < size && dark(r + 1, c);
      line += a && b ? "█" : a ? "▀" : b ? "▄" : " ";
    }
    lines.push(line);
  }
  return lines.join("\n");
}

const HB = /[█▀▄]/g;

/** Find runs of consecutive lines that look like a half-block QR. */
export function findHalfBlockBlocks(body: string): string[] {
  const lines = body.split(/\r?\n/);
  const blocks: string[] = [];
  let cur: string[] = [];
  const flush = () => {
    const txt = cur.join("\n");
    if ((txt.match(HB) ?? []).length > 50) blocks.push(txt);
    cur = [];
  };
  for (const l of lines) {
    if (/^[█▀▄ ]+$/.test(l) && /[█▀▄]/.test(l)) cur.push(l);
    else if (cur.length && l.trim() === "" && cur.length < 4) cur.push(l);
    else flush();
  }
  flush();
  return blocks;
}

/** Parse half-block text into a boolean module bitmap (true = dark). */
export function halfBlockToBitmap(txt: string): boolean[][] {
  const lines = txt.split("\n");
  const w = Math.max(...lines.map((l) => [...l].length));
  const rows: boolean[][] = [];
  for (const l of lines) {
    const chars = [...l.padEnd(w, " ")];
    rows.push(chars.map((c) => c === "█" || c === "▀"));
    rows.push(chars.map((c) => c === "█" || c === "▄"));
  }
  return rows;
}
