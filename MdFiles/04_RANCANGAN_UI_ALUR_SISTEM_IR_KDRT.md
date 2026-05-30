# Rancangan UI dan Alur Sistem IR KDRT

Status dokumen: rancangan produk dan alur sistem.  
Status implementasi: belum dikerjakan. Lanjut implementasi hanya setelah ada instruksi eksplisit dari Imam.

## Keputusan Arah Produk

Sistem yang akan dibangun adalah web pencarian putusan KDRT berbasis Information Retrieval. User tidak mencari dengan keyword hukum kaku, tetapi dapat menceritakan kejadian yang dialami dan memilih konteks korban agar sistem lebih memahami maksud kasus.

Dataset yang dipakai adalah dataset final locked:

- `data/final/putusan_kdrt_locked_usable_vsm.csv`
- Sumber data: putusan resmi Mahkamah Agung yang sudah dikumpulkan, digabung, diproses, dan dikunci.
- Status crawling: closed. Tidak ada crawling tambahan kecuali dataset lock dibuka ulang secara eksplisit.

## Tujuan Sistem

Tujuan utama sistem adalah membantu user menemukan putusan Mahkamah Agung yang paling mirip dengan cerita atau kejadian KDRT yang dialami.

Sistem tidak bertujuan memberi nasihat hukum final, memprediksi putusan, atau menggantikan bantuan profesional. Sistem hanya menampilkan putusan resmi yang relevan sebagai referensi pencarian.

## Alur User

1. User membuka halaman web pencarian kasus KDRT.
2. User mengisi cerita kejadian pada input teks panjang.
3. User memilih beberapa opsi konteks korban dan kejadian.
4. User menekan tombol cari putusan serupa.
5. Sistem memproses cerita dan opsi menjadi query berbobot.
6. Sistem mencocokkan query dengan dataset putusan memakai VSM/TF-IDF dan cosine similarity.
7. Sistem menampilkan maksimal 5 putusan paling relevan.
8. User dapat membuka detail hasil untuk melihat nomor putusan, pengadilan, tahun, snippet, skor kemiripan, dan sumber/PDF jika tersedia.

## Input Utama User

### 1. Cerita Kejadian

Input teks bebas, misalnya:

> Saya sering dipukul suami ketika bertengkar, diancam, dan tidak diberi nafkah selama beberapa bulan.

Input ini menjadi sinyal utama pencarian.

### 2. Posisi Korban

Pilihan awal:

- istri
- suami
- anak
- ibu
- ayah
- anggota keluarga lain

### 3. Status Hubungan

Pilihan awal:

- menikah
- belum cerai
- sudah cerai
- pisah rumah
- tinggal serumah
- tidak diketahui

### 4. Pelaku

Pilihan awal:

- suami
- istri
- orang tua
- anak
- keluarga lain
- tidak diketahui

### 5. Jenis Kekerasan

Pilihan awal:

- kekerasan fisik
- kekerasan psikis
- kekerasan seksual
- penelantaran rumah tangga
- ancaman
- pengusiran
- tidak diberi nafkah

### 6. Dampak yang Dialami

Pilihan awal:

- luka fisik
- trauma/ketakutan
- tekanan psikis
- tidak dinafkahi
- diancam
- diusir dari rumah
- anak ikut terdampak

## Cara Sistem Memahami Input

Sistem menggabungkan dua jenis sinyal:

1. Narasi bebas dari user.
2. Opsi konteks yang dipilih user.

Opsi tidak dipakai sebagai filter keras. Opsi dipakai sebagai penguat bobot pencarian agar sistem lebih fokus, tetapi tetap membuka kemungkinan dokumen relevan lain muncul.

Contoh:

Narasi user:

> Saya dipukul suami dan sering diancam ketika meminta nafkah.

Opsi:

- posisi korban: istri
- status hubungan: menikah
- jenis kekerasan: fisik, ancaman, penelantaran

