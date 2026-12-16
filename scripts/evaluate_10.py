
import csv
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.main import scan

IMAGE_FOLDER = PROJECT_ROOT / "img_samples"
RESULTS_FOLDER = PROJECT_ROOT / "results"
CSV_REPORT = RESULTS_FOLDER / "evaluation.csv"
HTML_REPORT = RESULTS_FOLDER / "evaluation.html"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
CSV_FIELDS = (
    "file",
    "raw_ocr",
    "final_vin",
    "processing_time_ms",
    "error",
)


def build_html(rows):
    cards = []
    for row in rows:
        filename = row["file"]
        error_html = (
            f'<dt>Error</dt><dd class="error">{escape(row["error"])}</dd>'
            if row["error"]
            else ""
        )
        cards.append(
            f"""
            <article class="card">
              <h2>{escape(filename)}</h2>
              <img src="../img_samples/{quote(filename)}" alt="{escape(filename)}">
              <dl>
                <dt>Raw OCR</dt><dd><pre>{escape(row["raw_ocr"])}</pre></dd>
                <dt>Final VIN</dt>
                <dd><pre class="final-vin">{escape(row["final_vin"])}</pre></dd>
                <dt>Processing time</dt>
                <dd>{escape(str(row["processing_time_ms"]))} ms</dd>
                {error_html}
              </dl>
            </article>
            """
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VIN OCR evaluation</title>
  <style>
    body {{ color: #202124; font: 16px system-ui, sans-serif;
      margin: 2rem auto; max-width: 1200px; padding: 0 1rem; }}
    .grid {{ display: grid; gap: 1rem;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); }}
    .card {{ border: 1px solid #dadce0; border-radius: 8px; padding: 1rem; }}
    .card img {{ background: #f1f3f4; display: block; height: 240px;
      object-fit: contain; width: 100%; }}
    dt {{ font-weight: 700; margin-top: .75rem; }}
    dd {{ margin: .25rem 0 0; overflow-wrap: anywhere; }}
    pre {{ background: #f1f3f4; border-radius: 4px; padding: .75rem;
      white-space: pre-wrap; }}
    .final-vin {{ background: #e6f4ea; color: #137333; }}
    .error {{ color: #b3261e; }}
  </style>
</head>
<body>
  <h1>VIN OCR evaluation</h1>
  <p>{len(rows)} image(s) evaluated.</p>
  <main class="grid">
    {''.join(cards)}
  </main>
</body>
</html>
"""


def main():
    image_files = sorted(
        (
            path
            for path in IMAGE_FOLDER.iterdir()
            if path.is_file() and path.suffix.lower() in EXTENSIONS
        ),
        key=lambda path: path.name.lower(),
    )
    if not image_files:
        raise FileNotFoundError(f"No images found in {IMAGE_FOLDER}")

    rows = []
    for image_path in image_files:
        result = scan(image_path.read_bytes())
        final_vin = result.get("vin") or "Not found"
        row = {
            "file": image_path.name,
            "final_vin": final_vin,
            "raw_ocr": result.get("raw") or "",
            "processing_time_ms": result["ms"],
            "error": result.get("error") or "",
        }
        rows.append(row)
        output = (
            f'{image_path.name}: raw OCR={row["raw_ocr"]}; '
            f'final VIN={final_vin}; '
            f'processing time={row["processing_time_ms"]} ms'
        )
        if row["error"]:
            output += f'; error={row["error"]}'
        print(output)

    RESULTS_FOLDER.mkdir(parents=True, exist_ok=True)
    with CSV_REPORT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    HTML_REPORT.write_text(build_html(rows), encoding="utf-8")
    print(f"CSV saved to {CSV_REPORT}")
    print(f"Open in a browser to see the image grid: {HTML_REPORT}")


if __name__ == "__main__":
    main()
