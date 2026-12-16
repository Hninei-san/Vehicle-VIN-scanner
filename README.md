# VIN / chassis scanner

## Setup (Python 3.9–3.12)
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.server:app --host 0.0.0.0 --port 8000
Open http://localhost:8000, or http://<computer-ip>:8000 from a phone on the same trusted network.
"Take photo" opens the camera on phones and a webcam preview on desktop. Allow camera access;
desktop webcam use requires localhost or HTTPS. Use "Upload image" to choose an existing photo.
The scanner accepts standard 17-character VINs and shorter 5–16 character chassis/frame numbers.
Chassis/frame number formats vary by manufacturer, so compare the result with the vehicle.

## Project layout
- `app/` contains the server, OCR code, and static web assets.
- `scripts/` contains command-line evaluation tools.
- `samples/` contains sample images; evaluation reports are written to `results/results.csv`.

## Install on a phone
The page includes a PWA manifest and icons. For phone installation, open it over HTTPS. For a
temporary demo link, start the app and run `cloudflared tunnel --url http://localhost:8000`.
Open the generated `https://…trycloudflare.com` link on your phone, then use the browser's
install/add-to-home-screen command. Quick Tunnels are public and this app has no authentication;
use only for a short demo with non-sensitive images.

## OCR choice
RapidOCR (PaddleOCR detection and recognition models on ONNX Runtime). Its text detector finds
angled text among other text, it runs on CPU, and it works offline with no API key or per-scan cost,
so photos stay on your own server. Tesseract was not chosen because it generally needs much more
pre-processing for scene photos. The two were not benchmarked here.

## How a VIN is picked
1. OCR the photo; only if nothing qualifies, retry with contrast/sharpening, then rotations.
2. Keep 17-character strings (I→1, O/Q→0, at least 5 digits).
3. Rank by ISO 3779 check digit, then OCR confidence. A failed check digit warns but does not reject,
   because not every market uses it.
4. If no VIN qualifies, accept a 5–16-character alphanumeric chassis/frame number containing both
   letters and digits, preserving the characters as read.

## Limitations
- General-purpose model, not trained on VINs: expect confusions such as 8/B, 5/S, 2/Z.
- Stamped or etched metal, windscreen glare, dirt, strong blur and curved surfaces are likely weak spots.
- The reported confidence is for the whole text line, not each character.
- A VIN read with a missing character is rejected, not guessed. Unreadable photos take several seconds
  because every retry pass runs.
- No live camera detection. No authentication or rate limiting; do not expose to the public internet.

## Testing
    python -m scripts.evaluate path/to/images
Name images `<VIN>_description.jpg` (or `NONE_description.jpg` for images without a VIN).
results/results.csv records expected VIN, result, raw OCR, time and passes.

**The results below are from SYNTHETIC images** (rendered text with simulated tilt, shadow, blur and
noise). They show the pipeline works; they do not predict accuracy on real vehicles.

Exact matches before edits: 12/12 VIN images (100%), plus 1 no-VIN image correctly rejected. CPU: 1 core.

| Image | Expected | Result | Raw OCR | ms |
|---|---|---|---|---|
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
