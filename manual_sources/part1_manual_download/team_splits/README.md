# Team Split Manual Download

Folder ini membagi `download_queue_427.csv` menjadi 4 file kerja.

## File Tim

- `download_queue_dinda.csv`
- `download_queue_ara.csv`
- `download_queue_sukma.csv`
- `download_queue_ahmad.csv`

## Aturan Pakai

1. Setiap orang membuka file CSV masing-masing.
2. Kerjakan dari `team_queue_no` paling kecil, tetap perhatikan `priority`.
3. Simpan PDF ke path pada kolom `manual_file_target`.
4. Isi `manual_status`: `downloaded`, `blocked`, `no_pdf`, atau `skip`.
5. Isi `downloaded_pdf_path` kalau file berhasil disimpan.

Catatan: `priority 4` adalah link yang kemungkinan besar blocked/challenge. Kalau browser tetap tidak bisa membuka, tandai `blocked`, jangan dipaksa.
