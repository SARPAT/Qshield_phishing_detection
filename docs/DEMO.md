# QShield demo guide (internal college presentation)

A five-minute live demo of the paper's main result: once a phishing lure leaves
the text layer, text-only detection (C1) misses it, and QShield (C4) catches it.

## Before the talk (once, on the demo laptop)

```bash
git pull origin main
python scripts/fetch_models.py           # models-v1 into models/ (sha256-checked)
make up                                  # Docker: postgres, sidecar, backend, dashboard
# no Docker?  make install && make demo  (needs Java 21 + Maven + Node 20)
```

Open http://localhost:5173 and check http://localhost:8080/api/health. The
sidecar health (`http://localhost:8001/v1/health`) must list `tfidf_lr`,
`char_ngram_lr` and `tesseract-*`. If it says `stub_*`, the models are missing:
rerun `fetch_models.py`.

**Fallback if anything breaks:** `cd frontend && npm run dev:mock` runs the
dashboard with recorded results and no backend. Keep the paper PDF open too.

## The script (about 5 minutes)

| # | Click on the Scan page | Say | What the screen shows |
|---|------------------------|-----|-----------------------|
| 1 | Demo sample **V0 phishing** | "A normal phishing email: every detector catches it." | C1 to C4 all phishing (0.96) |
| 2 | **V1 phishing** (lure as image) | "Same text, but pasted as a picture. The text model sees only a harmless one-liner." | C1 legitimate (0.01); C2 to C4 phishing (0.90) thanks to OCR; the OCR text panel shows the recovered lure |
| 3 | **V3 phishing** (inverted QR) | "Now the link hides in a light-on-dark QR code. The common Python decoder, pyzbar, cannot read it." | C1, C2 and C3 legitimate; C4 phishing (1.00); decoded URL and its bounding box on the image |
| 4 | **V4 phishing** (QR made of text characters) | "No image at all: the QR code is drawn with block characters. Image scanners have nothing to scan." | Only C4 decodes it, through the half-block text path (1.00) |
| 5 | **V3 legitimate** | "Does it cry wolf? A real seminar email with a QR code to an arXiv paper." | Legitimate under all four configurations (0.01) |
| 6 | **Research** page | "These match the paper: text-only falls to chance (recall 0.154); QShield recovers 0.83 to 0.99." | Tables I to IV and figures |
| 7 | **Stats** page (optional) | "Rescued by visual: emails only the visual segment caught." | counts from the scans just made |

Verified on 2026-12-02 through the inference sidecar with `models-v1`: every
score above is what `/v1/analyze` returns for the bundled samples.

## Likely questions

* **Why does C4 have a higher false positive rate in Table IV?** Max fusion adds the
  URL model's false alarms to the text model's (FPR 0.164 to 0.250 on V2-V4). The
  learned fusion layer (paper future work) is in `qshield/eval/learned_fusion.py`;
  its numbers are in `docs/RESULTS.md`.
* **Are the demo links real phishing sites?** No. Phishing hosts are fictional
  (`*.example`, reserved by RFC 2606); the legitimate link is a real arXiv paper.
* **Why zxing-cpp?** E3: it decodes 100% of every variant; pyzbar and OpenCV decode
  0% of inverted codes.
* **Is the text model DistilBERT?** The demo uses TF-IDF + logistic regression
  (F1 0.980, not significantly different from DistilBERT's 0.985, McNemar p = 0.164)
  because it runs on a laptop CPU in milliseconds.
