from __future__ import annotations

import argparse
from pathlib import Path

from src.common.config import ensure_directories, load_config, resolve_year_range
from src.common.logging_utils import setup_logging
from src.common.storage_guard import guard_from_config
from src.crawler.utils import (
    AccessBlockedError,
    DISCOVERY_COLUMNS,
    crawl_batch_id,
    find_next_page_url,
    make_session,
    merge_csv,
    parse_listing_items,
    request_with_retries,
    response_has_access_challenge,
    sleep_between,
    write_csv,
    read_csv,
)


def build_listing_url(config: dict, year: int, year_type: str) -> str:
    base_url = config["base_url"].rstrip("/")
    category = config["category"]
    return f"{base_url}/direktori/index/kategori/{category}/tahunjenis/{year_type}/tahun/{year}.html"


def save_listing_html(config: dict, year: int, year_type: str, page_number: int, html: str) -> Path:
    raw_dir = Path(config["paths"]["raw_dir"]) / "html_listing"
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / f"{year_type}_{year}_page_{page_number}.html"
    path.write_text(html, encoding="utf-8")
    return path


def write_access_blocked_report(config: dict, url: str, status_code: int) -> Path:
    reports_dir = Path(config["paths"]["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "access_blocked.md"
    path.write_text(
        "\n".join(
            [
                "# Access Blocked",
                "",
                "Discovery crawler dihentikan karena sumber resmi mengembalikan proteksi akses.",
                "",
                f"- URL: {url}",
                f"- HTTP status: {status_code}",
                "- Indikasi: Cloudflare challenge / anti-bot challenge",
                "",
                "Sesuai MD 1, crawler tidak melakukan bypass CAPTCHA, login, token tersembunyi, atau proteksi server.",
            ]
        ),
        encoding="utf-8",
    )
    return path


def crawl_year(
    config: dict,
    year: int,
    year_type: str,
    batch: str,
    output_path: Path,
    max_pages: int | None = None,
    max_documents: int | None = None,
) -> int:
    request_cfg = config["request"]
    logger = setup_logging(config["paths"]["logs_dir"], "discover_links")
    guard = guard_from_config(config)
    session = make_session(request_cfg["user_agent"])

    discovered_count = 0
    current_url = build_listing_url(config, year, year_type)
    seen_listing_urls: set[str] = set()
    page_number = 1

    while current_url and current_url not in seen_listing_urls:
        if max_pages and page_number > max_pages:
            logger.info("Stop tahun %s karena max_pages=%s", year, max_pages)
            break
        if max_documents and discovered_count >= max_documents:
            logger.info("Stop tahun %s karena max_documents=%s", year, max_documents)
            break

        guard.check()
        logger.info("Discovery tahun=%s tipe=%s page=%s url=%s", year, year_type, page_number, current_url)
        seen_listing_urls.add(current_url)

        try:
            response = request_with_retries(
                session=session,
                url=current_url,
                timeout=int(request_cfg["timeout_sec"]),
                max_retries=int(request_cfg["max_retries"]),
                logger=logger,
            )
            if response_has_access_challenge(response):
                report_path = write_access_blocked_report(config, current_url, response.status_code)
                raise AccessBlockedError(
                    f"Akses diblokir proteksi server pada {current_url}. Laporan: {report_path}"
                )
            if response.status_code != 200:
                logger.warning("HTTP %s saat discovery: %s", response.status_code, current_url)
                break

            html = response.text
            save_listing_html(config, year, year_type, page_number, html)
            rows = parse_listing_items(
                html=html,
                source_listing_url=current_url,
                base_url=config["base_url"],
                tahun_target=year,
                kategori=config["category_name"],
                crawl_batch=batch,
            )

            if rows:
                if max_documents:
                    rows = rows[: max(0, max_documents - discovered_count)]
                merge_csv(output_path, rows, DISCOVERY_COLUMNS, ["decision_url"])
                discovered_count += len(rows)
                logger.info("Ditemukan %s link pada page ini; total tahun ini %s", len(rows), discovered_count)
            else:
                logger.info("Tidak ada link putusan pada page ini.")

            next_url = find_next_page_url(html, current_url, config["base_url"], seen_listing_urls)
            if not next_url:
                break
            current_url = next_url
            page_number += 1
            sleep_between(float(request_cfg["delay_min_sec"]), float(request_cfg["delay_max_sec"]))
        except AccessBlockedError:
            logger.exception("Discovery dihentikan karena proteksi akses.")
            raise
        except Exception as exc:  # noqa: BLE001 - crawler must continue other years
            logger.exception("Discovery gagal pada %s: %s", current_url, exc)
            break

    return discovered_count


def run(
    config_path: str,
    max_pages: int | None = None,
    max_documents_override: int | None = None,
) -> Path:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "discover_links")
    output_path = Path(config["paths"]["interim_dir"]) / "discovered_decisions.csv"

    start_year, end_year = resolve_year_range(config)
    batch = crawl_batch_id()
    total_found = 0
    max_documents = max_documents_override if max_documents_override is not None else config.get("max_documents")

    existing = read_csv(output_path, DISCOVERY_COLUMNS)
    if not existing.empty:
        write_csv(existing.drop_duplicates(subset=["decision_url"], keep="last"), output_path, DISCOVERY_COLUMNS)

    for year in range(start_year, end_year + 1):
        remaining = None if max_documents is None else max(0, int(max_documents) - total_found)
        if remaining == 0:
            break
        found = crawl_year(
            config=config,
            year=year,
            year_type=config["prefer_year_type"],
            batch=batch,
            output_path=output_path,
            max_pages=max_pages,
            max_documents=remaining,
        )
        total_found += found

        if found == 0 and config.get("fallback_year_type"):
            logger.info("Fallback discovery tahun=%s tipe=%s", year, config["fallback_year_type"])
            remaining = None if max_documents is None else max(0, int(max_documents) - total_found)
            total_found += crawl_year(
                config=config,
                year=year,
                year_type=config["fallback_year_type"],
                batch=batch,
                output_path=output_path,
                max_pages=max_pages,
                max_documents=remaining,
            )

    logger.info("Discovery selesai. Output: %s", output_path)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Discovery link putusan KDRT MA RI.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--max-pages", type=int, default=None, help="Batas halaman per tahun untuk smoke test.")
    parser.add_argument("--max-documents", type=int, default=None, help="Batas total link putusan untuk smoke test.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config, max_pages=args.max_pages, max_documents_override=args.max_documents)


if __name__ == "__main__":
    main()
