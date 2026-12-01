import { describe, expect, it } from "vitest";
import { encodeHalfBlock, findHalfBlockBlocks } from "../lib/halfblock";
import { decodeHalfBlockText } from "../mock/qr";
import { textScore, urlScore } from "../mock/scorers";
import { parseCsv, tableI, tableIII, tableIV } from "../research/data";

describe("half-block QR (V4)", () => {
  it("round-trips a URL through text characters", () => {
    const url = "https://mfa-reset-portal.example/auth/update";
    const txt = encodeHalfBlock(url);
    expect(txt).toMatch(/[█▀▄]/);
    const body = `Please see the attached document.\n\n${txt}\n\nThanks`;
    const blocks = findHalfBlockBlocks(body);
    expect(blocks).toHaveLength(1);
    expect(decodeHalfBlockText(blocks[0])).toBe(url);
  });
  it("ignores ordinary text", () => {
    expect(findHalfBlockBlocks("hello\nworld")).toHaveLength(0);
  });
});

describe("mock scorers", () => {
  it("separates lure from neutral stub", () => {
    expect(textScore("Your account will be suspended within 24 hours unless you verify your password.")).toBeGreaterThan(0.5);
    expect(textScore("Please see the attached document.")).toBeLessThan(0.5);
  });
  it("scores phishing-looking hosts above campus hosts", () => {
    expect(urlScore("https://account-verify-secure-login.example/confirm")).toBeGreaterThan(0.5);
    expect(urlScore("https://library.campus.example/events/ai-seminar")).toBeLessThan(0.5);
  });
});

describe("research data matches the paper", () => {
  it("Table I", () => {
    expect(tableI.models).toEqual(["TF-IDF + LogReg", "TF-IDF + Linear SVM", "DistilBERT"]);
    expect(tableI.rows.find((r) => r.metric === "F1")!.values[0]).toBeCloseTo(0.9801, 4);
  });
  it("Table III: pyzbar reads 0% of inverted codes, zxing-cpp 100%", () => {
    const inv = tableIII.rows.find((r) => r.variant === "Inverted colour")!;
    expect(inv.values).toEqual([0, 0, 100]);
  });
  it("Table IV: C1 collapses on V1, C4 recovers V3", () => {
    expect(tableIV.get("V1 lure-as-image", "C1 text")!.recall).toBeCloseTo(0.154, 3);
    expect(tableIV.get("V3 inverted QR", "C4 QShield")!.recall).toBeCloseTo(0.83, 3);
  });
  it("parseCsv names the index column", () => {
    expect(parseCsv(",a\nx,1")[0]).toEqual({ name: "x", a: "1" });
  });
});
