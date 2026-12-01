import re
from email import policy
from email.parser import BytesParser

from ..contracts import EmailImage, ParsedEmail

_HREF = re.compile(r'href=["\']([^"\']+)["\']', re.I)
_TAG = re.compile(r"<[^>]+>")


class MinimalEmlParser:
    def parse_eml(self, raw: bytes) -> ParsedEmail:
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        texts, links, images = [], [], []
        for part in msg.walk():
            ctype = part.get_content_type()
            if part.is_multipart():
                continue
            if ctype.startswith("image/"):
                images.append(EmailImage(part.get_filename() or f"image{len(images)}", ctype,
                                         part.get_payload(decode=True) or b""))
            elif ctype == "text/plain" and part.get_content_disposition() != "attachment":
                texts.append(part.get_content())
            elif ctype == "text/html" and part.get_content_disposition() != "attachment":
                html = part.get_content()
                links += _HREF.findall(html)
                if not any(True for p in msg.walk() if p.get_content_type() == "text/plain"):
                    texts.append(_TAG.sub(" ", html))
        return ParsedEmail(subject=str(msg.get("subject", "")), sender=str(msg.get("from", "")),
                           body_text="\n".join(texts).strip(), images=images, links=links)
