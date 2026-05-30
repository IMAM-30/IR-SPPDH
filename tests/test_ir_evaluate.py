from pathlib import Path

import pandas as pd

from src.ir import build_index, evaluate, search


def build_fixture(tmp_path: Path) -> tuple[Path, Path]:
    corpus_path = tmp_path / "corpus.csv"
    index_dir = tmp_path / "index"
    pd.DataFrame(
        [
            {
                "row_index": 0,
                "doc_id": "doc-fisik",
                "decision_url": "https://example.test/fisik",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "fisik.pdf",
                "processed_text": "kekerasan fisik istri dipukul suami rumah tangga",
                "token_count": 8,
            },
            {
                "row_index": 1,
                "doc_id": "doc-nafkah",
                "decision_url": "https://example.test/nafkah",
                "nomor_putusan": "2/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "test",
                "local_pdf_path": "nafkah.pdf",
                "processed_text": "penelantaran nafkah keluarga istri suami",
                "token_count": 5,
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
                "processed_text": "anak korban kekerasan keluarga",
                "token_count": 4,
            },
        ]
    ).to_csv(corpus_path, index=False)
    build_index.build_tfidf_index(corpus_path, index_dir, max_features=1000)
    return corpus_path, index_dir


def test_relevant_doc_ids_require_each_term_group(tmp_path: Path) -> None:
    corpus_path, _ = build_fixture(tmp_path)
    corpus = pd.read_csv(corpus_path)

    relevant = evaluate.relevant_doc_ids(
        corpus,
        [["kekerasan"], ["istri", "isteri"], ["dipukul", "luka"]],
    )

    assert relevant == {"doc-fisik"}


def test_evaluate_query_computes_precision_and_recall_at_k(tmp_path: Path) -> None:
    corpus_path, index_dir = build_fixture(tmp_path)
    corpus = pd.read_csv(corpus_path)
    engine = search.SearchEngine.load(index_dir)
    spec = {
        "id": "Q_fisik",
        "theme": "Kekerasan fisik istri",
        "query": "Saya dipukul suami",
        "context_options": {"peran_korban": "istri", "jenis_kekerasan": "fisik"},
        "relevant_term_groups": [["kekerasan"], ["istri"], ["dipukul"]],
    }

    result = evaluate.evaluate_query(engine, corpus, spec, top_k=2)

    assert result["query_id"] == "Q_fisik"
    assert result["relevant_total"] == 1
    assert result["relevant_retrieved"] == 1
    assert result["precision_at_k"] == 0.5
    assert result["recall_at_k"] == 1.0
    assert result["results"][0]["is_relevant"] is True


def test_run_evaluation_writes_report_and_results(tmp_path: Path) -> None:
    corpus_path, index_dir = build_fixture(tmp_path)
    queries_path = tmp_path / "queries.json"
    report_path = tmp_path / "report.md"
    results_path = tmp_path / "results.csv"
    queries_path.write_text(
        """
[
  {
    "id": "Q_fisik",
    "theme": "Kekerasan fisik istri",
    "query": "Saya dipukul suami",
    "context_options": {"peran_korban": "istri", "jenis_kekerasan": "fisik"},
    "relevant_term_groups": [["kekerasan"], ["istri"], ["dipukul"]]
  }
]
""".strip(),
        encoding="utf-8",
    )

    summary = evaluate.run_evaluation(
        corpus_path=corpus_path,
        index_dir=index_dir,
        queries_path=queries_path,
        report_path=report_path,
        results_path=results_path,
        top_k=2,
    )

    assert summary["query_count"] == 1
    assert report_path.exists()
    assert results_path.exists()
    assert "Precision@2" in report_path.read_text(encoding="utf-8")
