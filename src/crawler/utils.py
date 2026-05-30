from __future__ import annotations

import hashlib
import random
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup


DISCOVERY_COLUMNS = [
    "source_listing_url",
    "decision_url",
    "judul",
    "nomor_putusan",
    "pengadilan",
    "kategori",
    "tanggal_register",
    "tanggal_putus",
    "tanggal_upload",
    "tahun_target",
    "crawl_batch",
    "discovered_at",
    "status",
]

DETAIL_COLUMNS = [
    "decision_url",
    "pdf_url",
    "judul",
    "nomor_putusan",
    "pengadilan",
    "tingkat_pengadilan",
    "klasifikasi",
    "sub_klasifikasi",
    "tanggal_register",
    "tanggal_putus",
    "tanggal_upload",
    "para_pihak_raw",
    "ringkasan_raw",
    "views",
    "downloads",
    "html_path",
    "fetch_status",
    "fetch_error",
    "fetched_at",
]

DOWNLOAD_COLUMNS = [
    "decision_url",
    "pdf_url",
    "local_pdf_path",
    "file_size_bytes",
    "sha256_pdf",
    "download_status",
    "download_error",
    "downloaded_at",
]

EXTRACT_COLUMNS = [
    "decision_url",
    "local_pdf_path",
    "local_text_path",
    "extract_method",
    "extract_status",
    "char_count",
    "word_count",
    "page_count",
    "is_text_extractable",
    "extracted_at",
]

FINAL_COLUMNS = [
    "doc_id",
    "decision_url",
    "pdf_url",
    "judul",
    "nomor_putusan",
    "pengadilan",
    "tingkat_pengadilan",
    "klasifikasi",
    "sub_klasifikasi",
    "tanggal_register",
    "tanggal_putus",
    "tanggal_upload",
    "tahun_putus",
    "tahun_upload",
    "para_pihak_raw",
    "ringkasan_raw",
    "local_pdf_path",
    "local_text_path",
    "text_raw",
    "text_clean_basic",
    "char_count",
    "word_count",
    "page_count",
    "sha256_pdf",
    "sha256_text_normalized",
    "kdrt_validation_status",
    "is_duplicate",
    "duplicate_reason",
    "duplicate_group_id",
    "is_usable_for_vsm",
    "crawl_batch",
    "created_at",
    "updated_at",
]

KDRT_INDICATORS = [
    "kdrt",
    "kekerasan dalam rumah tangga",
    "penghapusan kekerasan dalam rumah tangga",
    "uu nomor 23 tahun 2004",
    "uu no. 23 tahun 2004",
    "pkdrt",
    "lingkup rumah tangga",
    "suami",
    "istri",
    "anak",
    "korban",
    "terdakwa",
    "penelantaran rumah tangga",
    "kekerasan fisik",
    "kekerasan psikis",
    "kekerasan seksual",
]

STRONG_KDRT_INDICATORS = [
    "kdrt",
    "kekerasan dalam rumah tangga",
    "penghapusan kekerasan dalam rumah tangga",
    "uu nomor 23 tahun 2004",
    "uu no. 23 tahun 2004",
    "pkdrt",
    "penelantaran rumah tangga",
    "kekerasan fisik",
    "kekerasan psikis",
    "kekerasan seksual",
]


class AccessBlockedError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def crawl_batch_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def normalize_url(url: str, base_url: str) -> str:
    return urljoin(base_url.rstrip("/") + "/", (url or "").strip())


def stable_id(value: str, length: int = 16) -> str:
    return hashlib.sha256((value or "").encode("utf-8")).hexdigest()[:length]


def slugify(value: str, fallback: str = "unknown") -> str:
    normalized = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    return normalized or fallback


def clean_text_space(text: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text or "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_basic_text(text: str) -> str:
    text = clean_text_space(text)
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def normalize_text_for_hash(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"\bhalaman\s+\d+\b", " ", text)
    text = re.sub(r"\bpage\s+\d+\b", " ", text)
    text = re.sub(r"^\s*\d+\s*$", " ", text, flags=re.MULTILINE)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_probably_pdf(path: str | Path) -> bool:
    try:
        with Path(path).open("rb") as handle:
            return handle.read(5) == b"%PDF-"
    except OSError:
        return False


def read_csv(path: str | Path, columns: list[str] | None = None) -> pd.DataFrame:
    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        return pd.DataFrame(columns=columns)
    return pd.read_csv(file_path)


def write_csv(df: pd.DataFrame, path: str | Path, columns: list[str] | None = None) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if columns:
        for column in columns:
            if column not in df.columns:
                df[column] = None
        df = df[columns]
    df.to_csv(file_path, index=False)


def merge_csv(
    path: str | Path,
    rows: list[dict],
    columns: list[str],
    key_columns: list[str],
) -> pd.DataFrame:
    incoming = pd.DataFrame(rows, columns=columns)
    existing = read_csv(path, columns)
    combined = pd.concat([existing, incoming], ignore_index=True)
    if not combined.empty:
        combined = combined.drop_duplicates(subset=key_columns, keep="last")
    write_csv(combined, path, columns)
    return combined


def sleep_between(min_seconds: float, max_seconds: float) -> None:
    if max_seconds <= 0:
        return
    delay = random.uniform(max(min_seconds, 0), max(max_seconds, min_seconds))
    time.sleep(delay)


def make_session(user_agent: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
            "Accept-Language": "id,en-US;q=0.8,en;q=0.6",
        }
    )
    return session


