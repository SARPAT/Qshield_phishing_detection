# demo_samples/

Bundled `.eml` files for the live demo, produced by stream S3
(`python -m qshield.synth.demo_samples`). `index.json` lists them using the
`Sample` schema from `docs/api/openapi.yaml`:

```json
[{"name": "v3_inverted_qr_phish_01.eml", "variant": "V3", "label": "phishing",
  "description": "Neutral stub body + inverted-colour QR code pointing to a phishing host"}]
```

The backend (S4) serves this folder under `/api/samples`; the dashboard (S5)
shows it as one-click demo buttons. Hostnames must be from the PhiUSIIL test
split or clearly fake (e.g. `*.example`), never live phishing infrastructure.
