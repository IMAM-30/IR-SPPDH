from pathlib import Path

from src.crawler import integrate_manual_dataset as manual


def queue_row(**overrides) -> dict:
    row = {
        "queue_no": "1",
        "priority": "3",
        "manual_status": "",
        "manual_file_target": (
            "manual_sources/part1_manual_download/manual_downloads/"
            "putusan_7_pid_sus_2024_pt_bdg_pt_bandung_2024.pdf"
        ),
        "source_url": "https://putusan3.mahkamahagung.go.id/direktori/putusan/test.html",
        "direct_download_url": "",
        "local_pdf_filename": "putusan_7_pid_sus_2024_pt_bdg_pt_bandung_2024.pdf",
        "nomor_putusan": "7/PID/SUS/2024/PT BDG",
        "pengadilan": "PT BANDUNG",
        "tingkat_pengadilan": "Banding",
        "klasifikasi": "Pidana Khusus",
        "sub_klasifikasi": "KDRT",
        "tanggal_putus": "",
        "tanggal_upload": "",
        "tahun_target": "2024",
        "status_link": "needs_manual_check",
        "catatan": "manual candidate",
        "downloaded_pdf_path": "",
        "manual_notes": "",
        "original_row": "115",
    }
    row.update(overrides)
    return row


def test_manual_pdf_matching_normalizes_ma_timestamp_and_slug_variants() -> None:
    rows = [queue_row()]
    pdfs = [Path("Data Manual/IR DATA 1/putusan_7_pid.sus_2024_pt_bdg_20260525215307.pdf")]

    result = manual.match_manual_pdfs(pdfs, rows)

    assert len(result.matches) == 1
    assert result.matches[0].queue_row["queue_no"] == "1"
    assert result.unmatched == []
    assert result.ambiguous == []


def test_mark_imported_rows_sets_status_path_and_note() -> None:
    row = queue_row()
    match = manual.ManualMatch(
        source_path=Path("Data Manual/IR DATA 1/putusan_7_pid.sus_2024_pt_bdg_20260525215307.pdf"),
        target_path=Path(row["manual_file_target"]),
        queue_row=row,
        match_key="putusan_7_pid_sus_2024_pt_bdg",
        sha256_pdf="abc123",
    )

    updated = manual.mark_imported_rows([row], [match], imported_at="2026-05-30T00:00:00Z")

    assert updated[0]["manual_status"] == "downloaded"
    assert updated[0]["downloaded_pdf_path"] == row["manual_file_target"]
    assert "imported_from=Data Manual/IR DATA 1/putusan_7_pid.sus_2024_pt_bdg_20260525215307.pdf" in updated[0][
        "manual_notes"
    ]
    assert "sha256_pdf=abc123" in updated[0]["manual_notes"]


def test_mark_imported_rows_is_idempotent_for_existing_source_and_hash() -> None:
    existing_note = (
        "imported_from=Data Manual/IR DATA 1/putusan_7_pid.sus_2024_pt_bdg_20260525215307.pdf; "
        "imported_at=2026-05-30T00:00:00Z; sha256_pdf=abc123"
    )
    row = queue_row(manual_notes=existing_note)
    match = manual.ManualMatch(
        source_path=Path("Data Manual/IR DATA 1/putusan_7_pid.sus_2024_pt_bdg_20260525215307.pdf"),
        target_path=Path(row["manual_file_target"]),
        queue_row=row,
        match_key="putusan_7_pid_sus_2024_pt_bdg",
        sha256_pdf="abc123",
    )

    updated = manual.mark_imported_rows([row], [match], imported_at="2026-05-31T00:00:00Z")

    assert updated[0]["manual_notes"] == existing_note


def test_sync_team_split_rows_copies_download_status_from_master_queue() -> None:
    master = queue_row(downloaded_pdf_path="manual_downloads/doc.pdf", manual_status="downloaded", manual_notes="done")
    split = {
        "assigned_to": "Ara",
        "team_queue_no": "1",
        **queue_row(queue_no="1", manual_status="", downloaded_pdf_path="", manual_notes=""),
    }

    updated = manual.sync_team_split_rows([split], {"1": master})

    assert updated[0]["manual_status"] == "downloaded"
    assert updated[0]["downloaded_pdf_path"] == "manual_downloads/doc.pdf"
    assert updated[0]["manual_notes"] == "done"
