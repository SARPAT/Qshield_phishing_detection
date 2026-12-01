# Experiments

Each folder holds the script that reproduces one paper experiment and the
outputs of the run published in the paper (`outputs/`, from the original Colab
run). Scripts write to `outputs/rerun/` by default, so the published numbers are
never overwritten; `docs/RESULTS.md` compares the two.

| Exp | Paper | Script | Needs |
|-----|-------|--------|-------|
| E1 text classifiers | Table I, Figs. 3-4 | S1: `scripts/train_text.py` | emails (Hugging Face) |
| E2 URL classifiers | Table II, Fig. 5 | S1: `scripts/train_url.py` | PhiUSIIL (UCI) |
| E3 QR decoders | Table III, Fig. 6 | `e3_qr/run.py` | `data/urls_clean.parquet` |
| E4 evasion | Table IV, Fig. 7 | `e4_evasion/run.py` | `data/emails_clean.parquet`, `data/urls_with_split.parquet`, models in `models/` |

## Running the full reruns (on a machine with dataset access)

```bash
pip install -e ".[visual,train,dev]" -r requirements/s3-experiments.txt
sudo apt-get install -y tesseract-ocr libzbar0          # or: brew install tesseract zbar
python scripts/prepare_data.py                         # S1: builds data/*.parquet, asserts split sizes
python scripts/fetch_models.py                         # S1: models-v1 release -> models/

python experiments/e3_qr/run.py                        # ~1-2 min on 4 cores
python experiments/e4_evasion/run.py --reference-visual --fusion-train   # ~20-30 min (Tesseract OCR)
```

* `--reference-visual` uses the exact OCR and decoder calls from the paper's
  cells. Without it, E4 uses stream S2's production `qshield.visual`
  components, which is what the demo runs; both are worth reporting.
* `--fusion-train` trains the learned fusion layer (paper future work) on a
  disjoint sample from the E1/E2 **validation** splits, saves
  `models/fusion_learned_lr.joblib`, and reports it against max fusion on the
  E4 test sample (`outputs/rerun/e4_learned_fusion.csv`).
* `--scores outputs/rerun/e4_scores.csv` recomputes tables and figures from
  saved per-email scores without re-running OCR.

## Smoke runs without datasets

`--synthetic` replaces the datasets with generated `*.example` emails and URLs.
It proves the scripts run end to end; the numbers are **not** paper results.

```bash
python experiments/e3_qr/run.py --synthetic --out /tmp/e3
python experiments/e4_evasion/run.py --synthetic --reference-visual --n-per-class 20 --fusion-train \
    --out /tmp/e4 --models-dir /tmp/models
```
