# Results: paper vs repository

Status on 2026-12-01. Owner: stream S3. How to run everything: `experiments/README.md`.

| Experiment | Paper table | Committed outputs vs paper | Rerun from this repo's scripts |
|------------|-------------|----------------------------|--------------------------------|
| E1 text | Table I | match (S1 to confirm on retrain) | S1, needs Hugging Face data |
| E2 URL | Table II | match | S1, needs UCI data |
| E3 QR decoders | Table III | **match exactly** | script ready; synthetic smoke run done; real rerun pending dataset |
| E4 evasion | Table IV | **match exactly** (max abs delta 0.000 over 72 cells) | script ready; synthetic smoke run done; real rerun pending dataset + models |
| Learned fusion | future work (Sec. VI) | n/a | script ready; numbers pending E4 rerun |

"Committed outputs" are the files in `experiments/*/outputs/` from the original
Colab run. `qshield.eval.e4.paper_comparison()` checks them cell by cell against
`qshield/eval/paper_values.py`, which transcribes Tables III and IV of the paper.

## E3: decode success (%), 1,000 codes per variant (Table III)

| Variant | pyzbar | OpenCV | zxing-cpp | Rerun (real data) |
|---------|-------:|-------:|----------:|-------------------|
| Plain | 100.0 | 98.3 | 100.0 | pending |
| Inverted colour | 0.0 | 0.0 | 100.0 | pending |
| Logo-embedded | 91.9 | 98.0 | 100.0 | pending |
| Styled | 100.0 | 99.3 | 100.0 | pending |
| ASCII (rendered screenshot) | 11.1 | 63.1 | 100.0 | pending |
| All | 60.6 | 71.7 | 100.0 | pending |

Library versions in the paper run: OpenCV 5.0.0, zxing-cpp 3.1.1, pyzbar 0.1.9.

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

### What the rerun will differ on, and why

The E4 script now sends every email through `QShieldPipeline.analyze_all()`,
the code the demo runs, instead of the notebook's hand-routed scoring. Expect
small deviations, not a different story:

1. **OCR on QR images.** The pipeline OCRs every image, including QR images on
   V2/V3/V5; the notebook only OCR'd the lure image. Tesseract output on a QR
   code is a few junk characters, which may move C2-C4 scores slightly.
2. **URL model.** The notebook's E4 URL model scored F1 0.8201 against E2's
   0.8212 (liblinear randomness). The rerun uses S1's `models-v1` artifact.
3. **Visual components.** With `--reference-visual` the OCR and decoder calls are
   the paper's exactly; without it they are S2's production versions.

## Learned fusion (paper future work)

Max fusion (Eq. 3) adds the URL model's false positives to the text model's:
FPR rises from 0.164 to 0.250 on V2-V4 and from 0.020 to 0.114 on V5.
`qshield.eval.learned_fusion.LearnedFusion` is a logistic regression on
`[p_text, p_url, url_applicable]`, trained on a disjoint E4-style sample from
the E1/E2 validation splits (seed 23), and plugs into the pipeline through the
`Fusion` protocol (`QShieldPipeline(..., fusion=LearnedFusion.load(path))`).

| Variant (C4) | Max fusion recall / FPR / F1 | Learned fusion recall / FPR / F1 | McNemar p |
|--------------|------------------------------|----------------------------------|-----------|
| V0 to V5 | from Table IV | pending rerun | pending |

Results land in `experiments/e4_evasion/outputs/rerun/e4_learned_fusion.csv`
and this table is filled from it.
