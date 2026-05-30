# 02 — Dokumentasi Sistem Project VSM KDRT

## Status Dokumen

Dokumen ini adalah tahap kedua project dan harus dijalankan setelah tahap pertama selesai.

Tahap pertama:

```text
01_CRAWLING_DATASET_KDRT_MA_RI.md
```

Tahap pertama menghasilkan dataset:

```text
data/processed/putusan_kdrt_5tahun_full.csv
```

Tahap kedua membangun sistem pencarian dan antarmuka pengguna berbasis dataset tersebut.

---

## 1. Konteks Project

Judul project Tugas Akhir:

**Implementasi Algoritma Vector Space Model pada Sistem Pencarian Putusan pada Dokumen Hukum Kasus Kekerasan Dalam Rumah Tangga (KDRT) berdasarkan Hasil Putusan Pengadilan di Indonesia**

Sistem yang dibangun adalah aplikasi berbasis web sederhana yang membantu pengguna mencari dokumen putusan KDRT yang relevan berdasarkan:

1. cerita bebas pengguna;
2. pilihan pertanyaan terstruktur;
3. indikasi jenis KDRT;
4. pencocokan dokumen menggunakan TF-IDF, Vector Space Model, dan Cosine Similarity.

Sistem ini ditujukan untuk orang yang masih ragu apakah kejadian yang dialaminya berkaitan dengan KDRT, serta ingin melihat referensi putusan pengadilan yang memiliki pola kejadian serupa.

---

## 2. Hubungan dengan MD 1

MD 1 menghasilkan dataset.

MD 2 menggunakan dataset tersebut untuk:

1. membangun index TF-IDF;
2. membangun model Vector Space Model;
3. menyediakan fungsi pencarian berdasarkan query pengguna;
4. menampilkan dokumen putusan yang paling relevan;
5. menyediakan interface pengguna.

Input utama MD 2:

```text
data/processed/putusan_kdrt_5tahun_full.csv
```

Input tambahan jika tersedia:

```text
data/processed/putusan_kdrt_5tahun_balanced.csv
```

MD 2 tidak melakukan crawling ulang. Jika dataset belum ada, sistem harus menampilkan error jelas:

```text
Dataset belum tersedia. Jalankan tahap crawling terlebih dahulu sesuai 01_CRAWLING_DATASET_KDRT_MA_RI.md.
```

---

## 3. Tujuan Sistem

Tujuan sistem:

1. Menerima cerita atau pengalaman pengguna dalam bentuk teks bebas.
2. Menerima jawaban pilihan dari beberapa pertanyaan terstruktur.
3. Mengubah cerita dan jawaban menjadi query pencarian.
4. Memproses query menggunakan preprocessing teks.
5. Menghitung kemiripan query dengan dokumen putusan menggunakan TF-IDF dan Cosine Similarity.
6. Menampilkan dokumen putusan yang paling relevan.
7. Memberikan ringkasan indikasi jenis KDRT berdasarkan input pengguna.
8. Memberikan informasi edukatif tanpa menyatakan kepastian hukum.

---

## 4. Batasan Sistem

Sistem ini adalah sistem Information Retrieval, bukan sistem putusan hukum otomatis.

Sistem tidak boleh menyatakan:

```text
Kasus Anda pasti KDRT.
Pelaku pasti dihukum.
Putusan yang akan keluar pasti seperti ini.
Anda pasti menang.
Anda pasti harus melapor.
```

Sistem boleh menyatakan:

```text
Berdasarkan cerita dan pilihan yang diberikan, terdapat indikasi pola kekerasan fisik/psikis/seksual/penelantaran rumah tangga.
Dokumen berikut memiliki kemiripan teks dengan cerita pengguna.
Putusan serupa dapat dijadikan referensi awal, bukan kepastian hasil hukum.
```

Sistem harus selalu menampilkan disclaimer:

```text
Sistem ini bukan pengganti nasihat hukum profesional. Hasil yang ditampilkan hanya bersifat informasi awal berdasarkan kemiripan teks dengan dokumen putusan pengadilan. Jika pengguna berada dalam bahaya, segera hubungi pihak berwenang, layanan bantuan resmi, atau orang terpercaya terdekat.
```

---

