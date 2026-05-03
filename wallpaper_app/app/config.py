from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

TARGET_WIDTH = 1440
TARGET_HEIGHT = 3200
TARGET_SIZE = (TARGET_WIDTH, TARGET_HEIGHT)

INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
ARCHIVE_DIR = BASE_DIR / "archive"
FAILED_DIR = BASE_DIR / "failed"
TEMP_DIR = BASE_DIR / "temp"
PROCESSED_JSON = BASE_DIR / "processed.json"

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

WATCH_STABLE_CHECK_INTERVAL_SECONDS = 1.0
WATCH_STABLE_CHECKS = 2
