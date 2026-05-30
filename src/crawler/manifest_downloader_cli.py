from __future__ import annotations

import argparse
import shutil
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from src.common.config import ensure_directories, load_config
from src.common.logging_utils import setup_logging
from src.common.storage_guard import guard_from_config
from src.crawler.utils import (
    clean_text_space,
    is_probably_pdf,
    make_session,
    now_iso,
    read_csv,
    request_with_retries,
    response_has_access_challenge,
    sha256_file,
    sleep_between,
    slugify,
    stable_id,
    write_csv,
)


MANIFEST_COLUMNS = [
    "local_pdf_filename",
    "source_url",
    "direct_download_url",
    "nomor_putusan",
    "pengadilan",
    "tingkat_pengadilan",
    "klasifikasi",
    "sub_klasifikasi",
    "tanggal_putus",
    "tanggal_upload",
    "tahun_target",
    "status_link",
    "catatan",
]

REPORT_COLUMNS = MANIFEST_COLUMNS + [
    "manifest_index",
    "resolved_pdf_url",
    "action",
    "reason",
    "http_status",
    "content_type",
    "file_size_bytes",
    "sha256_pdf",
    "local_pdf_path",
    "existing_match_type",
    "existing_match_value",
    "checked_at",
]

SUCCESS_COLUMNS = [
    "decision_url",
    "pdf_url",
    "local_pdf_path",
    "file_size_bytes",
    "sha256_pdf",
    "nomor_putusan",
    "pengadilan",
    "tingkat_pengadilan",
    "klasifikasi",
    "sub_klasifikasi",
    "tanggal_putus",
    "tanggal_upload",
    "tahun_target",
    "downloaded_at",
]

SUPPORTED_STATUSES = {"direct_pdf", "detail_page", "needs_manual_check", "blocked", ""}
OFFICIAL_DOMAIN_SUFFIX = "mahkamahagung.go.id"
DEFAULT_OUTPUT_ROOT = "manual_sources/testing_awal_manifest_50"
UNPUBLISHED_MARKERS = [
    "putusan ini tidak dipublikasikan",
    "melindungi privasi",
    "menghubungi ppid pengadilan",
]
SUCCESS_ACTIONS = {"downloaded", "already_downloaded"}
DUPLICATE_ACTIONS = {"duplicate_skipped"}


@dataclass(frozen=True)
class ExistingIndex:
    urls: set[str]
    case_keys: dict[str, str]
    pdf_hashes: set[str]


def safe_value(value) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def emit_progress(message: str) -> None:
    print(message, flush=True)


def short_progress_text(value: object, max_length: int = 96) -> str:
    text = clean_text_space(safe_value(value))
    if len(text) <= max_length:
        return text
    return f"{text[: max_length - 3]}..."


def row_progress_label(row: dict) -> str:
    nomor = safe_value(row.get("nomor_putusan"))
    court = safe_value(row.get("pengadilan"))
    filename = safe_value(row.get("local_pdf_filename"))
    if nomor and court:
        return short_progress_text(f"{nomor} | {court}")
    return short_progress_text(filename or "baris tanpa nomor putusan")


def progress_totals(report_rows: list[dict]) -> dict[str, int]:
    success = sum(1 for row in report_rows if row.get("action") in SUCCESS_ACTIONS)
    duplicates = sum(1 for row in report_rows if row.get("action") in DUPLICATE_ACTIONS)
    held = len(report_rows) - success - duplicates
    return {"success": success, "duplicates": duplicates, "held": held}


def normalize_url_for_key(url: str) -> str:
    value = safe_value(url)
    if not value:
        return ""
    parsed = urlparse(value)
    if not parsed.scheme or not parsed.netloc:
        return value.rstrip("/")
    return parsed._replace(fragment="").geturl().rstrip("/")


def official_url(url: str, allowed_domain_suffix: str = OFFICIAL_DOMAIN_SUFFIX) -> bool:
    parsed = urlparse(safe_value(url))
    host = (parsed.hostname or "").lower()
    suffix = allowed_domain_suffix.lower().lstrip(".")
    return parsed.scheme in {"http", "https"} and (host == suffix or host.endswith(f".{suffix}"))


def case_key(nomor_putusan: str, pengadilan: str) -> str:
    nomor = clean_text_space(safe_value(nomor_putusan)).lower()
    court = clean_text_space(safe_value(pengadilan)).lower()
    if not nomor or not court:
        return ""
    return f"{nomor}|{court}"


