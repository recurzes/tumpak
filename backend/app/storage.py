from pathlib import Path
from typing import Protocol


class Storage(Protocol):
    def save(self, tenant_id: int, file_hash: str, data: bytes) -> str:
        """Stores the file and returns its key, `tenant/hash`."""
        ...

    def read(self, key: str) -> bytes: ...


class DiskStorage:
    def __init__(self, root: Path) -> None:
        self.root = root

    def save(self, tenant_id: int, file_hash: str, data: bytes) -> str:
        # The key is the dedupe key, so one file is stored once per tenant.
        key = f"{tenant_id}/{file_hash}"
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    def read(self, key: str) -> bytes:
        return (self.root / key).read_bytes()
