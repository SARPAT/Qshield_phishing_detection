import io

import pytest
import qrcode

from qshield.contracts import QrSource
from qshield.visual import build_halfblock_reader
from qshield.visual.halfblock import HalfBlockReader, ascii_to_img, find_blocks

from .helpers import URL, ascii_text, full_block_text

R = build_halfblock_reader()
pytestmark = pytest.mark.skipif(not isinstance(R, HalfBlockReader), reason="no QR decoder installed")


def test_roundtrip_reference_generator():
    got = R.decode_text(ascii_text())
    assert [q.payload for q in got] == [URL]
    assert got[0].source == QrSource.TEXT and got[0].decoder == "halfblock" and got[0].bbox is None


@pytest.mark.parametrize("invert", [False, True])
def test_roundtrip_qrcode_print_ascii(invert):
    q = qrcode.QRCode(border=1)
    q.add_data(URL)
    buf = io.StringIO()
    q.print_ascii(out=buf, invert=invert)
    assert [x.payload for x in R.decode_text(buf.getvalue())] == [URL]


def test_embedded_in_email_body_with_indent_and_two_codes():
    a, b = "https://first.example/x", "https://second.example/y"
    indented = "\n".join("    " + ln for ln in ascii_text(b).split("\n"))
    body = f"Dear user,\nScan to keep access:\n\n{ascii_text(a)}\n\nOr this one:\n{indented}\nThanks, IT"
    assert len(find_blocks(body)) == 2
    assert [q.payload for q in R.decode_text(body)] == [a, b]


def test_nbsp_crlf_and_reply_quoting():
    txt = ascii_text().replace(" ", " ").replace("\n", "\r\n")
    assert [q.payload for q in R.decode_text("hello\r\n" + txt)] == [URL]
    quoted = "\n".join("> " + ln for ln in ascii_text().split("\n"))
    assert [q.payload for q in R.decode_text("On Mon someone wrote:\n" + quoted)] == [URL]


@pytest.mark.parametrize("width", [1, 2])
def test_full_block_style(width):
    assert [q.payload for q in R.decode_text(full_block_text(width=width))] == [URL]


def test_no_false_positives():
    body = "Quarterly report\n" + "\n".join(["█" * 40, "▀" * 40, "▄▄ progress 50%", "█" * 40] * 3) + "\nRegards"
    assert R.decode_text(body) == []
    assert R.decode_text("") == [] and R.decode_text("plain text only") == []


def test_ascii_to_img_reference_bitmap_decodes():
    img = ascii_to_img(ascii_text(), box=8)
    assert img.dtype.name == "uint8" and img.ndim == 2
    assert img[:40].min() == 255                      # padded quiet zone
    assert [t for t, _ in R.decoders[0].read(img)] == [URL]
