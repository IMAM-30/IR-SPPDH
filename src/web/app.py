from __future__ import annotations

import argparse
import json
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd

from src.ir.search import MAX_RESULTS, SearchEngine


STATIC_DIR = Path(__file__).parent / "static"
INDEX_HTML = STATIC_DIR / "index.html"
DEFAULT_SOURCE_TEXT_PATH = Path("data/final/putusan_kdrt_locked_usable_vsm.csv")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
CANDIDATE_LIMIT = 30
CONTEXT_SUMMARY_MAX = 240
OUTCOME_SUMMARY_MAX = 220
FALLBACK_SUMMARY_MAX = 220

THEME_TERMS = [
    ("kekerasan seksual", ["seksual", "persetubuhan", "pemaksaan seksual"]),
    ("kekerasan psikis atau ancaman", ["psikis", "ancaman", "mengancam", "penghinaan", "trauma"]),
    (
        "kekerasan fisik",
        [
            "kekerasan fisik",
            "dipukul",
            "memukul",
            "ditampar",
            "menampar",
            "ditendang",
            "menendang",
            "luka",
        ],
    ),
    (
        "penelantaran atau nafkah keluarga",
        ["penelantaran", "nafkah", "biaya hidup", "tidak menafkahi", "tidak memberikan nafkah"],
    ),
    (
        "konflik rumah tangga atau perkawinan",
        [
            "perselisihan",
            "pertengkaran",
            "tidak harmonis",
            "pisah rumah",
            "pisah tempat tinggal",
            "cerai",
            "talak",
        ],
    ),
    ("isu anak atau keluarga", ["anak", "hak asuh", "hadlanah", "hadhanah", "orang tua"]),
]

CONTEXT_TERMS = [
    "kekerasan dalam rumah tangga",
    "kdrt",
    "kekerasan fisik",
    "dipukul",
    "memukul",
    "ditampar",
    "menampar",
    "ditendang",
    "menendang",
    "luka",
    "tidak menafkahi",
    "jarang menafkahi",
    "tidak memberikan nafkah",
    "nafkah",
    "penelantaran",
    "perselisihan",
    "pertengkaran",
    "tidak harmonis",
    "pisah tempat tinggal",
    "pisah rumah",
    "meninggalkan",
    "ancaman",
    "mengancam",
    "marah",
    "berkata kasar",
    "wanita idaman lain",
    "tidak nyaman",
    "anak",
    "rumah tangga",
]

HIGH_SIGNAL_CONTEXT_TERMS = [
    "tidak menafkahi",
    "tidak memberikan nafkah",
    "dipukul",
    "memukul",
    "ditampar",
    "ditendang",
    "kekerasan dalam rumah tangga",
    "kdrt",
    "berkata kasar",
    "wanita idaman lain",
    "pisah tempat tinggal",
    "pisah rumah",
    "meninggalkan",
    "tidak nyaman",
]

PRIMARY_OUTCOME_TERMS = [
    "memberi izin",
    "memberikan izin",
    "menjatuhkan talak",
    "menjatuhkan pidana",
    "pidana penjara",
    "terbukti secara sah",
    "menetapkan anak",
    "menghukum tergugat",
    "menghukum pemohon",
    "menguatkan putusan",
    "menolak gugatan",
]

OUTCOME_TERMS = [
    *PRIMARY_OUTCOME_TERMS,
    "mengabulkan gugatan",
    "mengabulkan permohonan",
    "membebankan",
]

GENERIC_OUTCOME_TERMS = [
    "mengabulkan gugatan",
    "mengabulkan permohonan",
    "membebankan",
    "biaya perkara",
]

OUTCOME_TERM_WEIGHTS = {
    "memberi izin": 32,
    "memberikan izin": 32,
    "menjatuhkan talak": 32,
    "menjatuhkan pidana": 32,
    "pidana penjara": 28,
    "terbukti secara sah": 26,
    "menguatkan putusan": 24,
    "menolak gugatan": 24,
    "menetapkan anak": 18,
    "menghukum tergugat": 16,
    "menghukum pemohon": 16,
    "mengabulkan gugatan": 8,
    "mengabulkan permohonan": 8,
    "membebankan": 4,
}

