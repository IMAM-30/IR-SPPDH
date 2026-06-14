from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.common.time_utils import now_iso
from src.ir import preprocess
from src.ir.build_index import DEFAULT_CORPUS_PATH, DEFAULT_INDEX_DIR
from src.ir.search import SearchEngine


DEFAULT_QUERIES_PATH = Path("config/ir_evaluation_queries.json")
DEFAULT_REPORT_PATH = Path("reports/ir_evaluation_report.md")
DEFAULT_RESULTS_PATH = Path("reports/ir_evaluation_results.csv")
DEFAULT_TOP_K = 5


def load_query_specs(path: Path = DEFAULT_QUERIES_PATH) -> list[dict[str, Any]]:
    specs = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(specs, list) or not specs:
        raise ValueError("Query evaluasi harus berupa list dan tidak boleh kosong.")
    for spec in specs:
        missing = [
            field
            for field in ["id", "theme", "query", "relevant_term_groups"]
            if field not in spec
        ]
        if missing:
            raise ValueError(f"Query evaluasi tidak lengkap: {missing}")
    return specs


def term_matches(text_tokens: set[str], term: str) -> bool:
    term_tokens = preprocess.preprocess_text(term).split()
    return bool(term_tokens) and all(token in text_tokens for token in term_tokens)


def relevant_doc_ids(corpus: pd.DataFrame, term_groups: list[list[str]]) -> set[str]:
    relevant: set[str] = set()
    for row in corpus.to_dict("records"):
        text_tokens = set(str(row.get("processed_text") or "").split())
        matches_all_groups = all(
            any(term_matches(text_tokens, term) for term in group)
            for group in term_groups
        )
        if matches_all_groups:
            relevant.add(str(row["doc_id"]))
    return relevant


def evaluate_query(
    engine: SearchEngine,
    corpus: pd.DataFrame,
    spec: dict[str, Any],
    top_k: int = DEFAULT_TOP_K,
) -> dict[str, Any]:
    relevant = relevant_doc_ids(corpus, spec["relevant_term_groups"])
    results = engine.search(
        spec["query"],
        context_options=spec.get("context_options") or {},
        top_k=top_k,
    )

    annotated_results: list[dict[str, Any]] = []
    relevant_retrieved = 0
    for result in results:
        is_relevant = str(result["doc_id"]) in relevant
        relevant_retrieved += int(is_relevant)
        annotated = dict(result)
        annotated["is_relevant"] = is_relevant
        annotated_results.append(annotated)

    precision = relevant_retrieved / top_k if top_k else 0.0
    recall = relevant_retrieved / len(relevant) if relevant else 0.0

    return {
        "query_id": spec["id"],
        "theme": spec["theme"],
        "query": spec["query"],
        "top_k": top_k,
        "relevant_total": len(relevant),
        "retrieved_total": len(results),
        "relevant_retrieved": relevant_retrieved,
        "precision_at_k": round(precision, 4),
        "recall_at_k": round(recall, 4),
        "results": annotated_results,
    }


