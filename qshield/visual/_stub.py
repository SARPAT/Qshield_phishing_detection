class NullOcr:
    def image_to_text(self, image_bgr):
        return ""


class NullHalfBlockReader:
    def decode_text(self, body):
        return []