LEGAL_NOISE_TERMS = [
    "demi keadilan berdasarkan ketuhanan yang maha esa",
    "mengingat segala peraturan",
    "memperhatikan pasal",
    "pengadilan agama berwenang",
    "berdasarkan alasan/dalil",
    "berdasarkan alasan-alasan",
    "subsider",
    "meskipun",
    "majelis menilai",
    "hakim menilai",
    "fakta hukum",
    "ketentuan hukum",
    "yurisprudensi",
    "penalaran hukum",
    "argumentasi yuridis",
    "dalil-dalil gugatan",
    "rangkaian dalil",
    "syarat materiil",
    "tidak perlu dilihat dari siapa penyebab",
    "tidak mengetahui penyebab",
    "tidak berarti dengan serta merta",
    "pendapat pakar",
    "hakim sependapat",
    "mengambil alih pendapat",
    "kitab",
    "artinya",
    "sayyid sabiq",
    "fiqhu as sunnah",
    "pasal 116",
    "inpres nomor",
    "surat edaran",
    "sema",
    "rumusan hukum",
    "kompilasi hukum islam",
    "cukup menunjukkan",
    "inakurasi informasi",
    "kepaniteraan@mahkamahagung",
    "direktori putusan",
    "putusan.mahkamahagung",
    "telp :",
    "setiap rumah tangga pada dasarnya",
    "refleksi perbedaan",
    "potensi terjadinya perselisihan",
]


def normalize_text(value: Any) -> str:
    return str(value or "").strip().casefold()


def classify_result(result: dict[str, Any]) -> dict[str, Any]:
    nomor = normalize_text(result.get("nomor_putusan"))
    court = normalize_text(result.get("pengadilan"))
    enriched = dict(result)

    if "mahkamah agung" in court:
        court_level = "Mahkamah Agung"
    elif court.startswith("pt "):
        court_level = "Pengadilan Tinggi"
    elif court.startswith("pn "):
        court_level = "Pengadilan Negeri"
    elif court.startswith("pa "):
        court_level = "Pengadilan Agama"
    else:
        court_level = "Lainnya"

    if "pdt.g" in nomor or "pdt g" in nomor or court.startswith("pa "):
        case_type = "perdata_agama"
        case_label = "Perdata Agama / Pdt.G"
    elif "pid.sus" in nomor or "pid sus" in nomor:
        case_type = "pidana"
        case_label = "Pidana / Pid.Sus"
    elif "mahkamah agung" in court:
        case_type = "mahkamah_agung"
        case_label = "Mahkamah Agung"
    else:
        case_type = "lainnya"
        case_label = "Lainnya"

    enriched["case_type"] = case_type
    enriched["case_label"] = case_label
    enriched["court_level"] = court_level
    return enriched


def normalize_case_filter(value: Any) -> str:
    case_filter = normalize_text(value).replace("-", "_").replace(" ", "_")
    return case_filter if case_filter in {"all", "pidana", "perdata_agama", "mahkamah_agung", "lainnya"} else "all"


def filter_results(results: list[dict[str, Any]], case_filter: str) -> list[dict[str, Any]]:
    if case_filter == "all":
        return results
    return [result for result in results if result.get("case_type") == case_filter]


def compact_text(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def trim_sentence(value: str, max_length: int = 220) -> str:
    compacted = compact_text(value)
    if len(compacted) <= max_length:
        return compacted
    clipped = compacted[: max_length - 3].rstrip()
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0].rstrip()
    return clipped + "..."


def ensure_sentence_end(value: str) -> str:
    compacted = compact_text(value).rstrip()
    if not compacted:
        return compacted
    return compacted if compacted.endswith((".", "!", "?", "...")) else f"{compacted}."


def detect_theme(source_text: str) -> str:
    normalized = normalize_text(source_text)
    for theme, terms in THEME_TERMS:
        if any(term in normalized for term in terms):
            return theme
    return "isu rumah tangga atau keluarga"


def clean_intro_segment(value: str) -> str:
    segment = compact_text(value)
    segment = re.sub(r"\bhalaman\s+\d+\s+dari\s+\d+\s+halaman,?\s*putusan nomor\s+[^,.;:]+", " ", segment, flags=re.I)
    segment = re.sub(r"\bputusan nomor\s+[\w/.-]+", " ", segment, flags=re.I)
    segment = re.sub(r"\b(?:amar putusan\s+)?m\s*e\s*n\s*g\s*a\s*d\s*i\s*l\s*i\b", " ", segment, flags=re.I)
    segment = re.sub(r"^[\s\-•*–]+", " ", segment)
    segment = re.sub(r"^(?:\d+(?:\.\d+)*\.?\s*)+", " ", segment)
    segment = re.sub(r"^[^\w]*(?:pokok perkara\s+)?(?:bahwa,?|menimbang,?\s*bahwa)\s+", " ", segment, flags=re.I)
    segment = re.sub(r"\s+", " ", segment).strip(" -:;,.")
    return segment


