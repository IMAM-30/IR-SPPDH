from __future__ import annotations

import argparse
import csv
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.common.config import ensure_directories, load_config
from src.crawler import make_balanced_subset
from src.crawler.build_dataset import mark_duplicates, mark_usable, safe_int, safe_str
from src.crawler.extract_texts import extract_pdf_text
from src.crawler.utils import (
    FINAL_COLUMNS,
    clean_basic_text,
    is_probably_pdf,
    normalize_text_for_hash,
    now_iso,
    parse_year,
    sha256_file,
    sha256_text,
    stable_id,
    validate_kdrt,
    write_csv,
)


DEFAULT_MANUAL_ROOT = Path("Data Manual")
DEFAULT_QUEUE_PATH = Path("manual_sources/part1_manual_download/download_queue_427.csv")
DEFAULT_TEAM_SPLIT_DIR = Path("manual_sources/part1_manual_download/team_splits")
DEFAULT_MANUAL_TEXT_DIR = Path("manual_sources/part1_manual_download/manual_texts")
DEFAULT_REPORT_DIR = Path("manual_sources/part1_manual_download/reports")
DEFAULT_EXISTING_DATASET = Path("data/processed/putusan_kdrt_5tahun_full.csv")
DEFAULT_MERGED_DATASET = Path("data/processed/putusan_kdrt_final_merged.csv")
DEFAULT_USABLE_DATASET = Path("data/processed/putusan_kdrt_final_usable.csv")
DEFAULT_BALANCED_DATASET = Path("data/processed/putusan_kdrt_final_balanced.csv")

MANUAL_PROVENANCE_COLUMNS = [
    "data_source",
    "manual_queue_no",
    "manual_priority",
    "manual_status_link",
    "manual_original_path",
    "manual_imported_at",
    "manual_extract_status",
    "manual_extract_method",
]
MERGED_COLUMNS = FINAL_COLUMNS + MANUAL_PROVENANCE_COLUMNS


@dataclass
class ManualMatch:
    source_path: Path
    target_path: Path
    queue_row: dict
    match_key: str
    sha256_pdf: str = ""


@dataclass
class MatchResult:
    matches: list[ManualMatch]
    unmatched: list[Path]
    ambiguous: list[tuple[Path, list[dict]]]


