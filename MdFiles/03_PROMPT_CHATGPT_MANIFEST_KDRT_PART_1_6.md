# PROMPT FILLER PART 1 - MELENGKAPI 139 KE 500

Gunakan bagian ini hanya untuk memperbaiki kondisi saat ini:
- Part 1 sudah punya 139 kandidat parsial di `csv-final`.
- Target Part 1 final tetap 500 kandidat.
- Kekurangan saat ini: 361 kandidat baru.
- Jangan lanjut Part 2 sebelum Part 1 final 500 lolos audit FRIDAY.

File exclude yang harus di-upload ke ChatGPT Pro sebelum menjalankan prompt filler:
- `csv-final/manifest_kdrt_part1_current_139_exclude.csv`

Cara pakai filler:
1. Upload `manifest_kdrt_part1_current_139_exclude.csv` ke ChatGPT Pro.
2. Copy bagian `PROMPT GLOBAL WAJIB`.
3. Copy satu `FILLER BLOCK` yang sedang dikerjakan.
4. Setelah hasil filler disimpan, audit dulu di FRIDAY.
5. Untuk filler berikutnya, upload juga hasil filler sebelumnya sebagai tambahan exclude.

Aturan khusus filler:
- Output hanya kandidat baru yang belum ada di file exclude.
- Jangan mengulang berdasarkan `nomor_putusan + pengadilan`, `source_url`, `direct_download_url`, atau `local_pdf_filename`.
- `source_url` wajib terisi dan wajib menuju halaman detail putusan resmi atau halaman resmi pengadilan untuk satu putusan.
- Jangan output listing, halaman kategori, halaman pencarian, atau halaman daftar.
- Jangan gunakan placeholder seperti `XXX`, `N/A`, `unknown`, `contoh`, atau nomor putusan yang tampak rekaan.
- `direct_download_url` hanya diisi jika benar-benar URL PDF/download resmi yang spesifik.
- Jika URL mengandung `/zip/`, jangan tandai sebagai `direct_pdf`; gunakan `detail_page` atau `needs_manual_check` sesuai kondisi.
- Prioritaskan tahun 2022-2026 dan variasi pengadilan, jangan dominan PA Probolinggo atau PA Surakarta.
- Jika tidak mampu menemukan jumlah target tanpa mengarang, berikan kandidat valid yang ditemukan dan tulis `INSUFFICIENT_VALID_ROWS` pada ringkasan.

# FILLER BLOCK KHUSUS - PART 1 FINAL 434-500

Gunakan blok khusus ini untuk kondisi terbaru setelah audit:
- Kandidat Part 1 yang diterima audit: 433.
- Filler 340-439 berisi 100 row, tetapi 6 row overlap dengan manifest 50 awal dan harus diganti.
- Target akhir Part 1 tetap 500 kandidat.
- Kebutuhan sekarang: tepat 67 kandidat baru.

BATCH YANG DIMINTA: PART 1 FINAL FILLER 434-500.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
File output sementara yang harus dibuat: manifest_kdrt_part1_filler_434_500_revisi.csv.
Buat tepat 67 kandidat baru untuk melengkapi Part 1 sampai total 500.

[EXCLUDE / JANGAN DIULANG]
Wajib baca file terlampir:
- manifest_kdrt_part1_current_433_exclude.csv

Jangan ulang semua kandidat dalam file tersebut. Semua output harus kandidat baru.

Larangan tambahan:
- Jangan gunakan kandidat dari manifest 50 awal.
- Jangan ulang kandidat overlap yang sudah ditolak dari file `manifest_kdrt_part1_filler_340_439_overlap_manifest50.csv` jika file itu ikut dilampirkan.
- Jangan gunakan SIPP, e-court, halaman tracking perkara, halaman jadwal sidang, atau halaman informasi perkara yang tidak menyediakan putusan/PDF.
- Untuk batch final ini, `source_url` wajib berupa detail putusan MA/JDIH, idealnya `putusan3.mahkamahagung.go.id/direktori/putusan/...html`, atau URL resmi pengadilan yang langsung menuju PDF/putusan.
- Jangan output listing, halaman kategori, atau halaman pencarian.
- Jangan mengarang nomor putusan atau metadata.

