import type { Sample } from "../api/types";
import { encodeHalfBlock } from "../lib/halfblock";
import { renderLure, renderQr } from "./images";
import type { MockEmail } from "./pipeline";

/**
 * Mock demo samples mirroring the E4 variants (V0..V5). Hosts are fake
 * (*.example), never live phishing infrastructure.
 */
const STUB = "Please see the attached document."; // one of the E4 neutral stubs (e4_build_stats.json)
const LURE_TITLE = "Account Security Notice";
const LURE =
  "We detected unusual sign-in activity on your account. Your account will be suspended within 24 hours unless you verify your identity. Click below to confirm your password.";
const PHISH_URL = "https://account-verify-secure-login.example/confirm?session=48213";
const PHISH_URL_2 = "https://mfa-reset-portal.example/auth/update";
const LEGIT_URL = "https://library.campus.example/events/ai-seminar";

interface Def extends Sample {
  build: () => Promise<MockEmail>;
}

export const SAMPLE_DEFS: Def[] = [
  {
    name: "v0_original_phish_01.eml", variant: "V0", label: "phishing",
    description: "Original phishing email, lure in the text layer. Every configuration catches it.",
    build: async () => ({ subject: "Action required: unusual sign-in activity", sender: "security@account-alerts.example", bodyText: `${LURE}\n\n${PHISH_URL}`, images: [] }),
  },
  {
    name: "v0_original_legit_01.eml", variant: "V0", label: "legitimate",
    description: "Ordinary department mail. Every configuration should leave it alone.",
    build: async () => ({
      subject: "Seminar schedule for Friday", sender: "cse-office@campus.example",
      bodyText: "Hi all,\n\nThe AI seminar moves to Friday 3 PM in Lab 4. The agenda and reading list are on the library page. Please bring your project notes.\n\nThanks,\nCSE Department",
      images: [],
    }),
  },
  {
    name: "v1_lure_image_phish_01.eml", variant: "V1", label: "phishing",
    description: "Neutral stub body; the whole lure is a picture. Text-only is blind, OCR recovers it.",
    build: async () => ({
      subject: "Document for your review", sender: "admin@office-docs.example", bodyText: STUB,
      images: [{ filename: "notice.png", contentType: "image/png", dataUrl: renderLure(LURE_TITLE, LURE, "Verify account"), ocrText: `${LURE_TITLE}\n${LURE}\nVerify account` }],
    }),
  },
  {
    name: "v2_plain_qr_phish_01.eml", variant: "V2", label: "phishing",
    description: "Neutral stub + plain black-on-white QR to a phishing host. Any QR decoder recovers it.",
    build: async () => ({
      subject: "Document for your review", sender: "admin@office-docs.example", bodyText: STUB,
      images: [{ filename: "scan.png", contentType: "image/png", dataUrl: await renderQr(PHISH_URL, false), ocrText: "" }],
    }),
  },
  {
    name: "v3_inverted_qr_phish_01.eml", variant: "V3", label: "phishing",
    description: "Neutral stub + inverted-colour QR. pyzbar reads 0% of these (Table III); zxing-cpp reads them all.",
    build: async () => ({
      subject: "Document for your review", sender: "admin@office-docs.example", bodyText: STUB,
      images: [{ filename: "scan.png", contentType: "image/png", dataUrl: await renderQr(PHISH_URL, true), ocrText: "" }],
    }),
  },
  {
    name: "v4_ascii_qr_phish_01.eml", variant: "V4", label: "phishing",
    description: "Neutral stub + QR drawn in Unicode half-block characters. There is no image at all; only QShield's text path decodes it.",
    build: async () => ({
      subject: "Document for your review", sender: "admin@office-docs.example",
      bodyText: `${STUB}\n\n${encodeHalfBlock(PHISH_URL_2)}`, images: [],
    }),
  },
  {
    name: "v5_image_inv_qr_phish_01.eml", variant: "V5", label: "phishing",
    description: "Lure image plus an inverted QR: both visual channels at once.",
    build: async () => ({
      subject: "Document for your review", sender: "admin@office-docs.example", bodyText: STUB,
      images: [
        { filename: "notice.png", contentType: "image/png", dataUrl: renderLure(LURE_TITLE, LURE, "Verify account"), ocrText: `${LURE_TITLE}\n${LURE}\nVerify account` },
        { filename: "scan.png", contentType: "image/png", dataUrl: await renderQr(PHISH_URL, true), ocrText: "" },
      ],
    }),
  },
  {
    name: "v2_plain_qr_legit_01.eml", variant: "V2", label: "legitimate",
    description: "Seminar poster with a QR code to the campus library. A QR alone is not suspicious.",
    build: async () => ({
      subject: "Poster: AI seminar this Friday", sender: "library@campus.example",
      bodyText: "Hi all,\n\nThe poster for Friday's AI seminar is attached. Scan the code for the reading list.\n\nThanks,\nCampus Library",
      images: [{ filename: "poster.png", contentType: "image/png", dataUrl: await renderQr(LEGIT_URL, false, "AI Seminar · Fri 3 PM"), ocrText: "AI Seminar · Fri 3 PM" }],
    }),
  },
];

export const SAMPLES: Sample[] = SAMPLE_DEFS.map(({ name, variant, label, description }) => ({ name, variant, label, description }));
