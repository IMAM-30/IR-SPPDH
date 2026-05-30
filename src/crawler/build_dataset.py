from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.common.config import ensure_directories, load_config, resolve_year_range
from src.common.logging_utils import setup_logging
from src.crawler.utils import (
    DETAIL_COLUMNS,
    DISCOVERY_COLUMNS,
    DOWNLOAD_COLUMNS,
    EXTRACT_COLUMNS,
    FINAL_COLUMNS,
    clean_basic_text,
    normalize_text_for_hash,
    now_iso,
    parse_year,
    read_csv,
    sha256_text,
    stable_id,
    validate_kdrt,
    write_csv,
)


def read_text_file(path_value) -> str:
    if path_value is None or pd.isna(path_value):
        return ""
    path = Path(str(path_value))
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")


def truthy(value) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or pd.isna(value):
        return False
    return str(value).strip().lower() in {"true", "1", "yes", "ya"}


def safe_str(value) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value)


def safe_int(value, default: int = 0) -> int:
    if value is None or pd.isna(value):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def build_base_dataframe(config: dict) -> pd.DataFrame:
    paths = config["paths"]
    interim_dir = Path(paths["interim_dir"])

    discovery = read_csv(interim_dir / "discovered_decisions.csv", DISCOVERY_COLUMNS)
    details = read_csv(interim_dir / "decision_details.csv", DETAIL_COLUMNS)
    downloads = read_csv(interim_dir / "downloaded_files.csv", DOWNLOAD_COLUMNS)
    extracts = read_csv(interim_dir / "extracted_texts.csv", EXTRACT_COLUMNS)

    if details.empty:
        raise FileNotFoundError("decision_details.csv belum tersedia atau kosong.")

    discovery_small = discovery[
        [col for col in ["decision_url", "kategori", "tahun_target", "crawl_batch"] if col in discovery.columns]
    ].drop_duplicates(subset=["decision_url"], keep="last")

    downloads_small = downloads[
        [
            col
            for col in [
                "decision_url",
                "local_pdf_path",
                "file_size_bytes",
                "sha256_pdf",
                "download_status",
                "download_error",
            ]
            if col in downloads.columns
        ]
    ].drop_duplicates(subset=["decision_url"], keep="last")

    extracts_small = extracts.drop_duplicates(subset=["decision_url"], keep="last")

    df = details.drop_duplicates(subset=["decision_url"], keep="last")
    if not discovery_small.empty:
        df = df.merge(discovery_small, on="decision_url", how="left")
    if not downloads_small.empty:
        df = df.merge(downloads_small, on="decision_url", how="left")
    if not extracts_small.empty:
        df = df.merge(extracts_small, on="decision_url", how="left", suffixes=("", "_extract"))

    return df


def add_final_columns(df: pd.DataFrame) -> pd.DataFrame:
    timestamp = now_iso()
    records: list[dict] = []

    for row in df.to_dict("records"):
        text_raw = read_text_file(row.get("local_text_path"))
        text_clean = clean_basic_text(text_raw)
        normalized_for_hash = normalize_text_for_hash(text_clean)
        metadata_text = " ".join(
            safe_str(row.get(column))
            for column in [
                "judul",
                "nomor_putusan",
                "pengadilan",
                "klasifikasi",
                "sub_klasifikasi",
                "ringkasan_raw",
            ]
        )

        tahun_putus = parse_year(row.get("tanggal_putus"))
        tahun_upload = parse_year(row.get("tanggal_upload"))
        char_count = safe_int(row.get("char_count"), len(text_clean))
        word_count = safe_int(row.get("word_count"), len(text_clean.split()))
        page_count = safe_int(row.get("page_count"), 0)

        records.append(
            {
                "doc_id": stable_id(safe_str(row.get("decision_url")), 16),
                "decision_url": row.get("decision_url"),
                "pdf_url": row.get("pdf_url"),
                "judul": row.get("judul"),
                "nomor_putusan": row.get("nomor_putusan"),
                "pengadilan": row.get("pengadilan"),
                "tingkat_pengadilan": row.get("tingkat_pengadilan"),
                "klasifikasi": row.get("klasifikasi"),
                "sub_klasifikasi": row.get("sub_klasifikasi"),
                "tanggal_register": row.get("tanggal_register"),
                "tanggal_putus": row.get("tanggal_putus"),
                "tanggal_upload": row.get("tanggal_upload"),
                "tahun_putus": tahun_putus or row.get("tahun_target"),
                "tahun_upload": tahun_upload,
                "para_pihak_raw": row.get("para_pihak_raw"),
                "ringkasan_raw": row.get("ringkasan_raw"),
                "local_pdf_path": row.get("local_pdf_path"),
                "local_text_path": row.get("local_text_path"),
                "text_raw": text_raw,
                "text_clean_basic": text_clean,
                "char_count": char_count,
                "word_count": word_count,
                "page_count": page_count,
                "sha256_pdf": row.get("sha256_pdf"),
                "sha256_text_normalized": sha256_text(normalized_for_hash) if normalized_for_hash else None,
                "kdrt_validation_status": validate_kdrt(
                    f"{metadata_text} {text_clean}",
                    kategori=safe_str(row.get("kategori")),
                ),
                "is_duplicate": False,
                "duplicate_reason": None,
                "duplicate_group_id": None,
                "is_usable_for_vsm": False,
                "crawl_batch": row.get("crawl_batch"),
                "created_at": timestamp,
                "updated_at": timestamp,
                "_extract_status": row.get("extract_status"),
                "_is_text_extractable": row.get("is_text_extractable"),
            }
        )

    return pd.DataFrame(records)