[OUTPUT]
Berikan CSV saja dengan header wajib persis seperti `PROMPT GLOBAL WAJIB`, lalu ringkasan singkat jumlah kandidat per status.

# FILLER BLOCK - PART 1 FILL 140-239

BATCH YANG DIMINTA: PART 1 FILLER 140-239.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
File output sementara yang harus dibuat: manifest_kdrt_part1_filler_140_239.csv.
Buat tepat 100 kandidat baru untuk melengkapi Part 1.

[EXCLUDE / JANGAN DIULANG]
Wajib baca file terlampir:
- manifest_kdrt_part1_current_139_exclude.csv

Jangan ulang semua kandidat dalam file tersebut. Semua output harus kandidat baru.

[OUTPUT]
Berikan CSV saja dengan header wajib persis seperti `PROMPT GLOBAL WAJIB`, lalu ringkasan singkat jumlah kandidat per status.

# FILLER BLOCK - PART 1 FILL 240-339

BATCH YANG DIMINTA: PART 1 FILLER 240-339.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
File output sementara yang harus dibuat: manifest_kdrt_part1_filler_240_339.csv.
Buat tepat 100 kandidat baru untuk melengkapi Part 1.

[EXCLUDE / JANGAN DIULANG]
Wajib baca file terlampir:
- manifest_kdrt_part1_current_139_exclude.csv
- manifest_kdrt_part1_filler_140_239.csv

Jangan ulang semua kandidat dalam file tersebut. Semua output harus kandidat baru.

[OUTPUT]
Berikan CSV saja dengan header wajib persis seperti `PROMPT GLOBAL WAJIB`, lalu ringkasan singkat jumlah kandidat per status.

# FILLER BLOCK - PART 1 FILL 340-439

BATCH YANG DIMINTA: PART 1 FILLER 340-439.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
File output sementara yang harus dibuat: manifest_kdrt_part1_filler_340_439.csv.
Buat tepat 100 kandidat baru untuk melengkapi Part 1.

[EXCLUDE / JANGAN DIULANG]
Wajib baca file terlampir:
- manifest_kdrt_part1_current_139_exclude.csv
- manifest_kdrt_part1_filler_140_239.csv
- manifest_kdrt_part1_filler_240_339.csv

Jangan ulang semua kandidat dalam file tersebut. Semua output harus kandidat baru.

[OUTPUT]
Berikan CSV saja dengan header wajib persis seperti `PROMPT GLOBAL WAJIB`, lalu ringkasan singkat jumlah kandidat per status.

# FILLER BLOCK - PART 1 FILL 440-500

BATCH YANG DIMINTA: PART 1 FILLER 440-500.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
File output sementara yang harus dibuat: manifest_kdrt_part1_filler_440_500.csv.
Buat tepat 61 kandidat baru untuk melengkapi Part 1 sampai total 500.

[EXCLUDE / JANGAN DIULANG]
Wajib baca file terlampir:
- manifest_kdrt_part1_current_139_exclude.csv
- manifest_kdrt_part1_filler_140_239.csv
- manifest_kdrt_part1_filler_240_339.csv
- manifest_kdrt_part1_filler_340_439.csv

Jangan ulang semua kandidat dalam file tersebut. Semua output harus kandidat baru.

[OUTPUT]
Berikan CSV saja dengan header wajib persis seperti `PROMPT GLOBAL WAJIB`, lalu ringkasan singkat jumlah kandidat per status.

# CARA PAKAI

Setiap kali meminta batch ke ChatGPT Pro, copy dua bagian:
1. Copy bagian `PROMPT GLOBAL WAJIB`.
2. Copy satu `BATCH BLOCK` yang sedang dikerjakan.

Jangan minta semua batch sekaligus. Satu respons GPT = satu batch 100 kandidat. Setelah hasil CSV disimpan, audit dulu di FRIDAY, lalu lanjut batch berikutnya.

# PROMPT GLOBAL WAJIB

Saya sedang membuat dataset putusan KDRT Mahkamah Agung RI untuk proyek Information Retrieval.