## 5. Target Pengguna

Target pengguna:

1. Masyarakat umum yang mengalami atau menduga mengalami KDRT.
2. Korban yang masih ragu untuk melaporkan kejadian.
3. Mahasiswa hukum atau informatika yang ingin mencari referensi putusan KDRT.
4. Praktisi atau pendamping yang membutuhkan pencarian awal dokumen putusan.
5. Peneliti yang membutuhkan contoh sistem Information Retrieval dokumen hukum.

Karena pengguna bisa berada dalam situasi sensitif, sistem harus menjaga privasi.

Aturan privasi:

- tidak meminta nama lengkap pengguna;
- tidak meminta nomor identitas;
- tidak meminta alamat detail;
- tidak menyimpan cerita pengguna secara permanen secara default;
- jika logging diperlukan untuk pengujian, lakukan secara anonim dan beri opsi matikan logging.

---

## 6. Bentuk Aplikasi

Rekomendasi utama:

```text
Streamlit web app
```

Alasan:

- cepat dibuat;
- mudah dijalankan di MacBook;
- cocok untuk prototype Tugas Akhir;
- mudah menampilkan form, tabel, dan hasil pencarian;
- tidak perlu setup backend/frontend kompleks.

Framework utama:

```text
Python + Streamlit + scikit-learn
```

---

## 7. Struktur Sistem

Codex harus membuat struktur project seperti berikut:

```text
kdrt-vsm-ir/
├── README.md
├── requirements.txt
├── config/
│   ├── crawl_config.yaml
│   └── system_config.yaml
├── data/
│   └── processed/
│       ├── putusan_kdrt_5tahun_full.csv
│       └── putusan_kdrt_5tahun_balanced.csv
├── models/
│   ├── tfidf_vectorizer.joblib
│   ├── tfidf_matrix.npz
│   ├── document_metadata.parquet
│   └── preprocessing_config.json
├── reports/
│   ├── indexing_summary.md
│   └── evaluation_report.md
├── src/
│   ├── ir/
│   │   ├── __init__.py
│   │   ├── preprocessing.py
│   │   ├── query_builder.py
│   │   ├── indication_rules.py
│   │   ├── build_index.py
│   │   ├── search.py
│   │   ├── snippets.py
│   │   └── evaluation.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── streamlit_app.py
│   │   └── ui_components.py
│   └── common/
│       ├── __init__.py
│       ├── config.py
│       └── logging_utils.py
└── tests/
    ├── test_preprocessing.py
    ├── test_query_builder.py
    └── test_search.py
```

---

## 8. Input Sistem

Sistem memiliki dua jenis input:

1. input cerita bebas;
2. input pilihan terstruktur.

### 8.1 Input Cerita Bebas

Contoh placeholder:

```text
Ceritakan secara singkat kejadian yang Anda alami. Anda tidak perlu menulis nama, alamat, atau identitas pribadi.
```

Contoh input:

```text
Saya sering dipukul oleh suami ketika bertengkar. Saya pernah ditampar dan diancam agar tidak menceritakan kejadian ini kepada keluarga.
```

Input cerita bebas menjadi komponen utama query.

---

### 8.2 Input Pertanyaan Terstruktur

Pertanyaan terstruktur digunakan untuk membantu sistem memahami konteks dan memperkuat query.

#### Pertanyaan 1 — Hubungan dengan pelaku

Tipe input:

```text
selectbox
```

Opsi:

```text
Suami / istri
Mantan suami / mantan istri
Orang tua
Anak
Anggota keluarga lain
Orang yang tinggal dalam satu rumah
Tidak yakin / lainnya
```

#### Pertanyaan 2 — Bentuk kejadian yang paling mendekati

Tipe input:

```text
multiselect
```

Opsi:

```text
Dipukul
Ditampar
Ditendang
Dicekik
Diseret
Dilempar benda
Diancam
Dihina atau direndahkan terus-menerus
Dikontrol secara berlebihan
Dilarang bekerja atau beraktivitas
Tidak diberi nafkah
Diusir dari rumah
Dipaksa melakukan hubungan seksual
Mengalami tekanan psikis
Mengalami luka fisik
Tidak yakin
```

#### Pertanyaan 3 — Dampak yang dialami

