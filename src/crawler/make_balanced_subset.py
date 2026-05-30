from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.crawler.utils import FINAL_COLUMNS, read_csv, write_csv


def dynamic_court_cap(df: pd.DataFrame) -> int:
    counts = df["pengadilan"].fillna("Tidak diketahui").value_counts()
    if counts.empty:
        return 0
    quantile_cap = int(counts.quantile(0.75))
    return max(10, quantile_cap)


def make_subset(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    if df["is_usable_for_vsm"].dtype != bool:
        df = df.copy()
        df["is_usable_for_vsm"] = df["is_usable_for_vsm"].astype(str).str.lower().isin({"true", "1", "yes"})
    usable = df[df["is_usable_for_vsm"] == True].copy()  # noqa: E712
    if usable.empty:
        return usable

    subset_cfg = config.get("balanced_subset", {})
    max_per_year_court = subset_cfg.get("max_per_year_court")
    max_per_court = subset_cfg.get("max_per_court")

    usable = usable.sort_values(["tahun_putus", "pengadilan", "doc_id"], na_position="last")

    if max_per_year_court:
        return (
            usable.groupby(["tahun_putus", "pengadilan"], dropna=False, group_keys=False)
            .head(int(max_per_year_court))
            .reset_index(drop=True)
        )

    cap = int(max_per_court) if max_per_court else dynamic_court_cap(usable)
    if cap <= 0:
        return usable.reset_index(drop=True)

    return usable.groupby("pengadilan", dropna=False, group_keys=False).head(cap).reset_index(drop=True)


def run(config_path: str) -> Path:
    config = load_config(config_path)
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "make_balanced_subset")

    input_path = Path(config["paths"]["processed_dir"]) / "putusan_kdrt_5tahun_full.csv"
    output_path = Path(config["paths"]["processed_dir"]) / "putusan_kdrt_5tahun_balanced.csv"
    df = read_csv(input_path, FINAL_COLUMNS)
    if df.empty:
        raise FileNotFoundError(f"Dataset full belum tersedia atau kosong: {input_path}")

    subset = make_subset(df, config)
    write_csv(subset, output_path, FINAL_COLUMNS)
    logger.info("Balanced subset dibuat: %s (%s baris)", output_path, len(subset))
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Buat subset balanced dari dataset final.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config)


if __name__ == "__main__":
    main()
