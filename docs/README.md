# GitHub Pages Static Build

Folder ini adalah versi static dari web IR KDRT untuk GitHub Pages.

## Cara deploy

1. Commit folder `docs/`.
2. Buka GitHub repository settings.
3. Masuk ke **Pages**.
4. Pilih source branch `main`.
5. Pilih folder `/docs`.
6. Save.

## Regenerate index

Jalankan ulang setelah data/index VSM berubah:

```bash
PYTHONPATH=. python3 -m src.web.export_static --output-dir docs --max-terms-per-doc 350
```

GitHub Pages tidak menjalankan Python server. Pencarian berjalan langsung di browser memakai `search-index.json`.
