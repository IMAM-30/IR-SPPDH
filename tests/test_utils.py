import requests

from src.crawler.utils import extract_pdf_url, parse_listing_items, response_has_access_challenge, validate_kdrt


def test_parse_listing_items_extracts_decision_links() -> None:
    html = """
    <html>
      <body>
        <div class="card">
          <a href="/direktori/putusan/abc123.html">Putusan Nomor 1/Pid.Sus/2024/PN Mdn</a>
          <span>Pengadilan Negeri Medan Tanggal Putus: 12 Januari 2024</span>
        </div>
      </body>
    </html>
    """

    rows = parse_listing_items(
        html=html,
        source_listing_url="https://putusan3.mahkamahagung.go.id/list.html",
        base_url="https://putusan3.mahkamahagung.go.id",
        tahun_target=2024,
        kategori="KDRT",
        crawl_batch="test",
    )

    assert len(rows) == 1
    assert rows[0]["decision_url"] == "https://putusan3.mahkamahagung.go.id/direktori/putusan/abc123.html"
    assert rows[0]["status"] == "discovered"


def test_extract_pdf_url_prefers_download_link() -> None:
    html = """
    <html>
      <body>
        <a href="/direktori/downloadpdf/abc123">Download PDF</a>
      </body>
    </html>
    """

    assert (
        extract_pdf_url(html, "https://putusan3.mahkamahagung.go.id")
        == "https://putusan3.mahkamahagung.go.id/direktori/downloadpdf/abc123"
    )


def test_validate_kdrt_from_strong_indicator() -> None:
    assert validate_kdrt("Terdakwa melakukan kekerasan dalam rumah tangga.", "KDRT") == "kdrt_validated"


def test_response_has_access_challenge_detects_cloudflare() -> None:
    response = requests.Response()
    response.status_code = 403
    response.headers["cf-mitigated"] = "challenge"
    response._content = b"<title>Just a moment...</title>"

    assert response_has_access_challenge(response) is True
