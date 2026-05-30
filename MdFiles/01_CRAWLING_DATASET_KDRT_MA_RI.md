# 01 — Dokumentasi Crawling Dataset Putusan KDRT MA RI

## Status Dokumen

Dokumen ini menjadi pegangan tahap pertama project. Setelah tahap ini selesai, hasil dataset akan digunakan oleh dokumen kedua:

`02_SYSTEM_PROJECT_VSM_KDRT.md`

Tahap ini fokus pada pengumpulan, validasi, ekstraksi teks, deduplikasi, dan penyimpanan dataset putusan pengadilan kasus Kekerasan Dalam Rumah Tangga (KDRT) dari Direktori Putusan Mahkamah Agung Republik Indonesia.

---

## 1. Konteks Project

Judul project Tugas Akhir:

**Implementasi Algoritma Vector Space Model pada Sistem Pencarian Putusan pada Dokumen Hukum Kasus Kekerasan Dalam Rumah Tangga (KDRT) berdasarkan Hasil Putusan Pengadilan di Indonesia**

Tujuan tahap crawling adalah menghasilkan dataset dokumen putusan KDRT yang dapat digunakan untuk membangun sistem pencarian berbasis:

- TF-IDF
- Vector Space Model
- Cosine Similarity
- Evaluasi Precision dan Recall

Dataset harus berupa dokumen teks hukum yang dapat diproses oleh algoritma Information Retrieval klasik.

---

## 2. Sumber Dataset

Sumber utama:

**Direktori Putusan Mahkamah Agung Republik Indonesia**

Domain utama:

```text
https://putusan3.mahkamahagung.go.id
```

Target utama:

```text
https://putusan3.mahkamahagung.go.id/direktori/index/kategori/kdrt-1.html
```

Target berbasis tahun putus:

```text
https://putusan3.mahkamahagung.go.id/direktori/index/kategori/kdrt-1/tahunjenis/putus/tahun/{YEAR}.html
```

Contoh tahun jika project dijalankan pada 2026:

```text
2022, 2023, 2024, 2025, 2026
```

Catatan:

- Gunakan halaman kategori KDRT sebagai sumber utama.
- Gunakan filter tahun `putus` sebagai prioritas.
- Jika halaman `tahunjenis/putus` tidak stabil atau tidak lengkap, gunakan fallback `tahunjenis/upload`.
- Jangan menggunakan sumber tidak resmi sebagai dataset utama.
- Jangan melakukan crawling pada halaman yang membutuhkan login, bypass CAPTCHA, token tersembunyi yang tidak wajar, atau teknik penghindaran proteksi server.

---

## 3. Batasan Dataset yang Sudah Disetujui

Dataset yang dikumpulkan harus mengikuti batasan berikut:

1. **Rentang waktu**
   - Data diambil dari **5 tahun terakhir**.
   - Jika script dijalankan pada tahun 2026, maka target tahun adalah:
     - 2022
     - 2023
     - 2024
     - 2025
     - 2026
   - Tahun terbaru tetap boleh parsial karena data tahun berjalan belum tentu lengkap.

2. **Jenis perkara**
   - Hanya putusan terkait **Kekerasan Dalam Rumah Tangga (KDRT)**.
   - Prioritas utama adalah kategori resmi `KDRT` pada Direktori Putusan MA RI.

3. **Wilayah**
   - Putusan berasal dari pengadilan di Indonesia.
   - Dataset sebaiknya beragam dari berbagai pengadilan dan wilayah.

4. **Variasi data**
   - Jangan hanya mengambil data dari satu pengadilan atau satu wilayah.
   - Hindari dataset yang terlalu berat pada satu titik.
   - Tetap crawl sebanyak mungkin, tetapi simpan metadata distribusi agar nanti bisa dibuat subset seimbang jika diperlukan.

5. **Duplikasi**
   - Hindari duplikasi:
     - URL sama
     - file PDF sama
     - nomor putusan sama
     - teks isi putusan sangat mirip
   - Dokumen duplikat tidak harus langsung dihapus dari folder raw, tetapi harus ditandai pada metadata.

