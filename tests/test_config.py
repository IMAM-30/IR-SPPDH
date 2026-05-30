from datetime import date

from src.common.config import DEFAULT_CONFIG, resolve_year_range
from src.crawler import discover_links


def test_resolve_year_range_last_5_years() -> None:
    config = DEFAULT_CONFIG.copy()
    config["start_year"] = None
    config["end_year"] = None

    assert resolve_year_range(config, today=date(2026, 5, 21)) == (2022, 2026)


def test_build_listing_url_uses_kdrt_year_filter() -> None:
    config = DEFAULT_CONFIG.copy()

    assert (
        discover_links.build_listing_url(config, 2024, "putus")
        == "https://putusan3.mahkamahagung.go.id/direktori/index/kategori/kdrt-1/tahunjenis/putus/tahun/2024.html"
    )
