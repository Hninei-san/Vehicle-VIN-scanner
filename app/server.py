from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import UnidentifiedImageError
from .main import scan

app = FastAPI()
STATIC = Path(__file__).parent / "static"
PAGE = STATIC / "index.html"
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.get("/")
def index():
    return FileResponse(PAGE)

@app.post("/scan")
def scan_image(file: UploadFile = File(...)):
    data = file.file.read(15_000_001)
    if len(data) > 15_000_000:
        raise HTTPException(413, "Image is over 15 MB. Choose a smaller one.")
    try:
        return scan(data)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(400, "That file isn’t a readable image. Use JPG, PNG or WebP.")