6. **Kesesuaian dengan algoritma**
   - Dokumen harus dapat diekstrak menjadi teks.
   - Dokumen harus cukup panjang untuk dipakai dalam TF-IDF dan Vector Space Model.
   - Dokumen hasil scan gambar yang tidak bisa diekstrak teksnya harus ditandai sebagai gagal ekstraksi, bukan dipaksakan masuk dataset utama.

7. **Tujuan crawling**
   - Crawling dilakukan untuk penelitian akademik dan pengembangan sistem Information Retrieval.
   - Sistem tidak bertujuan memberi nasihat hukum final atau menggantikan lembaga hukum.

---

## 4. Target Jumlah Dataset

Karena pengguna menggunakan MacBook Air M1 2020 dengan free space sekitar 50 GB, crawling boleh diusahakan semaksimal mungkin dengan batas keamanan storage.

Target utama:

```text
Crawl semua putusan KDRT yang tersedia dalam rentang 5 tahun terakhir.
```

Target praktis:

```text
Dataset mentah: sebanyak mungkin dari 5 tahun terakhir
Dataset bersih layak pakai: idealnya 3.000–7.000 dokumen atau lebih jika berhasil
```

Tidak perlu menetapkan batas kecil di awal. Namun script tetap harus memiliki sistem pengaman:

```text
min_free_space_gb: 8
max_project_storage_gb: 45
```

Jika storage tersisa kurang dari `8 GB`, proses harus berhenti aman dan menampilkan laporan.

---

## 5. Prinsip Crawling

Crawling harus profesional, bertahap, dan bisa dilanjutkan.

Wajib menggunakan:

- checkpoint
- resume
- deduplikasi
- retry terbatas
- delay antar request
- logging
- progress report
- penyimpanan metadata

Tidak boleh menggunakan:

- bypass CAPTCHA
- proxy rotation agresif
- teknik menyamar untuk menghindari rate limit
- request paralel berlebihan
- scraping yang membebani server

Rekomendasi konfigurasi default:

```yaml
request_delay_min_sec: 1.5
request_delay_max_sec: 5.0
download_delay_min_sec: 2.0
download_delay_max_sec: 6.0
max_concurrent_requests: 2
max_retries: 3
timeout_sec: 30
resume: true
```

Jika server melambat atau banyak error, turunkan concurrency menjadi `1` dan naikkan delay.

---

## 6. Strategi Crawling

### 6.1 Tahap Discovery Link

Tujuan:

- Mengambil daftar URL halaman putusan.
- Mengambil metadata awal dari listing.
- Menyimpan semua link yang ditemukan ke file manifest.

Input:

```text
https://putusan3.mahkamahagung.go.id/direktori/index/kategori/kdrt-1/tahunjenis/putus/tahun/{YEAR}.html
```

Output:

```text
data/interim/discovered_decisions.csv
```

Kolom minimal:

```text
source_listing_url
decision_url
judul
nomor_putusan
pengadilan
kategori
tanggal_register
tanggal_putus
tanggal_upload
tahun_target
crawl_batch
discovered_at
status
```

Aturan discovery:

1. Loop tahun target.
2. Buka halaman pertama kategori KDRT per tahun.
3. Parse semua link putusan.
4. Ikuti pagination sampai halaman habis.
5. Simpan progress per tahun dan per page.
6. Jika parsing gagal, simpan HTML ke folder debug.

Struktur halaman bisa berubah. Codex harus membuat parser fleksibel:

- ambil semua link yang mengandung `/direktori/putusan/`
- normalisasi URL relatif menjadi URL absolut
- hindari link duplikat
- parse metadata dari teks sekitar link jika tersedia

---

### 6.2 Tahap Fetch Detail Putusan

Tujuan:

- Membuka setiap halaman detail putusan.
- Mengambil metadata lebih lengkap.
- Mencari link download PDF atau dokumen terkait.

Output:

```text
data/interim/decision_details.csv
```

Kolom minimal:

```text
decision_url
pdf_url
judul
nomor_putusan
pengadilan
tingkat_pengadilan
klasifikasi
sub_klasifikasi
tanggal_register
tanggal_putus
tanggal_upload
para_pihak_raw
ringkasan_raw
views
downloads
html_path
fetch_status
fetch_error
fetched_at
```