Query internal yang diperkaya:

```text
kekerasan fisik istri suami korban dipukul ancaman penelantaran nafkah rumah tangga
```

## Alur Retrieval

1. Preprocessing narasi user:
   - casefolding
   - cleaning
   - tokenisasi
   - stopword removal
   - optional stemming

2. Ekspansi query dari opsi:
   - istri menambah konteks: istri, korban, suami
   - kekerasan fisik menambah konteks: dipukul, luka, penganiayaan, kekerasan fisik
   - penelantaran menambah konteks: nafkah, tidak dinafkahi, menelantarkan

3. Transformasi query ke TF-IDF vector.
4. Hitung cosine similarity terhadap dokumen dataset locked.
5. Ranking hasil dari skor tertinggi.
6. Ambil maksimal 5 hasil.

## Output Hasil Pencarian

Setiap hasil ditampilkan sebagai card.

Informasi minimum:

- ranking
- skor kecocokan
- nomor putusan
- pengadilan
- tahun
- jenis konteks yang cocok
- snippet teks putusan
- tombol lihat detail

Contoh tampilan hasil:

```text
1. 339/Pid.Sus/2023/PN Bgr
   Pengadilan: PN Bogor
   Tahun: 2023
   Skor kecocokan: 0.782
   Cocok karena: kekerasan fisik, istri, ancaman
   Snippet: ...terdakwa melakukan kekerasan terhadap korban yang merupakan istrinya...
```

## Batasan Hasil

- Sistem menampilkan maksimal 5 putusan.
- Jika hasil relevan lebih dari 5, tetap tampil 5 paling tinggi.
- Jika hasil sangat rendah, sistem tetap dapat menampilkan hasil dengan catatan bahwa kecocokan rendah.

## Bahasa Aman untuk User

Gunakan istilah:

- putusan serupa
- dokumen paling relevan
- referensi putusan resmi
- kemiripan berdasarkan cerita dan konteks

Hindari istilah:

- kasus kamu pasti sama
- ini putusan untuk kamu
- ini nasihat hukum final
- sistem memastikan pasal/putusan

## Modul yang Nanti Dibangun

### Backend IR

- `src/ir/preprocess.py`
- `src/ir/build_index.py`
- `src/ir/search.py`
- `src/ir/query_expansion.py`
- `src/ir/evaluate.py`

### Web Layer

Struktur akan ditentukan setelah tahap rancangan disetujui. Kandidat pendekatan:

- Flask/FastAPI sederhana untuk backend search.
- Template HTML sederhana atau frontend ringan untuk UI.

## Acceptance Criteria

Sistem dianggap sesuai rancangan jika:

1. User dapat mengisi cerita kejadian KDRT.
2. User dapat memilih opsi konteks korban dan kejadian.
3. Sistem menggabungkan narasi dan opsi menjadi query pencarian.
4. Sistem mencari ke dataset locked resmi.
5. Sistem menampilkan maksimal 5 putusan paling relevan.
6. Setiap hasil memiliki skor, metadata, snippet, dan alasan kecocokan ringkas.
7. Sistem tidak memberi klaim nasihat hukum final.
8. Dataset tidak berubah selama proses pencarian.

## Roadmap Setelah Disetujui

1. Bangun core preprocessing dan query expansion.
2. Bangun index TF-IDF dari dataset locked.
3. Bangun search engine top-5.
4. Bangun web form input cerita dan opsi.
5. Bangun result card dan detail view.
6. Tambahkan evaluasi query uji untuk laporan.
7. Rapikan dokumentasi teknis dan user flow.

## Catatan Eksekusi

Tidak ada implementasi yang dilakukan dari dokumen ini. Dokumen ini hanya mengunci rancangan UI, alur sistem, dan hasil akhir yang ingin dicapai. Tahap coding dimulai hanya setelah Imam memberi instruksi lanjut.
