from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

TARGET_WIDTH = 1440
TARGET_HEIGHT = 3200
TARGET_SIZE = (TARGET_WIDTH, TARGET_HEIGHT)

WALLPAPER_PROCESS_MODE = "fit"
BACKGROUND_FILL_MODE = "neutral_gray"

MAX_INPUT_PIXELS = 50_000_000
MAX_INPUT_LONG_EDGE = 8_000
SMART_FIT_EMPTY_AREA_THRESHOLD = 0.25
SMART_FIT_MAX_CROP_RATIO = 0.18
SMART_FIT_MAX_ZOOM = 1.45
SMART_FIT_ENABLE_ZOOM_LIMITS = False
SMART_FIT_TEST_FROM_CONTAIN = True
SMART_FIT_PORTRAIT_ASPECT_MAX = 0.80
SMART_FIT_LANDSCAPE_ASPECT_MIN = 1.05
SMART_FIT_PORTRAIT_ZOOM_BIAS = 1.20
SMART_FIT_LANDSCAPE_ZOOM_BIAS = 1.50
SMART_FIT_NEUTRAL_ZOOM_BIAS = 1.00
SMART_FIT_RATIO_PROFILES = {
    "portraitLike": {
        "zoom_bias": SMART_FIT_PORTRAIT_ZOOM_BIAS,
        "max_zoom": 1.80,
        "max_crop_ratio": 0.35,
    },
    "landscapeLike": {
        "zoom_bias": SMART_FIT_LANDSCAPE_ZOOM_BIAS,
        "max_zoom": 2.30,
        "max_crop_ratio": 0.45,
    },
    "neutral": {
        "zoom_bias": SMART_FIT_NEUTRAL_ZOOM_BIAS,
        "max_zoom": SMART_FIT_MAX_ZOOM,
        "max_crop_ratio": SMART_FIT_MAX_CROP_RATIO,
    },
}
MASK_FEATHER_RADIUS = 0
SAVE_PREVIEW_NO_MASK = False
PREVIEW_FILENAME = "wallpaper_preview_no_mask.png"
MASK_FILENAME = "wallpaper_mask.png"

INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
ARCHIVE_DIR = BASE_DIR / "archive"
FAILED_DIR = BASE_DIR / "failed"
TEMP_DIR = BASE_DIR / "temp"
PROCESSED_JSON = BASE_DIR / "processed.json"

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

WATCH_STABLE_CHECK_INTERVAL_SECONDS = 1.0
WATCH_STABLE_CHECKS = 2
