from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd


DEFAULT_INPUT_PATH = Path("data/final/putusan_kdrt_locked_usable_vsm.csv")
DEFAULT_OUTPUT_PATH = Path("data/index/corpus_preprocessed.csv")

CORPUS_COLUMNS = [
    "row_index",
    "doc_id",
    "decision_url",
    "nomor_putusan",
    "pengadilan",
    "tahun_putus",
    "data_source",
    "local_pdf_path",
    "processed_text",
    "token_count",
    "source_char_count",
    "source_word_count",
]
REQUIRED_SOURCE_COLUMNS = [
    "doc_id",
    "decision_url",
    "nomor_putusan",
    "pengadilan",
    "tahun_putus",
    "data_source",
    "text_clean_basic",
]

INDONESIAN_STOPWORDS = {
    "ada",
    "adalah",
    "agar",
    "akan",
    "atau",
    "bahwa",
    "bagi",
    "baik",
    "baru",
    "berada",
    "berdasarkan",
    "berupa",
    "dalam",
    "dan",
    "dari",
    "daripada",
    "dengan",
    "di",
    "dia",
    "ini",
    "itu",
    "jadi",
    "juga",
    "karena",
    "ke",
    "kembali",
    "kepada",
    "ketika",
    "lagi",
    "maka",
    "mereka",
    "oleh",
    "pada",
    "para",
    "saat",
    "saja",
    "saya",
    "sebagai",
    "sebuah",
    "sehingga",
    "selama",
    "setelah",
    "setiap",
    "sudah",
    "telah",
    "terhadap",
    "tersebut",
    "untuk",
    "yaitu",
    "yang",
}


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").casefold())


def preprocess_text(text: str, stopwords: set[str] | None = None) -> str:
    active_stopwords = stopwords if stopwords is not None else INDONESIAN_STOPWORDS
    tokens = [
        token
        for token in tokenize(text)
        if len(token) > 1 and token not in active_stopwords
    ]
    return " ".join(tokens)


def validate_source_columns(df: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_SOURCE_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Kolom dataset tidak lengkap: {missing}")


def build_corpus(
    input_path: Path = DEFAULT_INPUT_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    limit: int | None = None,
) -> Path:
    df = pd.read_csv(input_path)
    validate_source_columns(df)
    if limit is not None:
        df = df.head(limit).copy()

    rows: list[dict] = []
    for row_index, row in enumerate(df.to_dict("records")):
        processed_text = preprocess_text(str(row.get("text_clean_basic") or ""))
        token_count = len(processed_text.split()) if processed_text else 0
        if token_count == 0:
            continue
        rows.append(
            {
                "row_index": row_index,
                "doc_id": row.get("doc_id"),
                "decision_url": row.get("decision_url"),
                "nomor_putusan": row.get("nomor_putusan"),
                "pengadilan": row.get("pengadilan"),
                "tahun_putus": row.get("tahun_putus"),
                "data_source": row.get("data_source"),
                "local_pdf_path": row.get("local_pdf_path"),
                "processed_text": processed_text,
                "token_count": token_count,
                "source_char_count": row.get("char_count"),
                "source_word_count": row.get("word_count"),
            }
        )

    corpus = pd.DataFrame(rows, columns=CORPUS_COLUMNS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    corpus.to_csv(output_path, index=False)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Preprocessing corpus KDRT untuk VSM/TF-IDF.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output = build_corpus(input_path=args.input, output_path=args.output, limit=args.limit)
    corpus = pd.read_csv(output)
    print(f"corpus_output: {output}")
    print(f"rows: {len(corpus)}")
    print(f"total_tokens: {int(corpus['token_count'].sum()) if not corpus.empty else 0}")


if __name__ == "__main__":
    main()