Tipe input:

```text
multiselect
```

Opsi:

```text
Luka ringan
Luka berat
Trauma / ketakutan
Gangguan psikologis
Tidak dinafkahi
Kerugian ekonomi
Anak ikut terdampak
Ada visum atau bukti medis
Belum ada bukti
Tidak yakin
```

#### Pertanyaan 4 — Apakah kejadian terjadi dalam lingkup rumah tangga?

Tipe input:

```text
radio
```

Opsi:

```text
Ya
Tidak
Tidak yakin
```

#### Pertanyaan 5 — Apakah pengguna sedang dalam kondisi bahaya langsung?

Tipe input:

```text
radio
```

Opsi:

```text
Ya, saya merasa sedang dalam bahaya
Tidak saat ini
Tidak yakin
```

Jika pengguna memilih:

```text
Ya, saya merasa sedang dalam bahaya
```

Sistem harus menampilkan pesan prioritas:

```text
Jika Anda sedang berada dalam bahaya, segera cari tempat aman dan hubungi pihak berwenang, layanan bantuan resmi, atau orang terpercaya terdekat. Sistem ini tidak dapat menangani keadaan darurat.
```

Setelah itu sistem tetap boleh menampilkan hasil pencarian, tetapi pesan keselamatan harus muncul paling atas.

---

## 9. Indikasi Jenis KDRT

Sistem menggunakan aturan sederhana berbasis pilihan dan keyword untuk memberi indikasi awal.

Jenis indikasi:

```text
Kekerasan fisik
Kekerasan psikis
Kekerasan seksual
Penelantaran rumah tangga
Ancaman / intimidasi
Campuran / lebih dari satu indikasi
Tidak cukup informasi
```

Catatan:

- `Ancaman / intimidasi` bukan kategori utama UU yang berdiri sendiri dalam semua konteks, tetapi dipakai sebagai sinyal kejadian untuk membantu query.
- Output harus memakai kata "indikasi", bukan "diagnosis hukum" atau "putusan hukum".

---

## 10. Aturan Indikasi

Buat file:

```text
src/ir/indication_rules.py
```

Contoh mapping:

```python
INDICATION_RULES = {
    "Kekerasan fisik": [
        "dipukul", "ditampar", "ditendang", "dicekik", "diseret",
        "dilempar benda", "luka", "visum", "penganiayaan", "kekerasan fisik"
    ],
    "Kekerasan psikis": [
        "diancam", "dihina", "direndahkan", "ketakutan", "trauma",
        "tekanan psikis", "intimidasi", "ancaman"
    ],
    "Kekerasan seksual": [
        "dipaksa melakukan hubungan seksual", "pemaksaan hubungan seksual",
        "kekerasan seksual"
    ],
    "Penelantaran rumah tangga": [
        "tidak diberi nafkah", "ditelantarkan", "diusir dari rumah",
        "penelantaran", "kerugian ekonomi"
    ]
}
```

Skor indikasi:

- Tambahkan skor dari pilihan checkbox.
- Tambahkan skor dari keyword cerita bebas.
- Ambil 1–3 indikasi tertinggi.
- Jika semua skor rendah, tampilkan:
  ```text
  Tidak cukup informasi
  ```

Gunakan label kekuatan indikasi:

```text
Rendah
Sedang
Tinggi
```

Jangan tampilkan persentase yang terkesan terlalu pasti. Jika ingin menampilkan angka, sebut sebagai:

```text
skor indikasi internal
```

bukan probabilitas hukum.

---

## 11. Query Builder

Buat file:

```text
src/ir/query_builder.py
```

Tujuan:

Menggabungkan cerita pengguna, pilihan form, dan ekspansi istilah hukum menjadi query pencarian.

Komponen query:

1. cerita bebas pengguna;
2. hubungan pelaku;
3. bentuk kejadian;
4. dampak;
5. indikasi jenis KDRT;
6. istilah hukum terkait.

Contoh input:

```text
Cerita: Saya dipukul suami dan mengalami luka.
Hubungan: Suami / istri
Bentuk kejadian: Dipukul, ditampar
Dampak: Luka ringan, ada visum
```

Query hasil:

```text
dipukul suami luka kekerasan dalam rumah tangga kekerasan fisik penganiayaan visum suami istri UU PKDRT
```

