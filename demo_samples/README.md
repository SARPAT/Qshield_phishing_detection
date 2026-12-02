# demo_samples/

Bundled `.eml` files for the live demo, produced by stream S3:

```bash
python -m qshield.synth.demo_samples      # deterministic; rewrites the 12 files + index.json
```

One phishing and one legitimate email for each E4 variant:

| Variant | What the email contains | Expected (with real models) |
|---------|-------------------------|-----------------------------|
| V0 | lure as plain text | every configuration catches it |
| V1 | neutral stub + lure rendered as an image | C1 misses, C2-C4 catch it via OCR |
| V2 | stub + plain QR image | C1/C2 miss, C3 and C4 catch it via the URL |
| V3 | stub + inverted-colour QR | only C4 (zxing-cpp) reads it; pyzbar sees nothing |
| V4 | stub + QR drawn with Unicode half blocks, as text | only C4's text path reads it |
| V5 | lure image + inverted QR (inline `cid:` HTML) | C2-C4 via OCR; C4 adds the URL |

Brands and senders are fictional ("Northwind Bank", "Contoso College") on the
reserved `.example` TLD. The phishing QR codes point to a fictional `.example`
host, never live phishing infrastructure. The legitimate ones point to a real,
benign page (arXiv 2402.13871, the survey the paper cites): the URL model scores
unseen `.example` hosts around 0.8, which would make legitimate samples look
like false alarms. Every evasive variant uses the same neutral stub ("Please
see the attached notice.", text score 0.01).

Verdicts with `models-v1` (score in brackets): C1 says legitimate on every
phishing V1-V5 sample (0.01); C4 says phishing on all of them (0.90-1.00);
every legitimate sample is legitimate under all four configurations (<= 0.10).
`index.json` follows the `Sample` schema in `docs/api/openapi.yaml`; the backend
(S4) serves this folder under `/api/samples` and the dashboard (S5) shows it as
one-click demo buttons.

## live/

Three extra emails for uploading by hand on the Scan page (not in `index.json`,
so they are not one-click buttons). Regenerate with `python -m qshield.synth.live_demo`.

| File | What it is | Verdict with `models-v1` (C1 / C4) |
|------|------------|-------------------------------------|
| `1_legit_guest_lecture.eml` | lecture notice, plain QR to arXiv | legitimate 0.07 / legitimate 0.07 |
| `2_phish_payroll_image_qr.eml` | payroll lure as image + inverted QR | legitimate 0.01 / phishing 1.00 |
| `3_phish_parcel_text_qr.eml` | neutral text + QR drawn in Unicode blocks | legitimate 0.01 / phishing 0.88 |
