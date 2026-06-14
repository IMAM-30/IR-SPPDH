from pathlib import Path

import pandas as pd

from src.ir import preprocess


def test_preprocess_text_keeps_kdrt_signal_terms_and_negation() -> None:
    text = "Saya dipukul suami dan tidak diberi nafkah dalam rumah tangga."

    processed = preprocess.preprocess_text(text)

    assert "saya" not in processed.split()
    assert "dan" not in processed.split()
    assert "dipukul" in processed.split()
    assert "suami" in processed.split()
    assert "tidak" in processed.split()
    assert "nafkah" in processed.split()


def test_build_corpus_writes_ready_to_index_rows(tmp_path: Path) -> None:
    source = tmp_path / "locked.csv"
    output = tmp_path / "corpus.csv"
    pd.DataFrame(
        [
            {
                "doc_id": "doc-1",
                "decision_url": "https://example.test/1",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "manual_import",
                "local_pdf_path": "doc.pdf",
                "text_clean_basic": "Korban adalah istri yang dipukul suami.",
                "char_count": 100,
                "word_count": 8,
            }
        ]
    ).to_csv(source, index=False)

    result = preprocess.build_corpus(source, output)
    corpus = pd.read_csv(result)

    assert len(corpus) == 1
    assert corpus.loc[0, "doc_id"] == "doc-1"
    assert corpus.loc[0, "token_count"] >= 4
    assert "dipukul" in corpus.loc[0, "processed_text"]
    assert "istri" in corpus.loc[0, "processed_text"]
    assert "local_pdf_path" not in corpus.columns
