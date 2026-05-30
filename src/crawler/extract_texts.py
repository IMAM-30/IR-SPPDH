from __future__ import annotations

import argparse
from pathlib import Path

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.common.storage_guard import guard_from_config
from src.crawler.utils import (
    DOWNLOAD_COLUMNS,
    EXTRACT_COLUMNS,
    clean_basic_text,
    merge_csv,
    now_iso,
    read_csv,
)


def local_text_path(config: dict, local_pdf_path: str) -> Path:
    text_dir = Path(config["paths"]["raw_dir"]) / "text"
    text_dir.mkdir(parents=True, exist_ok=True)
    return text_dir / f"{Path(local_pdf_path).stem}.txt"


def extract_with_pymupdf(pdf_path: Path) -> tuple[str, int]:
    try:
        import fitz
    except ImportError as exc:  # pragma: no cover - dependency guidance path
        raise RuntimeError("PyMuPDF belum terpasang.") from exc

    parts: list[str] = []
    with fitz.open(pdf_path) as doc:
        page_count = doc.page_count
        for page in doc:
            parts.append(page.get_text("text"))
    return "\n".join(parts), page_count


def extract_with_pdfplumber(pdf_path: Path) -> tuple[str, int]:
    try:
        import pdfplumber
    except ImportError as exc:  # pragma: no cover - dependency guidance path
        raise RuntimeError("pdfplumber belum terpasang.") from exc

    parts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            parts.append(page.extract_text() or "")
    return "\n".join(parts), page_count


def extract_pdf_text(pdf_path: Path) -> tuple[str, int, str]:
    errors: list[str] = []
    try:
        text, page_count = extract_with_pymupdf(pdf_path)
        if text.strip():
            return text, page_count, "pymupdf"
    except Exception as exc:  # noqa: BLE001 - fallback extraction
        errors.append(f"pymupdf: {exc}")

    try:
        text, page_count = extract_with_pdfplumber(pdf_path)
        if text.strip():
            return text, page_count, "pdfplumber"
    except Exception as exc:  # noqa: BLE001 - return combined error
        errors.append(f"pdfplumber: {exc}")

    raise RuntimeError("; ".join(errors) if errors else "Tidak ada teks yang bisa diekstrak.")


def should_skip(existing_by_url: dict[str, str], decision_url: str, resume: bool) -> bool:
    if not resume:
        return False
    return existing_by_url.get(decision_url) in {"success", "too_short", "ocr_needed"}


def extract_one(config: dict, row: dict, logger) -> dict:
    quality = config["quality"]
    decision_url = row.get("decision_url")
    pdf_path_value = row.get("local_pdf_path")

    if not pdf_path_value or str(pdf_path_value) == "nan":
        return {
            "decision_url": decision_url,
            "local_pdf_path": None,
            "local_text_path": None,
            "extract_method": None,
            "extract_status": "missing_pdf",
            "char_count": 0,
            "word_count": 0,
            "page_count": 0,
            "is_text_extractable": False,
            "extracted_at": now_iso(),
        }

    pdf_path = Path(str(pdf_path_value))
    output_path = local_text_path(config, str(pdf_path))

    try:
        text_raw, page_count, method = extract_pdf_text(pdf_path)
        cleaned = clean_basic_text(text_raw)
        char_count = len(cleaned)
        word_count = len(cleaned.split())

        if char_count == 0 or word_count == 0:
            status = "ocr_needed"
            is_text_extractable = False
        elif char_count < int(quality["min_char_count"]) or word_count < int(quality["min_word_count"]):
            status = "too_short"
            is_text_extractable = True
        else:
            status = "success"
            is_text_extractable = True

        output_path.write_text(cleaned, encoding="utf-8")
        return {
            "decision_url": decision_url,
            "local_pdf_path": str(pdf_path),
            "local_text_path": str(output_path),
            "extract_method": method,
            "extract_status": status,
            "char_count": char_count,
            "word_count": word_count,
            "page_count": page_count,
            "is_text_extractable": is_text_extractable,
            "extracted_at": now_iso(),
        }
    except Exception as exc:  # noqa: BLE001 - persist per-row failure
        logger.warning("Ekstraksi gagal %s: %s", pdf_path, exc)
        return {
            "decision_url": decision_url,
            "local_pdf_path": str(pdf_path),
            "local_text_path": str(output_path) if output_path.exists() else None,
            "extract_method": None,
            "extract_status": "extract_failed",
            "char_count": 0,
            "word_count": 0,
            "page_count": 0,
            "is_text_extractable": False,
            "extracted_at": now_iso(),
        }


def run(config_path: str, resume: bool = True, limit: int | None = None) -> Path:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "extract_texts")
    guard = guard_from_config(config)

    downloads_path = Path(config["paths"]["interim_dir"]) / "downloaded_files.csv"
    output_path = Path(config["paths"]["interim_dir"]) / "extracted_texts.csv"
    downloads = read_csv(downloads_path, DOWNLOAD_COLUMNS)
    if downloads.empty:
        raise FileNotFoundError(f"Metadata download belum tersedia: {downloads_path}")

    downloads = downloads[downloads["download_status"] == "success"].copy()
    existing = read_csv(output_path, EXTRACT_COLUMNS)
    existing_by_url = dict(zip(existing.get("decision_url", []), existing.get("extract_status", [])))

    processed = 0
    for row in downloads.to_dict("records"):
        decision_url = row.get("decision_url")
        if not decision_url:
            continue
        if should_skip(existing_by_url, decision_url, resume):
            continue
        if limit is not None and processed >= limit:
            break

        guard.check()
        result = extract_one(config, row, logger)
        merge_csv(output_path, [result], EXTRACT_COLUMNS, ["decision_url"])
        existing_by_url[decision_url] = result["extract_status"]
        processed += 1

    logger.info("Ekstraksi teks selesai. Diproses=%s Output=%s", processed, output_path)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ekstraksi teks dari PDF putusan.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--resume", action="store_true", help="Skip dokumen yang sudah diproses.")
    parser.add_argument("--limit", type=int, default=None, help="Batas dokumen untuk smoke test.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config, resume=args.resume, limit=args.limit)


if __name__ == "__main__":
    main()
