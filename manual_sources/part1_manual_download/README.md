# Part 1 Manual Download Package

Gunakan folder ini untuk download manual PDF kandidat KDRT Part 1.

## File yang dipakai

- `download_queue_427.csv` = daftar kerja utama untuk download manual.
- `team_splits/` = 4 file CSV pembagian kerja untuk Dinda, Ara, Sukma, dan Ahmad.
- `manual_downloads/` = tempat simpan PDF hasil download manual.

## Ringkasan

- Total kandidat bersih: 427
- direct_pdf: 1
- detail_page: 37
- needs_manual_check: 84
- blocked: 305

## Cara kerja manual

1. Buka `download_queue_427.csv`.
2. Kerjakan berdasarkan `priority` dari 1 ke 4.
3. Buka `source_url` atau `direct_download_url` sesuai `manual_instruction`.
4. Simpan PDF ke path pada kolom `manual_file_target`.
5. Isi `manual_status` dengan `downloaded`, `blocked`, `no_pdf`, atau `skip`.
6. Isi `downloaded_pdf_path` jika PDF berhasil disimpan.

## Catatan penting

- Jangan pakai sumber SIPP/e-court/blog/mirror.
- Kalau halaman tetap challenge/403, tandai `blocked`; jangan dipaksa.
- Workflow GPT Part 2-6 dihentikan. Fokus berikutnya adalah memakai kandidat bersih yang sudah ada dan audit pipeline VSM.
