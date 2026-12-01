import numpy as np
import pytest
from PIL import Image

from qshield.contracts import QrSource
from qshield.visual import build_image_decoders
from qshield.visual.qr import CascadeDecoder, normalization_cascade

from .helpers import URL, VARIANTS, pil_to_bgr

DEC = build_image_decoders()
needs_all = pytest.mark.skipif(set(DEC) != {"zxing-cpp", "pyzbar", "opencv"}, reason="native QR libs missing")


@needs_all
@pytest.mark.parametrize("variant", list(VARIANTS))
def test_zxing_reads_every_e3_variant(variant):
    img = pil_to_bgr(VARIANTS[variant]())
    got = DEC["zxing-cpp"].decode_image(img, 3)
    assert [q.payload for q in got] == [URL]
    q = got[0]
    assert q.source == QrSource.IMAGE and q.decoder == "zxing-cpp" and q.image_index == 3
    assert len(q.bbox) == 4 and all(len(p) == 2 for p in q.bbox)
    h, w = img.shape[:2]
    assert all(-2 <= x <= w + 2 and -2 <= y <= h + 2 for x, y in q.bbox)


@needs_all
def test_e3_pattern_pyzbar_blind_to_inverted():
    """Paper Table III: pyzbar 0% on inverted-colour codes, 100% on plain."""
    assert [q.payload for q in DEC["pyzbar"].decode_image(pil_to_bgr(VARIANTS["plain"]()), 0)] == [URL]
    assert DEC["pyzbar"].decode_image(pil_to_bgr(VARIANTS["inverted_color"]()), 0) == []
    assert DEC["opencv"].decode_image(pil_to_bgr(VARIANTS["inverted_color"]()), 0) == []


@needs_all
@pytest.mark.parametrize("name", ["pyzbar", "opencv"])
def test_baselines_read_plain_with_bbox(name):
    got = DEC[name].decode_image(pil_to_bgr(VARIANTS["plain"]()), 0)
    assert got and got[0].payload == URL and got[0].decoder == name
    assert got[0].bbox and len(got[0].bbox) == 4


@needs_all
def test_bbox_locates_code_in_larger_image():
    canvas = Image.new("RGB", (900, 600), "white")
    code = VARIANTS["plain"]()
    canvas.paste(code, (500, 150))
    q = DEC["zxing-cpp"].decode_image(pil_to_bgr(canvas), 0)[0]
    xs, ys = [p[0] for p in q.bbox], [p[1] for p in q.bbox]
    w = code.size[0]
    assert 500 <= min(xs) and max(xs) <= 500 + w and 150 <= min(ys) and max(ys) <= 150 + w
    assert q.bbox[0][0] < q.bbox[1][0] and q.bbox[0][1] < q.bbox[3][1]   # TL, TR, BR, BL order


@needs_all
def test_multiple_codes_in_one_image():
    a, b = VARIANTS["plain"]("https://one.example/a"), VARIANTS["plain"]("https://two.example/b")
    canvas = Image.new("RGB", (a.size[0] + b.size[0] + 40, max(a.size[1], b.size[1])), "white")
    canvas.paste(a, (0, 0))
    canvas.paste(b, (a.size[0] + 40, 0))
    got = {q.payload for q in DEC["zxing-cpp"].decode_image(pil_to_bgr(canvas), 0)}
    assert got == {"https://one.example/a", "https://two.example/b"}


@needs_all
def test_no_false_positive_on_blank_and_gray_inputs():
    blank = np.full((200, 300, 3), 255, np.uint8)
    for d in DEC.values():
        assert d.decode_image(blank, 0) == []
        assert d.decode_image(blank[..., 0], 0) == []     # grayscale input works too


@needs_all
def test_normalization_cascade_rescues_pyzbar_on_inverted():
    img = pil_to_bgr(VARIANTS["inverted_color"]())
    got, step = normalization_cascade(img, [DEC["pyzbar"]])
    assert [q.payload for q in got] == [URL] and step != "raw_gray"
    assert CascadeDecoder([DEC["pyzbar"]]).decode_image(img, 1)[0].image_index == 1
