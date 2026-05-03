from app.config import ARCHIVE_DIR, FAILED_DIR, INPUT_DIR, OUTPUT_DIR, PROCESSED_JSON, TEMP_DIR
from app.services.hash_store import HashStore
from app.services.image_utils import ensure_directories
from app.services.watcher import run_watcher


def main() -> None:
    ensure_directories([INPUT_DIR, OUTPUT_DIR, ARCHIVE_DIR, FAILED_DIR, TEMP_DIR])
    HashStore(PROCESSED_JSON)
    run_watcher()


if __name__ == "__main__":
    main()
