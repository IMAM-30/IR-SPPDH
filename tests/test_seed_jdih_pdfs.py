from pathlib import Path

import pandas as pd

from src.crawler.seed_jdih_pdfs import load_seeds, seed_rows


def test_load_seeds_limits_and_deduplicates(tmp_path: Path) -> None:
    seed_path = tmp_path / "seeds.csv"
    pd.DataFrame(
        [
            {
                "decision_url": "https://example.test/a.pdf",
                "pdf_url": "https://example.test/a.pdf",
                "judul": "Putusan A",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tingkat_pengadilan": "Pertama",
                "klasifikasi": "Pidana Khusus",
                "sub_klasifikasi": "KDRT",
                "tanggal_putus": "2024",
                "tanggal_upload": "2024",
                "tahun_target": 2024,
            },
            {
                "decision_url": "https://example.test/a.pdf",
                "pdf_url": "https://example.test/a.pdf",
                "judul": "Putusan A",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tingkat_pengadilan": "Pertama",
                "klasifikasi": "Pidana Khusus",
                "sub_klasifikasi": "KDRT",
                "tanggal_putus": "2024",
                "tanggal_upload": "2024",
                "tahun_target": 2024,
            },
        ]
    ).to_csv(seed_path, index=False)

    seeds = load_seeds(seed_path, limit=20)
    discovery_rows, detail_rows = seed_rows(seeds, seed_path)

    assert len(seeds) == 1
    assert discovery_rows[0]["status"] == "seeded_official_pdf"
    assert detail_rows[0]["fetch_status"] == "seeded_pdf_url"
