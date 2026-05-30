from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path

import requests

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.common.storage_guard import guard_from_config
from src.crawler.utils import DETAIL_COLUMNS, DISCOVERY_COLUMNS, make_session, merge_csv, now_iso, read_csv


@dataclass(frozen=True)
class PatternSpec:
    name: str
    year: int
    court_name: str
    court_abbr: str
    classification: str
    level: str
    number_start: int
    number_end: int
    templates: tuple[str, ...]


DEFAULT_PATTERN_SPECS: tuple[PatternSpec, ...] = (
    PatternSpec(
        name="pa_prob_2025",
        year=2025,
        court_name="PA PROBOLINGGO",
        court_abbr="PA.Prob",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=260,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2025/"
            "2025PA3533{number}-Pdt.G-2025-PA.Prob.pdf",
        ),
    ),
    PatternSpec(
        name="pa_prob_2024",
        year=2024,
        court_name="PA PROBOLINGGO",
        court_abbr="PA.Prob",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=700,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2024/"
            "2024PA3533{number}-Pdt.G-2024-PA.Prob.pdf",
        ),
    ),
    PatternSpec(
        name="pa_prob_2023",
        year=2023,
        court_name="PA PROBOLINGGO",
        court_abbr="PA.Prob",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=900,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2023/"
            "2023PA3533{number}-Pdt.G-2023-PA.Prob.pdf",
        ),
    ),
    PatternSpec(
        name="pa_ska_2024",
        year=2024,
        court_name="PA SURAKARTA",
        court_abbr="PA.Ska",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=1100,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2024/"
            "2024PA3331{number}-Pdt.G-2024-PA.Ska.pdf",
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2024/"
            "2024PA3331{number}-Pdt.G-2024-PA.Ska..pdf",
        ),
    ),
    PatternSpec(
        name="pa_ska_2023",
        year=2023,
        court_name="PA SURAKARTA",
        court_abbr="PA.Ska",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=1200,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2023/"
            "2023PA3331{number}-Pdt.G-2023-PA.Ska.pdf",
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2023/"
            "2023PA3331{number}-Pdt.G-2023-PA.Ska..pdf",
        ),
    ),
    PatternSpec(
        name="pa_rtg_2023",
        year=2023,
        court_name="PA RUTENG",
        court_abbr="PA.Rtg",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=500,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2023/"
            "2023PA5310Nomor%20{number}-Pdt.G-2023-PA.Rtg.pdf",
        ),
    ),
    PatternSpec(
        name="pa_br_2023",
        year=2023,
        court_name="PA BARRU",
        court_abbr="PA.Br",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=500,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2023/"
            "2023PA{number}-Pdt.G-2023-PA.Br.pdf",
        ),
    ),
    PatternSpec(
        name="pa_sit_2024",
        year=2024,
        court_name="PA SITUBONDO",
        court_abbr="PA.Sit",
        classification="Perdata Agama",
        level="Pertama",
        number_start=1,
        number_end=900,
        templates=(
            "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2024/"
            "2024PA3512{number}-Pdt.G-2024-PA.Sit.pdf",
        ),
    ),
)


def build_pdf_urls(spec: PatternSpec, number: int) -> list[str]:
    return [template.format(number=number) for template in spec.templates]


def bounded_number_range(spec: PatternSpec, number_start: int | None = None, number_end: int | None = None) -> range:
    start = spec.number_start if number_start is None else max(spec.number_start, number_start)
    end = spec.number_end if number_end is None else min(spec.number_end, number_end)
    if start > end:
        return range(0)
    return range(start, end + 1)


def is_pdf_available(session: requests.Session, url: str, timeout_sec: int) -> bool:
    try:
        response = session.head(url, timeout=timeout_sec, allow_redirects=True)
    except requests.RequestException:
        return False
    content_type = response.headers.get("content-type", "").lower()
    return response.status_code == 200 and "pdf" in content_type


def seed_rows_from_pattern(spec: PatternSpec, number: int, pdf_url: str, batch: str) -> tuple[dict, dict]:
    timestamp = now_iso()
    nomor_putusan = f"{number}/Pdt.G/{spec.year}/{spec.court_abbr}"
    judul = f"Putusan {spec.court_name} Nomor {nomor_putusan}"
    source = f"jdih-pattern:{spec.name}"

    discovery_row = {
        "source_listing_url": source,
        "decision_url": pdf_url,
        "judul": judul,
        "nomor_putusan": nomor_putusan,
        "pengadilan": spec.court_name,
        "kategori": "JDIH Official Decision PDF",
        "tanggal_register": None,
        "tanggal_putus": str(spec.year),
        "tanggal_upload": str(spec.year),
        "tahun_target": spec.year,
        "crawl_batch": batch,
        "discovered_at": timestamp,
        "status": "seeded_official_pdf_pattern",
    }
    detail_row = {
        "decision_url": pdf_url,
        "pdf_url": pdf_url,
        "judul": judul,
        "nomor_putusan": nomor_putusan,
        "pengadilan": spec.court_name,
        "tingkat_pengadilan": spec.level,
        "klasifikasi": spec.classification,
        "sub_klasifikasi": "Belum diklasifikasi",
        "tanggal_register": None,
        "tanggal_putus": str(spec.year),
        "tanggal_upload": str(spec.year),
        "para_pihak_raw": None,
        "ringkasan_raw": "PDF resmi JDIH Mahkamah Agung RI; validasi tema dilakukan dari isi teks.",
        "views": None,
        "downloads": None,
        "html_path": None,
        "fetch_status": "seeded_pdf_url",
        "fetch_error": None,
        "fetched_at": timestamp,
    }
    return discovery_row, detail_row