Aturan:

- Simpan salinan HTML detail ke folder:
  ```text
  data/raw/html_detail/
  ```
- Jika link PDF tidak ditemukan, status:
  ```text
  missing_pdf_url
  ```
- Jangan buang data langsung. Tetap simpan metadata agar bisa dianalisis.

---

### 6.3 Tahap Download PDF

Tujuan:

- Mengunduh file PDF dari setiap `pdf_url`.
- Menyimpan file secara rapi.
- Menghitung hash file untuk deduplikasi.

Output folder:

```text
data/raw/pdf/
```

Format nama file:

```text
{year}_{court_slug}_{decision_id}.pdf
```

Contoh:

```text
2024_pn_medan_zaef123abc.pdf
```

Output metadata:

```text
data/interim/downloaded_files.csv
```

Kolom minimal:

```text
decision_url
pdf_url
local_pdf_path
file_size_bytes
sha256_pdf
download_status
download_error
downloaded_at
```

Aturan:

- Jangan download ulang file yang sudah ada dan hash valid.
- Jika file rusak atau bukan PDF, tandai:
  ```text
  invalid_pdf
  ```
- Jika server gagal, retry maksimal 3 kali.
- Jika masih gagal, simpan status error dan lanjut ke dokumen berikutnya.

---

### 6.4 Tahap Ekstraksi Teks PDF

Tujuan:

- Mengubah PDF menjadi teks.
- Menyimpan hasil ekstraksi.
- Menandai dokumen yang bisa dipakai oleh VSM.

Library utama yang disarankan:

- PyMuPDF / `fitz`
- pdfplumber sebagai fallback

OCR tidak wajib untuk tahap pertama karena berat. Jika PDF berupa scan gambar dan teks tidak bisa diekstrak, tandai sebagai:

```text
ocr_needed
```

Output folder:

```text
data/raw/text/
```

Output metadata:

```text
data/interim/extracted_texts.csv
```

Kolom minimal:

```text
decision_url
local_pdf_path
local_text_path
extract_method
extract_status
char_count
word_count
page_count
is_text_extractable
extracted_at
```

Kriteria dokumen layak pakai:

```text
char_count >= 1000
word_count >= 150
extract_status == "success"
is_text_extractable == true
```

Jika dokumen terlalu pendek:

```text
too_short
```

Jika ekstraksi gagal:

```text
extract_failed
```

---

## 7. Filtering KDRT

Karena sumber utama sudah kategori KDRT, dokumen dari kategori tersebut dianggap kandidat valid. Namun tetap lakukan validasi tambahan.

Kata/frasa indikator KDRT:

```text
kdrt
kekerasan dalam rumah tangga
penghapusan kekerasan dalam rumah tangga
UU Nomor 23 Tahun 2004
UU No. 23 Tahun 2004
PKDRT
lingkup rumah tangga
suami
istri
anak
korban
terdakwa
penelantaran rumah tangga
kekerasan fisik
kekerasan psikis
kekerasan seksual
```

Status validasi:

```text
kdrt_validated
kdrt_weak_signal
kdrt_uncertain
```

Aturan sederhana:

- Jika dokumen berasal dari kategori KDRT dan minimal 1 indikator kuat muncul, beri status `kdrt_validated`.
- Jika dokumen berasal dari kategori KDRT tetapi indikator teks lemah, beri status `kdrt_weak_signal`.
- Jika kategori tidak jelas dan indikator tidak ada, beri status `kdrt_uncertain`.

Dataset utama untuk sistem VSM menggunakan:

```text
kdrt_validation_status in ["kdrt_validated", "kdrt_weak_signal"]
is_usable_for_vsm == true
is_duplicate == false
```

---

## 8. Deduplikasi

Deduplikasi dilakukan bertahap.

### 8.1 Deduplikasi URL

Jika `decision_url` sama, hanya simpan satu.

### 8.2 Deduplikasi PDF

Jika `sha256_pdf` sama, tandai duplikat.

### 8.3 Deduplikasi Nomor Putusan

Gunakan kombinasi:

```text
nomor_putusan + pengadilan + tanggal_putus
```

