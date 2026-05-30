from pathlib import Path

import pandas as pd

from src.crawler import lock_final_dataset as lock


def write_dataset(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)


def dataset_row(**overrides) -> dict:
    row = {
        "doc_id": "doc-1",
        "decision_url": "https://putusan3.mahkamahagung.go.id/direktori/putusan/test.html",
        "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
        "pengadilan": "PN TEST",
        "text_clean_basic": "Kekerasan dalam rumah tangga terhadap korban.",
        "is_usable_for_vsm": True,
        "data_source": "manual_import",
    }
    row.update(overrides)
    return row


def test_validate_usable_dataset_rejects_empty_text(tmp_path: Path) -> None:
    path = tmp_path / "usable.csv"
    write_dataset(path, [dataset_row(text_clean_basic="")])

    result = lock.validate_dataset(path, dataset_kind="usable")

    assert result.errors == ["usable dataset has empty text_clean_basic values"]


def test_lock_dataset_copies_files_and_writes_manifest(tmp_path: Path) -> None:
    merged = tmp_path / "processed/merged.csv"
    usable = tmp_path / "processed/usable.csv"
    balanced = tmp_path / "processed/balanced.csv"
    write_dataset(merged, [dataset_row(), dataset_row(doc_id="doc-2", is_usable_for_vsm=False)])
    write_dataset(usable, [dataset_row()])
    write_dataset(balanced, [dataset_row()])

    result = lock.lock_dataset(
        merged_path=merged,
        usable_path=usable,
        balanced_path=balanced,
        lock_dir=tmp_path / "final",
        report_path=tmp_path / "reports/final_dataset_lock.md",
        locked_at="2026-05-30T00:00:00Z",
    )

    assert result["merged_rows"] == 2
    assert result["usable_rows"] == 1
    assert result["balanced_rows"] == 1
    assert (tmp_path / "final/putusan_kdrt_locked_full.csv").exists()
    assert (tmp_path / "final/putusan_kdrt_locked_usable_vsm.csv").exists()
    assert (tmp_path / "final/putusan_kdrt_locked_balanced.csv").exists()
    assert (tmp_path / "final/dataset_lock_manifest.json").exists()
    assert (tmp_path / "reports/final_dataset_lock.md").exists()
