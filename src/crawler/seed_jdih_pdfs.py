from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.crawler.utils import DETAIL_COLUMNS, DISCOVERY_COLUMNS, merge_csv, now_iso


SEED_COLUMNS = [
    "decision_url",
    "pdf_url",
    "judul",
    "nomor_putusan",
    "pengadilan",
    "tingkat_pengadilan",
    "klasifikasi",
    "sub_klasifikasi",
    "tanggal_putus",
    "tanggal_upload",
    "tahun_target",
]


def load_seeds(seed_path: str | Path, limit: int | None = None) -> pd.DataFrame:
    path = Path(seed_path)
    if not path.exists():
        raise FileNotFoundError(f"Seed CSV tidak ditemukan: {path}")
    df = pd.read_csv(path)
    missing = [column for column in SEED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Seed CSV kurang kolom: {', '.join(missing)}")
    df = df.dropna(subset=["decision_url", "pdf_url"]).drop_duplicates(subset=["decision_url"])
    if limit is not None:
        df = df.head(limit)
    return df


def seed_rows(seed_df: pd.DataFrame, source_path: str | Path) -> tuple[list[dict], list[dict]]:
    timestamp = now_iso()
    discovery_rows: list[dict] = []
    detail_rows: list[dict] = []

    for row in seed_df.to_dict("records"):
        discovery_rows.append(
            {
                "source_listing_url": str(source_path),
                "decision_url": row["decision_url"],
                "judul": row["judul"],
                "nomor_putusan": row["nomor_putusan"],
                "pengadilan": row["pengadilan"],
                "kategori": "JDIH Official Decision PDF",
                "tanggal_register": None,
                "tanggal_putus": row["tanggal_putus"],
                "tanggal_upload": row["tanggal_upload"],
                "tahun_target": row["tahun_target"],
                "crawl_batch": "jdih_seed_smoke",
                "discovered_at": timestamp,
                "status": "seeded_official_pdf",
            }
        )
        detail_rows.append(
            {
                "decision_url": row["decision_url"],
                "pdf_url": row["pdf_url"],
                "judul": row["judul"],
                "nomor_putusan": row["nomor_putusan"],
                "pengadilan": row["pengadilan"],
                "tingkat_pengadilan": row["tingkat_pengadilan"],
                "klasifikasi": row["klasifikasi"],
                "sub_klasifikasi": row["sub_klasifikasi"],
                "tanggal_register": None,
                "tanggal_putus": row["tanggal_putus"],
                "tanggal_upload": row["tanggal_upload"],
                "para_pihak_raw": None,
                "ringkasan_raw": "Seed PDF resmi JDIH Mahkamah Agung RI yang terindikasi KDRT.",
                "views": None,
                "downloads": None,
                "html_path": None,
                "fetch_status": "seeded_pdf_url",
                "fetch_error": None,
                "fetched_at": timestamp,
            }
        )

    return discovery_rows, detail_rows


def run(config_path: str, seed_path: str, limit: int | None = None) -> tuple[Path, Path]:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "seed_jdih_pdfs")

    seed_df = load_seeds(seed_path, limit=limit)
    discovery_rows, detail_rows = seed_rows(seed_df, seed_path)

    interim_dir = Path(config["paths"]["interim_dir"])
    discovery_path = interim_dir / "discovered_decisions.csv"
    detail_path = interim_dir / "decision_details.csv"

    merge_csv(discovery_path, discovery_rows, DISCOVERY_COLUMNS, ["decision_url"])
    merge_csv(detail_path, detail_rows, DETAIL_COLUMNS, ["decision_url"])

    logger.info("Seed JDIH selesai. Total=%s Discovery=%s Detail=%s", len(seed_df), discovery_path, detail_path)
    return discovery_path, detail_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed smoke crawl dari PDF resmi JDIH MA yang direct-open.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--seed", default="config/jdih_smoke_seeds.csv")
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config, args.seed, limit=args.limit)


if __name__ == "__main__":
    main()
