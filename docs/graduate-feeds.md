# Cakupan setelah rilis PR 2

Pengukuran 29 Desember 2026 WIB. Hasil pengembangan terpisah dari produksi. Tidak ada iklan atau kunci yang ditanam ke kode.

## Hasil yang bisa diperiksa

- [Sinkronisasi rilis](https://github.com/satria-d/satria-d.github.io/actions/runs/52541225590) mencatat 111 URL, estimasi 104 kelompok dan 18 kelompok baru terhadap arsip. Jooble sedang jeda. Snapshot dibuat sesudah merge dan sebelum publikasi Pages.
- [Uji langsung situs dan tiga sumber](https://github.com/satria-d/satria-d.github.io/actions/runs/52552008044) memakai izin baca tanpa kredensial kolektor. Verifikasi situs membandingkan berkas yang dimuat dan data terenkripsi dengan revisi produksi serta menguji penolakan kata sandi salah pada 1366, 390 dan 320 piksel.
- Untuk mengulangi pengujian publik, jalankan `python scripts/measure-coverage.py --graduate-check`. Tidak membaca riwayat. Nilai newGroups dalam mode ini dibandingkan dengan himpunan kosong. Gunakan estimatedUnique untuk mengukur jumlah posisi. Untuk menguji situs dari checkout rilis yang sesuai, jalankan `python scripts/check-live.py` dengan Playwright Chromium.

## Perbandingan sampel independen

Kontrol terdiri atas tujuh perusahaan Lever, lima Workable, Allianz, EY, Deloitte, Zurich, Kalibrr, Danamon dan BCA. Hasil 19 sumber itu ditahan tetap ketika menghitung gabungan. Tidak memakai Lokr, Jooble, kotak masuk atau kata sandi. Pengujian ulang tiga konektor di GitHub Actions menghasilkan jumlah yang sama dengan pengolahan lokal.

| Ukuran | Kontrol | Ditambah tiga sumber |
|---|---:|---:|
| URL | 45 | 69 |
| Estimasi posisi unik | 42 | 61 |
| URL berlebih | 3 | 8 |
| Aktuaria | 0 | 3 |
| Risk dan kredit | 9 | 17 |
| Perbankan | 6 | 8 |
| Graduate Programs | 2 | 4 |
| MT / ODP | 4 | 5 |
| Consulting dan advisory | 6 | 8 |
| Data dan BI | 11 | 12 |
| Underwriting dan asuransi lainnya | 4 | 4 |

Ada 19 tambahan terhadap kontrol, termasuk 2 halaman perusahaan dan 17 kelompok dari indeks. Jika entri yang ditandai lama oleh indeks disisihkan, tersisa 10 tambahan termasuk kedua halaman perusahaan. Hasil tidak bisa dijumlahkan dengan 104 kelompok produksi. Perusahaan, jabatan dan kota memperkirakan identitas. Dua rekrutmen yang memakai nama sama tetap mungkin berbeda. Semua URL disimpan. Satu kelompok EY juga muncul pada sumber langsung.

## Kebijakan akses dan kualitas

- WTW memakai sitemap publik dan Marsh memakai daftar Jakarta. Masing-masing maksimal delapan detail per putaran dengan interval minimal enam detik dan aturan robots bila lebih ketat. Periksa URL kanonis, identitas pemberi kerja atau nomor rekrutmen, lokasi Indonesia, tanggal dan JSON-LD. Tanggal Marsh dikosongkan bila daftar dan detail berbeda. Hanya halaman langsung yang bisa memasuki daftar terverifikasi. WTW memberi sinyal dari judul. Posisi consulting dari Marsh secara eksplisit menerima lulusan.
- [Freehire](https://freehire.me/docs/api) melalui pencarian agen tanpa akun, hanya untuk pelacak pribadi nonkomersial. Jangan menawarkan datanya kepada pihak lain tanpa paket dan lisensi sesuai. Maksimal 13 kueri nasional per putaran, 40 hasil per kueri, interval minimal empat detik. Simpan metadata dan sinyal di arsip pribadi terenkripsi. Jangan simpan isi iklan indeks, jangan ikuti pengalihan lamaran otomatis. Tautan membuka halaman iklan di Freehire. Tanggal perkiraan dan sumber penerbit diberi label.
- Dari 377 iklan berbeda, 22 URL lolos dan membentuk 18 kelompok. Enam kelompok mencantumkan LinkedIn. JobStreet tidak muncul. Sepuluh kelompok menyebut kesempatan lulusan baru, dua di antaranya memiliki bukti Matematika atau semua jurusan pada iklan yang sama dan ditandai baru. Indikasi ini belum membuktikan semua syarat terpenuhi. Usia publikasi dibatasi 60 hari dan pengamatan terakhir tujuh hari. Ringkasan tidak membuka ulang lowongan yang ditutup atau mengalahkan detail resmi.
- Akses langsung JobStreet masih mendapat 403 dan rute LinkedIn dibatasi robots. Pertahankan jeda dan jalur penerbit melalui agregator. Izin penggunaan yang dikonfirmasi pemilik tetap menjadi dasar. Untuk membuka kedua jalur langsung diperlukan rute yang diizinkan dan dapat diakses, misalnya feed mitra atau akses yang disediakan platform untuk agen RadarKarier. Jangan masukkan cookie, token atau isi surat ke repositori.
- [Freehire](https://github.com/strelov1/freehire) dipilih setelah uji data nyata. Sampel [Headcount](https://github.com/HeadcountLabs/job-postings) berisi kewajiban angkatan lama dan atribusi yang meragukan. Belum digunakan. Metode JobSpy yang ditinjau sebelumnya tetap di luar jalur produksi. Lihat [audit sumber](release-and-sources.md).

## Rilis dan pemulihan

Cabang pengembangan tidak menerbitkan Pages. Sebelum rilis berikutnya sinkronkan main terbaru, periksa kesamaan blob terenkripsi, jalankan tes dan tinjau hasil publik. Jika kode perlu ditarik, buat PR pembalikan perubahan kode sambil mempertahankan snapshot terbaru, lalu jalankan pemeriksaan Pages. Jangan reset main, memulihkan snapshot lama di atas riwayat baru, atau mengubah kredensial.
