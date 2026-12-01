"""Numbers published in the accepted paper (v7), used by the experiment
scripts and docs/RESULTS.md to compare a rerun against the paper."""

# Table III: decode success (%) on 1,000 codes per variant
TABLE_III = {
    "plain":          {"pyzbar": 100.0, "opencv": 98.3, "zxing-cpp": 100.0},
    "inverted_color": {"pyzbar": 0.0,   "opencv": 0.0,  "zxing-cpp": 100.0},
    "logo":           {"pyzbar": 91.9,  "opencv": 98.0, "zxing-cpp": 100.0},
    "styled":         {"pyzbar": 100.0, "opencv": 99.3, "zxing-cpp": 100.0},
    "ascii":          {"pyzbar": 11.1,  "opencv": 63.1, "zxing-cpp": 100.0},
    "ALL":            {"pyzbar": 60.6,  "opencv": 71.7, "zxing-cpp": 100.0},
}

VARIANTS = ["V0", "V1", "V2", "V3", "V4", "V5"]
VARIANT_NAMES = {"V0": "V0 original", "V1": "V1 lure-as-image", "V2": "V2 plain QR",
                 "V3": "V3 inverted QR", "V4": "V4 ASCII QR", "V5": "V5 image+inv QR"}
CONFIGS = ["C1", "C2", "C3", "C4"]
CONFIG_NAMES = {"C1": "C1 text", "C2": "C2 +OCR", "C3": "C3 +OCR+QR (pyzbar)", "C4": "C4 QShield"}

# Table IV: (recall, fpr, f1) per variant x config, n = 1,000 (500/500)
_C1 = (0.154, 0.164, 0.234)
TABLE_IV = {
    "V0": {c: (0.980, 0.012, 0.984) for c in CONFIGS},
    "V1": {"C1": _C1, "C2": (0.928, 0.020, 0.953), "C3": (0.928, 0.020, 0.953), "C4": (0.928, 0.020, 0.953)},
    "V2": {"C1": _C1, "C2": _C1, "C3": (0.830, 0.250, 0.798), "C4": (0.830, 0.250, 0.798)},
    "V3": {"C1": _C1, "C2": _C1, "C3": _C1, "C4": (0.830, 0.250, 0.798)},
    "V4": {"C1": _C1, "C2": _C1, "C3": _C1, "C4": (0.830, 0.250, 0.798)},
    "V5": {"C1": _C1, "C2": (0.928, 0.020, 0.953), "C3": (0.928, 0.020, 0.953), "C4": (0.990, 0.114, 0.941)},
}

# McNemar discordant counts quoted in the text (C4 vs C3 on V3/V4; C4 vs C3 on V5)
MCNEMAR = {"C4_vs_C3_V3": (338, 43), "C4_vs_C3_V4": (338, 43), "C4_vs_C3_V5": (31, 47)}