Query expansion:

```python
QUERY_EXPANSION = {
    "Kekerasan fisik": [
        "kekerasan fisik", "penganiayaan", "pemukulan", "penamparan",
        "luka", "visum", "Pasal 44", "UU PKDRT"
    ],
    "Kekerasan psikis": [
        "kekerasan psikis", "ancaman", "intimidasi", "trauma",
        "ketakutan", "Pasal 45", "UU PKDRT"
    ],
    "Kekerasan seksual": [
        "kekerasan seksual", "pemaksaan hubungan seksual",
        "Pasal 46", "Pasal 47", "UU PKDRT"
    ],
    "Penelantaran rumah tangga": [
        "penelantaran rumah tangga", "tidak memberi nafkah",
        "menelantarkan", "Pasal 49", "UU PKDRT"
    ]
}
```

Catatan:

- Query expansion harus membantu pencarian, bukan memberi kesimpulan hukum.
- Query final harus ditampilkan secara opsional di mode debug/penelitian, bukan wajib untuk user umum.

---

## 12. Preprocessing

Buat file:

```text
src/ir/preprocessing.py
```

Preprocessing untuk dokumen dan query harus konsisten.

Tahapan:

1. case folding;
2. normalisasi teks;
3. tokenizing;
4. stopword removal bahasa Indonesia;
5. stemming bahasa Indonesia;
6. penggabungan kembali token menjadi teks siap TF-IDF.

Library stemming:

```text
Sastrawi
```

Custom stopword:

- hapus kata umum bahasa Indonesia;
- pertimbangkan menghapus kata hukum yang terlalu sering muncul jika mengganggu retrieval;
- jangan langsung menghapus semua istilah hukum karena beberapa istilah penting untuk query.

Contoh kata yang mungkin terlalu umum dalam putusan:

```text
bahwa
terdakwa
hakim
menimbang
mengingat
putusan
pengadilan
negeri
pasal
ayat
undang
nomor
```

Namun jangan semuanya dihapus tanpa eksperimen. Buat konfigurasi agar bisa diuji:

```text
config/system_config.yaml
```

---

## 13. Konfigurasi Sistem

Buat file:

```text
config/system_config.yaml
```

Isi minimal:

```yaml
dataset:
  main_csv: "data/processed/putusan_kdrt_5tahun_full.csv"
  balanced_csv: "data/processed/putusan_kdrt_5tahun_balanced.csv"
  use_balanced_dataset: false
  text_column: "text_clean_basic"

index:
  vectorizer_path: "models/tfidf_vectorizer.joblib"
  matrix_path: "models/tfidf_matrix.npz"
  metadata_path: "models/document_metadata.parquet"

tfidf:
  lowercase: false
  min_df: 2
  max_df: 0.85
  max_features: 100000
  ngram_range: [1, 2]
  sublinear_tf: true
  norm: "l2"

search:
  top_k_default: 10
  top_k_options: [5, 10, 20]
  min_score_to_show: 0.0
  snippet_length: 450

privacy:
  log_user_queries: false
  anonymize_logs: true

ui:
  app_title: "Sistem Pencarian Putusan KDRT Berbasis VSM"
  show_debug_query: false
  show_similarity_score: true
```

---

## 14. Build Index TF-IDF

Buat file:

```text
src/ir/build_index.py
```

Input:

```text
data/processed/putusan_kdrt_5tahun_full.csv
```

Output:

```text
models/tfidf_vectorizer.joblib
models/tfidf_matrix.npz
models/document_metadata.parquet
models/preprocessing_config.json
reports/indexing_summary.md
```

Langkah:

1. Load dataset.
2. Filter:
   ```text
   is_usable_for_vsm == true
   is_duplicate == false
   text_clean_basic not null
   ```
3. Preprocess setiap dokumen.
4. Fit `TfidfVectorizer`.
5. Transform dokumen menjadi sparse matrix.
6. Simpan vectorizer.
7. Simpan matrix.
8. Simpan metadata dokumen.
9. Buat laporan indexing.

Parameter TF-IDF yang disarankan:

