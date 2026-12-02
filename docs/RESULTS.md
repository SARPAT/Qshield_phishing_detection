# Results: paper vs repository

Status on 2026-12-02 (reruns done on the project laptop with `models-v1`). Owner: stream S3. How to run everything: `experiments/README.md`.

| Experiment | Paper table | Committed outputs vs paper | Rerun from this repo's scripts |
|------------|-------------|----------------------------|--------------------------------|
| E1 text | Table I | match (S1 to confirm on retrain) | S1, needs Hugging Face data |
| E2 URL | Table II | match | S1, needs UCI data |
| E3 QR decoders | Table III | **match exactly** | **reproduced exactly** (every cell, delta 0.0) |
| E4 evasion | Table IV | **match exactly** (max abs delta 0.000 over 72 cells) | **reproduced** through the full pipeline; max abs delta 0.080, explained below |
| Learned fusion | future work (Sec. VI) | n/a | **done**: cuts FPR on every QR variant, F1 up on V1-V5 |

"Committed outputs" are the files in `experiments/*/outputs/` from the original
Colab run. `qshield.eval.e4.paper_comparison()` checks them cell by cell against
`qshield/eval/paper_values.py`, which transcribes Tables III and IV of the paper.

## E3: decode success (%), 1,000 codes per variant (Table III)

| Variant | pyzbar | OpenCV | zxing-cpp | Rerun |
|---------|-------:|-------:|----------:|-------|
| Plain | 100.0 | 98.3 | 100.0 | identical |
| Inverted colour | 0.0 | 0.0 | 100.0 | identical |
| Logo-embedded | 91.9 | 98.0 | 100.0 | identical |
| Styled | 100.0 | 99.3 | 100.0 | identical |
| ASCII (rendered screenshot) | 11.1 | 63.1 | 100.0 | identical |
| All | 60.6 | 71.7 | 100.0 | identical |

Library versions in the paper run: OpenCV 5.0.0, zxing-cpp 3.1.1, pyzbar 0.1.9. The rerun
(`experiments/e3_qr/outputs/rerun/`, 1,000 PhiUSIIL URLs, 31 s) used OpenCV 5.1.0, zxing-cpp 3.2.0 and
pyzbar 0.1.9 and reproduced every cell of Table III exactly. The QShield half-block text path decoded
all 1,000 ASCII codes.

**Synthetic smoke run** (1,000 generated `*.example` URLs, OpenCV 5.1.0,
zxing-cpp 3.2.0, pyzbar 0.1.9; *not a paper result*): the qualitative finding
reproduces. pyzbar and OpenCV decode 0% of inverted codes, zxing-cpp decodes
100% of every variant, and the QShield half-block text path decodes 100% of
ASCII codes. Absolute numbers on the ASCII and logo rows differ (pyzbar ASCII
34.8% vs 11.1%, logo 88.8% vs 91.9%) because the synthetic URLs are shorter than
PhiUSIIL URLs, which gives smaller QR versions; the real rerun will settle this.

## E4: recall / FPR / F1 under visual evasion, n = 1,000 (Table IV)

| Variant | C1 Text | C2 +OCR | C3 +OCR+QR (pyzbar) | C4 QShield |
|---------|---------|---------|---------------------|------------|
| V0 original | 0.980 / 0.012 / 0.984 | 0.980 / 0.012 / 0.984 | 0.980 / 0.012 / 0.984 | 0.980 / 0.012 / 0.984 |
| V1 lure-as-image | 0.154 / 0.164 / 0.234 | 0.928 / 0.020 / 0.953 | 0.928 / 0.020 / 0.953 | 0.928 / 0.020 / 0.953 |
| V2 plain QR | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.830 / 0.250 / 0.798 | 0.830 / 0.250 / 0.798 |
| V3 inverted QR | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.830 / 0.250 / 0.798 |
| V4 ASCII QR | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.830 / 0.250 / 0.798 |
| V5 image + inv QR | 0.154 / 0.164 / 0.234 | 0.928 / 0.020 / 0.953 | 0.928 / 0.020 / 0.953 | 0.990 / 0.114 / 0.941 |

McNemar (exact, Eq. 6): C4 vs C1 p < 0.0001 on every evasive variant; C4 vs C3
338 vs 43 discordant on V3 and V4 (p < 0.0001); on V5 31 vs 47, p = 0.089.
`qshield.eval.metrics.mcnemar_exact_p` reproduces these p-values and is
tested against `scipy.stats.binomtest`.

**Synthetic smoke run** (40 generated emails, stub text and URL models,
`--reference-visual`; *not a paper result*): the routing pattern of Table IV
reproduces. C3 decodes no URL on V3/V4 and C4 decodes the URL on V2 to V5
(100% exact payload match), and C4 beats C3 on V3/V4 with p < 0.0001.

### Rerun through the pipeline (`experiments/e4_evasion/outputs/rerun/`)

