from pathlib import Path

import joblib
import pandas as pd

from src.ir import build_index
from src.web import export_static


def write_static_fixture(tmp_path: Path) -> tuple[Path, Path]:
    corpus_path = tmp_path / "corpus.csv"
    index_dir = tmp_path / "index"
    source_path = tmp_path / "source.csv"

    pd.DataFrame(
        [
            {
                "row_index": 0,
                "doc_id": "doc-fisik",
                "decision_url": "https://example.test/fisik.pdf",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "data/raw/pdf/fisik.pdf",
                "processed_text": "kekerasan fisik korban istri dipukul suami rumah tangga",
                "token_count": 8,
            },
            {
                "row_index": 1,
                "doc_id": "doc-nafkah",
                "decision_url": "https://example.test/nafkah.pdf",
                "nomor_putusan": "2/Pdt.G/2024/PA Tst",
                "pengadilan": "PA TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "data/raw/pdf/nafkah.pdf",
                "processed_text": "penelantaran nafkah istri belum cerai suami rumah tangga",
                "token_count": 8,
            },
        ]
    ).to_csv(corpus_path, index=False)
    build_index.build_tfidf_index(corpus_path, index_dir, max_features=100)

    pd.DataFrame(
        [
            {
                "doc_id": "doc-fisik",
                "text_clean_basic": (
                    "Korban menerangkan Terdakwa melakukan kekerasan fisik dengan cara memukul korban. "
                    "M E N G A D I L I 1. Menjatuhkan pidana penjara selama enam bulan."
                ),
            },
            {
                "doc_id": "doc-nafkah",
                "text_clean_basic": (
                    "Rumah tangga Penggugat dan Tergugat tidak harmonis karena Tergugat tidak menafkahi. "
                    "M E N G A D I L I 1. Mengabulkan gugatan Penggugat; 2. Menjatuhkan talak satu."
                ),
            },
        ]
    ).to_csv(source_path, index=False)

    return index_dir, source_path


def test_build_static_docs_writes_github_pages_assets(tmp_path: Path) -> None:
    index_dir, source_path = write_static_fixture(tmp_path)
    output_dir = tmp_path / "docs"

    outputs = export_static.build_static_docs(
        index_dir=index_dir,
        source_text_path=source_path,
        output_dir=output_dir,
        max_terms_per_doc=5,
    )

    assert outputs["html"].exists()
    assert outputs["data"].exists()
    assert (output_dir / ".nojekyll").exists()

    html = outputs["html"].read_text(encoding="utf-8")
    payload = export_static.read_json(outputs["data"])

    assert "search-index.json" in html
    assert "Buka sumber resmi" in html
    assert "hero-shell" in html
    assert "workspace-grid" in html
    assert "@media (max-width: 760px)" in html
    assert "local_pdf_path" not in html
    assert "local_pdf_path" not in outputs["data"].read_text(encoding="utf-8")
    assert payload["documents"][0]["decision_url"] == "https://example.test/fisik.pdf"
    assert payload["documents"][0]["case_intro"].startswith("Isu utama:")
    assert payload["documents"][0]["case_type"] == "pidana"
    assert len(payload["documents"][0]["vector"]) <= 5


def test_sparse_vector_export_uses_scaled_weights(tmp_path: Path) -> None:
    index_dir, _ = write_static_fixture(tmp_path)
    matrix = joblib.load(index_dir / build_index.MATRIX_PATH).tocsr()

    vector = export_static.sparse_row_to_scaled_pairs(matrix.getrow(0), max_terms_per_doc=3, scale=1000)

    assert 1 <= len(vector) <= 3
    assert all(isinstance(term_index, int) for term_index, _ in vector)
    assert all(isinstance(weight, int) and weight > 0 for _, weight in vector)