Konteks proyek:
- Target final dataset: 3000 records putusan KDRT.
- Dataset saat ini: 1185 full records, 899 usable VSM, 417 balanced.
- Data harus dari sumber resmi saja.
- Rentang tahun target: 2022, 2023, 2024, 2025, 2026.
- Fokus kasus: KDRT / UU PKDRT / Pasal 44, 45, 46, 49 UU No. 23 Tahun 2004.
- Target manifest dibuat dalam 6 part.
- Setiap part final berisi 500 kandidat.
- Setiap part dibuat bertahap dalam 5 batch x 100 kandidat.
- Satu respons hanya boleh menghasilkan satu batch 100 kandidat.

Aturan sumber:
- Gunakan hanya sumber resmi:
  - putusan3.mahkamahagung.go.id
  - jdih.mahkamahagung.go.id
  - domain pengadilan resmi Indonesia.
- Jangan gunakan cookie, token, CAPTCHA bypass, scraping bypass, mirror, blog, repository bebas, media sosial, atau sumber tidak resmi.
- Jangan mengarang metadata.
- Jika tanggal tidak jelas dari sumber resmi, kosongkan.

Aturan kandidat:
- Setiap baris final wajib berupa putusan individual.
- Jangan output listing_page sebagai baris final.
- Listing hanya boleh dipakai untuk menemukan detail putusan individual.
- source_url wajib halaman detail putusan resmi atau halaman resmi pengadilan yang mengarah ke satu putusan.
- direct_download_url diisi hanya jika URL PDF/download resmi jelas tersedia.
- Jika PDF hanya bisa diunduh manual dari browser resmi, direct_download_url boleh kosong, tetapi source_url wajib detail putusan individual.
- Hindari duplikat berdasarkan nomor_putusan + pengadilan, source_url, direct_download_url, dan local_pdf_filename.
- Prioritaskan pengadilan non-dominan dan jangan terlalu fokus PA Probolinggo atau PA Surakarta.
- Jika tidak mampu menemukan 100 kandidat valid, jangan isi baris palsu. Berikan kandidat valid yang ditemukan dan tulis INSUFFICIENT_VALID_ROWS pada ringkasan.

status_link hanya boleh:
- direct_pdf
- detail_page
- blocked
- needs_manual_check

Output wajib:
- Berikan CSV saja, lalu ringkasan singkat jumlah kandidat per status.
- Jangan gunakan markdown table.
- Jangan beri narasi panjang.
- Header CSV wajib persis:

local_pdf_filename,source_url,direct_download_url,nomor_putusan,pengadilan,tingkat_pengadilan,klasifikasi,sub_klasifikasi,tanggal_putus,tanggal_upload,tahun_target,status_link,catatan

# BATCH BLOCK - PART 1 BATCH 001-100

BATCH YANG DIMINTA: PART 1 BATCH 001-100.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
Buat 100 kandidat baru untuk range 001-100.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, dan seluruh hasil batch lama jika ingin mulai ulang dari awal tanpa mengulang kandidat lama.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 1 BATCH 101-200

BATCH YANG DIMINTA: PART 1 BATCH 101-200.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
Buat 100 kandidat baru untuk range 101-200.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, PART 1 BATCH 001-100 yang sudah lolos audit, dan seluruh hasil batch lama yang ingin dihindari.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 1 BATCH 201-300

BATCH YANG DIMINTA: PART 1 BATCH 201-300.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
Buat 100 kandidat baru untuk range 201-300.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, PART 1 BATCH 001-100, dan PART 1 BATCH 101-200 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 1 BATCH 301-400

BATCH YANG DIMINTA: PART 1 BATCH 301-400.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
Buat 100 kandidat baru untuk range 301-400.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, dan seluruh PART 1 BATCH 001-300 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 1 BATCH 401-500

BATCH YANG DIMINTA: PART 1 BATCH 401-500.
Final file tujuan nanti: manifest_kdrt_part1_001_500_final.csv.
Buat 100 kandidat baru untuk range 401-500.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, dan seluruh PART 1 BATCH 001-400 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 2 BATCH 501-600