def mark_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["is_duplicate"] = False
    df["duplicate_reason"] = None
    df["duplicate_group_id"] = None

    duplicate_specs = [
        ("url_duplicate", ["decision_url"]),
        ("pdf_duplicate", ["sha256_pdf"]),
        ("decision_number_duplicate", ["nomor_putusan", "pengadilan", "tanggal_putus"]),
        ("text_duplicate", ["sha256_text_normalized"]),
    ]

    for reason, columns in duplicate_specs:
        available = [column for column in columns if column in df.columns]
        if len(available) != len(columns):
            continue

        subset = df[available].copy()
        non_empty = subset.apply(lambda col: col.notna() & (col.astype(str).str.strip() != "")).all(axis=1)
        duplicated = df.loc[non_empty, available].duplicated(keep="first")
        duplicate_indexes = duplicated[duplicated].index

        for index in duplicate_indexes:
            values = "|".join(safe_str(df.at[index, column]) for column in available)
            df.at[index, "is_duplicate"] = True
            existing_reason = df.at[index, "duplicate_reason"]
            df.at[index, "duplicate_reason"] = (
                reason if not existing_reason or pd.isna(existing_reason) else f"{existing_reason};{reason}"
            )
            df.at[index, "duplicate_group_id"] = f"{reason}:{stable_id(values, 12)}"

    return df


