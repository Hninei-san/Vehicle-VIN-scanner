"""Extract 17-character VINs from OCR results."""

import io
import re
import time

import cv2
import numpy as np
from PIL import Image, ImageOps
from rapidocr_onnxruntime import RapidOCR

# Initialize OCR
ocr = RapidOCR()
# Valid VIN format: 17 characters, excluding I, O and Q
VIN_RE = re.compile(r"[A-HJ-NPR-Z0-9]{17}")


def normalize_text(text):
    """Keep OCR alphanumerics and normalize common VIN character confusions."""
    return re.sub(r"[^A-Z0-9]", "", text.upper()).translate(
        str.maketrans("IOQ", "100")
    )


def candidates(text, score):
    """Extract possible 17-character VINs from OCR text."""
    s = normalize_text(text)
    for i in range(len(s) - 16):
        v = s[i:i + 17]

        # Validate VIN format
        if VIN_RE.fullmatch(v):
            yield {
                "vin": v,
                "confidence": round(score, 3)
            }

#handles a situation where OCR detects one VIN as multiple separate text boxes
def rows(result):
    """Return individual text boxes and combine boxes on the same line."""
    boxes = sorted(result, key=lambda r: min(p[0] for p in r[0]))
    lines = []
    for box, text, score in boxes:
        y = sum(p[1] for p in box) / 4
        h = max(p[1] for p in box) - min(p[1] for p in box)
        yield text, float(score)
        for line in lines:
            if abs(line["y"] - y) < h * 0.5:
                line["text"] += text
                line["score"] = min(line["score"], float(score))
                line["n"] += 1
                line["y"] = y
                break
        else:
            lines.append({
                "y": y,
                "text": text,
                "score": float(score),
                "n": 1
            })

    for line in lines:
        if line["n"] > 1:
            yield line["text"], line["score"]


def enhance(img):
    """Improve image contrast and sharpness."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    lab[:, :, 0] = cv2.createCLAHE(
        3.0, (8, 8)
    ).apply(lab[:, :, 0])
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    return cv2.addWeighted(
        out, 1.5,
        cv2.GaussianBlur(out, (0, 0), 3), -0.5,
        0
    )


def rotate(img, angle):
    """Rotate image while keeping the full image visible."""
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D(
        (w / 2, h / 2), angle, 1
    )
    c, s = abs(m[0, 0]), abs(m[0, 1])
    nw = int(h * s + w * c)
    nh = int(h * c + w * s)
    m[0, 2] += (nw - w) / 2
    m[1, 2] += (nh - h) / 2
    return cv2.warpAffine(
        img, m, (nw, nh),
        borderMode=cv2.BORDER_REPLICATE
    )


def scan(data):
    """Process an uploaded image and extract its VIN."""
    start = time.perf_counter()

    # prepare image
    pil = ImageOps.exif_transpose(
        Image.open(io.BytesIO(data))
    ).convert("RGB")
    # Resize image
    pil.thumbnail((1600, 1600))
    # Convert RGB to OpenCV BGR format
    img = cv2.cvtColor(
        np.array(pil),
        cv2.COLOR_RGB2BGR
    )
    # Prepare  image-processing attempts
    passes = [
        lambda: img,
        lambda: enhance(img)
    ] + [
        lambda a=a: rotate(enhance(img), a)
        for a in (90, -90, 180, 15, -15)
    ]
    raw, found = [], []
    short_vin_length = None
    # Run OCR on each image version
    for make in passes:
        result, _ = ocr(make())
        result = result or []
        # Store raw OCR text
        raw.append(" | ".join(t for _, t, _ in result))
        text_rows = list(rows(result))
        for text, _ in text_rows:
            normalized = normalize_text(text)
            if (
                10 <= len(normalized) < 17
                and any(character.isalpha() for character in normalized)
                and any(character.isdigit() for character in normalized)
            ):
                if short_vin_length is None or len(normalized) > short_vin_length:
                    short_vin_length = len(normalized)
        found = [c for text, score in text_rows for c in candidates(text, score)]
        if found:
            break
    # Select candidate with highest OCR confidence
    best = max(
        found,
        key=lambda c: c["confidence"],
        default=None
    )
    # Error Handling
    error = None
    if not best:
        if short_vin_length is not None:
            error = (
                f"A possible VIN with {short_vin_length} characters was detected, "
                "but a VIN must have exactly 17 characters. Make sure the full "
                "VIN is visible in the photo, then try again."
            )
        elif not any(raw):
            error = (
                "No text could be read. VIN number is not showing. "
                "Upload a clear photo."
            )
        else:
            error = (
                "Text was detected, but no VIN number was recognized. "
                "Upload a close, clear photo with the full number visible."
            )

    # Return result
    return {
        **(best or {"vin": None}),
        "error": error,
        "raw": raw[-1] if best else raw[0],
        "passes": len(raw),
        "ms": round(
            (time.perf_counter() - start) * 1000
        )
    }


__all__ = ["scan"]