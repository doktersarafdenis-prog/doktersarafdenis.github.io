# Praktik dr. Denis Harli Siregar, M.Ked(Neu), Sp.N, FMIN

Situs praktik dokter saraf di Binjai: https://doktersarafdenis.com/

## Analitik

Situs memakai [GoatCounter](https://doktersarafdenis.goatcounter.com/) dengan kode situs `doktersarafdenis`. Setiap halaman publik memuat tag resmi tepat di `<head>`:

```html
<script data-goatcounter="https://doktersarafdenis.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<script src="assets/js/analytics.js" defer></script>
```

Path skrip pelacak disesuaikan dengan kedalaman folder (`../assets/js/analytics.js` atau `../../assets/js/analytics.js`).

Kunjungan halaman tercatat sebagai path halaman, misalnya `/`, `/cara-berobat/`, dan `/cek-mandiri/`.

Tombol WhatsApp memakai `data-track="whatsapp"`. Tautan masuk ke Cek Mandiri memakai `data-track="cek-mandiri"`. `assets/js/analytics.js` mengirim event GoatCounter tanpa menunda navigasi:

- `click/whatsapp` — klik CTA WhatsApp, termasuk tautan `wa.me` yang dibuka di tab baru dan tombol hasil Cek Mandiri yang dibuat belakangan
- `click/cek-mandiri` — klik tautan atau tombol menuju `/cek-mandiri/`

Dashboard: https://doktersarafdenis.goatcounter.com/
