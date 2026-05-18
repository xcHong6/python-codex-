import time
from datetime import datetime, timezone
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from app.config import (
    ARCHIVE_DIR,
    BACKGROUND_FILL_MODE,
    FAILED_DIR,
    INPUT_DIR,
    PROCESSED_JSON,
    TARGET_HEIGHT,
    TARGET_WIDTH,
    WALLPAPER_PROCESS_MODE,
    WATCH_STABLE_CHECK_INTERVAL_SECONDS,
    WATCH_STABLE_CHECKS,
)
from app.services.hash_store import HashStore, calculate_sha256
from app.services.image_utils import is_supported_image, move_file_unique, wait_until_file_is_stable
from app.services.pipeline import process_image_to_wallpaper


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class WallpaperInputHandler(FileSystemEventHandler):
    def __init__(self, store: HashStore) -> None:
        self.store = store

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self.handle_path(Path(event.src_path))

    def on_moved(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self.handle_path(Path(event.dest_path))

    def handle_path(self, file_path: Path) -> None:
        if not is_supported_image(file_path):
            return

        print(f"检测到新图片：{file_path.name}")
        if not wait_until_file_is_stable(
            file_path,
            interval_seconds=WATCH_STABLE_CHECK_INTERVAL_SECONDS,
            stable_checks=WATCH_STABLE_CHECKS,
        ):
            print(f"处理失败：文件写入未稳定或文件不存在：{file_path.name}")
            return

        file_hash = calculate_sha256(file_path)
        if self.store.is_done(file_hash):
            print(f"跳过已处理图片：{file_path.name}")
            move_file_unique(file_path, ARCHIVE_DIR)
            return

        print(f"开始处理：{file_path.name}")
        print(f"使用 {WALLPAPER_PROCESS_MODE} 模式处理")
        result = process_image_to_wallpaper(file_path)

        if result.success:
            archived_path = move_file_unique(file_path, ARCHIVE_DIR)
            self.store.update_record(
                file_hash,
                {
                    "hash": file_hash,
                    "original_filename": file_path.name,
                    "archived_filename": archived_path.name,
                    "output_filename": result.output_filename,
                    "output_dir": str(result.output_dir) if result.output_dir else None,
                    "preview_filename": result.preview_filename,
                    "mask_filename": result.mask_filename,
                    "status": "done",
                    "process_mode": WALLPAPER_PROCESS_MODE,
                    "background_fill_mode": BACKGROUND_FILL_MODE,
                    "processed_at": utc_now_iso(),
                    "source_size": {
                        "width": result.width,
                        "height": result.height,
                    },
                    "target_size": {
                        "width": TARGET_WIDTH,
                        "height": TARGET_HEIGHT,
                    },
                },
            )
            print(f"处理成功：{file_path.name} -> {result.output_filename}")
            return

        failed_path = move_file_unique(file_path, FAILED_DIR)
        self.store.update_record(
            file_hash,
            {
                "hash": file_hash,
                "original_filename": file_path.name,
                "failed_filename": failed_path.name,
                "status": "failed",
                "error": result.error,
                "failed_at": utc_now_iso(),
            },
        )
        print(f"处理失败：{file_path.name}，原因：{result.error}")


def scan_existing_input(handler: WallpaperInputHandler) -> None:
    for file_path in sorted(INPUT_DIR.iterdir()):
        if is_supported_image(file_path):
            handler.handle_path(file_path)


def run_watcher() -> None:
    store = HashStore(PROCESSED_JSON)
    handler = WallpaperInputHandler(store)

    print(f"正在监听 input：{INPUT_DIR}")
    scan_existing_input(handler)

    observer = Observer()
    observer.schedule(handler, str(INPUT_DIR), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("正在停止监听...")
        observer.stop()
    observer.join()
