# Vehicle VIN & Chassis Scanner

Scan a photo of a vehicle's VIN or chassis/frame number using local OCR.

## Features

- Runs OCR locally on your computer.
- Supports standard 17-character VINs and 5–16-character chassis/frame numbers.
- Uses a webcam on desktop or the device camera on supported phones.
- Can be installed as a PWA from an HTTPS address.

## Quick start

Requires Python 3.9–3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Open [http://localhost:8000](http://localhost:8000). Allow camera access when prompted.
Use **Upload image** to select an existing photo instead.

### Docker

```bash
docker build -t vin-scanner .
docker run --rm --name vin-scanner -p 8000:8000 vin-scanner
```

Then open [http://localhost:8000](http://localhost:8000).

## Install on a phone

For a temporary demo, start the app and run this in another terminal:

```bash
cloudflared tunnel --url http://127.0.0.1:8000
```

Open the generated HTTPS `trycloudflare.com` link on your phone. In Android Chrome, choose
**Install app** or **Add to Home screen**. On iPhone, use Safari's **Share → Add to Home Screen**.

Quick Tunnels are public, the URL changes when the tunnel restarts, and this app has no
authentication. Use only for short demos with non-sensitive images.

## Project layout

- `app/` — application code and static web assets
- `scripts/` — command-line tools
- `img_samples/` — ten test images
- `results/` — generated evaluation reports

## OCR and number selection

RapidOCR with ONNX Runtime runs on the computer's CPU. For a standard VIN, the scanner checks
17-character candidates and ranks them using the ISO 3779 check digit and OCR confidence. A
check-digit mismatch is shown as a warning, not a rejection. If no VIN qualifies, it accepts a
5–16-character alphanumeric chassis/frame number containing both letters and digits.

## Limitations

- The general-purpose OCR model can confuse characters such as `8/B`, `5/S`, and `2/Z`.
- Stamped or etched metal, glare, dirt, blur, and curved surfaces can reduce accuracy.
- Confidence applies to the whole OCR text line, not individual characters.
- Unreadable images may take several seconds because the scanner retries with image adjustments.

## Testing

The ten images in `img_samples/` can be scanned with:

```bash
.venv/bin/python scripts/evaluate_10.py
```

The latest run found a number in **10/10 images**. This is a detection count, not an accuracy
score: `EXPECTED` in `scripts/evaluate_10.py` must contain the ground-truth values to calculate
exact matches. The detailed report is written to `results/ten-image-evaluation.csv`.

For a separate image folder with expected values in the filenames, name files
`<EXPECTEDVIN>_description.jpg` (or `NONE_description.jpg` for images without a VIN), then run:

```bash
python -m scripts.evaluate path/to/images
```

That report is written to `results/results.csv`.

