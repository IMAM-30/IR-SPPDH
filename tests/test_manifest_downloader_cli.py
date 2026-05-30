from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests
import yaml

from src.crawler import manifest_downloader_cli as cli


def make_response(body: bytes | str, status: int = 200, content_type: str = "text/html") -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.headers["content-type"] = content_type
    response._content = body.encode("utf-8") if isinstance(body, str) else body
    return response


class FakeSession:
    def __init__(self, responses: dict[str, requests.Response]) -> None:
        self.responses = responses
        self.calls: list[str] = []

    def get(self, url: str, **kwargs) -> requests.Response:
        self.calls.append(url)
        response = self.responses.get(url)
        if response is None:
            raise requests.RequestException(f"unexpected URL: {url}")
        return response


def write_manifest(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=cli.MANIFEST_COLUMNS).to_csv(path, index=False)


def manifest_row(**overrides) -> dict:
    row = {
        "local_pdf_filename": "putusan_1_pid.sus_2024_pn_tst.pdf",
        "source_url": "https://putusan3.mahkamahagung.go.id/direktori/putusan/doc1.html",
        "direct_download_url": "",
        "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
        "pengadilan": "PN TEST",
        "tingkat_pengadilan": "Pertama",
        "klasifikasi": "Pidana Khusus",
        "sub_klasifikasi": "KDRT",
        "tanggal_putus": "2024-01-02",
        "tanggal_upload": "2024-01-03",
        "tahun_target": 2024,
        "status_link": "detail_page",
        "catatan": "candidate",
    }
    row.update(overrides)
    return row


def write_config(path: Path) -> None:
    config = {
        "base_url": "https://putusan3.mahkamahagung.go.id",
        "category": "kdrt-1",
        "request": {
            "timeout_sec": 1,
            "max_retries": 0,
            "download_delay_min_sec": 0,
            "download_delay_max_sec": 0,
            "max_concurrent_requests": 1,
            "user_agent": "test-agent",
        },
        "storage": {
            "min_free_space_gb": 1,
            "max_project_storage_gb": 999,
        },
        "paths": {
            "data_dir": str(path.parent / "data"),
            "raw_dir": str(path.parent / "data/raw"),
            "interim_dir": str(path.parent / "data/interim"),
            "processed_dir": str(path.parent / "data/processed"),
            "logs_dir": str(path.parent / "logs"),
            "reports_dir": str(path.parent / "reports"),
        },
    }
    path.write_text(yaml.safe_dump(config), encoding="utf-8")


def test_extract_pdf_link_from_detail_html_prefers_pdf_attachment() -> None:
    html = """
    <html><body>
      <aside>
        <a href="/direktori/download_file/abc/zip/putusan.zip">133/Pid.Sus/2024/PN_Pya.zip</a>
        <a href="/direktori/download_file/abc/pdf/putusan.pdf">133/Pid.Sus/2024/PN_Pya.pdf</a>
      </aside>
    </body></html>
    """

    assert cli.extract_pdf_link_from_detail_html(
        html,
        "https://putusan3.mahkamahagung.go.id/direktori/putusan/doc.html",
    ) == "https://putusan3.mahkamahagung.go.id/direktori/download_file/abc/pdf/putusan.pdf"


def test_run_downloads_available_official_pdf_from_detail_page(tmp_path: Path) -> None:
    config_path = tmp_path / "crawl_config.yaml"
    manifest_path = tmp_path / "manifest.csv"
    output_root = tmp_path / "manual_sources/testing_awal_manifest_50"
    write_config(config_path)
    write_manifest(manifest_path, [manifest_row()])

    pdf_url = "https://putusan3.mahkamahagung.go.id/direktori/download_file/abc/pdf/putusan.pdf"
    detail_html = f"""
    <html><body>
      <section>Lampiran</section>
      <a href="{pdf_url}">1/Pid.Sus/2024/PN_Tst.pdf</a>
    </body></html>
    """
    session = FakeSession(
        {
            "https://putusan3.mahkamahagung.go.id/direktori/putusan/doc1.html": make_response(detail_html),
            pdf_url: make_response(b"%PDF-1.4\n% test pdf", content_type="application/pdf"),
        }
    )

    outputs = cli.run(
        manifest_path=manifest_path,
        output_root=output_root,
        config_path=config_path,
        session=session,
        no_delay=True,
    )

    report = pd.read_csv(outputs["report"])
    success = pd.read_csv(outputs["success"])
    assert report.loc[0, "action"] == "downloaded"
    assert Path(report.loc[0, "local_pdf_path"]).exists()
    assert success.loc[0, "pdf_url"] == pdf_url