```python
TfidfVectorizer(
    min_df=2,
    max_df=0.85,
    max_features=100000,
    ngram_range=(1, 2),
    sublinear_tf=True,
    norm="l2"
)
```

Karena preprocessing manual sudah dilakukan, vectorizer bisa menerima teks yang sudah diproses.

Perintah:

```bash
python -m src.ir.build_index --config config/system_config.yaml
```

---

## 15. Search Engine

Buat file:

```text
src/ir/search.py
```

Fungsi utama:

```python
search(query: str, top_k: int = 10) -> list[dict]
```

Langkah:

1. Terima query final dari `query_builder.py`.
2. Preprocess query dengan pipeline yang sama seperti dokumen.
3. Transform query menggunakan vectorizer yang sudah disimpan.
4. Hitung cosine similarity terhadap TF-IDF matrix.
5. Ambil top-K dokumen.
6. Return metadata dan skor.

Output per hasil:

```text
rank
doc_id
similarity_score
judul
nomor_putusan
pengadilan
tanggal_putus
tahun_putus
decision_url
pdf_url
snippet
matched_terms
```

Gunakan sparse matrix agar tetap ringan di MacBook M1.

---

## 16. Snippet dan Highlight

Buat file:

```text
src/ir/snippets.py
```

Tujuan:

- Menampilkan cuplikan teks dokumen yang relevan.
- Membantu user memahami kenapa dokumen muncul.

Snippet tidak harus sempurna. Minimal:

1. cari posisi kemunculan keyword utama dari query;
2. ambil beberapa ratus karakter di sekitarnya;
3. jika tidak ada keyword, ambil awal teks yang bersih;
4. batasi panjang snippet.

Contoh:

```text
... terdakwa melakukan kekerasan fisik terhadap korban yang merupakan istrinya dengan cara memukul ...
```

Jangan tampilkan teks terlalu panjang agar UI tetap rapi.

---

## 17. Interface Streamlit

Buat file:

```text
src/app/streamlit_app.py
```

Jalankan dengan:

```bash
streamlit run src/app/streamlit_app.py
```

Halaman utama terdiri dari:

1. header project;
2. disclaimer;
3. form cerita bebas;
4. form pertanyaan terstruktur;
5. tombol proses;
6. hasil indikasi;
7. hasil dokumen putusan relevan;
8. detail dokumen;
9. statistik dataset.

---

## 18. Desain UI

### 18.1 Header

Tampilkan:

```text
Sistem Pencarian Putusan KDRT Berbasis Vector Space Model
```

Subjudul:

```text
Sistem ini membantu mencocokkan cerita pengguna dengan dokumen putusan KDRT yang relevan berdasarkan kemiripan teks.
```

### 18.2 Disclaimer

Tampilkan dalam box yang jelas:

```text
Sistem ini bukan pengganti nasihat hukum profesional. Hasil pencarian hanya bersifat informasi awal berdasarkan kemiripan teks dengan dokumen putusan pengadilan. Jika Anda berada dalam bahaya, segera cari tempat aman dan hubungi pihak berwenang, layanan bantuan resmi, atau orang terpercaya.
```

### 18.3 Form Input

Komponen:

```text
st.text_area
st.selectbox
st.multiselect
st.radio
st.slider atau st.selectbox untuk jumlah hasil
st.button
```

Tombol:

```text
Cari Putusan yang Relevan
```

### 18.4 Output Indikasi

Contoh output:

```text
Indikasi awal:
- Kekerasan fisik: Tinggi
- Ancaman / intimidasi: Sedang

Catatan:
Indikasi ini bukan kesimpulan hukum final. Sistem hanya membaca pola dari cerita dan pilihan yang diberikan.
```

### 18.5 Output Dokumen

Tampilkan tabel top-K:

```text
Rank
Skor Kemiripan
Nomor Putusan
Pengadilan
Tahun
Ringkasan / Snippet
Link Sumber
```

Tampilkan skor dengan format:

```text
0.8231
```

Tambahkan tombol atau expander:

```text
Lihat detail
```

Detail berisi:

- judul;
- nomor putusan;
- pengadilan;
- tanggal putus;
- tahun;
- skor similarity;
- snippet lebih panjang;
- link ke halaman putusan;
- link PDF jika tersedia.

---

## 19. Output Sistem yang Diinginkan