BATCH YANG DIMINTA: PART 2 BATCH 501-600.
Final file tujuan nanti: manifest_kdrt_part2_501_1000_final.csv.
Buat 100 kandidat baru untuk range 501-600.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1 final, dan seluruh kandidat lama yang ingin dihindari.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 2 BATCH 601-700

BATCH YANG DIMINTA: PART 2 BATCH 601-700.
Final file tujuan nanti: manifest_kdrt_part2_501_1000_final.csv.
Buat 100 kandidat baru untuk range 601-700.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1 final, dan PART 2 BATCH 501-600 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 2 BATCH 701-800

BATCH YANG DIMINTA: PART 2 BATCH 701-800.
Final file tujuan nanti: manifest_kdrt_part2_501_1000_final.csv.
Buat 100 kandidat baru untuk range 701-800.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1 final, dan seluruh PART 2 BATCH 501-700 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 2 BATCH 801-900

BATCH YANG DIMINTA: PART 2 BATCH 801-900.
Final file tujuan nanti: manifest_kdrt_part2_501_1000_final.csv.
Buat 100 kandidat baru untuk range 801-900.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1 final, dan seluruh PART 2 BATCH 501-800 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 2 BATCH 901-1000

BATCH YANG DIMINTA: PART 2 BATCH 901-1000.
Final file tujuan nanti: manifest_kdrt_part2_501_1000_final.csv.
Buat 100 kandidat baru untuk range 901-1000.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1 final, dan seluruh PART 2 BATCH 501-900 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 3 BATCH 1001-1100

BATCH YANG DIMINTA: PART 3 BATCH 1001-1100.
Final file tujuan nanti: manifest_kdrt_part3_1001_1500_final.csv.
Buat 100 kandidat baru untuk range 1001-1100.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1 final, seluruh PART 2 final, dan seluruh kandidat lama yang ingin dihindari.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 3 BATCH 1101-1200

BATCH YANG DIMINTA: PART 3 BATCH 1101-1200.
Final file tujuan nanti: manifest_kdrt_part3_1001_1500_final.csv.
Buat 100 kandidat baru untuk range 1101-1200.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-2 final, dan PART 3 BATCH 1001-1100 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 3 BATCH 1201-1300

BATCH YANG DIMINTA: PART 3 BATCH 1201-1300.
Final file tujuan nanti: manifest_kdrt_part3_1001_1500_final.csv.
Buat 100 kandidat baru untuk range 1201-1300.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-2 final, dan seluruh PART 3 BATCH 1001-1200 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 3 BATCH 1301-1400

BATCH YANG DIMINTA: PART 3 BATCH 1301-1400.
Final file tujuan nanti: manifest_kdrt_part3_1001_1500_final.csv.
Buat 100 kandidat baru untuk range 1301-1400.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-2 final, dan seluruh PART 3 BATCH 1001-1300 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 3 BATCH 1401-1500

BATCH YANG DIMINTA: PART 3 BATCH 1401-1500.
Final file tujuan nanti: manifest_kdrt_part3_1001_1500_final.csv.
Buat 100 kandidat baru untuk range 1401-1500.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-2 final, dan seluruh PART 3 BATCH 1001-1400 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 4 BATCH 1501-1600

BATCH YANG DIMINTA: PART 4 BATCH 1501-1600.
Final file tujuan nanti: manifest_kdrt_part4_1501_2000_final.csv.
Buat 100 kandidat baru untuk range 1501-1600.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-3 final, dan seluruh kandidat lama yang ingin dihindari.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 4 BATCH 1601-1700

BATCH YANG DIMINTA: PART 4 BATCH 1601-1700.
Final file tujuan nanti: manifest_kdrt_part4_1501_2000_final.csv.
Buat 100 kandidat baru untuk range 1601-1700.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-3 final, dan PART 4 BATCH 1501-1600 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 4 BATCH 1701-1800

BATCH YANG DIMINTA: PART 4 BATCH 1701-1800.
Final file tujuan nanti: manifest_kdrt_part4_1501_2000_final.csv.
Buat 100 kandidat baru untuk range 1701-1800.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-3 final, dan seluruh PART 4 BATCH 1501-1700 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 4 BATCH 1801-1900

