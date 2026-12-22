# Jooble Indonesia · 21 Desember 2026

Pengujian terbatas berhasil di cabang pengembangan. Rilis masih ditahan.

## Apa yang terjadi

[Uji pertama](https://github.com/satria-d/satria-d.github.io/actions/runs/50751892823/job/156610475294) selesai dengan status gagal meskipun 8 kueri berhasil. Validasi lama memperlakukan setiap baris yang tidak lengkap sebagai perubahan format. [Pengujian ulang](https://github.com/satria-d/satria-d.github.io/actions/runs/50752167409/job/156611344616) mencatat empat iklan tanpa perusahaan dan lulus setelah perbaikan. Dua pengujian memakai kelompok kueri yang sama.

| Hasil uji kedua | Jumlah |
| --- | ---: |
| Kueri selesai / permintaan API | 8 / 8 |
| Baris diterima | 290 |
| Baris tanpa perusahaan yang dilewati | 4 |
| Baris yang lolos seleksi | 12 |
| Kemunculan ulang ID | 3 |
| ID unik / estimasi posisi unik | 9 / 9 |
| Domain penerbit berbeda | 7 |

Dua posisi perbankan, dua MT/ODP, dua Data & BI, satu Risk & Kredit, satu Asuransi, satu Underwriting dan nol Aktuaria. Sebanyak 25% baris yang lolos merupakan pengulangan. Pemrosesan ulang tidak menambah baris. Kecocokan dari ringkasan belum membuktikan penerimaan lulusan baru atau status buka. Jangan menjumlahkan hasil ini dengan [pengukuran sumber lain](graduate.md). Periode dan identitas lintas sumber belum dicocokkan secara penuh.

## Pengamanan operasional

- Gunakan [API Indonesia](https://id.jooble.org/api/about) hanya dari proses kolektor. Kunci berasal dari Actions secret `JOOBLE_ID_KEY`. Tanpa kunci, sumber dilewati. Jangan menulis URL permintaan, respons, nilai kunci, atau isi data pribadi ke log. PR reguler memakai data uji. Pemicu sementara uji langsung telah dihapus.
- Delapan kueri per putaran, halaman pertama hingga 40 hasil per kueri. Empat rotasi menggabungkan pencarian nasional, Jakarta dan Bandung. Jeda sukses enam jam dihitung dari awal putaran. Setiap permintaan memiliki paling banyak satu percobaan ulang untuk gangguan sementara. 403 dan 429 menghentikan putaran Jooble. Hormati Retry-After dan periksa waktu coba lagi sebelum pengujian tambahan.
- [Kuota gratis](https://help.jooble.org/id/support/solutions/articles/60001448238-dokumentasi-rest-api) 100 permintaan per hari UTC. Empat putaran memerlukan 32 permintaan normal atau paling banyak 64 termasuk pengulangan. Ini anggaran untuk empat putaran, tanpa penghitung global lintas proses. Proses yang terputus sebelum penyimpanan, diagnostik dan penggunaan kunci oleh pihak lain bisa menambah pemakaian.
- Untuk pengujian terpisah di lingkungan tepercaya dengan kunci sudah terpasang, `python scripts/measure-jooble.py` memakai kuota riil. Skrip hanya melaporkan agregat, mulai dari riwayat kosong, tanpa akses ke kata sandi atau snapshot. Jangan menjalankan ulang otomatis. Pada sinkronisasi terjadwal, hasil dan waktu jeda disimpan di dalam snapshot terenkripsi.
- Baris yang tidak lengkap dihitung dan dilewati. Jika seluruh isi kueri nonkosong tidak dapat dibaca, format berubah, atau ID dan tautan tidak konsisten, status tetap bermasalah. Respons dengan daftar kosong sah. Hasil valid sebelumnya tetap tersedia.
- ID bertanda dipakai untuk mengelompokkan variasi tautan. URL sumber asli tetap disimpan. Nama penerbit dan tanggal pembaruan terpisah dari tanggal posting. Ringkasan tidak dapat membuka kembali arsip atau mengganti detail yang terverifikasi. Dashboard menampilkan pengulangan ID dan iklan yang dilewati.
- Sebelum rilis, periksa kembali ketersediaan kuota, izin penggunaan dan persetujuan pemilik. Pemulihan melalui PR pembalik kode tanpa menimpa riwayat terbaru.
