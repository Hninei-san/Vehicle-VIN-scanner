"""Evaluate OCR against a folder of images named <EXPECTEDVIN>.jpg or NONE_x.jpg."""

import argparse
import csv
from pathlib import Path
from typing import Optional, Sequence

from app.main import scan

PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def evaluate_folder(folder: Path, output: Optional[Path] = None) -> Path:
    """Scan named images, print match results, and write a CSV report."""
    if not folder.is_absolute():
        folder = PROJECT_ROOT / folder
    if not folder.is_dir():
        raise FileNotFoundError(f"Image folder does not exist: {folder}")

    files = sorted(
        path for path in folder.iterdir() if path.suffix.lower() in IMAGE_SUFFIXES
    )
    if not files:
        raise ValueError(f"No supported images found in: {folder}")

    rows = []
    hits = total = 0
    for path in files:
        expected = path.stem.split("_")[0].upper()
        result = scan(path.read_bytes())
        actual = result["vin"] or "NONE"
        match = actual == expected

        if expected != "NONE":
            total += 1
            hits += match

        rows.append(
            [
                path.name,
                expected,
                actual,
                match,
                result["ms"],
                result["passes"],
                result["raw"],
            ]
        )
        print(f"{expected:17} {actual:17} {'OK  ' if match else 'MISS'} {result['ms']} ms")

    report = output or PROJECT_ROOT / "results" / "results.csv"
    if not report.is_absolute():
        report = PROJECT_ROOT / report
    report.parent.mkdir(parents=True, exist_ok=True)

    with report.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["file", "expected", "result", "exact_match", "ms", "passes", "raw_ocr"]
        )
        writer.writerows(rows)

    if total:
        print(f"Exact matches: {hits}/{total} = {100 * hits / total:.0f}%")
    print(f"Results saved to {report}")
    return report


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="folder of named image files to scan")
    parser.add_argument(
        "--output",
        type=Path,
        help="CSV report path (default: results/results.csv)",
    )
    args = parser.parse_args(argv)
    evaluate_folder(args.folder, args.output)


if __name__ == "__main__":
    main()
