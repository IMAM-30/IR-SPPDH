# Final Dataset Lock

Folder ini menyimpan dataset utama yang dipakai langsung oleh eksperimen IR/VSM dan web search engine.

- `putusan_kdrt_locked_usable_vsm.csv` adalah dataset utama untuk VSM.

Dataset utama ini menjadi input untuk:

```bash
PYTHONPATH=. python3 -m src.ir.preprocess
```

File audit penuh, subset balanced, data mentah, dan hasil crawl/manual lama sudah tidak disimpan di versi ringkas project ini.
