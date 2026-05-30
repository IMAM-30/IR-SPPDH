# IR Index Artifacts

Folder ini menyimpan output preprocessing dan index VSM/TF-IDF lokal.

- `corpus_preprocessed.csv` berisi corpus siap indeks.
- `tfidf_vectorizer.joblib` berisi TF-IDF vectorizer.
- `tfidf_matrix.joblib` berisi sparse matrix dokumen.
- `document_metadata.csv` memetakan `vector_row` ke `doc_id` dan metadata.
- `index_manifest.json` berisi parameter dan statistik index.

File artifact di folder ini di-ignore dari Git karena dapat dibuat ulang dengan:

```bash
PYTHONPATH=. python3 -m src.ir.preprocess
PYTHONPATH=. python3 -m src.ir.build_index
```

Smoke test search backend:

```bash
PYTHONPATH=. python3 -m src.ir.search "Saya dipukul suami dan tidak diberi nafkah dalam rumah tangga" \
  --context peran_korban=istri \
  --context status_perkawinan=belum_cerai \
  --context jenis_kekerasan=penelantaran \
  --top-k 5
```

Jalankan web UI lokal:

```bash
PYTHONPATH=. python3 -m src.web.app --host 127.0.0.1 --port 8000
```
