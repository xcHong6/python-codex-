import shutil
import time
from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image, UnidentifiedImageError

from app.config import MAX_INPUT_LONG_EDGE, MAX_INPUT_PIXELS, SUPPORTED_IMAGE_EXTENSIONS


def ensure_directories(paths: Iterable[Path]) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def is_supported_image(file_path: Path) -> bool:
    return file_path.is_file() and file_path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def wait_until_file_is_stable(
    file_path: Path,
    interval_seconds: float = 1.0,
    stable_checks: int = 2,
    timeout_seconds: float = 60.0,
) -> bool:
    deadline = time.time() + timeout_seconds
    previous_size = -1
    unchanged_count = 0

    while time.time() < deadline:
        if not file_path.exists():
            return False

        current_size = file_path.stat().st_size
        if current_size > 0 and current_size == previous_size:
            unchanged_count += 1
            if unchanged_count >= stable_checks:
                return True
        else:
            unchanged_count = 0

        previous_size = current_size
        time.sleep(interval_seconds)

    return False


def unique_path(directory: Path, filename: str) -> Path:
    candidate = directory / filename
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while True:
        candidate = directory / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def unique_output_path(output_dir: Path, source_path: Path, suffix: str = ".png") -> Path:
    return unique_path(output_dir, f"{source_path.stem}{suffix}")


def unique_output_dir(output_dir: Path, source_path: Path) -> Path:
    return unique_path(output_dir, source_path.stem)


def read_image_dimensions_safely(image_path: Path) -> Tuple[int, int]:
    """Read image dimensions without decoding the full pixel buffer.

    Pillow's decompression-bomb guard can raise before normal processing for
    oversized images. We temporarily raise the pixel guard only for metadata
    probing so the next step can downsample instead of failing immediately.
    The guard is restored before returning.
    """
    original_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = None if original_limit is None else max(original_limit, MAX_INPUT_PIXELS * 16)
    try:
        with Image.open(image_path) as image:
            return image.size
    except UnidentifiedImageError:
        raise
    finally:
        Image.MAX_IMAGE_PIXELS = original_limit


def image_needs_safe_downsample(width: int, height: int) -> bool:
    original_pixels = width * height
    return original_pixels > MAX_INPUT_PIXELS or max(width, height) > MAX_INPUT_LONG_EDGE


def calculate_safe_downsample_size(width: int, height: int) -> Tuple[int, int]:
    """Return an internal working size capped by pixel count and long edge."""
    scale = min(
        1.0,
        (MAX_INPUT_PIXELS / (width * height)) ** 0.5,
        MAX_INPUT_LONG_EDGE / max(width, height),
    )
    return max(1, int(width * scale + 0.5)), max(1, int(height * scale + 0.5))


def open_image_with_safe_preprocessing(image_path: Path) -> Tuple[Image.Image, int, int]:
    """Open an image and downsample oversized inputs before wallpaper fitting.

    This is the first real image-processing step. It protects the pipeline from
    oversized image / decompression bomb / memory issue failures by checking
    source dimensions, then loading a reduced working copy when either the
    pixel count or long edge is above the configured safety threshold.
    """
    original_width, original_height = read_image_dimensions_safely(image_path)
    original_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = None if original_limit is None else max(original_limit, original_width * original_height)
    try:
        with Image.open(image_path) as image:
            has_alpha = image.mode in ("RGBA", "LA") or (
                image.mode == "P" and "transparency" in image.info
            )
            if image_needs_safe_downsample(original_width, original_height):
                safe_size = calculate_safe_downsample_size(original_width, original_height)
                # For formats such as JPEG, draft() lets Pillow decode close to
                # the requested working size instead of expanding the full
                # oversized source first. thumbnail() then enforces the final
                # safety cap while preserving aspect ratio.
                image.draft("RGBA" if has_alpha else "RGB", safe_size)
                image.thumbnail(safe_size, Image.Resampling.LANCZOS)

            normalized = image.convert("RGBA" if has_alpha else "RGB")
            return normalized.copy(), original_width, original_height
    finally:
        Image.MAX_IMAGE_PIXELS = original_limit


def move_file_unique(source_path: Path, destination_dir: Path) -> Path:
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_path = unique_path(destination_dir, source_path.name)
    return Path(shutil.move(str(source_path), str(destination_path)))