def split_intro_segments(source_text: str) -> list[str]:
    compacted = compact_text(source_text)
    if not compacted:
        return []

    compacted = re.sub(
        r"\bhalaman\s+\d+\s+dari\s+\d+\s+halaman,?\s*putusan nomor\s+[\w/.-]+",
        " ",
        compacted,
        flags=re.I,
    )
    compacted = re.sub(r"\bputusan nomor\s+[\w/.-]+", " ", compacted, flags=re.I)
    raw_segments = re.split(r";+|\n+|(?<=[.!?])\s+", compacted)
    segments = []
    for raw_segment in raw_segments:
        segment = clean_intro_segment(raw_segment)
        if len(segment) >= 35:
            segments.append(segment)
    return segments or [trim_sentence(compacted, 320)]


def has_any_term(value: str, terms: list[str]) -> bool:
    normalized = normalize_text(value)
    return any(term in normalized for term in terms)


def is_noise_segment(value: str) -> bool:
    normalized = normalize_text(value)
    return any(term in normalized for term in LEGAL_NOISE_TERMS)


def context_score(segment: str) -> int:
    normalized = normalize_text(segment)
    score = 0
    score += sum(20 for term in HIGH_SIGNAL_CONTEXT_TERMS if term in normalized)
    score += sum(4 for term in CONTEXT_TERMS if term in normalized)
    score += sum(2 for _, terms in THEME_TERMS for term in terms if term in normalized)
    if "penyebab" in normalized or "sebab-sebab" in normalized:
        score += 16
    if "rumah tangga" in normalized and ("tidak harmonis" in normalized or "perselisihan" in normalized):
        score += 6
    if "korban" in normalized:
        score += 4
    if any(term in normalized for term in OUTCOME_TERMS):
        score -= 5
    if is_noise_segment(segment):
        score -= 40
    if 70 <= len(segment) <= 360:
        score += 2
    return score


def combine_related_segments(segments: list[str], index: int, terms: list[str], max_length: int) -> str:
    selected = {index}
    for neighbor in (index - 1, index + 1, index + 2):
        if (
            0 <= neighbor < len(segments)
            and has_any_term(segments[neighbor], terms)
            and not is_noise_segment(segments[neighbor])
        ):
            selected.add(neighbor)

    combined = ". ".join(format_intro_segment(segments[item]).rstrip(".") for item in sorted(selected))
    return trim_sentence(combined, max_length)


def format_intro_segment(value: str) -> str:
    segment = compact_text(value)
    if not segment:
        return segment
    return f"{segment[0].upper()}{segment[1:]}"


def extract_context_sentence(source_text: str) -> str:
    segments = split_intro_segments(source_text)
    if not segments:
        return "Teks sumber belum tersedia untuk menggambarkan konteks perkara."

    best_index = max(range(len(segments)), key=lambda index: context_score(segments[index]))
    if context_score(segments[best_index]) > 0:
        return combine_related_segments(segments, best_index, CONTEXT_TERMS, CONTEXT_SUMMARY_MAX)

    for index, segment in enumerate(segments):
        if any(has_any_term(segment, terms) for _, terms in THEME_TERMS):
            return combine_related_segments(segments, index, CONTEXT_TERMS, FALLBACK_SUMMARY_MAX)
    return trim_sentence(segments[0], FALLBACK_SUMMARY_MAX)


def outcome_score(segment: str) -> int:
    normalized = normalize_text(segment)
    score = 0
    score += max(
        [weight for term, weight in OUTCOME_TERM_WEIGHTS.items() if term in normalized] or [0]
    )
    score += sum(2 for term in OUTCOME_TERMS if term in normalized)
    if any(term in normalized for term in GENERIC_OUTCOME_TERMS) and not any(term in normalized for term in PRIMARY_OUTCOME_TERMS):
        score -= 4
    if any(term in normalized for term in LEGAL_NOISE_TERMS):
        score -= 4
    return score


def extract_outcome_sentence(source_text: str) -> str:
    segments = split_intro_segments(source_text)
    if not segments:
        return "Teks sumber belum tersedia untuk ringkasan hasil putusan."

    scored = [(index, outcome_score(segment)) for index, segment in enumerate(segments)]
    viable = [(index, score) for index, score in scored if score > 0]
    if viable:
        best_index = max(viable, key=lambda item: (item[1], item[0]))[0]
        return combine_related_segments(segments, best_index, OUTCOME_TERMS, OUTCOME_SUMMARY_MAX)

    for index, segment in enumerate(segments):
        if any(has_any_term(segment, terms) for _, terms in THEME_TERMS):
            return trim_sentence(segment, FALLBACK_SUMMARY_MAX)
    return trim_sentence(segments[0], FALLBACK_SUMMARY_MAX)


