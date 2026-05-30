from __future__ import annotations

import argparse

from src.crawler import build_dataset, discover_links, download_pdfs, extract_texts, fetch_details, make_balanced_subset


def run(
    config_path: str,
    max_pages: int | None = None,
    limit: int | None = None,
    max_documents: int | None = None,
) -> None:
    discover_links.run(config_path, max_pages=max_pages, max_documents_override=max_documents)
    fetch_details.run(config_path, resume=True, limit=limit)
    download_pdfs.run(config_path, resume=True, limit=limit)
    extract_texts.run(config_path, resume=True, limit=limit)
    build_dataset.run(config_path)
    make_balanced_subset.run(config_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Jalankan seluruh tahap crawling dataset KDRT.")
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--max-pages", type=int, default=None, help="Batas halaman per tahun untuk smoke test.")
    parser.add_argument("--limit", type=int, default=None, help="Batas dokumen untuk fetch/download/extract.")
    parser.add_argument("--max-documents", type=int, default=None, help="Batas total link putusan untuk discovery.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(args.config, max_pages=args.max_pages, limit=args.limit, max_documents=args.max_documents)


if __name__ == "__main__":
    main()
