from pathlib import Path

import pandas as pd
import pytest

from src.ir import build_index, search


def write_test_index(tmp_path: Path) -> Path:
    corpus_path = tmp_path / "corpus.csv"
    index_dir = tmp_path / "index"
    pd.DataFrame(
        [
            {
                "row_index": 0,
                "doc_id": "doc-fisik-istri",
                "decision_url": "https://example.test/fisik-istri",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "fisik.pdf",
                "processed_text": "kekerasan fisik korban istri dipukul suami rumah tangga",
                "token_count": 8,
            },
            {
                "row_index": 1,
                "doc_id": "doc-nafkah-istri",
                "decision_url": "https://example.test/nafkah-istri",
                "nomor_putusan": "2/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "nafkah.pdf",
                "processed_text": "penelantaran nafkah istri belum cerai suami rumah tangga",
                "token_count": 8,
            },
            {
                "row_index": 2,
                "doc_id": "doc-anak",
                "decision_url": "https://example.test/anak",
                "nomor_putusan": "3/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "anak.pdf",
                "processed_text": "kekerasan anak orang tua korban rumah tangga",
                "token_count": 7,
            },
            {
                "row_index": 3,
                "doc_id": "doc-psikis",
                "decision_url": "https://example.test/psikis",
                "nomor_putusan": "4/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "psikis.pdf",
                "processed_text": "kekerasan psikis ancaman penghinaan korban",
                "token_count": 5,
            },
            {
                "row_index": 4,
                "doc_id": "doc-seksual",
                "decision_url": "https://example.test/seksual",
                "nomor_putusan": "5/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "seksual.pdf",
                "processed_text": "kekerasan seksual korban rumah tangga",
                "token_count": 5,
            },
            {
                "row_index": 5,
                "doc_id": "doc-ekonomi",
                "decision_url": "https://example.test/ekonomi",
                "nomor_putusan": "6/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "ekonomi.pdf",
                "processed_text": "kekerasan ekonomi nafkah biaya keluarga korban",
                "token_count": 6,
            },
        ]
    ).to_csv(corpus_path, index=False)
    build_index.build_tfidf_index(corpus_path, index_dir, max_features=1000)
    return index_dir


def test_search_returns_ranked_results_with_metadata_and_top_k_cap(tmp_path: Path) -> None:
    index_dir = write_test_index(tmp_path)
    engine = search.SearchEngine.load(index_dir)

    results = engine.search("Korban mengalami kekerasan dalam rumah tangga", top_k=20)

    assert len(results) == 5
    assert results[0]["score"] > 0
    assert results[0]["rank"] == 1
    assert results[0]["nomor_putusan"]
    assert results[0]["decision_url"]


def test_context_options_focus_ranking_without_strict_filtering(tmp_path: Path) -> None:
    index_dir = write_test_index(tmp_path)
    engine = search.SearchEngine.load(index_dir)

    results = engine.search(
        "Korban mengalami masalah dalam rumah tangga",
        context_options={
            "peran_korban": "istri",
            "status_perkawinan": "belum_cerai",
            "jenis_kekerasan": "penelantaran",
        },
        top_k=5,
    )

    assert results[0]["doc_id"] == "doc-nafkah-istri"
    assert {result["doc_id"] for result in results} >= {"doc-fisik-istri", "doc-anak"}


def test_search_candidates_can_return_more_than_public_top5_for_filtering(tmp_path: Path) -> None:
    index_dir = write_test_index(tmp_path)
    engine = search.SearchEngine.load(index_dir)

    public_results = engine.search("Korban mengalami kekerasan dalam rumah tangga", top_k=20)
    candidate_results = engine.search_candidates(
        "Korban mengalami kekerasan dalam rumah tangga",
        limit=6,
    )

    assert len(public_results) == 5
    assert len(candidate_results) == 6


def test_search_rejects_empty_query_without_context(tmp_path: Path) -> None:
    index_dir = write_test_index(tmp_path)
    engine = search.SearchEngine.load(index_dir)

    with pytest.raises(ValueError, match="Query kosong"):
        engine.search("   ", context_options={})
