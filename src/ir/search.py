from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from src.ir import preprocess
from src.ir.build_index import (
    DEFAULT_INDEX_DIR,
    MATRIX_PATH,
    METADATA_PATH,
    VECTORIZER_PATH,
)


MAX_RESULTS = 5

KEY_ALIASES = {
    "peran": "victim_role",
    "peran_korban": "victim_role",
    "sebagai": "victim_role",
    "victim_role": "victim_role",
    "status": "marital_status",
    "status_perkawinan": "marital_status",
    "marital_status": "marital_status",
    "jenis_kekerasan": "violence_type",
    "tipe_kekerasan": "violence_type",
    "kekerasan": "violence_type",
    "violence_type": "violence_type",
    "relasi_pelaku": "perpetrator_relation",
    "pelaku": "perpetrator_relation",
    "perpetrator_relation": "perpetrator_relation",
}

CONTEXT_TERMS = {
    "victim_role": {
        "istri": ["istri", "isteri", "suami", "perkawinan", "rumah tangga"],
        "isteri": ["istri", "isteri", "suami", "perkawinan", "rumah tangga"],
        "anak": ["anak", "korban anak", "orang tua", "keluarga"],
        "ibu": ["ibu", "istri", "anak", "keluarga", "rumah tangga"],
        "suami": ["suami", "istri", "rumah tangga"],
        "orang_tua": ["orang tua", "anak", "keluarga"],
    },
    "marital_status": {
        "menikah": ["menikah", "perkawinan", "suami", "istri", "rumah tangga"],
        "belum_cerai": ["belum cerai", "masih istri", "masih suami", "perkawinan"],
        "belum cerai": ["belum cerai", "masih istri", "masih suami", "perkawinan"],
        "cerai": ["cerai", "perceraian", "mantan suami", "mantan istri"],
        "bercerai": ["cerai", "perceraian", "mantan suami", "mantan istri"],
        "pisah_rumah": ["pisah rumah", "rumah tangga", "suami", "istri"],
    },
    "violence_type": {
        "fisik": ["kekerasan fisik", "dipukul", "menampar", "menendang", "luka"],
        "psikis": ["kekerasan psikis", "ancaman", "penghinaan", "takut", "trauma"],
        "seksual": ["kekerasan seksual", "persetubuhan", "pemaksaan", "korban"],
        "penelantaran": ["penelantaran", "nafkah", "biaya hidup", "keluarga"],
        "ekonomi": ["kekerasan ekonomi", "nafkah", "uang", "biaya", "keluarga"],
        "ancaman": ["ancaman", "mengancam", "takut", "psikis"],
    },
    "perpetrator_relation": {
        "suami": ["suami", "istri", "rumah tangga"],
        "istri": ["istri", "suami", "rumah tangga"],
        "ayah": ["ayah", "anak", "keluarga"],
        "ibu": ["ibu", "anak", "keluarga"],
        "orang_tua": ["orang tua", "anak", "keluarga"],
    },
}


@dataclass(frozen=True)
class SearchArtifacts:
    index_dir: Path
    matrix_path: Path
    vectorizer_path: Path
    metadata_path: Path


def normalize_option_key(key: str) -> str:
    normalized = str(key or "").strip().casefold().replace("-", "_").replace(" ", "_")
    return KEY_ALIASES.get(normalized, normalized)


def normalize_option_value(value: Any) -> str:
    return str(value or "").strip().casefold().replace("-", "_")


def context_terms(context_options: dict[str, Any] | None) -> list[str]:
    if not context_options:
        return []

    terms: list[str] = []
    for raw_key, raw_value in context_options.items():
        key = normalize_option_key(raw_key)
        values = raw_value if isinstance(raw_value, (list, tuple, set)) else [raw_value]
        for value in values:
            normalized_value = normalize_option_value(value)
            if not normalized_value:
                continue
            terms.append(str(value))
            terms.extend(CONTEXT_TERMS.get(key, {}).get(normalized_value, []))
    return terms


