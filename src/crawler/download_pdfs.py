from __future__ import annotations

import argparse
from pathlib import Path

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.common.storage_guard import guard_from_config
from src.crawler.utils import (
    DETAIL_COLUMNS,
    DOWNLOAD_COLUMNS,
    is_probably_pdf,
    make_session,
    merge_csv,
    now_iso,
    parse_year,
    read_csv,
    request_with_retries,
    sha256_file,
    sleep_between,
    slugify,
    stable_id,
)


def local_pdf_path(config: dict, row: dict) -> Path:
    pdf_dir = Path(config["paths"]["raw_dir"]) / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    year = parse_year(row.get("tanggal_putus")) or parse_year(row.get("tanggal_upload")) or "unknown"
    court = slugify(str(row.get("pengadilan") or "unknown"), fallback="unknown-court")
    decision_id = stable_id(str(row.get("decision_url") or row.get("pdf_url")), 12)
    return pdf_dir / f"{year}_{court}_{decision_id}.pdf"


def should_skip(existing_by_url: dict[str, str], decision_url: str, resume: bool) -> bool:
    if not resume:
        return False
    return existing_by_url.get(decision_url) == "success"


def download_one(config: dict, session, row: dict, logger) -> dict:
    request_cfg = config["request"]
    decision_url = row.get("decision_url")
    pdf_url = row.get("pdf_url")
    output_path = local_pdf_path(config, row)

    if not pdf_url or str(pdf_url) == "nan":
        return {
            "decision_url": decision_url,
            "pdf_url": None,
            "local_pdf_path": None,
            "file_size_bytes": None,
            "sha256_pdf": None,
            "download_status": "missing_pdf_url",
            "download_error": "pdf_url kosong",
            "downloaded_at": now_iso(),
        }

    try:
        if output_path.exists() and is_probably_pdf(output_path):
            return {
                "decision_url": decision_url,
                "pdf_url": pdf_url,
                "local_pdf_path": str(output_path),
                "file_size_bytes": output_path.stat().st_size,
                "sha256_pdf": sha256_file(output_path),
                "download_status": "success",
                "download_error": None,
                "downloaded_at": now_iso(),
            }

        response = request_with_retries(
            session=session,
            url=str(pdf_url),
            timeout=int(request_cfg["timeout_sec"]),
            max_retries=int(request_cfg["max_retries"]),
            logger=logger,
            stream=True,
        )
        if response.status_code != 200:
            raise RuntimeError(f"HTTP {response.status_code}")

        temp_path = output_path.with_suffix(".tmp")
        with temp_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 128):
                if chunk:
                    handle.write(chunk)

        if not is_probably_pdf(temp_path):
            temp_path.unlink(missing_ok=True)
            return {
                "decision_url": decision_url,
                "pdf_url": pdf_url,
                "local_pdf_path": None,
                "file_size_bytes": None,
                "sha256_pdf": None,
                "download_status": "invalid_pdf",
                "download_error": "File hasil download bukan PDF valid",
                "downloaded_at": now_iso(),
            }

        temp_path.replace(output_path)
        return {
            "decision_url": decision_url,
            "pdf_url": pdf_url,
            "local_pdf_path": str(output_path),
            "file_size_bytes": output_path.stat().st_size,
            "sha256_pdf": sha256_file(output_path),
            "download_status": "success",
            "download_error": None,
            "downloaded_at": now_iso(),
        }
    except Exception as exc:  # noqa: BLE001 - persist per-row failure
        logger.warning("Download PDF gagal %s: %s", pdf_url, exc)
        return {
            "decision_url": decision_url,
            "pdf_url": pdf_url,
            "local_pdf_path": str(output_path) if output_path.exists() else None,
            "file_size_bytes": output_path.stat().st_size if output_path.exists() else None,
            "sha256_pdf": sha256_file(output_path) if output_path.exists() else None,
            "download_status": "download_failed",
            "download_error": str(exc)[:500],
            "downloaded_at": now_iso(),
        }


def run(config_path: str, resume: bool = True, limit: int | None = None) -> Path:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "download_pdfs")
    guard = guard_from_config(config)
    request_cfg = config["request"]

    detail_path = Path(config["paths"]["interim_dir"]) / "decision_details.csv"
    output_path = Path(config["paths"]["interim_dir"]) / "downloaded_files.csv"
    details = read_csv(detail_path, DETAIL_COLUMNS)
    if details.empty:
        raise FileNotFoundError(f"Detail putusan belum tersedia: {detail_path}")

    existing = read_csv(output_path, DOWNLOAD_COLUMNS)
    existing_by_url = dict(zip(existing.get("decision_url", []), existing.get("download_status", [])))
    session = make_session(request_cfg["user_agent"])

    processed = 0
    for row in details.to_dict("records"):
        decision_url = row.get("decision_url")
        if not decision_url:
            continue
        if should_skip(existing_by_url, decision_url, resume):
            continue
        if limit is not None and processed >= limit:
            break

        guard.check()
        result = download_one(config, session, row, logger)
        merge_csv(output_path, [result], DOWNLOAD_COLUMNS, ["decision_url"])
        existing_by_url[decision_url] = result["download_status"]
        processed += 1
        sleep_between(
            float(request_cfg["download_delay_min_sec"]),
            float(request_cfg["download_delay_max_sec"]),
        )

    logger.info("Download PDF selesai. Diproses=%s Output=%s", processed, output_path)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download PDF putusan.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--resume", action="store_true", help="Skip PDF yang sudah sukses.")
    parser.add_argument("--limit", type=int, default=None, help="Batas dokumen untuk smoke test.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config, resume=args.resume, limit=args.limit)


if __name__ == "__main__":
    main()
