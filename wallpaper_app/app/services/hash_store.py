import hashlib
import json
from pathlib import Path
from typing import Any, Dict


def calculate_sha256(file_path: Path) -> str:
    sha256 = hashlib.sha256()
    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


class HashStore:
    def __init__(self, store_path: Path) -> None:
        self.store_path = store_path
        self.ensure_store()

    def ensure_store(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.store_path.exists() or self.store_path.stat().st_size == 0:
            self.write({})

    def read(self) -> Dict[str, Any]:
        self.ensure_store()
        try:
            with self.store_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError:
            data = {}
            self.write(data)

        if not isinstance(data, dict):
            data = {}
            self.write(data)
        return data

    def write(self, data: Dict[str, Any]) -> None:
        with self.store_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")

    def is_done(self, file_hash: str) -> bool:
        record = self.read().get(file_hash)
        return isinstance(record, dict) and record.get("status") == "done"

    def update_record(self, file_hash: str, record: Dict[str, Any]) -> None:
        data = self.read()
        data[file_hash] = record
        self.write(data)