BATCH YANG DIMINTA: PART 4 BATCH 1801-1900.
Final file tujuan nanti: manifest_kdrt_part4_1501_2000_final.csv.
Buat 100 kandidat baru untuk range 1801-1900.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-3 final, dan seluruh PART 4 BATCH 1501-1800 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 4 BATCH 1901-2000

BATCH YANG DIMINTA: PART 4 BATCH 1901-2000.
Final file tujuan nanti: manifest_kdrt_part4_1501_2000_final.csv.
Buat 100 kandidat baru untuk range 1901-2000.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-3 final, dan seluruh PART 4 BATCH 1501-1900 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 5 BATCH 2001-2100

BATCH YANG DIMINTA: PART 5 BATCH 2001-2100.
Final file tujuan nanti: manifest_kdrt_part5_2001_2500_final.csv.
Buat 100 kandidat baru untuk range 2001-2100.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-4 final, dan seluruh kandidat lama yang ingin dihindari.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 5 BATCH 2101-2200

BATCH YANG DIMINTA: PART 5 BATCH 2101-2200.
Final file tujuan nanti: manifest_kdrt_part5_2001_2500_final.csv.
Buat 100 kandidat baru untuk range 2101-2200.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-4 final, dan PART 5 BATCH 2001-2100 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 5 BATCH 2201-2300

BATCH YANG DIMINTA: PART 5 BATCH 2201-2300.
Final file tujuan nanti: manifest_kdrt_part5_2001_2500_final.csv.
Buat 100 kandidat baru untuk range 2201-2300.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-4 final, dan seluruh PART 5 BATCH 2001-2200 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 5 BATCH 2301-2400

BATCH YANG DIMINTA: PART 5 BATCH 2301-2400.
Final file tujuan nanti: manifest_kdrt_part5_2001_2500_final.csv.
Buat 100 kandidat baru untuk range 2301-2400.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-4 final, dan seluruh PART 5 BATCH 2001-2300 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 5 BATCH 2401-2500

BATCH YANG DIMINTA: PART 5 BATCH 2401-2500.
Final file tujuan nanti: manifest_kdrt_part5_2001_2500_final.csv.
Buat 100 kandidat baru untuk range 2401-2500.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-4 final, dan seluruh PART 5 BATCH 2001-2400 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 6 BATCH 2501-2600

BATCH YANG DIMINTA: PART 6 BATCH 2501-2600.
Final file tujuan nanti: manifest_kdrt_part6_2501_3000_final.csv.
Buat 100 kandidat baru untuk range 2501-2600.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-5 final, dan seluruh kandidat lama yang ingin dihindari.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 6 BATCH 2601-2700

BATCH YANG DIMINTA: PART 6 BATCH 2601-2700.
Final file tujuan nanti: manifest_kdrt_part6_2501_3000_final.csv.
Buat 100 kandidat baru untuk range 2601-2700.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-5 final, dan PART 6 BATCH 2501-2600 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 6 BATCH 2701-2800

BATCH YANG DIMINTA: PART 6 BATCH 2701-2800.
Final file tujuan nanti: manifest_kdrt_part6_2501_3000_final.csv.
Buat 100 kandidat baru untuk range 2701-2800.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-5 final, dan seluruh PART 6 BATCH 2501-2700 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 6 BATCH 2801-2900

BATCH YANG DIMINTA: PART 6 BATCH 2801-2900.
Final file tujuan nanti: manifest_kdrt_part6_2501_3000_final.csv.
Buat 100 kandidat baru untuk range 2801-2900.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-5 final, dan seluruh PART 6 BATCH 2501-2800 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.

# BATCH BLOCK - PART 6 BATCH 2901-3000

BATCH YANG DIMINTA: PART 6 BATCH 2901-3000.
Final file tujuan nanti: manifest_kdrt_part6_2501_3000_final.csv.
Buat 100 kandidat baru untuk range 2901-3000.

[EXCLUDE / JANGAN DIULANG]
Tempel dataset existing, manifest 50 awal, seluruh PART 1-5 final, dan seluruh PART 6 BATCH 2501-2900 yang sudah lolos audit.

[LINK AWAL OPSIONAL]
Tempel link resmi awal jika ada.
