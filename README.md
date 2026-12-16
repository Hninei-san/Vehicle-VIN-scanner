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
- The scanner captures a photo for each scan; it does not continuously detect VINs in live video.
- Unreadable images may take several seconds because the scanner retries with image adjustments.
- The app has no authentication or rate limiting. Do not expose it publicly for regular use.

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

## Synthetic benchmark

These results are from synthetic images with simulated tilt, shadow, blur, and noise. They do not
predict accuracy on real vehicles. Before edits, the scanner matched all 12 VIN images and rejected
the no-VIN image. Measurements were taken on one CPU core.

| Image | Expected | Result | Raw OCR | ms |
|---|---|---|---|---:|
| noise | 30XJ9D62522160021 | 30XJ9D62522160021 | MOTOR VEHICLE CO. LTD MADE 2021 / 30XJ9D62522160021 / GVWR 2450 KG PAINT 070 | 861 |
| sideways | 677WFKGY37L529369 | 677WFKGY37L529369 | 677WFKGY37L529369 / MOTORVEHICLECO.LTD MADE2021 / GVWR2450KGPAINT070 | 684 |
| dark | B6ZLH8DP5JS394142 | B6ZLH8DP5JS394142 | MOTORVEHICLECO.LTD MADE2021 / B6ZLH8DP5JS394142 / GVWR2450KG PAINT070 | 700 |
| hard | BBU7TNZ5X0F221269 | BBU7TNZ5X0F221269 | IOHVEHICLECO LTD MADE2021 / BBU7TNZ5X0F221269 / Wm24S0XG PAINT070 | 635 |
| tilt25 | GEDP84X630W217034 | GEDP84X630W217034 | MOTORVEHICLE CO.LTD MADE 2021 / GEDP84X630W217034 / GVWR2450KGPAINT070 | 630 |
| blur | J4U3Z1RK1MK224520 | J4U3Z1RK1MK224520 | MOTORVEHICLECO.LTDMADE2021 / J4U3Z1RK1MK224520 / GVWR2450KGPAINT070 | 688 |
| none | NONE | NONE | MOTORVEHICLECO.LTDMADE2021 / MODELGX-200 / GVWR2450KGPAINT070 | 5774 |
| tilt8 | RD2DRCJV9KH556151 | RD2DRCJV9KH556151 | MOTORVEHICLECO.LTDMADE2021 / RD2DRCJV9KH556151 / GVWR2450KGPAINT070 | 668 |
| upside | WFT0LZR95RN887253 | WFT0LZR95RN887253 | GVWR2450KGPAINT070 / WFT0LZR95RN887253 / MOTORVEHICLECO.LTDMADE2021 | 731 |
| clean | XK2DEG0D4PC042505 | XK2DEG0D4PC042505 | MOTORVEHICLECO.LTDMADE2021 / XK2DEG0D4PC042505 / GVWR2450KGPAINT070 | 689 |
| persp | Y5VEH93L8K8490578 | Y5VEH93L8K8490578 | MOTORVEHICLECO.LTDMADE2021 / Y5VEH93L8K8490578 / GVWR2450KGPAINT070 | 689 |
| mixed | YDGAKG0B5P1123318 | YDGAKG0B5P1123318 | MOTORVEHICLECO.LTD MADE2021 / YDGAKG0B5P1123318 / GVWR2450KGPAINT070 | 635 |
| shadow | YZ86EFU79DW698236 | YZ86EFU79DW698236 | MOTORVEHICLECO.LTD MADE2021 / YZ86EFU79DW698236 / GVWR2450KGPAINT070 | 672 |
