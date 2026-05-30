# Final Dataset Lock

Folder ini menyimpan salinan lokal dataset final yang sudah dikunci untuk eksperimen IR/VSM.

- `putusan_kdrt_locked_usable_vsm.csv` adalah dataset utama untuk VSM.
- `putusan_kdrt_locked_full.csv` adalah dataset audit penuh.
- `putusan_kdrt_locked_balanced.csv` adalah subset balanced.
- `dataset_lock_manifest.json` berisi row count, checksum, dan metadata lock.

File CSV/JSON lock di folder ini di-ignore dari Git karena berukuran besar dan dapat dibuat ulang dengan:

```bash
PYTHONPATH=. python3 -m src.crawler.lock_final_dataset
```