def discover_pattern_rows(
    config: dict,
    limit: int,
    max_per_spec: int,
    timeout_sec: int,
    delay_sec: float,
    spec_names: set[str] | None = None,
    number_start: int | None = None,
    number_end: int | None = None,
    flush_every: int = 0,
    discovery_path: Path | None = None,
    detail_path: Path | None = None,
) -> tuple[list[dict], list[dict]]:
    logger = setup_logging(config["paths"]["logs_dir"], "discover_jdih_pattern_pdfs")
    request_cfg = config["request"]
    guard = guard_from_config(config)
    session = make_session(request_cfg["user_agent"])
    batch = f"jdih_pattern_{now_iso().replace(':', '').replace('-', '')}"

    existing_details = read_csv(Path(config["paths"]["interim_dir"]) / "decision_details.csv", DETAIL_COLUMNS)
    seen_urls = set(existing_details.get("decision_url", []))

    discovery_rows: list[dict] = []
    detail_rows: list[dict] = []

    for spec in DEFAULT_PATTERN_SPECS:
        if spec_names and spec.name not in spec_names:
            continue
        found_for_spec = 0
        checked_for_spec = 0
        logger.info("Mulai discovery pattern %s", spec.name)
        for number in bounded_number_range(spec, number_start, number_end):
            if len(detail_rows) >= limit:
                return discovery_rows, detail_rows
            if found_for_spec >= max_per_spec:
                logger.info("Stop pattern %s karena max_per_spec=%s", spec.name, max_per_spec)
                break

            for pdf_url in build_pdf_urls(spec, number):
                if pdf_url in seen_urls:
                    continue
                guard.check()
                checked_for_spec += 1
                if is_pdf_available(session, pdf_url, timeout_sec=timeout_sec):
                    discovery_row, detail_row = seed_rows_from_pattern(spec, number, pdf_url, batch)
                    discovery_rows.append(discovery_row)
                    detail_rows.append(detail_row)
                    seen_urls.add(pdf_url)
                    found_for_spec += 1
                    logger.info("PDF resmi ditemukan pattern=%s nomor=%s total=%s", spec.name, number, len(detail_rows))
                    if flush_every > 0 and len(detail_rows) % flush_every == 0 and discovery_path and detail_path:
                        merge_csv(discovery_path, discovery_rows, DISCOVERY_COLUMNS, ["decision_url"])
                        merge_csv(detail_path, detail_rows, DETAIL_COLUMNS, ["decision_url"])
                        logger.info("Checkpoint discovery tersimpan total=%s", len(detail_rows))
                    break
                if delay_sec > 0:
                    time.sleep(delay_sec)

        logger.info("Selesai pattern %s checked=%s found=%s", spec.name, checked_for_spec, found_for_spec)

    return discovery_rows, detail_rows


def run(
    config_path: str,
    limit: int,
    max_per_spec: int,
    timeout_sec: int,
    delay_sec: float,
    spec_names: set[str] | None = None,
    number_start: int | None = None,
    number_end: int | None = None,
    flush_every: int = 25,
) -> tuple[Path, Path]:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "discover_jdih_pattern_pdfs")
    interim_dir = Path(config["paths"]["interim_dir"])
    discovery_path = interim_dir / "discovered_decisions.csv"
    detail_path = interim_dir / "decision_details.csv"

    discovery_rows, detail_rows = discover_pattern_rows(
        config=config,
        limit=limit,
        max_per_spec=max_per_spec,
        timeout_sec=timeout_sec,
        delay_sec=delay_sec,
        spec_names=spec_names,
        number_start=number_start,
        number_end=number_end,
        flush_every=flush_every,
        discovery_path=discovery_path,
        detail_path=detail_path,
    )

    merge_csv(discovery_path, discovery_rows, DISCOVERY_COLUMNS, ["decision_url"])
    merge_csv(detail_path, detail_rows, DETAIL_COLUMNS, ["decision_url"])

    logger.info("Discovery pattern JDIH selesai. Baru=%s Discovery=%s Detail=%s", len(detail_rows), discovery_path, detail_path)
    return discovery_path, detail_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Discovery PDF resmi JDIH MA dari pola URL terbatas.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--limit", type=int, default=120, help="Jumlah maksimum PDF baru yang dicari.")
    parser.add_argument("--max-per-spec", type=int, default=50, help="Batas PDF baru per pola pengadilan/tahun.")
    parser.add_argument("--timeout-sec", type=int, default=4, help="Timeout HEAD per kandidat URL.")
    parser.add_argument("--delay-sec", type=float, default=0.05, help="Delay kecil antar HEAD request.")
    parser.add_argument("--number-start", type=int, default=None, help="Nomor perkara awal untuk scan terbatas.")
    parser.add_argument("--number-end", type=int, default=None, help="Nomor perkara akhir untuk scan terbatas.")
    parser.add_argument("--flush-every", type=int, default=25, help="Simpan checkpoint setiap N PDF baru.")
    parser.add_argument(
        "--spec-name",
        action="append",
        default=None,
        help="Batasi discovery ke nama pattern tertentu. Bisa dipakai berulang, contoh: --spec-name pa_ska_2024.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(
        config_path=args.config,
        limit=args.limit,
        max_per_spec=args.max_per_spec,
        timeout_sec=args.timeout_sec,
        delay_sec=args.delay_sec,
        spec_names=set(args.spec_name) if args.spec_name else None,
        number_start=args.number_start,
        number_end=args.number_end,
        flush_every=args.flush_every,
    )


if __name__ == "__main__":
    main()