def read_dict_rows(path: Path) -> tuple[list[dict], list[str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader), list(reader.fieldnames or [])


def write_dict_rows(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def normalize_decision_key(value: str) -> str:
    stem = Path(value).stem
    stem = re.sub(r"_20\d{12,14}$", "", stem)
    stem = re.sub(r"[^a-zA-Z0-9]+", "_", stem).strip("_").lower()
    return stem


def match_manual_pdfs(manual_pdf_paths: list[Path], queue_rows: list[dict]) -> MatchResult:
    queue_index: list[tuple[str, dict]] = []
    for row in queue_rows:
        target = row.get("manual_file_target") or row.get("local_pdf_filename") or ""
        if target:
            queue_index.append((normalize_decision_key(target), row))

    matches: list[ManualMatch] = []
    unmatched: list[Path] = []
    ambiguous: list[tuple[Path, list[dict]]] = []

    for source_path in sorted(manual_pdf_paths):
        match_key = normalize_decision_key(source_path.name)
        hits = [row for queue_key, row in queue_index if queue_key.startswith(match_key)]
        if len(hits) == 1:
            row = hits[0]
            matches.append(
                ManualMatch(
                    source_path=source_path,
                    target_path=Path(row["manual_file_target"]),
                    queue_row=row,
                    match_key=match_key,
                )
            )
        elif len(hits) > 1:
            ambiguous.append((source_path, hits))
        else:
            unmatched.append(source_path)

    return MatchResult(matches=matches, unmatched=unmatched, ambiguous=ambiguous)


def copy_matched_pdfs(matches: list[ManualMatch]) -> None:
    for match in matches:
        if not is_probably_pdf(match.source_path):
            raise ValueError(f"File bukan PDF valid: {match.source_path}")
        match.target_path.parent.mkdir(parents=True, exist_ok=True)
        if match.target_path.exists():
            existing_hash = sha256_file(match.target_path)
            source_hash = sha256_file(match.source_path)
            if existing_hash != source_hash:
                raise FileExistsError(f"Target sudah ada dengan isi berbeda: {match.target_path}")
            match.sha256_pdf = source_hash
            continue
        shutil.copy2(match.source_path, match.target_path)
        match.sha256_pdf = sha256_file(match.target_path)


def mark_imported_rows(queue_rows: list[dict], matches: list[ManualMatch], imported_at: str) -> list[dict]:
    matches_by_queue_no = {safe_str(match.queue_row.get("queue_no")): match for match in matches}
    updated: list[dict] = []

    for row in queue_rows:
        row = dict(row)
        match = matches_by_queue_no.get(safe_str(row.get("queue_no")))
        if match:
            row["manual_status"] = "downloaded"
            row["downloaded_pdf_path"] = str(match.target_path)
            source_marker = f"imported_from={match.source_path}"
            hash_marker = f"sha256_pdf={match.sha256_pdf}"
            note = (
                f"{source_marker}; "
                f"imported_at={imported_at}; "
                f"{hash_marker}"
            )
            existing_note = safe_str(row.get("manual_notes")).strip()
            if source_marker in existing_note and hash_marker in existing_note:
                row["manual_notes"] = existing_note
            else:
                row["manual_notes"] = note if not existing_note else f"{existing_note}; {note}"
        updated.append(row)

    return updated


def sync_team_split_rows(team_rows: list[dict], queue_by_no: dict[str, dict]) -> list[dict]:
    synced: list[dict] = []
    for row in team_rows:
        row = dict(row)
        master = queue_by_no.get(safe_str(row.get("queue_no")))
        if master:
            for column in ["manual_status", "downloaded_pdf_path", "manual_notes"]:
                if column in row and column in master:
                    row[column] = master[column]
        synced.append(row)
    return synced


def sync_team_split_files(team_split_dir: Path, updated_queue_rows: list[dict]) -> None:
    if not team_split_dir.exists():
        return

    queue_by_no = {safe_str(row.get("queue_no")): row for row in updated_queue_rows}
    for path in sorted(team_split_dir.glob("download_queue_*.csv")):
        rows, columns = read_dict_rows(path)
        if "queue_no" not in columns:
            continue
        write_dict_rows(path, sync_team_split_rows(rows, queue_by_no), columns)


def extract_manual_texts(matches: list[ManualMatch], text_dir: Path, config: dict, imported_at: str) -> dict[str, dict]:
    quality = config["quality"]
    text_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict] = {}

    for match in matches:
        text_path = text_dir / f"{match.target_path.stem}.txt"
        try:
            raw_text, page_count, method = extract_pdf_text(match.target_path)
            cleaned = clean_basic_text(raw_text)
            char_count = len(cleaned)
            word_count = len(cleaned.split())
            if char_count == 0 or word_count == 0:
                status = "ocr_needed"
                extractable = False
            elif char_count < int(quality["min_char_count"]) or word_count < int(quality["min_word_count"]):
                status = "too_short"
                extractable = True
            else:
                status = "success"
                extractable = True
            text_path.write_text(cleaned, encoding="utf-8")
            results[safe_str(match.queue_row.get("queue_no"))] = {
                "local_text_path": str(text_path),
                "text_raw": cleaned,
                "text_clean_basic": cleaned,
                "extract_method": method,
                "extract_status": status,
                "char_count": char_count,
                "word_count": word_count,
                "page_count": page_count,
                "is_text_extractable": extractable,
                "extracted_at": imported_at,
                "extract_error": "",
            }
        except Exception as exc:  # noqa: BLE001 - persist row-level extraction failure
            results[safe_str(match.queue_row.get("queue_no"))] = {
                "local_text_path": str(text_path) if text_path.exists() else "",
                "text_raw": "",
                "text_clean_basic": "",
                "extract_method": "",
                "extract_status": "extract_failed",
                "char_count": 0,
                "word_count": 0,
                "page_count": 0,
                "is_text_extractable": False,
                "extracted_at": imported_at,
                "extract_error": str(exc),
            }

    return results


def build_manual_dataframe(
    matches: list[ManualMatch],
    extracts_by_queue_no: dict[str, dict],
    imported_at: str,
) -> pd.DataFrame:
    records: list[dict] = []
    for match in matches:
        row = match.queue_row
        queue_no = safe_str(row.get("queue_no"))
        extract = extracts_by_queue_no.get(queue_no, {})
        text_clean = safe_str(extract.get("text_clean_basic"))
        metadata_text = " ".join(
            safe_str(row.get(column))
            for column in [
                "nomor_putusan",
                "pengadilan",
                "klasifikasi",
                "sub_klasifikasi",
                "catatan",
            ]
        )
        normalized_for_hash = normalize_text_for_hash(text_clean)
        decision_url = safe_str(row.get("source_url")) or f"manual://queue/{queue_no}"
        tahun_putus = parse_year(row.get("tanggal_putus")) or safe_int(row.get("tahun_target"), 0)

        records.append(
            {
                "doc_id": stable_id(decision_url, 16),
                "decision_url": decision_url,
                "pdf_url": row.get("direct_download_url"),
                "judul": f"Putusan {row.get('nomor_putusan')}",
                "nomor_putusan": row.get("nomor_putusan"),
                "pengadilan": row.get("pengadilan"),
                "tingkat_pengadilan": row.get("tingkat_pengadilan"),
                "klasifikasi": row.get("klasifikasi"),
                "sub_klasifikasi": row.get("sub_klasifikasi"),
                "tanggal_register": "",
                "tanggal_putus": row.get("tanggal_putus"),
                "tanggal_upload": row.get("tanggal_upload"),
                "tahun_putus": tahun_putus if tahun_putus else None,
                "tahun_upload": parse_year(row.get("tanggal_upload")),
                "para_pihak_raw": "",
                "ringkasan_raw": row.get("catatan"),
                "local_pdf_path": str(match.target_path),
                "local_text_path": extract.get("local_text_path"),
                "text_raw": extract.get("text_raw"),
                "text_clean_basic": text_clean,
                "char_count": extract.get("char_count", 0),
                "word_count": extract.get("word_count", 0),
                "page_count": extract.get("page_count", 0),
                "sha256_pdf": match.sha256_pdf,
                "sha256_text_normalized": sha256_text(normalized_for_hash) if normalized_for_hash else None,
                "kdrt_validation_status": validate_kdrt(f"{metadata_text} {text_clean}", kategori="KDRT"),
                "is_duplicate": False,
                "duplicate_reason": None,
                "duplicate_group_id": None,
                "is_usable_for_vsm": False,
                "crawl_batch": "manual_final_import",
                "created_at": imported_at,
                "updated_at": imported_at,
                "data_source": "manual_import",
                "manual_queue_no": queue_no,
                "manual_priority": row.get("priority"),
                "manual_status_link": row.get("status_link"),
                "manual_original_path": str(match.source_path),
                "manual_imported_at": imported_at,
                "manual_extract_status": extract.get("extract_status"),
                "manual_extract_method": extract.get("extract_method"),
                "_extract_status": extract.get("extract_status"),
                "_is_text_extractable": extract.get("is_text_extractable"),
            }
        )

    return pd.DataFrame(records)


def prepare_existing_dataframe(path: Path) -> pd.DataFrame:
    existing = pd.read_csv(path)
    for column in MANUAL_PROVENANCE_COLUMNS:
        if column not in existing.columns:
            existing[column] = ""
    existing["data_source"] = existing["data_source"].replace("", pd.NA).fillna("automatic_pipeline")
    existing["_extract_status"] = existing.apply(
        lambda row: "success"
        if safe_int(row.get("char_count"), 0) > 0 and safe_str(row.get("local_text_path"))
        else "extract_failed",
        axis=1,
    )
    existing["_is_text_extractable"] = existing["_extract_status"] == "success"
    return existing


def build_merged_outputs(existing: pd.DataFrame, manual_df: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    combined = pd.concat([existing, manual_df], ignore_index=True)
    combined = mark_duplicates(combined)
    combined = mark_usable(combined, config)

    merged_columns = [column for column in MERGED_COLUMNS if column in combined.columns]
    combined = combined[merged_columns + [column for column in combined.columns if column.startswith("_")]]

    public_combined = combined[[column for column in combined.columns if not column.startswith("_")]].copy()
    usable = public_combined[
        public_combined["is_usable_for_vsm"].astype(str).str.lower().isin({"true", "1", "yes"})
    ].copy()
    balanced = make_balanced_subset.make_subset(public_combined, config)
    return public_combined, usable, balanced


def write_import_reports(
    matches: list[ManualMatch],
    unmatched: list[Path],
    ambiguous: list[tuple[Path, list[dict]]],
    extracts_by_queue_no: dict[str, dict],
    report_dir: Path,
) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    match_rows = []
    for match in matches:
        queue_no = safe_str(match.queue_row.get("queue_no"))
        extract = extracts_by_queue_no.get(queue_no, {})
        match_rows.append(
            {
                "queue_no": queue_no,
                "priority": match.queue_row.get("priority"),
                "status_link": match.queue_row.get("status_link"),
                "nomor_putusan": match.queue_row.get("nomor_putusan"),
                "pengadilan": match.queue_row.get("pengadilan"),
                "source_pdf_path": str(match.source_path),
                "target_pdf_path": str(match.target_path),
                "sha256_pdf": match.sha256_pdf,
                "extract_status": extract.get("extract_status"),
                "char_count": extract.get("char_count"),
                "word_count": extract.get("word_count"),
                "page_count": extract.get("page_count"),
                "extract_error": extract.get("extract_error"),
            }
        )
    pd.DataFrame(match_rows).to_csv(report_dir / "manual_import_matches.csv", index=False)
    pd.DataFrame({"source_pdf_path": [str(path) for path in unmatched]}).to_csv(
        report_dir / "manual_import_unmatched.csv",
        index=False,
    )
    pd.DataFrame(
        [
            {
                "source_pdf_path": str(source),
                "candidate_queue_no": "|".join(safe_str(row.get("queue_no")) for row in rows),
            }
            for source, rows in ambiguous
        ]
    ).to_csv(report_dir / "manual_import_ambiguous.csv", index=False)


def write_summary(
    path: Path,
    *,
    matches: list[ManualMatch],
    unmatched: list[Path],
    ambiguous: list[tuple[Path, list[dict]]],
    merged: pd.DataFrame,
    usable: pd.DataFrame,
    balanced: pd.DataFrame,
) -> None:
    manual_rows = merged[merged["data_source"] == "manual_import"]
    manual_usable = manual_rows[manual_rows["is_usable_for_vsm"].astype(str).str.lower().isin({"true", "1", "yes"})]
    duplicate_count = int(merged["is_duplicate"].astype(str).str.lower().isin({"true", "1", "yes"}).sum())
    summary = f"""# Manual Data Integration Report

## Source
- Manual source folder: `Data Manual/`
- Official manual target: `manual_sources/part1_manual_download/manual_downloads/`
- Manual queue: `manual_sources/part1_manual_download/download_queue_427.csv`

## Import Result
- Manual PDFs matched and imported: {len(matches)}
- Unmatched PDFs: {len(unmatched)}
- Ambiguous PDFs: {len(ambiguous)}
- Manual rows in merged dataset: {len(manual_rows)}
- Manual usable rows: {len(manual_usable)}

## Final Dataset
- Final merged rows: {len(merged)}
- Final usable rows: {len(usable)}
- Final balanced rows: {len(balanced)}
- Duplicate rows flagged: {duplicate_count}

## Output Files
- `data/processed/putusan_kdrt_final_merged.csv`
- `data/processed/putusan_kdrt_final_usable.csv`
- `data/processed/putusan_kdrt_final_balanced.csv`
- `manual_sources/part1_manual_download/reports/manual_import_matches.csv`
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(summary, encoding="utf-8")


def run(
    config_path: str = "config/crawl_config.yaml",
    manual_root: Path = DEFAULT_MANUAL_ROOT,
    queue_path: Path = DEFAULT_QUEUE_PATH,
    team_split_dir: Path = DEFAULT_TEAM_SPLIT_DIR,
    existing_dataset_path: Path = DEFAULT_EXISTING_DATASET,
    manual_text_dir: Path = DEFAULT_MANUAL_TEXT_DIR,
    report_dir: Path = DEFAULT_REPORT_DIR,
    merged_output_path: Path = DEFAULT_MERGED_DATASET,
    usable_output_path: Path = DEFAULT_USABLE_DATASET,
    balanced_output_path: Path = DEFAULT_BALANCED_DATASET,
) -> dict[str, Path | int]:
    config = load_config(config_path)
    ensure_directories(config)
    imported_at = now_iso()

    queue_rows, queue_columns = read_dict_rows(queue_path)
    manual_pdf_paths = sorted(manual_root.rglob("*.pdf"))
    match_result = match_manual_pdfs(manual_pdf_paths, queue_rows)
    if match_result.ambiguous:
        raise RuntimeError(f"Ada PDF ambigu, import dihentikan: {len(match_result.ambiguous)} file")

    copy_matched_pdfs(match_result.matches)
    updated_queue_rows = mark_imported_rows(queue_rows, match_result.matches, imported_at)
    write_dict_rows(queue_path, updated_queue_rows, queue_columns)
    sync_team_split_files(team_split_dir, updated_queue_rows)

    extracts_by_queue_no = extract_manual_texts(match_result.matches, manual_text_dir, config, imported_at)
    manual_df = build_manual_dataframe(match_result.matches, extracts_by_queue_no, imported_at)
    existing_df = prepare_existing_dataframe(existing_dataset_path)
    merged, usable, balanced = build_merged_outputs(existing_df, manual_df, config)

    write_csv(merged, merged_output_path, MERGED_COLUMNS)
    write_csv(usable, usable_output_path, MERGED_COLUMNS)
    write_csv(balanced, balanced_output_path, MERGED_COLUMNS)
    write_import_reports(
        match_result.matches,
        match_result.unmatched,
        match_result.ambiguous,
        extracts_by_queue_no,
        report_dir,
    )
    write_summary(
        Path("reports/manual_data_integration.md"),
        matches=match_result.matches,
        unmatched=match_result.unmatched,
        ambiguous=match_result.ambiguous,
        merged=merged,
        usable=usable,
        balanced=balanced,
    )

    return {
        "matched": len(match_result.matches),
        "unmatched": len(match_result.unmatched),
        "merged_rows": len(merged),
        "usable_rows": len(usable),
        "balanced_rows": len(balanced),
        "merged_output": merged_output_path,
        "usable_output": usable_output_path,
        "balanced_output": balanced_output_path,
        "report": Path("reports/manual_data_integration.md"),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Integrasi Data Manual ke dataset final KDRT.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--manual-root", type=Path, default=DEFAULT_MANUAL_ROOT)
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE_PATH)
    parser.add_argument("--team-split-dir", type=Path, default=DEFAULT_TEAM_SPLIT_DIR)
    parser.add_argument("--existing-dataset", type=Path, default=DEFAULT_EXISTING_DATASET)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run(
        config_path=args.config,
        manual_root=args.manual_root,
        queue_path=args.queue,
        team_split_dir=args.team_split_dir,
        existing_dataset_path=args.existing_dataset,
    )
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
