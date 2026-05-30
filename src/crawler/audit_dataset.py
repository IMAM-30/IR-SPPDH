from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.common.config import load_config
from src.common.logging_utils import setup_logging
from src.crawler.utils import DOWNLOAD_COLUMNS, EXTRACT_COLUMNS, FINAL_COLUMNS, read_csv


REQUIRED_FINAL_COLUMNS = [
    "doc_id",
    "decision_url",
    "pdf_url",
    "judul",
    "nomor_putusan",
    "pengadilan",
    "tahun_putus",
    "text_clean_basic",
    "is_usable_for_vsm",
]


def bool_counts(series: pd.Series) -> dict[str, int]:
    return series.astype(str).value_counts(dropna=False).to_dict()


def next_stage_target(row_count: int) -> int:
    if row_count < 500:
        return 500
    if row_count < 1000:
        return 1000
    if row_count < 3000:
        return 3000
    return 7000


def run(config_path: str) -> Path:
    config = load_config(config_path)
    logger = setup_logging(config["paths"]["logs_dir"], "audit_dataset")

    processed_dir = Path(config["paths"]["processed_dir"])
    interim_dir = Path(config["paths"]["interim_dir"])
    reports_dir = Path(config["paths"]["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)

    full = read_csv(processed_dir / "putusan_kdrt_5tahun_full.csv", FINAL_COLUMNS)
    balanced = read_csv(processed_dir / "putusan_kdrt_5tahun_balanced.csv", FINAL_COLUMNS)
    downloads = read_csv(interim_dir / "downloaded_files.csv", DOWNLOAD_COLUMNS)
    extracts = read_csv(interim_dir / "extracted_texts.csv", EXTRACT_COLUMNS)

    missing_columns = [column for column in REQUIRED_FINAL_COLUMNS if column not in full.columns]
    usable_count = int(full["is_usable_for_vsm"].astype(str).str.lower().isin(["true", "1"]).sum()) if not full.empty else 0
    duplicate_count = int(full["is_duplicate"].astype(str).str.lower().isin(["true", "1"]).sum()) if not full.empty else 0
    download_success = int((downloads.get("download_status", pd.Series(dtype=str)) == "success").sum())
    extract_success = int((extracts.get("extract_status", pd.Series(dtype=str)) == "success").sum())
    total_downloads = len(downloads)
    total_extracts = len(extracts)

    if full.empty:
        char_summary = "n/a"
        word_summary = "n/a"
        year_summary = "n/a"
        court_summary = "n/a"
        top_court = "-"
        top_court_share = 0.0
    else:
        char_summary = (
            f"min={int(full['char_count'].min())}, "
            f"max={int(full['char_count'].max())}, "
            f"mean={round(full['char_count'].mean(), 1)}"
        )
        word_summary = (
            f"min={int(full['word_count'].min())}, "
            f"max={int(full['word_count'].max())}, "
            f"mean={round(full['word_count'].mean(), 1)}"
        )
        year_summary = str(full["tahun_putus"].value_counts(dropna=False).sort_index().to_dict())
        court_counts = full["pengadilan"].value_counts(dropna=False)
        court_summary = str(court_counts.head(10).to_dict())
        top_court = str(court_counts.index[0])
        top_court_share = float(court_counts.iloc[0] / len(full))

    pipeline_green = (
        len(full) > 0
        and total_downloads > 0
        and total_extracts > 0
        and download_success == total_downloads
        and extract_success == total_extracts
        and duplicate_count == 0
        and not missing_columns
    )
    usable_green = usable_count >= 100
    distribution_green = top_court_share <= 0.80
    next_target = next_stage_target(len(full))
    if pipeline_green and usable_green and distribution_green:
        scale_decision = f"GREEN_TO_CONTINUE_{next_target}"
        scale_note = f"Aman lanjut tahap {next_target} dengan audit ulang setelah selesai."
    elif pipeline_green and usable_green:
        scale_decision = f"HOLD_BEFORE_{next_target}_FIX_DISTRIBUTION"
        scale_note = (
            "Pipeline siap, tetapi distribusi pengadilan terlalu berat pada satu sumber. "
            f"Perbaiki variasi sumber sebelum {next_target}."
        )
    else:
        scale_decision = f"HOLD_BEFORE_{next_target}_FIX_QUALITY"
        scale_note = (
            f"Belum aman lanjut {next_target}. "
            "Tambah/bersihkan kandidat sampai minimal 100 dokumen usable dan pipeline hijau."
        )

    report = f"""# Dataset Quality Audit

## Status
- Dataset full rows: {len(full)}
- Dataset balanced rows: {len(balanced)}
- PDF download success: {download_success}/{total_downloads}
- Text extraction success: {extract_success}/{total_extracts}
- Usable for VSM: {usable_count}/{len(full)}
- Duplicate rows: {duplicate_count}
- Missing required columns: {missing_columns}

## Quality
- Character count: {char_summary}
- Word count: {word_summary}
- KDRT validation: {full["kdrt_validation_status"].value_counts(dropna=False).to_dict() if not full.empty else {}}
- Years: {year_summary}
- Top courts: {court_summary}
- Top court dominance: {top_court} ({round(top_court_share * 100, 1)}%)

## Stage Readiness
- Pipeline green: {pipeline_green}
- Minimum 100 usable documents met: {usable_green}
- Distribution healthy for scaling: {distribution_green}
- Next staged target: {next_target}
- Scale decision: {scale_decision}
- Scale note: {scale_note}

## Notes
- Primary Direktori Putusan endpoint may be blocked by Cloudflare challenge.
- Current green smoke uses official direct PDF files from JDIH Mahkamah Agung RI seed fallback.
- Full crawl should prefer Direktori Putusan once access is normal; JDIH fallback is suitable for proving PDF/text/CSV pipeline behavior.
"""

    output_path = reports_dir / "dataset_quality_audit.md"
    output_path.write_text(report, encoding="utf-8")
    logger.info("Audit dataset dibuat: %s", output_path)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit kualitas dataset hasil crawling.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config)


if __name__ == "__main__":
    main()
