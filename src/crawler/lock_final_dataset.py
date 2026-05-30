from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.crawler.utils import now_iso


DEFAULT_MERGED_PATH = Path("data/processed/putusan_kdrt_final_merged.csv")
DEFAULT_USABLE_PATH = Path("data/processed/putusan_kdrt_final_usable.csv")
DEFAULT_BALANCED_PATH = Path("data/processed/putusan_kdrt_final_balanced.csv")
DEFAULT_LOCK_DIR = Path("data/final")
DEFAULT_REPORT_PATH = Path("reports/final_dataset_lock.md")

LOCKED_FILES = {
    "merged": "putusan_kdrt_locked_full.csv",
    "usable": "putusan_kdrt_locked_usable_vsm.csv",
    "balanced": "putusan_kdrt_locked_balanced.csv",
}
REQUIRED_COLUMNS = [
    "doc_id",
    "decision_url",
    "nomor_putusan",
    "pengadilan",
    "text_clean_basic",
    "is_usable_for_vsm",
    "data_source",
]


@dataclass
class DatasetValidation:
    path: Path
    dataset_kind: str
    row_count: int
    column_count: int
    sha256: str
    byte_size: int
    data_source_counts: dict[str, int]
    errors: list[str]


def truthy_series(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().isin({"true", "1", "yes"})


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_dataset(path: Path, dataset_kind: str) -> DatasetValidation:
    errors: list[str] = []
    if not path.exists():
        return DatasetValidation(path, dataset_kind, 0, 0, "", 0, {}, [f"missing file: {path}"])

    df = pd.read_csv(path)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        errors.append(f"missing required columns: {missing_columns}")

    if df.empty:
        errors.append("dataset is empty")

    if "doc_id" in df.columns and df["doc_id"].duplicated().any():
        errors.append("doc_id values are not unique")

    if dataset_kind in {"usable", "balanced"} and "is_usable_for_vsm" in df.columns:
        if not truthy_series(df["is_usable_for_vsm"]).all():
            errors.append(f"{dataset_kind} dataset contains non-usable rows")

    if dataset_kind in {"usable", "balanced"} and "text_clean_basic" in df.columns:
        if df["text_clean_basic"].fillna("").astype(str).str.strip().eq("").any():
            errors.append(f"{dataset_kind} dataset has empty text_clean_basic values")

    data_source_counts: dict[str, int] = {}
    if "data_source" in df.columns:
        data_source_counts = {
            str(key): int(value)
            for key, value in df["data_source"].fillna("").astype(str).value_counts().sort_index().items()
        }

    return DatasetValidation(
        path=path,
        dataset_kind=dataset_kind,
        row_count=len(df),
        column_count=len(df.columns),
        sha256=sha256_file(path),
        byte_size=path.stat().st_size,
        data_source_counts=data_source_counts,
        errors=errors,
    )


def git_metadata() -> dict[str, str]:
    def run_git(args: list[str]) -> str:
        try:
            result = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except Exception:  # noqa: BLE001 - lock metadata should not fail outside git repos
            return ""

    return {
        "commit": run_git(["rev-parse", "HEAD"]),
        "branch": run_git(["branch", "--show-current"]),
        "status_short": run_git(["status", "--short"]),
    }


def copy_locked_file(source: Path, lock_dir: Path, dataset_kind: str) -> Path:
    target = lock_dir / LOCKED_FILES[dataset_kind]
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return target


def write_manifest(
    manifest_path: Path,
    *,
    locked_at: str,
    validations: dict[str, DatasetValidation],
    locked_paths: dict[str, Path],
) -> None:
    manifest = {
        "status": "LOCKED",
        "locked_at": locked_at,
        "git": git_metadata(),
        "datasets": [],
        "rules": [
            "Do not continue crawling for this dataset lock.",
            "Use putusan_kdrt_locked_usable_vsm.csv for VSM experiments unless a balanced subset is explicitly needed.",
            "Regenerate this lock only after a documented dataset change.",
        ],
    }
    for kind, validation in validations.items():
        locked_path = locked_paths[kind]
        manifest["datasets"].append(
            {
                "kind": kind,
                "source_path": str(validation.path),
                "locked_path": str(locked_path),
                "rows": validation.row_count,
                "columns": validation.column_count,
                "sha256": sha256_file(locked_path),
                "bytes": locked_path.stat().st_size,
                "data_source_counts": validation.data_source_counts,
            }
        )
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_report(
    report_path: Path,
    *,
    locked_at: str,
    validations: dict[str, DatasetValidation],
    locked_paths: dict[str, Path],
) -> None:
    lines = [
        "# Final Dataset Lock",
        "",
        f"- Status: LOCKED",
        f"- Locked at: {locked_at}",
        "- Crawling status: CLOSED / no further crawling",
        "",
        "## Locked Files",
    ]
    for kind, validation in validations.items():
        lines.extend(
            [
                f"- {kind}: `{locked_paths[kind]}`",
                f"  - rows: {validation.row_count}",
                f"  - columns: {validation.column_count}",
                f"  - sha256: `{sha256_file(locked_paths[kind])}`",
                f"  - data_source_counts: {validation.data_source_counts}",
            ]
        )
    lines.extend(
        [
            "",
            "## Usage",
            "- Main dataset for VSM: `data/final/putusan_kdrt_locked_usable_vsm.csv`",
            "- Full audit dataset: `data/final/putusan_kdrt_locked_full.csv`",
            "- Balanced subset: `data/final/putusan_kdrt_locked_balanced.csv`",
        ]
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def lock_dataset(
    merged_path: Path = DEFAULT_MERGED_PATH,
    usable_path: Path = DEFAULT_USABLE_PATH,
    balanced_path: Path = DEFAULT_BALANCED_PATH,
    lock_dir: Path = DEFAULT_LOCK_DIR,
    report_path: Path = DEFAULT_REPORT_PATH,
    locked_at: str | None = None,
) -> dict[str, int | Path]:
    locked_at = locked_at or now_iso()
    inputs = {
        "merged": merged_path,
        "usable": usable_path,
        "balanced": balanced_path,
    }
    validations = {kind: validate_dataset(path, kind) for kind, path in inputs.items()}
    errors = [
        f"{kind}: {error}"
        for kind, validation in validations.items()
        for error in validation.errors
    ]
    if errors:
        raise ValueError("Dataset lock validation failed:\n" + "\n".join(errors))

    lock_dir.mkdir(parents=True, exist_ok=True)
    locked_paths = {kind: copy_locked_file(path, lock_dir, kind) for kind, path in inputs.items()}
    manifest_path = lock_dir / "dataset_lock_manifest.json"
    lock_note_path = lock_dir / "DATASET_LOCKED.md"
    write_manifest(manifest_path, locked_at=locked_at, validations=validations, locked_paths=locked_paths)
    write_report(report_path, locked_at=locked_at, validations=validations, locked_paths=locked_paths)
    shutil.copy2(report_path, lock_note_path)

    return {
        "merged_rows": validations["merged"].row_count,
        "usable_rows": validations["usable"].row_count,
        "balanced_rows": validations["balanced"].row_count,
        "lock_dir": lock_dir,
        "manifest": manifest_path,
        "report": report_path,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lock dataset final KDRT untuk eksperimen IR/VSM.")
    parser.add_argument("--merged", type=Path, default=DEFAULT_MERGED_PATH)
    parser.add_argument("--usable", type=Path, default=DEFAULT_USABLE_PATH)
    parser.add_argument("--balanced", type=Path, default=DEFAULT_BALANCED_PATH)
    parser.add_argument("--lock-dir", type=Path, default=DEFAULT_LOCK_DIR)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = lock_dataset(
        merged_path=args.merged,
        usable_path=args.usable,
        balanced_path=args.balanced,
        lock_dir=args.lock_dir,
        report_path=args.report,
    )
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