def mark_usable(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    quality = config["quality"]
    min_chars = int(quality["min_char_count"])
    min_words = int(quality["min_word_count"])

    usable_statuses = {"kdrt_validated", "kdrt_weak_signal"}
    df = df.copy()
    df["is_usable_for_vsm"] = df.apply(
        lambda row: (
            safe_str(row.get("_extract_status")) == "success"
            and truthy(row.get("_is_text_extractable"))
            and safe_int(row.get("char_count"), 0) >= min_chars
            and safe_int(row.get("word_count"), 0) >= min_words
            and safe_str(row.get("kdrt_validation_status")) in usable_statuses
            and not truthy(row.get("is_duplicate"))
        ),
        axis=1,
    )
    return df


def write_distribution_reports(df: pd.DataFrame, config: dict) -> None:
    reports_dir = Path(config["paths"]["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)

    base = df[df["is_usable_for_vsm"] == True].copy()  # noqa: E712
    if base.empty:
        base = df.copy()

    by_year = base.groupby("tahun_putus", dropna=False).size().reset_index(name="total_documents")
    by_court = base.groupby("pengadilan", dropna=False).size().reset_index(name="total_documents")
    by_year_court = (
        base.groupby(["tahun_putus", "pengadilan"], dropna=False).size().reset_index(name="total_documents")
    )

    by_year.to_csv(reports_dir / "dataset_distribution_by_year.csv", index=False)
    by_court.sort_values("total_documents", ascending=False).to_csv(
        reports_dir / "dataset_distribution_by_court.csv",
        index=False,
    )
    by_year_court.to_csv(reports_dir / "dataset_distribution_by_year_and_court.csv", index=False)


def write_crawl_summary(df: pd.DataFrame, config: dict) -> None:
    reports_dir = Path(config["paths"]["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)
    start_year, end_year = resolve_year_range(config)

    interim_dir = Path(config["paths"]["interim_dir"])
    discovery = read_csv(interim_dir / "discovered_decisions.csv", DISCOVERY_COLUMNS)
    details = read_csv(interim_dir / "decision_details.csv", DETAIL_COLUMNS)
    downloads = read_csv(interim_dir / "downloaded_files.csv", DOWNLOAD_COLUMNS)
    extracts = read_csv(interim_dir / "extracted_texts.csv", EXTRACT_COLUMNS)

    fetch_status = details.get("fetch_status", pd.Series(dtype=str))
    seeded_count = int((fetch_status == "seeded_pdf_url").sum())
    detail_success_count = int((fetch_status == "success").sum())
    source_note = "Direktori Putusan MA RI"
    if seeded_count:
        source_note = "JDIH MA RI official PDF seed fallback; Direktori Putusan blocked by access challenge"

    total_pdf_success = int((downloads.get("download_status", pd.Series(dtype=str)) == "success").sum())
    total_pdf_failed = int((downloads.get("download_status", pd.Series(dtype=str)) != "success").sum())
    total_extract_success = int((extracts.get("extract_status", pd.Series(dtype=str)) == "success").sum())
    total_usable = int((df["is_usable_for_vsm"] == True).sum())  # noqa: E712
    total_duplicates = int((df["is_duplicate"] == True).sum())  # noqa: E712

    by_year = df[df["is_usable_for_vsm"] == True].groupby("tahun_putus").size()  # noqa: E712
    by_court = df[df["is_usable_for_vsm"] == True].groupby("pengadilan").size()  # noqa: E712
    dominant_year = str(by_year.idxmax()) if not by_year.empty else "-"
    dominant_court = str(by_court.idxmax()) if not by_court.empty else "-"

    summary = f"""# Crawl Summary

## Target
- Kategori: {config.get("category_name", "KDRT")}
- Tahun: {start_year}-{end_year}
- Sumber: {source_note}

## Hasil
- Total link ditemukan: {len(discovery)}
- Total halaman detail berhasil dibuka: {detail_success_count}
- Total seed PDF resmi JDIH: {seeded_count}
- Total PDF berhasil diunduh: {total_pdf_success}
- Total PDF gagal diunduh: {total_pdf_failed}
- Total teks berhasil diekstrak: {total_extract_success}
- Total dokumen layak VSM: {total_usable}
- Total duplikat: {total_duplicates}
- Total dokumen final full: {len(df)}
- Total dokumen final balanced: lihat `data/processed/putusan_kdrt_5tahun_balanced.csv` setelah `make_balanced_subset` dijalankan.

## Distribusi
- Distribusi per tahun: `reports/dataset_distribution_by_year.csv`
- Distribusi per pengadilan: `reports/dataset_distribution_by_court.csv`
- Pengadilan paling dominan: {dominant_court}
- Tahun paling dominan: {dominant_year}

## Masalah
- Dokumen gagal ekstrak: {int((extracts.get("extract_status", pd.Series(dtype=str)) == "extract_failed").sum())}
- Dokumen tanpa PDF: {int((details.get("fetch_status", pd.Series(dtype=str)) == "missing_pdf_url").sum())}
- Dokumen terlalu pendek: {int((extracts.get("extract_status", pd.Series(dtype=str)) == "too_short").sum())}

## Rekomendasi
- Jika dokumen layak VSM kurang dari 1000, perluas fallback ke `tahunjenis/upload`, evaluasi link gagal, dan aktifkan fallback ekstraksi PDF.
- Jika distribusi terlalu berat pada satu pengadilan, gunakan subset balanced untuk evaluasi tambahan.
"""
    (reports_dir / "crawl_summary.md").write_text(summary, encoding="utf-8")


def run(config_path: str) -> Path:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "build_dataset")

    df = build_base_dataframe(config)
    final_df = add_final_columns(df)
    final_df = mark_duplicates(final_df)
    final_df = mark_usable(final_df, config)
    final_df = final_df[FINAL_COLUMNS]

    output_path = Path(config["paths"]["processed_dir"]) / "putusan_kdrt_5tahun_full.csv"
    write_csv(final_df, output_path, FINAL_COLUMNS)
    write_distribution_reports(final_df, config)
    write_crawl_summary(final_df, config)

    logger.info("Dataset final dibuat: %s (%s baris)", output_path, len(final_df))
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build dataset final putusan KDRT.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config)


if __name__ == "__main__":
    main()
