import argparse
import logging
import queue
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"
DB_PATH = BASE_DIR / "metadata.db"

# Git does not keep empty folders, so create them on startup
INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# CloudWatch-like local logging
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    filename=LOG_DIR / "pipeline.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("image-pipeline")

# SQS-like in-memory queue (a local educational simulation)
task_queue = queue.Queue()


def init_storage():
    """Create the SQLite table used as a local DynamoDB metadata substitute."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS images (
                id TEXT PRIMARY KEY,
                original_name TEXT NOT NULL,
                output_name TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                error TEXT
            )
        """)
        conn.commit()


def add_metadata(image_id, original_name):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO images (id, original_name, status, created_at) VALUES (?, ?, ?, ?)",
            (image_id, original_name, "QUEUED", datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()


def update_metadata(image_id, status, output_name=None, error=None):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE images SET status=?, output_name=?, error=? WHERE id=?",
            (status, output_name, error, image_id),
        )
        conn.commit()


def add_watermark(image):
    """Add a simple text watermark while preserving RGB/RGBA compatibility."""
    # Put transparent areas on white (a plain RGB conversion can turn them black)
    image = image.convert("RGBA")
    background = Image.new("RGBA", image.size, (255, 255, 255, 255))
    image = Image.alpha_composite(background, image).convert("RGB")
    draw = ImageDraw.Draw(image)
    text = "PROCESSED"
    try:
        font = ImageFont.truetype("arial.ttf", max(16, image.width // 35))
    except OSError:
        font = ImageFont.load_default(size=max(16, image.width // 35))
    margin = max(10, image.width // 50)
    bbox = draw.textbbox((0, 0), text, font=font)
    x = image.width - (bbox[2] - bbox[0]) - margin
    y = image.height - (bbox[3] - bbox[1]) - margin
    draw.text((x, y), text, fill=(255, 255, 255), font=font,
              stroke_width=2, stroke_fill=(0, 0, 0))
    return image


def process_image(task):
    image_id, source_path = task
    source_path = Path(source_path)
    try:
        if not source_path.exists():
            raise FileNotFoundError(f"Input file not found: {source_path}")

        with Image.open(source_path) as original:
            original.load()
            # Respect the camera rotation stored in phone photos
            processed = ImageOps.exif_transpose(original)
        processed.thumbnail((800, 800))
        processed = add_watermark(processed)

        output_name = f"{image_id}_{source_path.stem}.jpg"
        output_path = OUTPUT_DIR / output_name
        processed.save(output_path, format="JPEG", quality=88, optimize=True)

        update_metadata(image_id, "COMPLETED", output_name=output_name)
        logger.info("Processed %s -> %s", source_path.name, output_name)
        print(f"[SUCCESS] {source_path.name} -> output/{output_name}")
    except Exception as exc:
        update_metadata(image_id, "FAILED", error=str(exc))
        logger.exception("Failed to process %s", source_path)
        print(f"[ERROR] {source_path.name}: {exc}")


def submit_image(path):
    source_path = Path(path).expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f"Image does not exist: {source_path}")
    image_id = str(uuid.uuid4())[:8]
    add_metadata(image_id, source_path.name)
    task_queue.put((image_id, str(source_path)))
    logger.info("Queued image %s with id %s", source_path.name, image_id)
    return image_id


def run_worker():
    """Lambda-like worker consumes tasks from the queue."""
    while not task_queue.empty():
        task = task_queue.get()
        try:
            process_image(task)
        finally:
            task_queue.task_done()


def show_status():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT id, original_name, status, output_name, error FROM images ORDER BY created_at DESC"
        ).fetchall()
    if not rows:
        print("No images have been submitted yet.")
        return
    print("\nID       | STATUS    | ORIGINAL                  | OUTPUT")
    print("-" * 85)
    for image_id, original, status, output, error in rows:
        print(f"{image_id:<8} | {status:<9} | {original[:25]:<25} | {output or error or '-'}")


def main():
    parser = argparse.ArgumentParser(description="Local Serverless Image Processing Pipeline demo")
    subparsers = parser.add_subparsers(dest="command", required=True)

    process_parser = subparsers.add_parser("process", help="Queue and process one or more images")
    process_parser.add_argument("images", nargs="+", help="Paths to image files")

    subparsers.add_parser("status", help="Display image processing metadata")

    args = parser.parse_args()
    init_storage()

    if args.command == "process":
        for image_path in args.images:
            image_id = submit_image(image_path)
            print(f"[QUEUED] {image_path} (id={image_id})")
        run_worker()
    elif args.command == "status":
        show_status()


if __name__ == "__main__":
    main()
