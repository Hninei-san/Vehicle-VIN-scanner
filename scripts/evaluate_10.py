"""Evaluate OCR against ten images with manually supplied expected values."""

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.main import scan

IMAGE_DIR = PROJECT_ROOT / "img_samples"
REPORT = PROJECT_ROOT / "results" / "ten-image-evaluation.csv"
EXPECTED = {
    "test0.jpeg": "",
    "test1.jpeg": "",
    "test2.png": "",
    "test3.jpeg": "",
    "test4.png": "",
    "test5.jpeg": "",
    "test6.png": "",
    "test7.jpeg": "",
    "test8.png": "",
    "test9.jpeg": "",
}


def main() -> None:
    missing = [filename for filename in EXPECTED if not (IMAGE_DIR / filename).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing images in {IMAGE_DIR}: {', '.join(missing)}"
        )

    rows = []
    for filename, expected in EXPECTED.items():
        result = scan((IMAGE_DIR / filename).read_bytes())
        actual = result.get("vin") or "NONE"
        expected = expected.strip().upper()
        exact_match = actual == expected if expected else ""
        row = {
            "file": filename,
            "expected": expected,
            "actual": actual,
            "recognized": actual != "NONE",
            "exact_match": exact_match,
            "confidence": result.get("confidence", ""),
            "number_type": result.get("number_type", ""),
            "ms": result["ms"],
            "raw_ocr": result["raw"],
            "error": result.get("error") or "",
        }
        rows.append(row)
        if expected:
            print(f"{filename}: expected {expected}, got {actual}")
        else:
            print(f"{filename}: read {actual}")

    recognized = sum(row["recognized"] for row in rows)
    print(f"Numbers recognized: {recognized}/{len(rows)}")
    labeled_rows = [row for row in rows if row["expected"]]
    if labeled_rows:
        matches = sum(row["exact_match"] for row in labeled_rows)
        print(
            f"Exact matches: {matches}/{len(labeled_rows)} "
            f"({matches / len(labeled_rows):.0%})"
        )
    else:
        print("Add expected values to EXPECTED to calculate exact-match accuracy.")

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Report saved to {REPORT}")


if __name__ == "__main__":
    main()
