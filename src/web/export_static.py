from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.crawler.utils import now_iso
from src.ir import preprocess
from src.ir.build_index import DEFAULT_INDEX_DIR, MATRIX_PATH, METADATA_PATH, VECTORIZER_PATH
from src.ir.search import CONTEXT_TERMS, MAX_RESULTS
from src.web.app import CANDIDATE_LIMIT, DEFAULT_SOURCE_TEXT_PATH, SummaryProvider, classify_result


DEFAULT_OUTPUT_DIR = Path("docs")
STATIC_TEMPLATE = Path(__file__).parent / "static" / "github-pages.html"
STATIC_DATA_NAME = "search-index.json"
WEIGHT_SCALE = 1_000_000
DEFAULT_MAX_TERMS_PER_DOC = 350


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def safe_value(value: Any) -> Any:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except TypeError:
        pass
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    return value


def sparse_row_to_scaled_pairs(row: Any, max_terms_per_doc: int, scale: int = WEIGHT_SCALE) -> list[list[int]]:
    row = row.tocsr()
    indices = row.indices
    weights = row.data
    if max_terms_per_doc > 0 and len(weights) > max_terms_per_doc:
        selected = np.argpartition(weights, -max_terms_per_doc)[-max_terms_per_doc:]
        indices = indices[selected]
        weights = weights[selected]

    order = np.argsort(indices)
    pairs: list[list[int]] = []
    for position in order:
        scaled_weight = int(round(float(weights[position]) * scale))
        if scaled_weight > 0:
            pairs.append([int(indices[position]), scaled_weight])
    return pairs


def build_static_documents(
    matrix: Any,
    metadata: pd.DataFrame,
    summary_provider: SummaryProvider,
    max_terms_per_doc: int = DEFAULT_MAX_TERMS_PER_DOC,
) -> list[dict[str, Any]]:
    matrix = matrix.tocsr()
    if matrix.shape[0] != len(metadata):
        raise ValueError("Jumlah baris matrix dan metadata tidak sama.")

    documents: list[dict[str, Any]] = []
    for row_index, row in metadata.reset_index(drop=True).iterrows():
        base = {key: safe_value(value) for key, value in row.to_dict().items()}
        enriched = classify_result(base)
        documents.append(
            {
                "doc_id": str(safe_value(enriched.get("doc_id"))),
                "nomor_putusan": str(safe_value(enriched.get("nomor_putusan"))),
                "pengadilan": str(safe_value(enriched.get("pengadilan"))),
                "tahun_putus": safe_value(enriched.get("tahun_putus")),
                "decision_url": str(safe_value(enriched.get("decision_url"))),
                "case_type": str(safe_value(enriched.get("case_type"))),
                "case_label": str(safe_value(enriched.get("case_label"))),
                "court_level": str(safe_value(enriched.get("court_level"))),
                "case_intro": summary_provider.intro_for(enriched),
                "vector": sparse_row_to_scaled_pairs(matrix.getrow(row_index), max_terms_per_doc),
            }
        )
    return documents


def build_static_payload(
    index_dir: Path = DEFAULT_INDEX_DIR,
    source_text_path: Path = DEFAULT_SOURCE_TEXT_PATH,
    max_terms_per_doc: int = DEFAULT_MAX_TERMS_PER_DOC,
) -> dict[str, Any]:
    matrix = joblib.load(index_dir / MATRIX_PATH)
    vectorizer = joblib.load(index_dir / VECTORIZER_PATH)
    metadata = pd.read_csv(index_dir / METADATA_PATH)
    summary_provider = SummaryProvider.load(source_text_path)

    return {
        "version": 1,
        "generated_at": now_iso(),
        "algorithm": "Vector Space Model / TF-IDF / cosine similarity",
        "max_results": MAX_RESULTS,
        "candidate_limit": CANDIDATE_LIMIT,
        "weight_scale": WEIGHT_SCALE,
        "max_terms_per_doc": max_terms_per_doc,
        "stopwords": sorted(preprocess.INDONESIAN_STOPWORDS),
        "context_terms": CONTEXT_TERMS,
        "vocabulary": vectorizer.get_feature_names_out().astype(str).tolist(),
        "idf": [int(round(float(value) * WEIGHT_SCALE)) for value in vectorizer.idf_],
        "documents": build_static_documents(
            matrix=matrix,
            metadata=metadata,
            summary_provider=summary_provider,
            max_terms_per_doc=max_terms_per_doc,
        ),
    }


def build_static_docs(
    index_dir: Path = DEFAULT_INDEX_DIR,
    source_text_path: Path = DEFAULT_SOURCE_TEXT_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    max_terms_per_doc: int = DEFAULT_MAX_TERMS_PER_DOC,
) -> dict[str, Path]:
    if not STATIC_TEMPLATE.exists():
        raise FileNotFoundError(f"Template static tidak ditemukan: {STATIC_TEMPLATE}")

    output_dir.mkdir(parents=True, exist_ok=True)
    html_path = output_dir / "index.html"
    data_path = output_dir / STATIC_DATA_NAME
    nojekyll_path = output_dir / ".nojekyll"

    shutil.copyfile(STATIC_TEMPLATE, html_path)
    payload = build_static_payload(
        index_dir=index_dir,
        source_text_path=source_text_path,
        max_terms_per_doc=max_terms_per_doc,
    )
    data_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    nojekyll_path.write_text("", encoding="utf-8")

    return {"html": html_path, "data": data_path, "nojekyll": nojekyll_path}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export web IR KDRT static untuk GitHub Pages /docs.")
    parser.add_argument("--index-dir", type=Path, default=DEFAULT_INDEX_DIR)
    parser.add_argument("--source-text", type=Path, default=DEFAULT_SOURCE_TEXT_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--max-terms-per-doc", type=int, default=DEFAULT_MAX_TERMS_PER_DOC)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    outputs = build_static_docs(
        index_dir=args.index_dir,
        source_text_path=args.source_text,
        output_dir=args.output_dir,
        max_terms_per_doc=args.max_terms_per_doc,
    )
    payload = read_json(outputs["data"])
    print(f"html: {outputs['html']}")
    print(f"data: {outputs['data']}")
    print(f"documents: {len(payload['documents'])}")
    print(f"features: {len(payload['vocabulary'])}")


if __name__ == "__main__":
    main()