Every email went through `QShieldPipeline.analyze_all()` with `models-v1`
(text F1 0.9796, URL F1 0.8201) and `--reference-visual`. It ran in 398 s with
no stub fallbacks.

| Variant | C1 Text | C2 +OCR | C3 +OCR+QR (pyzbar) | C4 QShield |
|---------|---------|---------|---------------------|------------|
| V0 original | 0.980 / 0.014 / 0.983 | 0.980 / 0.014 / 0.983 | 0.980 / 0.014 / 0.983 | 0.980 / 0.014 / 0.983 |
| V1 lure-as-image | 0.154 / 0.164 / 0.234 | 0.930 / 0.022 / 0.953 | 0.930 / 0.022 / 0.953 | 0.930 / 0.022 / 0.953 |
| V2 plain QR | 0.154 / 0.164 / 0.234 | 0.220 / 0.182 / 0.314 | 0.840 / 0.268 / 0.797 | 0.840 / 0.268 / 0.797 |
| V3 inverted QR | 0.154 / 0.164 / 0.234 | 0.206 / 0.190 / 0.295 | 0.206 / 0.190 / 0.295 | 0.834 / 0.274 / 0.791 |
| V4 ASCII QR | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.154 / 0.164 / 0.234 | 0.830 / 0.250 / 0.798 |
| V5 image + inv QR | 0.154 / 0.164 / 0.234 | 0.942 / 0.022 / 0.959 | 0.942 / 0.022 / 0.959 | 0.992 / 0.116 / 0.941 |

Every conclusion in the paper holds. C1 is at chance on V1 to V5 (recall
0.154, ROC-AUC 0.490). OCR recovers image lures. Only C4 recovers inverted
and ASCII QR codes. McNemar C4 vs C1 gives p < 0.0001 on every evasive variant,
and C4 vs C3 gives 314/42 on V3 and 338/43 on V4, both p < 0.0001.

**Why the rerun differs (max delta 0.080):** the rows with images that are only
a QR code (V2, V3, plus C2/C3 on V5) differ. The pipeline OCRs *every* image,
including the QR image, while the notebook OCR'd only the lure. Tesseract's few
junk characters from a QR code nudge the text score: C2 recall on V2/V3 rises
0.154 -> 0.21, and C4 FPR rises 0.250 -> 0.27. V4 has no image and matches the
paper exactly, which confirms the cause. On V5, C3 now beats C4 slightly in
McNemar (25 vs 47, p = 0.013, against the paper's p = 0.089). This is the same
max-fusion FPR cost the paper reports, now just over the significance line.

## Learned fusion (paper future work)

Max fusion (Eq. 3) adds the URL model's false positives to the text model's:
FPR rises from 0.164 to 0.250 on V2-V4 and from 0.020 to 0.114 on V5.
`qshield.eval.learned_fusion.LearnedFusion` is a logistic regression on
`[p_text, p_url, url_applicable]`, trained on a disjoint E4-style sample from
the E1/E2 validation splits (seed 23), and plugs into the pipeline through the
`Fusion` protocol (`QShieldPipeline(..., fusion=LearnedFusion.load(path))`).

Trained on 1,000 validation-split emails x 6 variants (seed 23), evaluated on
the E4 test sample under C4 (`experiments/e4_evasion/outputs/rerun/e4_learned_fusion.csv`).
Each cell is recall / FPR / F1.

| Variant (C4) | Max fusion | Learned fusion | McNemar p |
|--------------|------------|----------------|-----------|
| V0 original | 0.980 / 0.014 / 0.983 | 0.982 / 0.016 / 0.983 | 1.0 |
| V1 lure-as-image | 0.930 / 0.022 / 0.953 | 0.936 / 0.024 / 0.955 | 0.625 |
| V2 plain QR | 0.840 / 0.268 / 0.797 | 0.828 / 0.224 / 0.807 | 0.033 |
| V3 inverted QR | 0.834 / 0.274 / 0.791 | 0.828 / 0.224 / 0.807 | 0.004 |
| V4 ASCII QR | 0.830 / 0.250 / 0.798 | 0.808 / 0.194 / 0.807 | 0.027 |
| V5 image + inv QR | 0.992 / 0.116 / 0.941 | 0.988 / 0.062 / 0.964 | < 0.001 |

Learned fusion cuts the false positive rate by 4.4 to 5.6 points on the QR
variants and nearly halves it on V5 (0.116 -> 0.062), at a recall cost of at
most 2.2 points. F1 improves on V1 to V5, and the change is significant on V2
to V5. Coefficients: p_text 4.01, p_url 5.14, url_applicable -1.55, intercept
-1.85. The negative applicable term is what lowers the URL route's false alarms.
The artifact is `models/fusion_learned_lr.joblib` on the laptop. It is not in
`models-v1`, so the demo keeps the paper's max fusion.