def request_with_retries(
    session: requests.Session,
    url: str,
    timeout: int,
    max_retries: int,
    logger,
    stream: bool = False,
) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 2):
        try:
            response = session.get(url, timeout=timeout, stream=stream)
            if response.status_code < 500:
                return response
            last_error = RuntimeError(f"HTTP {response.status_code}")
        except requests.RequestException as exc:
            last_error = exc

        logger.warning("Request gagal attempt %s/%s: %s", attempt, max_retries + 1, url)
        if attempt <= max_retries:
            time.sleep(min(2 * attempt, 10))

    raise RuntimeError(f"Request gagal setelah retry: {url} | {last_error}")


def response_has_access_challenge(response: requests.Response) -> bool:
    mitigated = response.headers.get("cf-mitigated", "").lower() == "challenge"
    title_hit = "just a moment" in (response.text or "")[:1000].lower()
    return response.status_code == 403 and (mitigated or title_hit)


def extract_decision_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html or "", "lxml")
    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "")
        if "/direktori/putusan/" not in href:
            continue
        url = normalize_url(href, base_url)
        if url not in seen:
            seen.add(url)
            links.append(url)
    return links


def nearest_text(anchor) -> str:
    parent = anchor
    for _ in range(4):
        if parent is None:
            break
        text = parent.get_text(" ", strip=True)
        if len(text) > 40:
            return text
        parent = parent.parent
    return anchor.get_text(" ", strip=True)


def parse_listing_items(
    html: str,
    source_listing_url: str,
    base_url: str,
    tahun_target: int,
    kategori: str,
    crawl_batch: str,
) -> list[dict]:
    soup = BeautifulSoup(html or "", "lxml")
    rows: list[dict] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "")
        if "/direktori/putusan/" not in href:
            continue
        decision_url = normalize_url(href, base_url)
        if decision_url in seen:
            continue
        seen.add(decision_url)

        context = nearest_text(anchor)
        judul = clean_text_space(anchor.get_text(" ", strip=True)) or clean_text_space(context[:180])
        rows.append(
            {
                "source_listing_url": source_listing_url,
                "decision_url": decision_url,
                "judul": judul,
                "nomor_putusan": extract_by_label(context, ["nomor", "no putusan"]),
                "pengadilan": extract_court(context),
                "kategori": kategori,
                "tanggal_register": extract_by_label(context, ["tanggal register", "tgl register"]),
                "tanggal_putus": extract_by_label(context, ["tanggal putus", "tgl putus"]),
                "tanggal_upload": extract_by_label(context, ["tanggal upload", "tgl upload"]),
                "tahun_target": tahun_target,
                "crawl_batch": crawl_batch,
                "discovered_at": now_iso(),
                "status": "discovered",
            }
        )
    return rows


def extract_by_label(text: str, labels: Iterable[str]) -> str | None:
    normalized = clean_text_space(text)
    for label in labels:
        pattern = re.compile(rf"{re.escape(label)}\s*:?\s*([^|;\n]+)", re.IGNORECASE)
        match = pattern.search(normalized)
        if match:
            return clean_text_space(match.group(1))[:250]
    return None


def extract_court(text: str) -> str | None:
    normalized = clean_text_space(text)
    match = re.search(
        r"\b(PN|PA|PT|MS|MA|Pengadilan Negeri|Pengadilan Agama|Mahkamah Agung)\s+[A-Za-z .'-]+",
        normalized,
        flags=re.IGNORECASE,
    )
    if match:
        return clean_text_space(match.group(0))[:120]
    return extract_by_label(normalized, ["pengadilan"])


def find_next_page_url(html: str, current_url: str, base_url: str, seen_urls: set[str]) -> str | None:
    soup = BeautifulSoup(html or "", "lxml")
    candidates: list[str] = []

    for anchor in soup.find_all("a", href=True):
        text = anchor.get_text(" ", strip=True).lower()
        rel = " ".join(anchor.get("rel", [])).lower() if anchor.get("rel") else ""
        href = normalize_url(anchor["href"], base_url)
        if href in seen_urls:
            continue
        if text in {"next", "berikutnya", "selanjutnya", ">"} or "next" in rel:
            return href
        if "page" in href or "halaman" in text:
            candidates.append(href)

    current_page = page_number_from_url(current_url)
    higher_pages = [
        href for href in candidates if page_number_from_url(href) and page_number_from_url(href) > current_page
    ]
    if higher_pages:
        return sorted(higher_pages, key=page_number_from_url)[0]
    return None


