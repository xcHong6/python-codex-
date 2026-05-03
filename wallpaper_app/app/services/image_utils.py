import shutil
import time
from pathlib import Path
from typing import Iterable

from app.config import SUPPORTED_IMAGE_EXTENSIONS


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


def move_file_unique(source_path: Path, destination_dir: Path) -> Path:
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_path = unique_path(destination_dir, source_path.name)
    return Path(shutil.move(str(source_path), str(destination_path)))
