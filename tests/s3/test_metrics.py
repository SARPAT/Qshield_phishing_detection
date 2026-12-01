import numpy as np
import pytest

from qshield.eval.metrics import binary_metrics, mcnemar, mcnemar_exact_p


def test_binary_metrics_counts():
    y = [1, 1, 1, 0, 0, 0]
    s = [0.9, 0.6, 0.2, 0.7, 0.1, 0.4]
    m = binary_metrics(y, s)
    assert (m["tp"], m["fn"], m["fp"], m["tn"]) == (2, 1, 1, 2)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["fpr"] == pytest.approx(1 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert 0 <= m["roc_auc"] <= 1


def test_single_class_auc_is_none():
    assert binary_metrics([1, 1], [0.2, 0.9])["roc_auc"] is None


@pytest.mark.parametrize("b,c,p", [(0, 0, 1.0), (7, 0, 0.015625), (31, 47, 0.0888)])
def test_mcnemar_exact(b, c, p):
    assert mcnemar_exact_p(b, c) == pytest.approx(p, abs=5e-4)


def test_mcnemar_matches_scipy_and_paper():
    scipy = pytest.importorskip("scipy.stats")
    for b, c in [(338, 43), (467, 8), (31, 47), (12, 19)]:
        assert mcnemar_exact_p(b, c) == pytest.approx(scipy.binomtest(min(b, c), b + c, .5).pvalue, rel=1e-9)
    assert mcnemar_exact_p(338, 43) < 1e-4          # paper: C4 vs C3 on V3/V4


def test_mcnemar_from_predictions():
    y = np.array([1, 1, 0, 0])
    r = mcnemar(y, [1, 1, 0, 1], [0, 1, 0, 0])
    assert r["A_right_B_wrong"] == 1 and r["A_wrong_B_right"] == 1
