from pathlib import Path

from src.web import app


class FakeEngine:
    def search_candidates(self, query, context_options=None, limit=30):
        return [
            {
                "rank": index + 1,
                "score": 0.9 - (index * 0.01),
                "doc_id": f"doc-{index}",
                "nomor_putusan": nomor,
                "pengadilan": court,
                "tahun_putus": 2024,
                "decision_url": f"https://example.test/{index}",
                "local_pdf_path": f"doc-{index}.pdf",
            }
            for index, (nomor, court) in enumerate(
                [
                    ("1/Pid.Sus/2024/PN Tst", "PN TEST"),
                    ("2/Pdt.G/2024/PA Tst", "PA TEST"),
                    ("3/Pid.Sus/2024/PT Tst", "PT TEST"),
                    ("4/Pdt.G/2024/PA Tst", "PA TEST"),
                    ("5/Pid.Sus/2024/PN Tst", "PN TEST"),
                    ("6/Pid.Sus/2024/PN Tst", "PN TEST"),
                    ("7/Pid.Sus/2024/PN Tst", "PN TEST"),
                ]
            )
        ][:limit]


class FakeSummaryProvider:
    def intro_for(self, result):
        return f"Pengantar untuk {result['doc_id']}"


def test_classify_result_adds_transparent_case_labels() -> None:
    pidana = app.classify_result({"nomor_putusan": "12/Pid.Sus/2024/PN Tst", "pengadilan": "PN TEST"})
    perdata = app.classify_result({"nomor_putusan": "12/Pdt.G/2024/PA Tst", "pengadilan": "PA TEST"})
    ma = app.classify_result({"nomor_putusan": "12 K/Pid.Sus/2024", "pengadilan": "MAHKAMAH AGUNG"})

    assert pidana["case_type"] == "pidana"
    assert pidana["case_label"] == "Pidana / Pid.Sus"
    assert perdata["case_type"] == "perdata_agama"
    assert perdata["case_label"] == "Perdata Agama / Pdt.G"
    assert ma["court_level"] == "Mahkamah Agung"


def test_build_case_intro_extracts_theme_and_outcome_signal() -> None:
    result = {"case_label": "Pidana / Pid.Sus", "pengadilan": "PN TEST"}
    intro = app.build_case_intro(
        result,
        "Korban menerangkan Terdakwa melakukan kekerasan fisik dalam lingkup rumah tangga "
        "dengan cara memukul dan menendang korban di rumah. "
        "Majelis hakim menyatakan Terdakwa terbukti secara sah dan menjatuhkan pidana penjara selama enam bulan.",
    )

    assert "kekerasan fisik" in intro
    assert "memukul dan menendang korban" in intro
    assert "menjatuhkan pidana" in intro


def test_build_case_intro_combines_context_and_specific_civil_outcome() -> None:
    result = {"case_label": "Perdata Agama / Pdt.G", "pengadilan": "PA TEST"}
    intro = app.build_case_intro(
        result,
        "Bahwa sejak pertengahan tahun 2021 rumah tangga Penggugat dan Tergugat mulai tidak harmonis, "
        "sering terjadi perselisihan dan pertengkaran terus menerus, serta Tergugat sudah tidak menafkahi "
        "Penggugat dan anak. M E N G A D I L I 1. Mengabulkan gugatan Penggugat; "
        "2. Menjatuhkan talak satu ba'in sughra Tergugat kepada Penggugat; "
        "3. Menghukum Tergugat membayar nafkah anak setiap bulan.",
    )

    assert "perselisihan dan pertengkaran terus menerus" in intro
    assert "tidak menafkahi" in intro
    assert "Menjatuhkan talak" in intro
    assert "nafkah anak" in intro


def test_build_case_intro_uses_natural_theme_label() -> None:
    result = {"case_label": "Perdata Agama / Pdt.G", "pengadilan": "PA TEST"}
    intro = app.build_case_intro(
        result,
        "Setelah menikah Penggugat dan Tergugat telah dikaruniai satu orang anak. "
        "Rumah tangga mulai tidak harmonis dan sering terjadi perselisihan hingga pisah rumah. "
        "M E N G A D I L I 1. Mengabulkan gugatan Penggugat; "
        "2. Menjatuhkan talak satu ba'in sughra Tergugat kepada Penggugat.",
    )

    assert "perkara konteks" not in intro
    assert "Konteks: Setelah menikah" in intro


