from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path


GB = 1024**3


class StorageLimitError(RuntimeError):
    pass


def get_dir_size_bytes(path: str | Path) -> int:
    root = Path(path)
    if not root.exists():
        return 0

    total = 0
    for file_path in root.rglob("*"):
        if file_path.is_file():
            try:
                total += file_path.stat().st_size
            except OSError:
                continue
    return total


def get_free_space_gb(path: str | Path) -> float:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(target)
    return usage.free / GB


@dataclass(frozen=True)
class StorageGuard:
    project_root: Path
    min_free_space_gb: float = 8.0
    max_project_storage_gb: float = 45.0

    def check(self) -> None:
        free_gb = get_free_space_gb(self.project_root)
        project_size_gb = get_dir_size_bytes(self.project_root) / GB

        if free_gb < self.min_free_space_gb:
            raise StorageLimitError(
                f"Storage tersisa {free_gb:.2f} GB, di bawah batas aman "
                f"{self.min_free_space_gb:.2f} GB."
            )

        if project_size_gb > self.max_project_storage_gb:
            raise StorageLimitError(
                f"Ukuran project {project_size_gb:.2f} GB, melewati batas "
                f"{self.max_project_storage_gb:.2f} GB."
            )


def guard_from_config(config: dict, root: str | Path = ".") -> StorageGuard:
    storage = config.get("storage", {})
    return StorageGuard(
        project_root=Path(root),
        min_free_space_gb=float(storage.get("min_free_space_gb", 8)),
        max_project_storage_gb=float(storage.get("max_project_storage_gb", 45)),
    )