def extract_signal_sentence(source_text: str) -> str:
    return extract_outcome_sentence(source_text)


def build_case_intro(result: dict[str, Any], source_text: str) -> str:
    context = extract_context_sentence(source_text)
    signal = extract_outcome_sentence(source_text)
    theme = detect_theme(f"{context} {signal}")
    intro = f"Isu utama: {theme}."
    if context == signal:
        return f"{intro} Ringkasan: {ensure_sentence_end(context)}"
    return f"{intro} Konteks: {ensure_sentence_end(context)} Putusan: {ensure_sentence_end(signal)}"


class SummaryProvider:
    def __init__(self, text_by_doc_id: dict[str, str]) -> None:
        self.text_by_doc_id = text_by_doc_id

    @classmethod
    def load(cls, source_text_path: Path = DEFAULT_SOURCE_TEXT_PATH) -> "SummaryProvider":
        if not source_text_path.exists():
            return cls({})
        df = pd.read_csv(
            source_text_path,
            usecols=lambda column: column in {"doc_id", "text_clean_basic"},
        )
        text_by_doc_id = dict(
            zip(
                df["doc_id"].fillna("").astype(str),
                df["text_clean_basic"].fillna("").astype(str),
            )
        )
        return cls(text_by_doc_id)

    def intro_for(self, result: dict[str, Any]) -> str:
        doc_id = str(result.get("doc_id") or "")
        return build_case_intro(result, self.text_by_doc_id.get(doc_id, ""))


def build_search_response(
    payload: dict[str, Any],
    engine: SearchEngine,
    summary_provider: SummaryProvider | None = None,
    candidate_limit: int = CANDIDATE_LIMIT,
) -> dict[str, Any]:
    query = str(payload.get("query") or "").strip()
    context_options = payload.get("context_options") or {}
    if not isinstance(context_options, dict):
        context_options = {}
    case_filter = normalize_case_filter(payload.get("case_filter") or "all")

    candidates = engine.search_candidates(
        query=query,
        context_options=context_options,
        limit=candidate_limit,
    )
    enriched = [classify_result(result) for result in candidates]
    filtered = filter_results(enriched, case_filter)
    visible = filtered[:MAX_RESULTS]
    for rank, result in enumerate(visible, start=1):
        result["display_rank"] = rank
        if summary_provider is not None:
            result["case_intro"] = summary_provider.intro_for(result)
        else:
            result["case_intro"] = build_case_intro(result, "")

    return {
        "query": query,
        "context_options": context_options,
        "case_filter": case_filter,
        "candidate_count": len(candidates),
        "filtered_count": len(filtered),
        "returned_count": len(visible),
        "max_results": MAX_RESULTS,
        "message": "" if visible else "Tidak ada hasil untuk filter ini.",
        "results": visible,
    }


class IRWebHandler(BaseHTTPRequestHandler):
    engine: SearchEngine | None = None
    summary_provider: SummaryProvider | None = None

    def log_message(self, format: str, *args: Any) -> None:
        return

    def send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status.value)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path, content_type: str) -> None:
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK.value)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw_body = self.rfile.read(length).decode("utf-8")
        return json.loads(raw_body or "{}")

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self.send_file(INDEX_HTML, "text/html; charset=utf-8")
            return
        if path == "/health":
            self.send_json(HTTPStatus.OK, {"status": "ok"})
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path != "/api/search":
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        try:
            if self.engine is None:
                self.__class__.engine = SearchEngine.load()
            if self.summary_provider is None:
                self.__class__.summary_provider = SummaryProvider.load()
            payload = self.read_json()
            response = build_search_response(payload, self.engine, self.summary_provider)
            self.send_json(HTTPStatus.OK, response)
        except ValueError as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except FileNotFoundError as exc:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})


def run_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
    IRWebHandler.engine = SearchEngine.load()
    IRWebHandler.summary_provider = SummaryProvider.load()
    server = ThreadingHTTPServer((host, port), IRWebHandler)
    print(f"IR web app running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Jalankan web UI pencarian putusan KDRT.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_server(args.host, args.port)


if __name__ == "__main__":
    main()
