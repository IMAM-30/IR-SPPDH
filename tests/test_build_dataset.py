from pathlib import Path

import pandas as pd
import yaml

from src.crawler import build_dataset
from src.crawler.utils import DETAIL_COLUMNS, DISCOVERY_COLUMNS, DOWNLOAD_COLUMNS, EXTRACT_COLUMNS


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)


def test_build_dataset_marks_usable_document(tmp_path: Path) -> None:
    text_path = tmp_path / "data/raw/text/doc1.txt"
    text_path.parent.mkdir(parents=True, exist_ok=True)
    text_path.write_text(
        "Kekerasan dalam rumah tangga terjadi terhadap istri korban. "
        "Terdakwa memukul korban dan menyebabkan luka fisik.",
        encoding="utf-8",
    )

    config = {
        "paths": {
            "data_dir": str(tmp_path / "data"),
            "raw_dir": str(tmp_path / "data/raw"),
            "interim_dir": str(tmp_path / "data/interim"),
            "processed_dir": str(tmp_path / "data/processed"),
            "logs_dir": str(tmp_path / "logs"),
            "reports_dir": str(tmp_path / "reports"),
        },
        "quality": {"min_char_count": 20, "min_word_count": 5},
    }
    config_path = tmp_path / "crawl_config.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    decision_url = "https://putusan3.mahkamahagung.go.id/direktori/putusan/doc1.html"
    write_csv(
        tmp_path / "data/interim/discovered_decisions.csv",
        [
            {
                "source_listing_url": "listing",
                "decision_url": decision_url,
                "judul": "Putusan KDRT",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN Test",
                "kategori": "KDRT",
                "tanggal_register": "",
                "tanggal_putus": "2024-01-02",
                "tanggal_upload": "2024-01-03",
                "tahun_target": 2024,
                "crawl_batch": "test",
                "discovered_at": "2026-01-01T00:00:00Z",
                "status": "discovered",
            }
        ],
        DISCOVERY_COLUMNS,
    )
    write_csv(
        tmp_path / "data/interim/decision_details.csv",
        [
            {
                "decision_url": decision_url,
                "pdf_url": "https://example.test/doc1.pdf",
                "judul": "Putusan KDRT",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN Test",
                "tingkat_pengadilan": "Pertama",
                "klasifikasi": "Pidana Khusus",
                "sub_klasifikasi": "KDRT",
                "tanggal_register": "",
                "tanggal_putus": "2024-01-02",
                "tanggal_upload": "2024-01-03",
                "para_pihak_raw": "",
                "ringkasan_raw": "Kekerasan dalam rumah tangga",
                "views": "",
                "downloads": "",
                "html_path": "",
                "fetch_status": "success",
                "fetch_error": "",
                "fetched_at": "2026-01-01T00:00:00Z",
            }
        ],
        DETAIL_COLUMNS,
    )
    write_csv(
        tmp_path / "data/interim/downloaded_files.csv",
        [
            {
                "decision_url": decision_url,
                "pdf_url": "https://example.test/doc1.pdf",
                "local_pdf_path": str(tmp_path / "data/raw/pdf/doc1.pdf"),
                "file_size_bytes": 100,
                "sha256_pdf": "pdfhash",
                "download_status": "success",
                "download_error": "",
                "downloaded_at": "2026-01-01T00:00:00Z",
            }
        ],
        DOWNLOAD_COLUMNS,
    )
    write_csv(
        tmp_path / "data/interim/extracted_texts.csv",
        [
            {
                "decision_url": decision_url,
                "local_pdf_path": str(tmp_path / "data/raw/pdf/doc1.pdf"),
                "local_text_path": str(text_path),
                "extract_method": "pymupdf",
                "extract_status": "success",
                "char_count": 120,
                "word_count": 16,
                "page_count": 1,
                "is_text_extractable": True,
                "extracted_at": "2026-01-01T00:00:00Z",
            }
        ],
        EXTRACT_COLUMNS,
    )

    output_path = build_dataset.run(str(config_path))
    output = pd.read_csv(output_path)

    assert len(output) == 1
    assert bool(output.loc[0, "is_usable_for_vsm"]) is True
    assert output.loc[0, "kdrt_validation_status"] == "kdrt_validated"
    assert (tmp_path / "reports/crawl_summary.md").exists()