def safe_pdf_filename(row: dict, index: int) -> str:
    filename = Path(safe_value(row.get("local_pdf_filename"))).name
    if not filename:
        court = slugify(safe_value(row.get("pengadilan")), fallback="unknown-court")
        number = slugify(safe_value(row.get("nomor_putusan")), fallback=f"manifest-{index}")
        filename = f"{number}_{court}.pdf"
    if not filename.lower().endswith(".pdf"):
        filename = f"{Path(filename).stem}.pdf"
    return filename


def load_manifest(manifest_path: str | Path, limit: int | None = None) -> pd.DataFrame:
    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"Manifest CSV tidak ditemukan: {path}")
    df = pd.read_csv(path)
    missing = [column for column in MANIFEST_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Manifest CSV kurang kolom: {', '.join(missing)}")
    df = df[MANIFEST_COLUMNS].copy()
    if limit is not None:
        df = df.head(limit)
    return df


def add_urls_from_frame(index: ExistingIndex, df: pd.DataFrame, source_label: str) -> ExistingIndex:
    urls = set(index.urls)
    case_keys = dict(index.case_keys)
    pdf_hashes = set(index.pdf_hashes)

    for column in ["decision_url", "pdf_url", "source_url", "direct_download_url"]:
        if column not in df.columns:
            continue
        for value in df[column].dropna().astype(str):
            normalized = normalize_url_for_key(value)
            if normalized:
                urls.add(normalized)

    if "sha256_pdf" in df.columns:
        for value in df["sha256_pdf"].dropna().astype(str):
            digest = value.strip()
            if digest:
                pdf_hashes.add(digest)

    if {"nomor_putusan", "pengadilan"}.issubset(df.columns):
        for row in df[["nomor_putusan", "pengadilan"]].to_dict("records"):
            key = case_key(row.get("nomor_putusan"), row.get("pengadilan"))
            if key:
                case_keys.setdefault(key, source_label)

    return ExistingIndex(urls=urls, case_keys=case_keys, pdf_hashes=pdf_hashes)


def project_root_from_config_path(config_path: str | Path) -> Path:
    path = Path(config_path).resolve()
    if path.parent.name == "config":
        return path.parent.parent
    return path.parent


def load_existing_index(config: dict, project_root: str | Path = ".") -> ExistingIndex:
    paths = config["paths"]
    index = ExistingIndex(urls=set(), case_keys={}, pdf_hashes=set())
    candidates = [
        Path(paths["processed_dir"]) / "putusan_kdrt_5tahun_full.csv",
        Path(paths["interim_dir"]) / "discovered_decisions.csv",
        Path(paths["interim_dir"]) / "decision_details.csv",
        Path(paths["interim_dir"]) / "downloaded_files.csv",
    ]

    config_dir = Path(project_root) / "config"
    candidates.extend(sorted(config_dir.glob("*valid_seeds.csv")))
    candidates.extend(sorted(config_dir.glob("*extra_seeds.csv")))
    candidates.append(config_dir / "jdih_smoke_seeds.csv")

    for csv_path in candidates:
        if not csv_path.exists() or csv_path.stat().st_size == 0:
            continue
        try:
            index = add_urls_from_frame(index, pd.read_csv(csv_path), str(csv_path))
        except Exception:
            continue
    return index


def extract_pdf_link_from_detail_html(html: str, page_url: str) -> str | None:
    soup = BeautifulSoup(html or "", "lxml")
    candidates: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = safe_value(anchor.get("href"))
        text = clean_text_space(anchor.get_text(" ", strip=True))
        combined = f"{href} {text}".lower()
        if not href or ".zip" in combined:
            continue
        if (
            ".pdf" in combined
            or "downloadpdf" in combined
            or ("download_file" in combined and "/pdf" in combined)
        ):
            candidates.append(urljoin(page_url, href))

    for candidate in candidates:
        lower = candidate.lower()
        if lower.endswith(".pdf") or "/pdf" in lower or "downloadpdf" in lower:
            return candidate
    return candidates[0] if candidates else None


def detail_is_unpublished(html: str) -> bool:
    text = clean_text_space(BeautifulSoup(html or "", "lxml").get_text(" ", strip=True)).lower()
    return any(marker in text for marker in UNPUBLISHED_MARKERS)


def response_content_type(response: requests.Response) -> str:
    return response.headers.get("content-type", "").split(";")[0].strip().lower()


def response_status(response: requests.Response | None) -> str:
    if response is None:
        return ""
    return str(response.status_code)


def find_existing_match(row: dict, pdf_url: str | None, index: ExistingIndex) -> tuple[str, str]:
    url_values = [
        safe_value(row.get("source_url")),
        safe_value(row.get("direct_download_url")),
        safe_value(pdf_url),
    ]
    for value in url_values:
        normalized = normalize_url_for_key(value)
        if normalized and normalized in index.urls:
            return "url", normalized

    key = case_key(row.get("nomor_putusan"), row.get("pengadilan"))
    if key and key in index.case_keys:
        return "nomor_putusan_pengadilan", index.case_keys[key]
    return "", ""


def fetch_detail_pdf_url(
    session: requests.Session,
    source_url: str,
    timeout: int,
    max_retries: int,
    logger,
) -> tuple[str | None, dict]:
    try:
        response = request_with_retries(
            session=session,
            url=source_url,
            timeout=timeout,
            max_retries=max_retries,
            logger=logger,
        )
    except Exception as exc:  # noqa: BLE001 - keep per-row result instead of stopping batch
        return None, {
            "action": "failed",
            "reason": f"detail fetch failed: {exc}",
            "http_status": "",
            "content_type": "",
        }

    content_type = response_content_type(response)
    if response_has_access_challenge(response):
        return None, {
            "action": "blocked",
            "reason": "access challenge/403 from official detail page",
            "http_status": response_status(response),
            "content_type": content_type,
        }
    if response.status_code != 200:
        return None, {
            "action": "failed",
            "reason": f"detail page returned HTTP {response.status_code}",
            "http_status": response_status(response),
            "content_type": content_type,
        }

    html = response.text
    if detail_is_unpublished(html):
        return None, {
            "action": "unpublished",
            "reason": "official detail page says decision is not published",
            "http_status": response_status(response),
            "content_type": content_type,
        }

    pdf_url = extract_pdf_link_from_detail_html(html, source_url)
    if not pdf_url:
        return None, {
            "action": "no_pdf_link",
            "reason": "detail page has no downloadable PDF link",
            "http_status": response_status(response),
            "content_type": content_type,
        }
    logger.info("PDF link ditemukan dari detail: %s", pdf_url)
    return pdf_url, {
        "action": "pdf_link_found",
        "reason": "PDF link found in official detail page",
        "http_status": response_status(response),
        "content_type": content_type,
    }


def download_pdf(
    session: requests.Session,
    url: str,
    output_path: Path,
    timeout: int,
    max_retries: int,
    logger,
    dry_run: bool = False,
) -> dict:
    if dry_run:
        return {
            "action": "dry_run_candidate",
            "reason": "dry-run: PDF URL resolved but not downloaded",
            "http_status": "",
            "content_type": "",
            "file_size_bytes": "",
            "sha256_pdf": "",
            "local_pdf_path": str(output_path),
        }

    temp_path = output_path.with_suffix(output_path.suffix + ".tmp")
    try:
        response = request_with_retries(
            session=session,
            url=url,
            timeout=timeout,
            max_retries=max_retries,
            logger=logger,
            stream=True,
        )
    except Exception as exc:  # noqa: BLE001 - keep per-row result instead of stopping batch
        return {
            "action": "failed",
            "reason": f"PDF download failed: {exc}",
            "http_status": "",
            "content_type": "",
            "file_size_bytes": "",
            "sha256_pdf": "",
            "local_pdf_path": "",
        }

    content_type = response_content_type(response)
    if response_has_access_challenge(response):
        return {
            "action": "blocked",
            "reason": "access challenge/403 from official PDF URL",
            "http_status": response_status(response),
            "content_type": content_type,
            "file_size_bytes": "",
            "sha256_pdf": "",
            "local_pdf_path": "",
        }
    if response.status_code != 200:
        return {
            "action": "failed",
            "reason": f"PDF URL returned HTTP {response.status_code}",
            "http_status": response_status(response),
            "content_type": content_type,
            "file_size_bytes": "",
            "sha256_pdf": "",
            "local_pdf_path": "",
        }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with temp_path.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1024 * 128):
            if chunk:
                handle.write(chunk)

    if not is_probably_pdf(temp_path):
        temp_path.unlink(missing_ok=True)
        return {
            "action": "invalid_pdf",
            "reason": "downloaded response is not a valid PDF",
            "http_status": response_status(response),
            "content_type": content_type,
            "file_size_bytes": "",
            "sha256_pdf": "",
            "local_pdf_path": "",
        }

    temp_path.replace(output_path)
    digest = sha256_file(output_path)
    logger.info("PDF tersimpan: %s", output_path)
    return {
        "action": "downloaded",
        "reason": "official PDF downloaded and validated",
        "http_status": response_status(response),
        "content_type": content_type,
        "file_size_bytes": output_path.stat().st_size,
        "sha256_pdf": digest,
        "local_pdf_path": str(output_path),
    }


