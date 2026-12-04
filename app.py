
import os
import uuid
import subprocess
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "uploads"
OUTPUTS = ROOT / "outputs"
STATIC = ROOT / "static"

for folder in (UPLOADS, OUTPUTS, STATIC):
    folder.mkdir(exist_ok=True, parents=True)

app = FastAPI(title="FaceLive AI")

app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

MAX_SIZE = 100 * 1024 * 1024
IMAGE_TYPES = {".jpg", ".jpeg", ".png"}
VIDEO_TYPES = {".mp4", ".mov", ".mkv", ".webm"}


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "healthy"}


async def save_upload(file, path, allowed):
    ext = Path(file.filename or "").suffix.lower()

    if ext not in allowed:
        raise HTTPException(400, "Unsupported file type.")

    size = 0

    with open(path, "wb") as destination:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)

            if size > MAX_SIZE:
                path.unlink(missing_ok=True)
                raise HTTPException(413, "Maximum file size is 100 MB.")

            destination.write(chunk)

    if size == 0:
        path.unlink(missing_ok=True)
        raise HTTPException(400, "Empty upload.")


@app.post("/api/swap")
async def swap(source: UploadFile = File(...), target: UploadFile = File(...)):
    job = uuid.uuid4().hex

    source_ext = Path(source.filename or "").suffix.lower()
    target_ext = Path(target.filename or "").suffix.lower()

    if source_ext not in IMAGE_TYPES:
        raise HTTPException(400, "Source must be an image.")

    if target_ext not in IMAGE_TYPES | VIDEO_TYPES:
        raise HTTPException(400, "Target must be an image or video.")

    source_path = UPLOADS / f"{job}_source{source_ext}"
    target_path = UPLOADS / f"{job}_target{target_ext}"
    output_path = OUTPUTS / f"{job}_result{target_ext}"

    try:
        await save_upload(source, source_path, IMAGE_TYPES)
        await save_upload(target, target_path, IMAGE_TYPES | VIDEO_TYPES)

        command = [
            "python", str(ROOT / "run.py"),
            "--source", str(source_path),
            "--target", str(target_path),
            "--output", str(output_path),
            "--execution-provider", "cpu",
            "--frame-processor", "face_swapper"
        ]

        result = subprocess.run(
            command,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=900
        )

        if result.returncode != 0 or not output_path.exists():
            raise HTTPException(
                500,
                (result.stderr or result.stdout or "AI processing failed.")[-3000:]
            )

        return {
            "success": True,
            "download_url": f"/api/download/{job}"
        }

    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Processing timed out.")

    finally:
        source_path.unlink(missing_ok=True)
        target_path.unlink(missing_ok=True)
        await source.close()
        await target.close()


@app.get("/api/download/{job}")
def download(job: str):
    if len(job) != 32 or not job.isalnum():
        raise HTTPException(400, "Invalid job.")

    files = list(OUTPUTS.glob(f"{job}_result.*"))

    if not files:
        raise HTTPException(404, "Result not found.")

    return FileResponse(files[0], filename=files[0].name)