def page_number_from_url(url: str) -> int:
    parsed = urlparse(url)
    match = re.search(r"(?:page|halaman)(?:/|=|-)(\d+)", parsed.path + "?" + parsed.query)
    if match:
        return int(match.group(1))
    match = re.search(r"[?&]page=(\d+)", parsed.query)
    if match:
        return int(match.group(1))
    return 1


def extract_pdf_url(html: str, base_url: str) -> str | None:
    soup = BeautifulSoup(html or "", "lxml")
    candidates: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "")
        text = anchor.get_text(" ", strip=True).lower()
        href_lower = href.lower()
        if href_lower.endswith(".pdf") or "download" in href_lower or "pdf" in text:
            candidates.append(normalize_url(href, base_url))

    for candidate in candidates:
        lower = candidate.lower()
        if lower.endswith(".pdf") or "download" in lower:
            return candidate
    return candidates[0] if candidates else None


def extract_detail_metadata(html: str) -> dict[str, str | None]:
    soup = BeautifulSoup(html or "", "lxml")
    pairs: dict[str, str] = {}

    for row in soup.find_all("tr"):
        cells = row.find_all(["th", "td"])
        if len(cells) >= 2:
            key = normalize_label(cells[0].get_text(" ", strip=True))
            value = clean_text_space(cells[1].get_text(" ", strip=True))
            if key and value:
                pairs[key] = value

    for text in soup.get_text("\n", strip=True).splitlines():
        if ":" not in text:
            continue
        key, value = text.split(":", 1)
        key = normalize_label(key)
        value = clean_text_space(value)
        if key and value and key not in pairs:
            pairs[key] = value

    title = None
    for selector in ["h1", "h2", "title"]:
        node = soup.find(selector)
        if node:
            title = clean_text_space(node.get_text(" ", strip=True))
            break

    text_all = clean_text_space(soup.get_text(" ", strip=True))
    return {
        "judul": pick_pair(pairs, ["judul", "putusan"]) or title,
        "nomor_putusan": pick_pair(pairs, ["nomor", "nomor putusan", "no putusan"]),
        "pengadilan": pick_pair(pairs, ["pengadilan"]),
        "tingkat_pengadilan": pick_pair(pairs, ["tingkat", "tingkat pengadilan"]),
        "klasifikasi": pick_pair(pairs, ["klasifikasi"]),
        "sub_klasifikasi": pick_pair(pairs, ["sub klasifikasi", "subklasifikasi"]),
        "tanggal_register": pick_pair(pairs, ["tanggal register", "tgl register"]),
        "tanggal_putus": pick_pair(pairs, ["tanggal putus", "tgl putus"]),
        "tanggal_upload": pick_pair(pairs, ["tanggal upload", "tgl upload"]),
        "para_pihak_raw": pick_pair(pairs, ["para pihak", "pihak"]),
        "ringkasan_raw": pick_pair(pairs, ["amar", "ringkasan", "catatan amar"]) or text_all[:1200],
        "views": pick_pair(pairs, ["views", "dilihat"]),
        "downloads": pick_pair(pairs, ["downloads", "diunduh"]),
    }


def normalize_label(label: str) -> str:
    label = (label or "").lower()
    label = re.sub(r"[^a-z0-9 ]", " ", label)
    label = re.sub(r"\s+", " ", label).strip()
    return label


def pick_pair(pairs: dict[str, str], aliases: list[str]) -> str | None:
    aliases = [normalize_label(alias) for alias in aliases]
    for key, value in pairs.items():
        if key in aliases or any(alias in key for alias in aliases):
            return value
    return None


def parse_year(value: str | float | int | None) -> int | None:
    if value is None or pd.isna(value):
        return None
    match = re.search(r"(20\d{2}|19\d{2})", str(value))
    return int(match.group(1)) if match else None


def validate_kdrt(text: str, kategori: str | None = None) -> str:
    normalized = normalize_text_for_hash(f"{kategori or ''} {text or ''}")
    strong_hit = any(normalize_text_for_hash(indicator) in normalized for indicator in STRONG_KDRT_INDICATORS)
    weak_hit = any(normalize_text_for_hash(indicator) in normalized for indicator in KDRT_INDICATORS)

    category_is_kdrt = "kdrt" in (kategori or "").lower()
    if category_is_kdrt and strong_hit:
        return "kdrt_validated"
    if category_is_kdrt and weak_hit:
        return "kdrt_weak_signal"
    if category_is_kdrt:
        return "kdrt_weak_signal"
    if strong_hit:
        return "kdrt_validated"
    return "kdrt_uncertain"