def base_report_row(row: dict, index: int) -> dict:
    result = {column: row.get(column) for column in MANIFEST_COLUMNS}
    result.update(
        {
            "manifest_index": index,
            "resolved_pdf_url": "",
            "action": "",
            "reason": "",
            "http_status": "",
            "content_type": "",
            "file_size_bytes": "",
            "sha256_pdf": "",
            "local_pdf_path": "",
            "existing_match_type": "",
            "existing_match_value": "",
            "checked_at": now_iso(),
        }
    )
    return result


def process_row(
    row: dict,
    manifest_index: int,
    session: requests.Session,
    existing_index: ExistingIndex,
    output_root: Path,
    timeout: int,
    max_retries: int,
    dry_run: bool,
    logger,
    allowed_domain_suffix: str = OFFICIAL_DOMAIN_SUFFIX,
) -> dict:
    result = base_report_row(row, manifest_index)
    status_link = safe_value(row.get("status_link")).lower()
    source_url = safe_value(row.get("source_url"))
    direct_url = safe_value(row.get("direct_download_url"))

    if status_link not in SUPPORTED_STATUSES:
        result.update({"action": "unsupported_status", "reason": f"status_link tidak didukung: {status_link}"})
        return result

    for url_value, label in [(source_url, "source_url"), (direct_url, "direct_download_url")]:
        if url_value and not official_url(url_value, allowed_domain_suffix):
            result.update({"action": "rejected_non_official", "reason": f"{label} bukan domain resmi MA"})
            return result

    match_type, match_value = find_existing_match(row, direct_url, existing_index)
    if match_type:
        result.update(
            {
                "resolved_pdf_url": direct_url,
                "action": "duplicate_skipped",
                "reason": "candidate already exists in current project data",
                "existing_match_type": match_type,
                "existing_match_value": match_value,
            }
        )
        return result

    pdf_url = direct_url
    detail_meta = {"http_status": "", "content_type": ""}
    if not pdf_url and source_url:
        pdf_url, detail_meta = fetch_detail_pdf_url(session, source_url, timeout, max_retries, logger)
        if not pdf_url:
            result.update(detail_meta)
            return result
    elif not pdf_url:
        result.update({"action": "no_pdf_link", "reason": "manifest row has no source_url or direct_download_url"})
        return result

    if not official_url(pdf_url, allowed_domain_suffix):
        result.update(
            {
                "resolved_pdf_url": pdf_url,
                "action": "rejected_non_official",
                "reason": "resolved PDF URL bukan domain resmi MA",
            }
        )
        return result

    match_type, match_value = find_existing_match(row, pdf_url, existing_index)
    if match_type:
        result.update(
            {
                "resolved_pdf_url": pdf_url,
                "action": "duplicate_skipped",
                "reason": "candidate already exists in current project data",
                "existing_match_type": match_type,
                "existing_match_value": match_value,
            }
        )
        return result

    filename = safe_pdf_filename(row, manifest_index)
    output_path = output_root / "downloads" / filename
    if output_path.exists() and is_probably_pdf(output_path):
        digest = sha256_file(output_path)
        result.update(
            {
                "resolved_pdf_url": pdf_url,
                "action": "already_downloaded",
                "reason": "valid PDF already exists in output folder",
                "file_size_bytes": output_path.stat().st_size,
                "sha256_pdf": digest,
                "local_pdf_path": str(output_path),
            }
        )
        return result

    download_result = download_pdf(session, pdf_url, output_path, timeout, max_retries, logger, dry_run=dry_run)
    result.update({"resolved_pdf_url": pdf_url, **detail_meta, **download_result})

    digest = safe_value(download_result.get("sha256_pdf"))
    if digest and digest in existing_index.pdf_hashes:
        duplicate_path = output_root / "duplicates" / filename
        duplicate_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.exists():
            shutil.move(str(output_path), str(duplicate_path))
        result.update(
            {
                "action": "duplicate_skipped",
                "reason": "downloaded PDF hash already exists in current project data",
                "local_pdf_path": str(duplicate_path),
                "existing_match_type": "sha256_pdf",
                "existing_match_value": digest,
            }
        )
    return result


