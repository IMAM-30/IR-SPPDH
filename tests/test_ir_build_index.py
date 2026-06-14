from pathlib import Path

import joblib
import pandas as pd

from src.ir import build_index


def test_build_index_outputs_matrix_vectorizer_metadata_and_manifest(tmp_path: Path) -> None:
    corpus_path = tmp_path / "corpus.csv"
    output_dir = tmp_path / "index"
    pd.DataFrame(
        [
            {
                "row_index": 0,
                "doc_id": "doc-1",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "manual_import",
                "local_pdf_path": "stale-local-file.pdf",
                "processed_text": "kekerasan fisik istri dipukul suami",
                "token_count": 6,
            },
            {
                "row_index": 1,
                "doc_id": "doc-2",
                "nomor_putusan": "2/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "tahun_putus": "2024",
                "data_source": "automatic_pipeline",
                "processed_text": "penelantaran rumah tangga nafkah korban",
                "token_count": 5,
            },
        ]
    ).to_csv(corpus_path, index=False)

    outputs = build_index.build_tfidf_index(corpus_path, output_dir)

    matrix = joblib.load(outputs["matrix"])
    metadata = pd.read_csv(outputs["metadata"])

    assert matrix.shape[0] == 2
    assert matrix.shape[1] > 0
    assert metadata["doc_id"].tolist() == ["doc-1", "doc-2"]
    assert "local_pdf_path" not in metadata.columns
    assert outputs["vectorizer"].exists()
    assert outputs["manifest"].exists()
