"""Small image helpers shared by the decoders and OCR."""
from __future__ import annotations

import numpy as np


def to_gray(img: np.ndarray) -> np.ndarray:
    """BGR / BGRA / gray uint8 array -> contiguous gray uint8 array."""
    import cv2

    if img is None:
        raise ValueError("image is None")
    if img.dtype != np.uint8:
        img = np.clip(img, 0, 255).astype(np.uint8)
    if img.ndim == 2:
        g = img
    elif img.shape[2] == 4:
        g = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
    elif img.shape[2] == 3:
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        g = img[..., 0]
    return np.ascontiguousarray(g)


def otsu(g: np.ndarray) -> np.ndarray:
    import cv2

    return cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]


def pad(g: np.ndarray, k: int = 40, value: int = 255) -> np.ndarray:
    import cv2

    return cv2.copyMakeBorder(g, k, k, k, k, cv2.BORDER_CONSTANT, value=value)


def bbox_int(points) -> list[list[int]]:
    return [[round(float(x)), round(float(y))] for x, y in points]