def write_outputs(output_root: Path, report_rows: list[dict]) -> dict[str, Path]:
    reports_dir = output_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    report_df = pd.DataFrame(report_rows, columns=REPORT_COLUMNS)
    report_path = reports_dir / "manifest_download_report.csv"
    write_csv(report_df, report_path, REPORT_COLUMNS)

    success_df = report_df[report_df["action"].isin(["downloaded", "already_downloaded"])].copy()
    success_rows = []
    for row in success_df.to_dict("records"):
        success_rows.append(
            {
                "decision_url": row.get("source_url"),
                "pdf_url": row.get("resolved_pdf_url"),
                "local_pdf_path": row.get("local_pdf_path"),
                "file_size_bytes": row.get("file_size_bytes"),
                "sha256_pdf": row.get("sha256_pdf"),
                "nomor_putusan": row.get("nomor_putusan"),
                "pengadilan": row.get("pengadilan"),
                "tingkat_pengadilan": row.get("tingkat_pengadilan"),
                "klasifikasi": row.get("klasifikasi"),
                "sub_klasifikasi": row.get("sub_klasifikasi"),
                "tanggal_putus": row.get("tanggal_putus"),
                "tanggal_upload": row.get("tanggal_upload"),
                "tahun_target": row.get("tahun_target"),
                "downloaded_at": row.get("checked_at"),
            }
        )
    success_path = output_root / "success_downloads.csv"
    write_csv(pd.DataFrame(success_rows, columns=SUCCESS_COLUMNS), success_path, SUCCESS_COLUMNS)

    held_path = output_root / "held_candidates.csv"
    held_df = report_df[~report_df["action"].isin(["downloaded", "already_downloaded", "duplicate_skipped"])].copy()
    write_csv(held_df, held_path, REPORT_COLUMNS)

    duplicate_path = output_root / "duplicate_candidates.csv"
    duplicate_df = report_df[report_df["action"] == "duplicate_skipped"].copy()
    write_csv(duplicate_df, duplicate_path, REPORT_COLUMNS)

    counts = report_df["action"].value_counts(dropna=False).to_dict()
    summary_path = reports_dir / "manifest_download_summary.md"
    summary_lines = [
        "# Manifest Download Summary",
        "",
        f"- Total rows checked: {len(report_df)}",
        f"- Downloaded/already available: {int(success_df.shape[0])}",
        f"- Duplicates skipped: {int(duplicate_df.shape[0])}",
        f"- Held/failed/manual review: {int(held_df.shape[0])}",
        "",
        "## Action Counts",
    ]
    for action, count in sorted(counts.items()):
        summary_lines.append(f"- `{action}`: {count}")
    summary_lines.extend(
        [
            "",
            "## Outputs",
            f"- Full report: `{report_path}`",
            f"- Success downloads: `{success_path}`",
            f"- Held candidates: `{held_path}`",
            f"- Duplicate candidates: `{duplicate_path}`",
            "",
            "## Rule",
            "- Only official MA URLs are accepted.",
            "- Rows without an available PDF link, unpublished decisions, blocked pages, invalid PDF responses, and duplicates are not ingested.",
        ]
    )
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    return {
        "report": report_path,
        "success": success_path,
        "held": held_path,
        "duplicates": duplicate_path,
        "summary": summary_path,
    }