Jika sama, tandai sebagai kandidat duplikat.

### 8.4 Deduplikasi Teks

Gunakan hash teks normalisasi:

```text
sha256_text_normalized
```

Normalisasi sebelum hash:

- lowercase
- hapus whitespace berlebih
- hapus nomor halaman
- hapus karakter non-teks yang jelas tidak bermakna

Jika hash sama, tandai duplikat.

### 8.5 Similar Duplicate Opsional

Untuk duplikat sangat mirip, gunakan SimHash atau MinHash. Ini opsional.

Jika similarity teks di atas `0.98`, tandai:

```text
near_duplicate
```

Jangan hapus otomatis. Simpan status agar bisa diputuskan nanti.

---

## 9. Menjaga Keragaman Dataset

Karena tujuan project adalah sistem pencarian putusan KDRT yang general, dataset jangan terlalu berat di satu pengadilan saja.

Namun karena instruksi project adalah crawling semaksimal mungkin, strategi terbaik adalah:

1. Simpan semua dokumen valid ke dataset full.
2. Buat statistik distribusi.
3. Buat subset seimbang sebagai opsi tambahan.

Output utama:

```text
data/processed/putusan_kdrt_5tahun_full.csv
```

Output tambahan:

```text
data/processed/putusan_kdrt_5tahun_balanced.csv
```

Dataset full:

- Dipakai untuk sistem pencarian utama.
- Berisi semua dokumen valid, tidak duplikat, dan bisa diekstrak teks.

Dataset balanced:

- Dipakai untuk analisis tambahan atau evaluasi.
- Mengurangi dominasi pengadilan/wilayah tertentu.

Statistik yang wajib dibuat:

```text
reports/dataset_distribution_by_year.csv
reports/dataset_distribution_by_court.csv
reports/dataset_distribution_by_year_and_court.csv
reports/crawl_summary.md
```

---

## 10. Cleaning Teks untuk Dataset

Tahap crawling hanya melakukan cleaning dasar. Preprocessing penuh untuk TF-IDF dilakukan pada tahap sistem.

Cleaning dasar:

- hapus whitespace berlebih
- hapus karakter kontrol
- normalisasi newline
- hapus header/footer berulang jika mudah dikenali
- simpan teks asli tetap tersedia

Kolom yang harus disimpan:

```text
text_raw
text_clean_basic
```

Jangan langsung melakukan stemming pada tahap crawling. Stemming dilakukan pada tahap indexing sistem agar eksperimen preprocessing lebih mudah dikontrol.

---

## 11. Struktur Folder yang Harus Dibuat Codex

Codex harus membuat struktur project seperti berikut:

```text
kdrt-vsm-ir/
├── README.md
├── requirements.txt
├── config/
│   └── crawl_config.yaml
├── data/
│   ├── raw/
│   │   ├── html_listing/
│   │   ├── html_detail/
│   │   ├── pdf/
│   │   └── text/
│   ├── interim/
│   │   ├── discovered_decisions.csv
│   │   ├── decision_details.csv
│   │   ├── downloaded_files.csv
│   │   └── extracted_texts.csv
│   └── processed/
│       ├── putusan_kdrt_5tahun_full.csv
│       └── putusan_kdrt_5tahun_balanced.csv
├── logs/
├── reports/
│   ├── crawl_summary.md
│   ├── dataset_distribution_by_year.csv
│   ├── dataset_distribution_by_court.csv
│   └── dataset_distribution_by_year_and_court.csv
└── src/
    ├── crawler/
    │   ├── __init__.py
    │   ├── discover_links.py
    │   ├── fetch_details.py
    │   ├── download_pdfs.py
    │   ├── extract_texts.py
    │   ├── build_dataset.py
    │   ├── make_balanced_subset.py
    │   └── utils.py
    └── common/
        ├── __init__.py
        ├── config.py
        ├── logging_utils.py
        └── storage_guard.py
```

---

## 12. Konfigurasi Crawling

Buat file:

```text
config/crawl_config.yaml
```

Isi minimal:

```yaml
project_name: "kdrt-vsm-ir"
base_url: "https://putusan3.mahkamahagung.go.id"

category: "kdrt-1"
category_name: "KDRT"

year_mode: "last_5_years"
start_year: null
end_year: null
prefer_year_type: "putus"
fallback_year_type: "upload"

crawl_mode: "maximum"
max_documents: null

request:
  timeout_sec: 30
  max_retries: 3
  delay_min_sec: 1.5
  delay_max_sec: 5.0
  download_delay_min_sec: 2.0
  download_delay_max_sec: 6.0
  max_concurrent_requests: 2
  user_agent: "AcademicResearch-KDRT-IR-VSM/1.0"

storage:
  min_free_space_gb: 8
  max_project_storage_gb: 45

paths:
  data_dir: "data"
  raw_dir: "data/raw"
  interim_dir: "data/interim"
  processed_dir: "data/processed"
  logs_dir: "logs"
  reports_dir: "reports"

quality:
  min_char_count: 1000
  min_word_count: 150

deduplication:
  enable_url_dedup: true
  enable_pdf_hash_dedup: true
  enable_text_hash_dedup: true
  enable_near_duplicate_check: false
  near_duplicate_threshold: 0.98

balanced_subset:
  enabled: true
  max_per_court: null
  max_per_year_court: null
```

Jika `start_year` dan `end_year` bernilai `null`, script harus otomatis menghitung:

```text
end_year = tahun saat script berjalan
start_year = end_year - 4
```

---

## 13. Dataset Final yang Wajib Dihasilkan

File utama:

```text
data/processed/putusan_kdrt_5tahun_full.csv
```

Kolom wajib:

```text
doc_id
decision_url
pdf_url
judul
nomor_putusan
pengadilan
tingkat_pengadilan
klasifikasi
sub_klasifikasi
tanggal_register
tanggal_putus
tanggal_upload
tahun_putus
tahun_upload
para_pihak_raw
ringkasan_raw
local_pdf_path
local_text_path
text_raw
text_clean_basic
char_count
word_count
page_count
sha256_pdf
sha256_text_normalized
kdrt_validation_status
is_duplicate
duplicate_reason
duplicate_group_id
is_usable_for_vsm
crawl_batch
created_at
updated_at
```

File tambahan:

```text
data/processed/putusan_kdrt_5tahun_balanced.csv
```

Kolom sama seperti dataset full.

---

## 14. Perintah yang Harus Bisa Dijalankan

Codex harus membuat script agar tahap crawling bisa dijalankan seperti ini:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Discovery:

```bash
python -m src.crawler.discover_links --config config/crawl_config.yaml
```

Fetch detail:

```bash
python -m src.crawler.fetch_details --config config/crawl_config.yaml --resume
```

Download PDF:

```bash
python -m src.crawler.download_pdfs --config config/crawl_config.yaml --resume
```

Extract text:

```bash
python -m src.crawler.extract_texts --config config/crawl_config.yaml --resume
```

Build dataset final:

```bash
python -m src.crawler.build_dataset --config config/crawl_config.yaml
```

Buat subset seimbang:

```bash
python -m src.crawler.make_balanced_subset --config config/crawl_config.yaml
```

Jalankan semua tahap secara berurutan:

```bash
python -m src.crawler.run_all --config config/crawl_config.yaml
```

Catatan:

- `run_all.py` boleh dibuat sebagai orchestrator.
- Setiap tahap harus bisa dijalankan ulang tanpa mengulang dari nol.
- Setiap tahap harus menulis log ke folder `logs/`.

---

## 15. Requirements Python

Buat `requirements.txt` minimal:

```text
requests
beautifulsoup4
lxml
pandas
numpy
tqdm
pyyaml
python-slugify
pymupdf
pdfplumber
scikit-learn
joblib
```

Opsional:

```text
pyarrow
rich
```

Jangan gunakan dependency berat tanpa alasan jelas.

---

## 16. Laporan Crawling

Setelah crawling selesai, Codex harus menghasilkan:

```text
reports/crawl_summary.md
```

Isi minimal:

```text
# Crawl Summary

## Target
- Kategori: KDRT
- Tahun: {start_year}–{end_year}
- Sumber: Direktori Putusan MA RI

## Hasil
- Total link ditemukan:
- Total halaman detail berhasil dibuka:
- Total PDF berhasil diunduh:
- Total PDF gagal diunduh:
- Total teks berhasil diekstrak:
- Total dokumen layak VSM:
- Total duplikat:
- Total dokumen final full:
- Total dokumen final balanced:

## Distribusi
- Distribusi per tahun
- Distribusi per pengadilan
- Pengadilan paling dominan
- Tahun paling dominan

## Masalah
- Daftar error umum
- Jumlah dokumen gagal ekstrak
- Jumlah dokumen tanpa PDF
- Jumlah dokumen terlalu pendek

## Rekomendasi
- Apakah dataset sudah cukup untuk sistem VSM?
- Apakah perlu crawling tambahan?
- Apakah perlu menurunkan scope?
```

---

## 17. Quality Gate Sebelum Lanjut ke MD 2

Tahap crawling dianggap selesai jika:

1. File berikut tersedia:
   ```text
   data/processed/putusan_kdrt_5tahun_full.csv
   ```

2. Dataset memiliki minimal:
   ```text
   1000 dokumen layak VSM
   ```

3. Idealnya dataset memiliki:
   ```text
   3000 dokumen atau lebih
   ```

4. Kolom wajib tersedia:
   ```text
   doc_id
   judul
   nomor_putusan
   pengadilan
   tahun_putus
   text_clean_basic
   is_usable_for_vsm
   ```

5. Deduplikasi sudah dilakukan.

6. Laporan berikut tersedia:
   ```text
   reports/crawl_summary.md
   reports/dataset_distribution_by_year.csv
   reports/dataset_distribution_by_court.csv
   ```

7. Dataset tidak hanya terkonsentrasi di satu pengadilan.

Jika dataset kurang dari 1000 dokumen layak, lakukan:

- perluas ke `tahunjenis/upload`
- tambahkan keyword search:
  - `kekerasan dalam rumah tangga`
  - `UU PKDRT`
  - `penghapusan kekerasan dalam rumah tangga`
- evaluasi ulang link yang gagal download
- aktifkan fallback ekstraksi PDF kedua

---

## 18. Output yang Dibutuhkan oleh MD 2

MD 2 akan menggunakan file berikut:

```text
data/processed/putusan_kdrt_5tahun_full.csv
```

Dan jika tersedia:

```text
data/processed/putusan_kdrt_5tahun_balanced.csv
```

Kolom utama yang akan dipakai sistem:

```text
doc_id
judul
nomor_putusan
pengadilan
tanggal_putus
tahun_putus
decision_url
pdf_url
text_clean_basic
ringkasan_raw
```

MD 2 tidak boleh dimulai sebelum dataset final dari MD 1 tersedia.

---

## 19. Instruksi Utama untuk Codex

Bangun tahap crawling dengan prinsip berikut:

1. Mulai dari kategori resmi KDRT.
2. Ambil data 5 tahun terakhir.
3. Crawl semaksimal mungkin dalam batas storage dan etika crawling.
4. Jangan hardcode jumlah halaman.
5. Jangan hardcode jumlah dokumen.
6. Buat sistem resume.
7. Buat sistem logging.
8. Buat deduplikasi.
9. Simpan semua metadata penting.
10. Ekstrak PDF menjadi teks.
11. Hasilkan dataset final CSV yang siap dipakai untuk TF-IDF dan Vector Space Model.
12. Jangan melakukan bypass proteksi situs.
13. Jangan membuang data gagal tanpa mencatat alasan gagalnya.
14. Pastikan output MD 1 bisa langsung dipakai oleh MD 2.

---

## 20. Catatan Penting

Dataset hasil crawling adalah data hukum publik, tetapi tetap harus diperlakukan dengan hati-hati.

Sistem tidak boleh:

- mengekspos identitas pihak secara tidak perlu pada UI publik
- menyimpulkan seseorang pasti bersalah
- memberi prediksi hukum final
- menggantikan peran pengacara, polisi, pengadilan, atau lembaga bantuan hukum

Tahap ini hanya bertujuan menghasilkan korpus dokumen putusan untuk kebutuhan Information Retrieval.