def test_run_skips_unpublished_and_no_pdf_detail_pages(tmp_path: Path) -> None:
    config_path = tmp_path / "crawl_config.yaml"
    manifest_path = tmp_path / "manifest.csv"
    output_root = tmp_path / "manual_sources/testing_awal_manifest_50"
    write_config(config_path)
    write_manifest(
        manifest_path,
        [
            manifest_row(source_url="https://putusan3.mahkamahagung.go.id/direktori/putusan/unpublished.html"),
            manifest_row(
                local_pdf_filename="putusan_2.pdf",
                source_url="https://putusan3.mahkamahagung.go.id/direktori/putusan/no_pdf.html",
                nomor_putusan="2/Pid.Sus/2024/PN Tst",
            ),
        ],
    )
    session = FakeSession(
        {
            "https://putusan3.mahkamahagung.go.id/direktori/putusan/unpublished.html": make_response(
                "Putusan ini tidak dipublikasikan untuk melindungi privasi."
            ),
            "https://putusan3.mahkamahagung.go.id/direktori/putusan/no_pdf.html": make_response(
                "<html><body><h3>Download PDF</h3><p>-</p></body></html>"
            ),
        }
    )

    outputs = cli.run(
        manifest_path=manifest_path,
        output_root=output_root,
        config_path=config_path,
        session=session,
        no_delay=True,
    )

    report = pd.read_csv(outputs["report"])
    assert report["action"].tolist() == ["unpublished", "no_pdf_link"]


def test_run_accepts_blocked_manifest_status_as_held_candidate(tmp_path: Path) -> None:
    config_path = tmp_path / "crawl_config.yaml"
    manifest_path = tmp_path / "manifest.csv"
    output_root = tmp_path / "manual_sources/testing_awal_manifest_50"
    write_config(config_path)
    write_manifest(manifest_path, [manifest_row(status_link="blocked")])

    session = FakeSession(
        {
            "https://putusan3.mahkamahagung.go.id/direktori/putusan/doc1.html": make_response(
                "<html><title>Just a moment...</title></html>",
                status=403,
            ),
        }
    )

    outputs = cli.run(
        manifest_path=manifest_path,
        output_root=output_root,
        config_path=config_path,
        session=session,
        no_delay=True,
    )

    report = pd.read_csv(outputs["report"])
    held = pd.read_csv(outputs["held"])
    assert report.loc[0, "action"] == "blocked"
    assert held.loc[0, "status_link"] == "blocked"


def test_run_skips_existing_case_without_network_download(tmp_path: Path) -> None:
    config_path = tmp_path / "crawl_config.yaml"
    manifest_path = tmp_path / "manifest.csv"
    output_root = tmp_path / "manual_sources/testing_awal_manifest_50"
    write_config(config_path)
    write_manifest(manifest_path, [manifest_row(direct_download_url="https://putusan3.mahkamahagung.go.id/a.pdf")])

    processed_dir = tmp_path / "data/processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "decision_url": "https://existing.test/doc",
                "pdf_url": "https://existing.test/doc.pdf",
                "nomor_putusan": "1/Pid.Sus/2024/PN Tst",
                "pengadilan": "PN TEST",
                "sha256_pdf": "existinghash",
            }
        ]
    ).to_csv(processed_dir / "putusan_kdrt_5tahun_full.csv", index=False)

    session = FakeSession({})
    outputs = cli.run(
        manifest_path=manifest_path,
        output_root=output_root,
        config_path=config_path,
        session=session,
        no_delay=True,
    )

    report = pd.read_csv(outputs["report"])
    assert report.loc[0, "action"] == "duplicate_skipped"
    assert session.calls == []