def build_weighted_query(
    query: str,
    context_options: dict[str, Any] | None = None,
    context_weight: int = 2,
) -> str:
    parts = [query or ""]
    expanded_context = " ".join(context_terms(context_options))
    if expanded_context:
        parts.extend([expanded_context] * max(1, context_weight))

    processed = preprocess.preprocess_text(" ".join(parts))
    if not processed:
        raise ValueError("Query kosong setelah preprocessing.")
    return processed


class SearchEngine:
    def __init__(self, matrix: Any, vectorizer: Any, metadata: pd.DataFrame) -> None:
        self.matrix = matrix
        self.vectorizer = vectorizer
        self.metadata = metadata.reset_index(drop=True)
        if self.matrix.shape[0] != len(self.metadata):
            raise ValueError("Jumlah baris matrix dan metadata tidak sama.")

    @classmethod
    def load(cls, index_dir: Path = DEFAULT_INDEX_DIR) -> "SearchEngine":
        artifacts = SearchArtifacts(
            index_dir=index_dir,
            matrix_path=index_dir / MATRIX_PATH,
            vectorizer_path=index_dir / VECTORIZER_PATH,
            metadata_path=index_dir / METADATA_PATH,
        )
        missing = [
            str(path)
            for path in [
                artifacts.matrix_path,
                artifacts.vectorizer_path,
                artifacts.metadata_path,
            ]
            if not path.exists()
        ]
        if missing:
            raise FileNotFoundError(f"Artifact index belum lengkap: {missing}")

        matrix = joblib.load(artifacts.matrix_path)
        vectorizer = joblib.load(artifacts.vectorizer_path)
        metadata = pd.read_csv(artifacts.metadata_path)
        return cls(matrix=matrix, vectorizer=vectorizer, metadata=metadata)

    def search(
        self,
        query: str,
        context_options: dict[str, Any] | None = None,
        top_k: int = MAX_RESULTS,
        min_score: float = 0.0,
    ) -> list[dict[str, Any]]:
        return self.search_candidates(
            query=query,
            context_options=context_options,
            limit=min(MAX_RESULTS, max(1, int(top_k))),
            min_score=min_score,
        )

    def search_candidates(
        self,
        query: str,
        context_options: dict[str, Any] | None = None,
        limit: int = 30,
        min_score: float = 0.0,
    ) -> list[dict[str, Any]]:
        processed_query = build_weighted_query(query, context_options)
        query_vector = self.vectorizer.transform([processed_query])
        scores = cosine_similarity(query_vector, self.matrix).ravel()

        result_limit = max(1, int(limit))
        ranked_indices = scores.argsort()[::-1]

        results: list[dict[str, Any]] = []
        for index in ranked_indices:
            score = float(scores[index])
            if score <= min_score:
                continue
            row = self.metadata.iloc[int(index)].to_dict()
            row["rank"] = len(results) + 1
            row["score"] = round(score, 6)
            results.append(row)
            if len(results) >= result_limit:
                break
        return results


def parse_context(values: list[str] | None) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in values or []:
        if "=" not in item:
            raise ValueError(f"Format context harus key=value: {item}")
        key, value = item.split("=", 1)
        parsed[key.strip()] = value.strip()
    return parsed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cari putusan KDRT dari index VSM/TF-IDF.")
    parser.add_argument("query", help="Narasi kejadian atau kebutuhan pencarian.")
    parser.add_argument("--index-dir", type=Path, default=DEFAULT_INDEX_DIR)
    parser.add_argument("--top-k", type=int, default=MAX_RESULTS)
    parser.add_argument(
        "--context",
        action="append",
        default=[],
        help="Opsi konteks dalam format key=value, contoh: peran_korban=istri.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    engine = SearchEngine.load(args.index_dir)
    results = engine.search(
        args.query,
        context_options=parse_context(args.context),
        top_k=args.top_k,
    )
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
