# Vehicle VIN Scanner

Read a vehicle's 17-character VIN from a photo using local OCR.

## Features

- Runs OCR locally on your computer.
- Scans uploaded images or captures a photo.
- Can be installed as a PWA when opened over HTTPS.

## Setup and run

Requires Python 3.10–3.12.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Open [http://localhost:8000](http://localhost:8000). Allow camera access when prompted, or choose
**Upload image**. 

### Docker

```bash
docker build -t vin-scanner .
docker run --rm -p 8000:8000 vin-scanner
```

Then open [http://localhost:8000](http://localhost:8000). 

## Open on a phone

First start the app using the local setup instructions. In a second terminal, start a temporary
Cloudflare Quick Tunnel:

```bash
~/.local/bin/cloudflared tunnel --url http://127.0.0.1:8000
```

Open the generated HTTPS link on your phone. The temporary link changes when the tunnel restarts
and is public to anyone who has it. In Android Chrome, choose **Install app** or **Add to Home
screen**. On iPhone, use Safari's **Share → Add to Home Screen**.

## Project layout

- `app/` — application code and static web assets
- `scripts/` — command-line tools
- `img_samples/` — sample images used for evaluation
- `results/` — generated evaluation reports

## OCR selection

I chose RapidOCR for lighter deployment of PaddleOCR's model.



### OCR comparisons

![Traditional OCR compared with vision language models](docs/images/ocr-vs-vlm-comparison.png)

![Comparison of traditional OCR engines](docs/images/ocr-engine-comparison.png)

## Working process

![OCR scanning workflow from image preprocessing through VIN extraction](docs/images/ocr-working-process.png)

## Limitations

- The general-purpose OCR model can confuse characters such as `8/B`, `5/S`, and `2/Z`.
- Confidence score applies to the whole OCR text line, not individual characters.
- The scanner may take several seconds because it retries with image adjustments.

## Testing

To scan all supported images in `img_samples/` and create the reports:

```bash
.venv/bin/python scripts/evaluate_10.py
```

Open `results/evaluation.html` to view the image grid, including each image, raw OCR, final VIN,
processing time, and any error message. The same results are saved to `results/evaluation.csv`.

## Results

![OCR evaluation summary and example error handling](docs/images/evaluation-results.png)


