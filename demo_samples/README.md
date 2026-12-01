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

All brands, senders and hosts are fictional ("Northwind Bank", "Contoso
College") on the reserved `.example` TLD, never live phishing infrastructure.
`index.json` follows the `Sample` schema in `docs/api/openapi.yaml`; the backend
(S4) serves this folder under `/api/samples` and the dashboard (S5) shows it as
one-click demo buttons.
