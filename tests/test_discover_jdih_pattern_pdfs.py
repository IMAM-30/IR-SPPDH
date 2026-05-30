from src.crawler.discover_jdih_pattern_pdfs import (
    DEFAULT_PATTERN_SPECS,
    bounded_number_range,
    build_pdf_urls,
    seed_rows_from_pattern,
)


def test_build_pdf_urls_uses_official_jdih_storage() -> None:
    spec = DEFAULT_PATTERN_SPECS[0]

    urls = build_pdf_urls(spec, 130)

    assert urls == [
        "https://jdih.mahkamahagung.go.id/storage/uploads/putusan/2025/"
        "2025PA3533130-Pdt.G-2025-PA.Prob.pdf"
    ]


def test_seed_rows_from_pattern_does_not_prevalidate_kdrt_category() -> None:
    spec = DEFAULT_PATTERN_SPECS[0]

    discovery, detail = seed_rows_from_pattern(spec, 130, build_pdf_urls(spec, 130)[0], "batch-test")

    assert discovery["kategori"] == "JDIH Official Decision PDF"
    assert discovery["status"] == "seeded_official_pdf_pattern"
    assert detail["fetch_status"] == "seeded_pdf_url"
    assert detail["nomor_putusan"] == "130/Pdt.G/2025/PA.Prob"


def test_pattern_names_are_unique() -> None:
    names = [spec.name for spec in DEFAULT_PATTERN_SPECS]

    assert len(names) == len(set(names))


def test_bounded_number_range_clamps_to_spec_limits() -> None:
    spec = DEFAULT_PATTERN_SPECS[0]

    assert list(bounded_number_range(spec, -10, 3)) == [1, 2, 3]
    assert list(bounded_number_range(spec, spec.number_end + 1, spec.number_end + 10)) == []
