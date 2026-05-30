from __future__ import annotations

import argparse
from pathlib import Path

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.common.storage_guard import guard_from_config
from src.crawler.utils import (
    DETAIL_COLUMNS,
    DISCOVERY_COLUMNS,
    extract_detail_metadata,
    extract_pdf_url,
    make_session,
    merge_csv,
    now_iso,
    read_csv,
    request_with_retries,
    sleep_between,
    stable_id,
)


def html_detail_path(config: dict, decision_url: str) -> Path:
    html_dir = Path(config["paths"]["raw_dir"]) / "html_detail"
    html_dir.mkdir(parents=True, exist_ok=True)
    return html_dir / f"{stable_id(decision_url, 24)}.html"


def should_skip(existing_by_url: dict[str, str], decision_url: str, resume: bool) -> bool:
    if not resume:
        return False
    status = existing_by_url.get(decision_url)
    return status in {"success", "missing_pdf_url"}


def fetch_one(config: dict, session, row: dict, logger) -> dict:
    request_cfg = config["request"]
    decision_url = row["decision_url"]
    output_html = html_detail_path(config, decision_url)

    try:
        response = request_with_retries(
            session=session,
            url=decision_url,
            timeout=int(request_cfg["timeout_sec"]),
            max_retries=int(request_cfg["max_retries"]),
            logger=logger,
        )
        if response.status_code != 200:
            raise RuntimeError(f"HTTP {response.status_code}")

        html = response.text
        output_html.write_text(html, encoding="utf-8")
        metadata = extract_detail_metadata(html)
        pdf_url = extract_pdf_url(html, config["base_url"])
        status = "success" if pdf_url else "missing_pdf_url"

        return {
            "decision_url": decision_url,
            "pdf_url": pdf_url,
            "judul": metadata.get("judul") or row.get("judul"),
            "nomor_putusan": metadata.get("nomor_putusan") or row.get("nomor_putusan"),
            "pengadilan": metadata.get("pengadilan") or row.get("pengadilan"),
            "tingkat_pengadilan": metadata.get("tingkat_pengadilan"),
            "klasifikasi": metadata.get("klasifikasi"),
            "sub_klasifikasi": metadata.get("sub_klasifikasi"),
            "tanggal_register": metadata.get("tanggal_register") or row.get("tanggal_register"),
            "tanggal_putus": metadata.get("tanggal_putus") or row.get("tanggal_putus"),
            "tanggal_upload": metadata.get("tanggal_upload") or row.get("tanggal_upload"),
            "para_pihak_raw": metadata.get("para_pihak_raw"),
            "ringkasan_raw": metadata.get("ringkasan_raw"),
            "views": metadata.get("views"),
            "downloads": metadata.get("downloads"),
            "html_path": str(output_html),
            "fetch_status": status,
            "fetch_error": None,
            "fetched_at": now_iso(),
        }
    except Exception as exc:  # noqa: BLE001 - persist per-row failure
        logger.warning("Fetch detail gagal %s: %s", decision_url, exc)
        return {
            "decision_url": decision_url,
            "pdf_url": None,
            "judul": row.get("judul"),
            "nomor_putusan": row.get("nomor_putusan"),
            "pengadilan": row.get("pengadilan"),
            "tingkat_pengadilan": None,
            "klasifikasi": None,
            "sub_klasifikasi": None,
            "tanggal_register": row.get("tanggal_register"),
            "tanggal_putus": row.get("tanggal_putus"),
            "tanggal_upload": row.get("tanggal_upload"),
            "para_pihak_raw": None,
            "ringkasan_raw": None,
            "views": None,
            "downloads": None,
            "html_path": str(output_html) if output_html.exists() else None,
            "fetch_status": "fetch_failed",
            "fetch_error": str(exc)[:500],
            "fetched_at": now_iso(),
        }


def run(config_path: str, resume: bool = True, limit: int | None = None) -> Path:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "fetch_details")
    guard = guard_from_config(config)
    request_cfg = config["request"]

    discovery_path = Path(config["paths"]["interim_dir"]) / "discovered_decisions.csv"
    output_path = Path(config["paths"]["interim_dir"]) / "decision_details.csv"
    discovered = read_csv(discovery_path, DISCOVERY_COLUMNS)
    if discovered.empty:
        raise FileNotFoundError(
            f"Discovery kosong/belum tersedia: {discovery_path}. Jalankan discover_links terlebih dahulu."
        )

    existing = read_csv(output_path, DETAIL_COLUMNS)
    existing_by_url = dict(zip(existing.get("decision_url", []), existing.get("fetch_status", [])))
    session = make_session(request_cfg["user_agent"])

    processed = 0
    for row in discovered.to_dict("records"):
        decision_url = row.get("decision_url")
        if not decision_url:
            continue
        if should_skip(existing_by_url, decision_url, resume):
            continue
        if limit is not None and processed >= limit:
            break

        guard.check()
        result = fetch_one(config, session, row, logger)
        merge_csv(output_path, [result], DETAIL_COLUMNS, ["decision_url"])
        existing_by_url[decision_url] = result["fetch_status"]
        processed += 1
        sleep_between(float(request_cfg["delay_min_sec"]), float(request_cfg["delay_max_sec"]))

    logger.info("Fetch detail selesai. Diproses=%s Output=%s", processed, output_path)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch detail putusan dan metadata PDF.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--resume", action="store_true", help="Skip baris yang sudah sukses.")
    parser.add_argument("--limit", type=int, default=None, help="Batas dokumen untuk smoke test.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config, resume=args.resume, limit=args.limit)


if __name__ == "__main__":
    main()