Setelah user mengisi form, sistem menghasilkan:

1. ringkasan input tanpa data pribadi;
2. indikasi jenis KDRT;
3. query final yang digunakan, opsional untuk mode debug;
4. daftar dokumen putusan paling relevan;
5. skor cosine similarity;
6. snippet isi dokumen;
7. catatan bahwa hasil bukan kepastian hukum.

Contoh output naratif:

```text
Berdasarkan cerita dan pilihan yang diberikan, sistem menemukan indikasi pola kekerasan fisik dalam rumah tangga. Sistem kemudian mencari dokumen putusan yang memiliki kemiripan teks dengan pola kejadian tersebut. Berikut adalah beberapa putusan yang paling relevan sebagai referensi awal.
```

---

## 20. Evaluasi Sistem

Evaluasi mengikuti rencana Tugas Akhir:

- Precision
- Recall

Tambahkan metrik praktis untuk sistem ranking:

- Precision@5
- Precision@10
- Recall@10

Opsional:

- MAP
- NDCG@10

Buat folder:

```text
evaluation/
```

File manual query:

```text
evaluation/test_queries.csv
```

Kolom:

```text
query_id
query_text
scenario
expected_indication
```

File relevansi manual:

```text
evaluation/qrels.csv
```

Kolom:

```text
query_id
doc_id
relevance
```

Nilai relevance:

```text
0 = tidak relevan
1 = relevan
2 = sangat relevan
```

Buat script:

```text
src/ir/evaluation.py
```

Perintah:

```bash
python -m src.ir.evaluation --config config/system_config.yaml
```

Output:

```text
reports/evaluation_report.md
```

Isi laporan:

```text
Jumlah query uji
Precision@5
Precision@10
Recall@10
Rata-rata skor similarity
Contoh query terbaik
Contoh query terburuk
Analisis singkat
```

---

## 21. Dataset Statistik di UI

Tambahkan bagian statistik dataset di sidebar atau tab khusus.

Tampilkan:

- jumlah dokumen;
- rentang tahun;
- jumlah pengadilan;
- distribusi tahun;
- 10 pengadilan dengan dokumen terbanyak;
- jumlah dokumen yang dipakai untuk index.

Ini membantu saat sidang karena sistem terlihat transparan.

---

## 22. Privasi dan Keamanan Pengguna

Aturan wajib:

1. Jangan simpan input user secara permanen secara default.
2. Jangan meminta nama asli.
3. Jangan meminta alamat detail.
4. Jangan meminta nomor telepon.
5. Jangan menampilkan output yang menyalahkan korban.
6. Jangan menampilkan kesimpulan hukum final.
7. Jika user menyatakan dalam bahaya, tampilkan pesan keselamatan terlebih dahulu.
8. Jika query logging diaktifkan untuk eksperimen, simpan anonim dan berikan catatan.

---

## 23. Requirements Python

Tambahkan dependency berikut ke `requirements.txt`:

```text
streamlit
pandas
numpy
scikit-learn
scipy
joblib
Sastrawi
pyyaml
pyarrow
```

Jika requirements dari MD 1 sudah ada, gabungkan dependency tanpa duplikasi.

---

## 24. Perintah yang Harus Bisa Dijalankan

Setup:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Build index:

```bash
python -m src.ir.build_index --config config/system_config.yaml
```

Jalankan aplikasi:

```bash
streamlit run src/app/streamlit_app.py
```

Evaluasi:

```bash
python -m src.ir.evaluation --config config/system_config.yaml
```

---

## 25. Acceptance Criteria

Sistem dianggap berhasil jika:

1. Bisa membaca dataset dari MD 1.
2. Bisa membangun TF-IDF index.
3. Bisa menerima cerita bebas pengguna.
4. Bisa menerima pertanyaan terstruktur.
5. Bisa menghasilkan indikasi jenis KDRT.
6. Bisa membangun query final.
7. Bisa menghitung cosine similarity.
8. Bisa menampilkan top 5/top 10 dokumen relevan.
9. Bisa menampilkan skor kemiripan.
10. Bisa menampilkan metadata putusan.
11. Bisa menampilkan snippet dokumen.
12. Bisa berjalan di MacBook Air M1.
13. Tidak menyimpan data pribadi user secara default.
14. Memiliki disclaimer non-legal-advice.
15. Memiliki script evaluasi precision dan recall.