def run(
    manifest_path: str | Path,
    output_root: str | Path = DEFAULT_OUTPUT_ROOT,
    config_path: str | Path = "config/crawl_config.yaml",
    limit: int | None = None,
    max_downloads: int | None = None,
    dry_run: bool = False,
    no_delay: bool = False,
    session: requests.Session | None = None,
) -> dict[str, Path]:
    config = load_config(str(config_path))
    ensure_directories(config)
    logger = setup_logging(config["paths"]["logs_dir"], "manifest_downloader_cli")
    guard = guard_from_config(config)
    request_cfg = config["request"]

    manifest_df = load_manifest(manifest_path, limit=limit)
    output_path = Path(output_root)
    output_path.mkdir(parents=True, exist_ok=True)
    (output_path / "downloads").mkdir(parents=True, exist_ok=True)
    (output_path / "duplicates").mkdir(parents=True, exist_ok=True)

    existing_index = load_existing_index(config, project_root_from_config_path(config_path))
    active_session = session or make_session(request_cfg["user_agent"])
    timeout = int(request_cfg["timeout_sec"])
    max_retries = int(request_cfg["max_retries"])

    report_rows: list[dict] = []
    downloaded_count = 0
    manifest_rows = manifest_df.to_dict("records")
    total_rows = len(manifest_rows)
    max_label = str(max_downloads) if max_downloads is not None else "tanpa batas"
    delay_label = "off" if no_delay else f"{request_cfg['download_delay_min_sec']}-{request_cfg['download_delay_max_sec']}s"
    mode_label = "dry-run" if dry_run else "download"
    interrupted = False

    emit_progress(
        f"Manifest downloader mulai: {total_rows} baris | mode={mode_label} | "
        f"max-downloads={max_label} | delay={delay_label}"
    )
    emit_progress(f"Output root: {output_path}")

    try:
        for manifest_index, row in enumerate(manifest_rows):
            row_no = manifest_index + 1
            label = row_progress_label(row)
            emit_progress(f"[{row_no}/{total_rows}] Cek: {label}")

            if max_downloads is not None and downloaded_count >= max_downloads:
                pending = base_report_row(row, manifest_index)
                pending.update({"action": "max_downloads_skipped", "reason": "max-downloads limit reached"})
                report_rows.append(pending)
                totals = progress_totals(report_rows)
                emit_progress(
                    f"[{row_no}/{total_rows}] max_downloads_skipped | "
                    f"sukses={totals['success']} duplicate={totals['duplicates']} held={totals['held']}"
                )
                continue

            guard.check()
            result = process_row(
                row=row,
                manifest_index=manifest_index,
                session=active_session,
                existing_index=existing_index,
                output_root=output_path,
                timeout=timeout,
                max_retries=max_retries,
                dry_run=dry_run,
                logger=logger,
            )
            report_rows.append(result)
            if result.get("action") in SUCCESS_ACTIONS:
                downloaded_count += 1
                if result.get("resolved_pdf_url"):
                    existing_index.urls.add(normalize_url_for_key(result["resolved_pdf_url"]))
                if result.get("sha256_pdf"):
                    existing_index.pdf_hashes.add(str(result["sha256_pdf"]))

            totals = progress_totals(report_rows)
            action = safe_value(result.get("action")) or "unknown"
            reason = short_progress_text(result.get("reason"), max_length=84)
            emit_progress(
                f"[{row_no}/{total_rows}] {action}: {reason} | "
                f"sukses={totals['success']} duplicate={totals['duplicates']} held={totals['held']}"
            )

            if not no_delay:
                emit_progress(f"[{row_no}/{total_rows}] Delay aman sebelum baris berikutnya...")
                sleep_between(float(request_cfg["download_delay_min_sec"]), float(request_cfg["download_delay_max_sec"]))
    except KeyboardInterrupt:
        interrupted = True
        emit_progress("\nDihentikan oleh user. Menulis report parsial dari baris yang sudah diproses...")

    outputs = write_outputs(output_path, report_rows)
    totals = progress_totals(report_rows)
    emit_progress(
        f"Selesai: checked={len(report_rows)}/{total_rows} | "
        f"sukses={totals['success']} duplicate={totals['duplicates']} held={totals['held']}"
    )
    emit_progress(f"Summary: {outputs['summary']}")
    emit_progress(f"Report: {outputs['report']}")
    if interrupted:
        logger.warning("Manifest downloader dihentikan user. Partial output=%s", outputs["summary"])
    else:
        logger.info("Manifest downloader selesai. Output=%s", outputs["summary"])
    return outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download PDF resmi dari manifest ChatGPT Pro KDRT, dengan skip otomatis untuk duplicate/blocked/no-PDF."
    )
    parser.add_argument("--manifest", default="manifest_kandidat_putusan_kdrt_ma_50.csv")
    parser.add_argument("--output-root", default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--config", default="config/crawl_config.yaml")
    parser.add_argument("--limit", type=int, default=None, help="Batas baris manifest untuk smoke test.")
    parser.add_argument("--max-downloads", type=int, default=None, help="Batas PDF sukses dalam satu run.")
    parser.add_argument("--dry-run", action="store_true", help="Resolve link dan dedupe, tapi jangan download PDF.")
    parser.add_argument("--no-delay", action="store_true", help="Matikan jeda antar request untuk test lokal.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    outputs = run(
        manifest_path=args.manifest,
        output_root=args.output_root,
        config_path=args.config,
        limit=args.limit,
        max_downloads=args.max_downloads,
        dry_run=args.dry_run,
        no_delay=args.no_delay,
    )


if __name__ == "__main__":
    main()
