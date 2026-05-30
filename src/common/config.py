from __future__ import annotations

from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - dependency guidance path
    raise RuntimeError(
        "PyYAML belum terpasang. Jalankan: pip install -r requirements.txt"
    ) from exc


DEFAULT_CONFIG: dict[str, Any] = {
    "project_name": "kdrt-vsm-ir",
    "base_url": "https://putusan3.mahkamahagung.go.id",
    "category": "kdrt-1",
    "category_name": "KDRT",
    "year_mode": "last_5_years",
    "start_year": None,
    "end_year": None,
    "prefer_year_type": "putus",
    "fallback_year_type": "upload",
    "crawl_mode": "maximum",
    "max_documents": None,
    "request": {
        "timeout_sec": 30,
        "max_retries": 3,
        "delay_min_sec": 1.5,
        "delay_max_sec": 5.0,
        "download_delay_min_sec": 2.0,
        "download_delay_max_sec": 6.0,
        "max_concurrent_requests": 2,
        "user_agent": "AcademicResearch-KDRT-IR-VSM/1.0",
    },
    "storage": {
        "min_free_space_gb": 8,
        "max_project_storage_gb": 45,
    },
    "paths": {
        "data_dir": "data",
        "raw_dir": "data/raw",
        "interim_dir": "data/interim",
        "processed_dir": "data/processed",
        "logs_dir": "logs",
        "reports_dir": "reports",
    },
    "quality": {
        "min_char_count": 1000,
        "min_word_count": 150,
    },
    "deduplication": {
        "enable_url_dedup": True,
        "enable_pdf_hash_dedup": True,
        "enable_text_hash_dedup": True,
        "enable_near_duplicate_check": False,
        "near_duplicate_threshold": 0.98,
    },
    "balanced_subset": {
        "enabled": True,
        "max_per_court": None,
        "max_per_year_court": None,
    },
}


class ConfigError(ValueError):
    pass


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(config_path: str | Path) -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        raise ConfigError(f"Config tidak ditemukan: {path}")

    with path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    if not isinstance(raw, dict):
        raise ConfigError("Config harus berupa mapping YAML.")

    config = deep_merge(DEFAULT_CONFIG, raw)
    validate_config(config)
    return config


def validate_config(config: dict[str, Any]) -> None:
    if not config.get("base_url"):
        raise ConfigError("base_url wajib diisi.")
    if not config.get("category"):
        raise ConfigError("category wajib diisi.")

    request_cfg = config.get("request", {})
    if request_cfg.get("max_concurrent_requests", 1) > 4:
        raise ConfigError("max_concurrent_requests terlalu tinggi untuk crawler akademik.")
    if request_cfg.get("max_retries", 0) < 0:
        raise ConfigError("max_retries tidak boleh negatif.")

    storage_cfg = config.get("storage", {})
    if storage_cfg.get("min_free_space_gb", 0) < 1:
        raise ConfigError("min_free_space_gb minimal 1 GB.")


def resolve_year_range(config: dict[str, Any], today: date | None = None) -> tuple[int, int]:
    current = today or date.today()
    end_year = config.get("end_year") or current.year
    start_year = config.get("start_year")

    if start_year is None:
        if config.get("year_mode") == "last_5_years":
            start_year = int(end_year) - 4
        else:
            start_year = int(end_year)

    start_year = int(start_year)
    end_year = int(end_year)

    if start_year > end_year:
        raise ConfigError("start_year tidak boleh lebih besar dari end_year.")

    return start_year, end_year


def ensure_directories(config: dict[str, Any], root: str | Path = ".") -> None:
    root_path = Path(root)
    paths = config["paths"]

    directory_paths = [
        paths["data_dir"],
        paths["raw_dir"],
        f"{paths['raw_dir']}/html_listing",
        f"{paths['raw_dir']}/html_detail",
        f"{paths['raw_dir']}/pdf",
        f"{paths['raw_dir']}/text",
        paths["interim_dir"],
        paths["processed_dir"],
        paths["logs_dir"],
        paths["reports_dir"],
    ]

    for directory in directory_paths:
        (root_path / directory).mkdir(parents=True, exist_ok=True)


def path_from_config(config: dict[str, Any], key: str, root: str | Path = ".") -> Path:
    paths = config["paths"]
    if key not in paths:
        raise ConfigError(f"Path key tidak dikenal: {key}")
    return Path(root) / paths[key]