def flatten_results(evaluations: list[dict[str, Any]]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for evaluation in evaluations:
        for result in evaluation["results"]:
            rows.append(
                {
                    "query_id": evaluation["query_id"],
                    "theme": evaluation["theme"],
                    "rank": result.get("rank"),
                    "doc_id": result.get("doc_id"),
                    "score": result.get("score"),
                    "is_relevant": result.get("is_relevant"),
                    "nomor_putusan": result.get("nomor_putusan"),
                    "pengadilan": result.get("pengadilan"),
                    "tahun_putus": result.get("tahun_putus"),
                    "decision_url": result.get("decision_url"),
                }
            )
    return pd.DataFrame(rows)


def write_report(
    evaluations: list[dict[str, Any]],
    report_path: Path,
    results_path: Path,
    top_k: int,
) -> None:
    average_precision = sum(item["precision_at_k"] for item in evaluations) / len(evaluations)
    average_recall = sum(item["recall_at_k"] for item in evaluations) / len(evaluations)

    lines = [
        "# IR Evaluation Report",
        "",
        f"- Created at: `{now_iso()}`",
        f"- Query count: `{len(evaluations)}`",
        f"- Metric: `Precision@{top_k}` and `Recall@{top_k}`",
        f"- Results CSV: `{results_path}`",
        "",
        "## Summary",
        "",
        f"- Average Precision@{top_k}: `{average_precision:.4f}`",
        f"- Average Recall@{top_k}: `{average_recall:.4f}`",
        "",
        "## Query Results",
        "",
    ]

    for evaluation in evaluations:
        lines.extend(
            [
                f"### {evaluation['query_id']} - {evaluation['theme']}",
                "",
                f"- Query: {evaluation['query']}",
                f"- Expected relevant docs by theme: `{evaluation['relevant_total']}`",
                f"- Relevant in top-{top_k}: `{evaluation['relevant_retrieved']}`",
                f"- Precision@{top_k}: `{evaluation['precision_at_k']:.4f}`",
                f"- Recall@{top_k}: `{evaluation['recall_at_k']:.4f}`",
                "",
                "| Rank | Relevant | Score | Nomor Putusan | Pengadilan | Tahun | Doc ID |",
                "| --- | --- | ---: | --- | --- | ---: | --- |",
            ]
        )
        for result in evaluation["results"]:
            lines.append(
                "| {rank} | {relevant} | {score:.6f} | {nomor} | {court} | {year} | {doc_id} |".format(
                    rank=result.get("rank"),
                    relevant="yes" if result.get("is_relevant") else "no",
                    score=float(result.get("score") or 0),
                    nomor=result.get("nomor_putusan") or "-",
                    court=result.get("pengadilan") or "-",
                    year=result.get("tahun_putus") or "-",
                    doc_id=result.get("doc_id") or "-",
                )
            )
        lines.append("")

    lines.extend(
        [
            "## Interpretation Notes",
            "",
            "- Precision@5 paling penting untuk rancangan UI karena sistem hanya menampilkan maksimal 5 putusan.",
            "- Recall@5 cenderung kecil jika tema relevan sangat luas, karena denominator-nya semua dokumen corpus yang cocok dengan tema.",
            "- Relevance set ini adalah weak relevance berbasis tema/kata kunci corpus, bukan anotasi ahli hukum manual.",
            "- Jika top-5 berisi campuran perkara pidana dan perdata agama, itu perlu diputuskan sebagai behavior produk: tetap sebagai putusan serupa lintas konteks, atau difilter hanya ke perkara pidana KDRT.",
            "",
        ]
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def run_evaluation(
    corpus_path: Path = DEFAULT_CORPUS_PATH,
    index_dir: Path = DEFAULT_INDEX_DIR,
    queries_path: Path = DEFAULT_QUERIES_PATH,
    report_path: Path = DEFAULT_REPORT_PATH,
    results_path: Path = DEFAULT_RESULTS_PATH,
    top_k: int = DEFAULT_TOP_K,
) -> dict[str, Any]:
    corpus = pd.read_csv(corpus_path)
    engine = SearchEngine.load(index_dir)
    specs = load_query_specs(queries_path)
    evaluations = [
        evaluate_query(engine, corpus, spec, top_k=top_k)
        for spec in specs
    ]

    results_path.parent.mkdir(parents=True, exist_ok=True)
    flatten_results(evaluations).to_csv(results_path, index=False)
    write_report(evaluations, report_path, results_path, top_k)

    average_precision = sum(item["precision_at_k"] for item in evaluations) / len(evaluations)
    average_recall = sum(item["recall_at_k"] for item in evaluations) / len(evaluations)
    return {
        "query_count": len(evaluations),
        "average_precision_at_k": round(average_precision, 4),
        "average_recall_at_k": round(average_recall, 4),
        "report_path": str(report_path),
        "results_path": str(results_path),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluasi backend IR/VSM dengan Precision@K dan Recall@K.")
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_PATH)
    parser.add_argument("--index-dir", type=Path, default=DEFAULT_INDEX_DIR)
    parser.add_argument("--queries", type=Path, default=DEFAULT_QUERIES_PATH)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS_PATH)
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = run_evaluation(
        corpus_path=args.corpus,
        index_dir=args.index_dir,
        queries_path=args.queries,
        report_path=args.report,
        results_path=args.results,
        top_k=args.top_k,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
