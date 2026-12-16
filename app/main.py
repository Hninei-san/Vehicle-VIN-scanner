"""VIN and chassis-number extraction: OCR passes, candidate filtering, ranking."""
import io, re, time
import cv2
import numpy as np
from PIL import Image, ImageOps
from rapidocr_onnxruntime import RapidOCR

ocr = RapidOCR()
VIN_RE = re.compile(r"[A-HJ-NPR-Z0-9]{17}")
LABEL_RE = re.compile(r"^(VINNO|VINNUMBER|VIN|CHASSISNO|CHASSIS|FRAMENO)")
VALUES = dict(zip("0123456789ABCDEFGHJKLMNPRSTUVWXYZ",
    [*range(10), 1,2,3,4,5,6,7,8, 1,2,3,4,5,7,9, 2,3,4,5,6,7,8,9]))
WEIGHTS = [8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2]

def check_digit_ok(vin):
    r = sum(VALUES[c] * w for c, w in zip(vin, WEIGHTS)) % 11
    return vin[8] == ("X" if r == 10 else str(r))

def candidates(text, score):
    s = re.sub(r"[^A-Z0-9]", "", text.upper())
    s = LABEL_RE.sub("", s)
    # I, O, Q never appear in a VIN, so they are misreadings of 1 and 0.
    s = s.translate(str.maketrans("IOQ", "100"))
    for i in range(len(s) - 16):
        v = s[i:i + 17]
        valid = check_digit_ok(v) if VIN_RE.fullmatch(v) else False
        # Longer runs are ambiguous: accept a slice only if its check digit passes.
        if VIN_RE.fullmatch(v) and sum(c.isdigit() for c in v) >= 5 and (len(s) == 17 or valid):
            yield {"vin": v, "number_type": "vin", "confidence": round(score, 3),
                   "check_digit": valid}

    # Short chassis/frame numbers are manufacturer-specific; preserve their letters as read.
    for v in re.findall(r"[A-Z0-9]+", text.upper()):
        if (5 <= len(v) < 17 and re.fullmatch(r"[A-Z0-9]+", v)
                and re.search(r"[A-Z]", v) and re.search(r"\d", v)):
            yield {"vin": v, "number_type": "chassis", "confidence": round(score, 3),
                   "check_digit": None}

def rows(result):
    """Each detected box, plus boxes on the same line joined (split VINs)."""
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
            lines.append({"y": y, "text": text, "score": float(score), "n": 1})
    for line in lines:
        if line["n"] > 1:
            yield line["text"], line["score"]

def enhance(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    lab[:, :, 0] = cv2.createCLAHE(3.0, (8, 8)).apply(lab[:, :, 0])
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    return cv2.addWeighted(out, 1.5, cv2.GaussianBlur(out, (0, 0), 3), -0.5, 0)

def rotate(img, angle):
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    c, s = abs(m[0, 0]), abs(m[0, 1])
    nw, nh = int(h * s + w * c), int(h * c + w * s)
    m[0, 2] += (nw - w) / 2
    m[1, 2] += (nh - h) / 2
    return cv2.warpAffine(img, m, (nw, nh), borderMode=cv2.BORDER_REPLICATE)

def scan(data):
    start = time.perf_counter()
    pil = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    pil.thumbnail((1600, 1600))
    img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    passes = [lambda: img, lambda: enhance(img)] + [
        lambda a=a: rotate(enhance(img), a) for a in (90, -90, 180, 15, -15)]
    raw, found = [], []
    for make in passes:  # cheap pass first, stop at the first hit
        result, _ = ocr(make())
        result = result or []
        raw.append(" | ".join(t for _, t, _ in result))
        found = [c for t, s in rows(result) for c in candidates(t, s)]
        if found:
            break
    best = max(found, key=lambda c: (
        c["number_type"] == "vin",
        c["check_digit"] or False,
        len(c["vin"]) if c["number_type"] == "chassis" else c["confidence"],
        c["confidence"] if c["number_type"] == "chassis" else 0,
    ), default=None)
    error = None
    if not best:
        error = ("No text could be read. VIN number is not showing. "
                 "Upload a clear photo of its plate or sticker."
                 if not any(raw) else
                 "Text was detected, but no VIN number was recognized. "
                 "Upload a close, clear photo with the full number visible.")
    return {**(best or {"vin": None}), "error": error, "raw": raw[-1] if best else raw[0],
            "passes": len(raw), "ms": round((time.perf_counter() - start) * 1000)}


__all__ = ["scan"]
