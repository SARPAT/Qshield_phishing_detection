/**
 * Mock-mode scorers. These are transparent keyword/lexical heuristics so the UI
 * works without the backend; they are NOT the paper's trained models
 * (TF-IDF + LR and char n-gram LR run in the Python sidecar).
 */
const sigmoid = (z: number) => 1 / (1 + Math.exp(-z));

const TEXT_WEIGHTS: [RegExp, number][] = [
  [/\bverify\b|\bverification\b/i, 1.2],
  [/\bsuspend(ed)?\b|\blocked\b|\bdeactivat/i, 1.4],
  [/\bpassword\b|\bcredential/i, 1.1],
  [/\burgent\b|\bimmediately\b|\bwithin 24 hours\b|\bexpire/i, 1.1],
  [/\bconfirm\b/i, 0.7],
  [/\baccount\b/i, 0.6],
  [/\bclick (here|below)\b|\blog ?in\b|\bsign ?in\b/i, 0.9],
  [/\bunusual (sign-in )?activity\b|\bunauthori[sz]ed\b/i, 1.2],
  [/\bpayment\b|\binvoice\b|\bfee\b|\brefund\b/i, 0.6],
  [/\bmailbox\b|\bquota\b|\bpayroll\b|\bmfa\b|\b2fa\b/i, 0.7],
  [/\bwinner\b|\bprize\b|\bgift card\b/i, 1.0],
  [/\bseminar\b|\blecture\b|\bschedule\b|\bagenda\b|\bminutes\b/i, -0.9],
  [/\bthanks\b|\bregards\b|\bcheers\b/i, -0.3],
  [/\blibrary\b|\bworkshop\b|\bcampus\b|\bclass\b/i, -0.6],
];

export function textScore(text: string): number {
  let z = -0.85;
  for (const [re, w] of TEXT_WEIGHTS) if (re.test(text)) z += w;
  return sigmoid(z);
}

const URL_TOKENS = /(login|signin|verify|secure|account|update|confirm|wallet|password|auth|reset|billing|pay|unlock|suspend|helpdesk|quota|payroll|redeliver)/gi;

export function urlScore(raw: string): number {
  let u = raw.trim().toLowerCase();
  if (!/^[a-z]+:\/\//.test(u)) u = "http://" + u;
  let host = u, path = "";
  try {
    const p = new URL(u);
    host = p.hostname;
    path = p.pathname + p.search;
  } catch { /* keep raw */ }
  let z = -1.6;
  const toks = (host.match(URL_TOKENS) ?? []).length + 0.5 * (path.match(URL_TOKENS) ?? []).length;
  z += 1.15 * toks;
  z += 0.45 * (host.match(/-/g) ?? []).length;
  if (/\d/.test(host)) z += 0.6;
  if (/^\d+\.\d+\.\d+\.\d+$/.test(host)) z += 2;
  if (host.split(".").length > 3) z += 0.7;
  if (/\.(zip|top|xyz|click|live|cn|ru)$/.test(host)) z += 1.2;
  if (raw.includes("@")) z += 1;
  if (/\.(edu|ac\.in|gov)$/.test(host) || /(^|\.)campus\.example$/.test(host)) z -= 1.2;
  return sigmoid(z);
}

export function looksLikeUrl(payload: string): boolean {
  const p = payload.trim().toLowerCase();
  return p.startsWith("http://") || p.startsWith("https://") || p.startsWith("www.") || (p.includes(".") && !p.includes(" ") && p.length < 2048);
}
