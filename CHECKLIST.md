# Checklist verifikasi situs

Jalankan pemeriksaan otomatis dari akar repo:

```bash
python3 scripts/verify_site.py
```

Skrip memakai Python 3 standard library saja. Tidak perlu memasang paket tambahan.

## Yang dicek

- Setiap file HTML publik punya `<title>` yang unik.
- Halaman yang boleh diindeks punya `<link rel="canonical">` yang sesuai URL publiknya.
- Halaman yang boleh diindeks punya JSON-LD (`application/ld+json`), dan setiap blok itu adalah JSON yang valid.
- Tautan internal, termasuk `href="/..."` dan tautan relatif, mengarah ke file atau halaman yang ada.
- `sitemap.xml` valid dan sinkron dengan halaman publik utama.
- Tidak ada anjuran menghubungi `119` pada teks darurat, dan tidak ada teks terlarang seperti nomor rekening, kredensial, atau ajakan "ketik MAU".

Halaman `noindex` tetap dicek judul, tautan, dan aturan dasarnya. Halaman itu tidak wajib masuk sitemap.

## Hasil

- Keluar dengan kode `0` jika semua pemeriksaan lulus.
- Keluar dengan kode `1` jika ada temuan. Baca daftar temuan, lalu perbaiki hanya setelah ada persetujuan untuk mengubah halaman publik.

Jika `main` masih punya temuan lama, laporkan temuan itu. Jangan mengubah HTML publik hanya agar pemeriksaan lulus.
