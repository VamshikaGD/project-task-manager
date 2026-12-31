from pathlib import Path
from uuid import uuid4

# backend/storage/. No route serves this folder directly.
STORAGE_DIR = Path(__file__).resolve().parent.parent / "storage"


def get_stored_path(storage_key: str) -> Path:
    return STORAGE_DIR / storage_key


def store_file(content: bytes) -> str:
    """Save the file under a random name and return that name."""
    storage_key = uuid4().hex
    STORAGE_DIR.mkdir(exist_ok=True)
    get_stored_path(storage_key).write_bytes(content)
    return storage_key


def delete_stored_files(storage_keys: list[str]) -> None:
    """When deleting rows, call this after db.commit(), so a failed delete never loses a file."""
    for storage_key in storage_keys:
        get_stored_path(storage_key).unlink(missing_ok=True)