def test_build_case_intro_skips_source_disclaimer_noise() -> None:
    result = {"case_label": "Pidana / Pid.Sus", "pengadilan": "PN TEST"}
    intro = app.build_case_intro(
        result,
        "Dalam hal Anda menemukan inakurasi informasi, hubungi Kepaniteraan Mahkamah Agung RI "
        "melalui Email kepaniteraan@mahkamahagung.go.id. Direktori Putusan Mahkamah Agung Republik Indonesia "
        "putusan.mahkamahagung.go.id fisik kepada saksi; "
        "Suami saksi telah melakukan kekerasan dalam rumah tangga secara psikis lebih dari lima kali. "
        "Atas kejadian tersebut saksi mengalami tekanan psikis dan merasa tidak nyaman. "
        "M E N G A D I L I 1. Menyatakan Terdakwa terbukti secara sah melakukan kekerasan psikis; "
        "2. Menjatuhkan pidana penjara selama empat bulan.",
    )

    assert "kepaniteraan@mahkamahagung.go.id" not in intro
    assert "Direktori Putusan" not in intro
    assert "Isu utama: kekerasan psikis atau ancaman" in intro
    assert "tekanan psikis" in intro


def test_build_case_intro_stays_scannable() -> None:
    result = {"case_label": "Perdata Agama / Pdt.G", "pengadilan": "PA TEST"}
    intro = app.build_case_intro(
        result,
        "Yang menjadi alasan gugatan cerai Penggugat adalah karena antara Penggugat dan Tergugat "
        "terjadi perselisihan dan pertengkaran sejak awal tahun 2022 yang disebabkan Tergugat tidak "
        "memberi nafkah lahir terhadap Penggugat, sering marah dan berkata kasar, sering keluar rumah "
        "dan meninggalkan Penggugat tanpa kabar, serta keluarga sudah berusaha mendamaikan tetapi tidak berhasil. "
        "M E N G A D I L I 1. Mengabulkan gugatan Penggugat secara verstek; "
        "2. Menjatuhkan talak satu ba'in sughra Tergugat kepada Penggugat; "
        "3. Menghukum Tergugat membayar nafkah anak setiap bulan sampai anak dewasa; "
        "4. Membebankan biaya perkara kepada Penggugat.",
    )

    assert "Konteks:" in intro
    assert "Putusan:" in intro
    assert not intro.startswith("Putusan Perdata Agama")
    assert len(intro) <= 520


def test_result_card_hides_local_pdf_path_from_ui() -> None:
    html = Path("src/web/static/index.html").read_text(encoding="utf-8")

    assert "Buka sumber resmi" in html
    assert "item.local_pdf_path" not in html


def test_build_search_response_filters_after_candidate_pool_and_caps_to_five() -> None:
    response = app.build_search_response(
        {
            "query": "Saya dipukul suami",
            "context_options": {"jenis_kekerasan": "fisik"},
            "case_filter": "pidana",
        },
        engine=FakeEngine(),
        summary_provider=FakeSummaryProvider(),
        candidate_limit=7,
    )

    assert response["returned_count"] == 5
    assert response["case_filter"] == "pidana"
    assert {result["case_type"] for result in response["results"]} == {"pidana"}
    assert response["results"][0]["case_intro"] == "Pengantar untuk doc-0"


def test_build_search_response_reports_empty_filtered_state() -> None:
    response = app.build_search_response(
        {
            "query": "Saya dipukul suami",
            "case_filter": "mahkamah_agung",
        },
        engine=FakeEngine(),
        summary_provider=FakeSummaryProvider(),
        candidate_limit=3,
    )

    assert response["returned_count"] == 0
    assert response["message"] == "Tidak ada hasil untuk filter ini."
