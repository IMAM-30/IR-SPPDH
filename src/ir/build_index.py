from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from src.common.time_utils import now_iso


DEFAULT_CORPUS_PATH = Path("data/index/corpus_preprocessed.csv")
DEFAULT_INDEX_DIR = Path("data/index")

MATRIX_PATH = "tfidf_matrix.joblib"
VECTORIZER_PATH = "tfidf_vectorizer.joblib"
METADATA_PATH = "document_metadata.csv"
MANIFEST_PATH = "index_manifest.json"

REQUIRED_CORPUS_COLUMNS = [
    "row_index",
    "doc_id",
    "nomor_putusan",
    "pengadilan",
    "tahun_putus",
    "processed_text",
    "token_count",
]

EXCLUDED_METADATA_COLUMNS = {
    "local_pdf_path",
    "local_text_path",
    "manual_original_path",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_corpus(df: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_CORPUS_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Kolom corpus tidak lengkap: {missing}")
    if df.empty:
        raise ValueError("Corpus kosong.")
    if df["doc_id"].duplicated().any():
        raise ValueError("doc_id pada corpus tidak unik.")
    empty_text = df["processed_text"].fillna("").astype(str).str.strip().eq("")
    if empty_text.any():
        raise ValueError("Corpus mengandung processed_text kosong.")


def build_tfidf_index(
    corpus_path: Path = DEFAULT_CORPUS_PATH,
    output_dir: Path = DEFAULT_INDEX_DIR,
    max_features: int = 50_000,
) -> dict[str, Path]:
    corpus = pd.read_csv(corpus_path)
    validate_corpus(corpus)

    vectorizer = TfidfVectorizer(
        lowercase=False,
        tokenizer=str.split,
        token_pattern=None,
        ngram_range=(1, 2),
        max_df=0.95,
        min_df=1,
        max_features=max_features,
        sublinear_tf=True,
        norm="l2",
    )
    matrix = vectorizer.fit_transform(corpus["processed_text"].astype(str).tolist())

    output_dir.mkdir(parents=True, exist_ok=True)
    matrix_path = output_dir / MATRIX_PATH
    vectorizer_path = output_dir / VECTORIZER_PATH
    metadata_path = output_dir / METADATA_PATH
    manifest_path = output_dir / MANIFEST_PATH

    metadata_columns = [
        column
        for column in corpus.columns
        if column != "processed_text" and column not in EXCLUDED_METADATA_COLUMNS
    ]
    metadata = corpus[metadata_columns].copy()
    metadata.insert(0, "vector_row", range(len(metadata)))

    joblib.dump(matrix, matrix_path)
    joblib.dump(vectorizer, vectorizer_path)
    metadata.to_csv(metadata_path, index=False)

    manifest = {
        "created_at": now_iso(),
        "source_corpus": str(corpus_path),
        "source_corpus_sha256": sha256_file(corpus_path),
        "row_count": int(matrix.shape[0]),
        "feature_count": int(matrix.shape[1]),
        "nonzero_values": int(matrix.nnz),
        "matrix_path": str(matrix_path),
        "vectorizer_path": str(vectorizer_path),
        "metadata_path": str(metadata_path),
        "parameters": {
            "ngram_range": [1, 2],
            "max_df": 0.95,
            "min_df": 1,
            "max_features": max_features,
            "sublinear_tf": True,
            "norm": "l2",
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "matrix": matrix_path,
        "vectorizer": vectorizer_path,
        "metadata": metadata_path,
        "manifest": manifest_path,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bangun index VSM/TF-IDF dari corpus preprocessed.")
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_INDEX_DIR)
    parser.add_argument("--max-features", type=int, default=50_000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    outputs = build_tfidf_index(
        corpus_path=args.corpus,
        output_dir=args.output_dir,
        max_features=args.max_features,
    )
    manifest = json.loads(outputs["manifest"].read_text(encoding="utf-8"))
    for key, value in outputs.items():
        print(f"{key}: {value}")
    print(f"row_count: {manifest['row_count']}")
    print(f"feature_count: {manifest['feature_count']}")
    print(f"nonzero_values: {manifest['nonzero_values']}")


if __name__ == "__main__":
    main()