---

## 26. Alur End-to-End

Alur final project:

```text
1. Jalankan MD 1
   ↓
2. Crawl data putusan KDRT dari Direktori Putusan MA RI
   ↓
3. Download PDF
   ↓
4. Extract text
   ↓
5. Deduplikasi dan filtering
   ↓
6. Hasilkan dataset CSV final
   ↓
7. Jalankan MD 2
   ↓
8. Build TF-IDF index
   ↓
9. Jalankan Streamlit app
   ↓
10. User mengisi cerita dan pilihan
   ↓
11. Sistem membangun query
   ↓
12. Sistem menghitung cosine similarity
   ↓
13. Sistem menampilkan indikasi dan dokumen putusan relevan
```

---

## 27. Instruksi Utama untuk Codex

Codex harus membangun sistem dengan prioritas berikut:

1. Gunakan dataset final dari MD 1.
2. Jangan crawling ulang di MD 2.
3. Buat pipeline preprocessing konsisten untuk dokumen dan query.
4. Gunakan TF-IDF dan Cosine Similarity sebagai metode utama.
5. Buat query builder dari cerita bebas dan pilihan terstruktur.
6. Buat indikasi jenis KDRT berbasis aturan sederhana.
7. Buat interface Streamlit yang mudah dipakai.
8. Tampilkan disclaimer secara jelas.
9. Jangan memberi kepastian hukum.
10. Jangan menyimpan data pribadi user secara default.
11. Buat script build index dan search yang modular.
12. Buat evaluasi precision dan recall.
13. Pastikan sistem mudah dijalankan dari terminal.
14. Pastikan output sistem bisa dipakai untuk demo dan sidang Tugas Akhir.

---

## 28. Catatan Akademik

Dalam laporan Tugas Akhir, sistem ini dapat dijelaskan sebagai:

```text
Sistem temu kembali informasi dokumen hukum berbasis Vector Space Model yang menerima input naratif dan pilihan terstruktur untuk membangun query pencarian. Sistem menghitung kemiripan antara query pengguna dan dokumen putusan KDRT menggunakan TF-IDF dan cosine similarity, kemudian menampilkan dokumen yang paling relevan sebagai referensi awal.
```

Tekankan bahwa:

- sistem adalah Information Retrieval;
- bukan sistem pakar hukum penuh;
- bukan legal advice;
- bukan prediksi putusan final;
- output utama adalah ranking dokumen relevan.

---

## 29. Risiko dan Mitigasi

### Risiko 1 — Query pengguna terlalu pendek

Mitigasi:

- gunakan pertanyaan terstruktur;
- gunakan query expansion;
- tampilkan saran agar pengguna menambahkan detail umum tanpa identitas pribadi.

### Risiko 2 — Dataset terlalu tidak seimbang

Mitigasi:

- gunakan metadata distribusi dari MD 1;
- sediakan opsi menggunakan dataset balanced;
- tampilkan statistik dataset.

### Risiko 3 — Dokumen banyak berisi istilah hukum umum

Mitigasi:

- gunakan custom stopword;
- uji preprocessing dengan dan tanpa stemming;
- evaluasi Precision@10.

### Risiko 4 — Output dianggap nasihat hukum

Mitigasi:

- gunakan disclaimer;
- gunakan kata "indikasi";
- hindari kalimat pasti;
- tampilkan bahwa hasil hanya berdasarkan kemiripan teks.

### Risiko 5 — Pengguna memasukkan data pribadi

Mitigasi:

- tampilkan peringatan pada text area:
  ```text
  Jangan tuliskan nama lengkap, alamat detail, nomor identitas, atau informasi pribadi lain.
  ```

---

## 30. Penutup

MD 2 harus menghasilkan sistem yang siap didemokan:

- input cerita;
- input pilihan;
- indikasi jenis KDRT;
- ranking dokumen putusan;
- skor similarity;
- snippet;
- link sumber;
- evaluasi precision dan recall.

Sistem harus tetap sederhana, akademis, aman, dan sesuai dengan metode Vector Space Model yang menjadi inti project.
