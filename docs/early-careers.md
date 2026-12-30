# Program lulusan dan verifikasi sumber, 30 Desember 2026

## Batas akses dan perubahan

Penggunaan pribadi nonkomersial. Tidak memakai cookie, login, kotak surat, layanan berbayar maupun API internal. Pemeriksaan robots, jeda per host, batas waktu dan penghentian saat akses ditolak tetap berlaku. Pembaca tidak mengirim formulir. Sumber baru diuji tanpa mengakses data pribadi. Tidak ada URL lowongan individual yang ditanam sebagai hasil.

- [Indosat](https://careers.ioh.co.id/) menautkan halaman iAccelerate di Ambiz. Cocokkan nama perusahaan, angkatan, periode pendaftaran, tenggat dan keberadaan formulir. ID angkatan berasal dari tautan pemberi kerja. Dua host punya klien terpisah.
- [ITS Career Center](https://careers.its.ac.id/lowongan) memakai lima pencarian publik dan maksimal enam detail. Cocokkan judul, perusahaan, batas waktu, kualifikasi dan tombol lamaran. Hindari tautan login berparameter. Beri tahu pengguna jika akun pelamar diperlukan. Jangan menganggap label lulusan baru menjamin semua jurusan diterima.
- [Mandiri Utama Finance](https://future.muf.co.id/lowongan-kerja) memakai daftar kantor pusat dan pencarian analis. Cocokkan jabatan dan ID tujuan lamaran. Abaikan jalur rekrutmen internal dan jabatan kepala bagian meski judulnya hanya menyebut analis.
- Batas umur verifikasi langsung tujuh hari. Hasil tanpa konfirmasi masuk pemeriksaan. Kegagalan pengambilan tidak menutup posisi. Awal pendaftaran, tanggal indeks melihat iklan dan tanggal publikasi memiliki arti berbeda.
- [Freehire](https://freehire.me/docs/api/data) tetap menggunakan API publik. Pertahankan tautan atribusi. Tautan asli tidak selalu tersedia di paket gratis. Jangan merekonstruksi URL dari ID atau membuka pengalihan untuk menyiasati ketentuan tersebut.

## Audit kode eksternal

Pemeriksaan statis pada revisi berikut. Tidak menjalankan kode pihak ketiga. Tidak ada lisensi kode pihak ketiga yang memberi kewenangan tambahan untuk mengambil data platform.

| Proyek | Hasil dan keputusan |
| --- | --- |
| [depermana12/jobstreet-scraper](https://github.com/depermana12/jobstreet-scraper/blob/9ab506d1b827b351d8b087cb98d6c6475aab284d/src/jobscraper/scraper.py) | Selenium masih memerlukan akses ke halaman JobStreet yang dibatasi. |
| [szuryuu/gha-scrape-job](https://github.com/szuryuu/gha-scrape-job/blob/72b9ce64e8ab7a9c4cffd7e9cdae7e226db94fc8/main.go) | Mengandalkan GraphQL JobStreet. Belum ada izin spesifik untuk antarmuka tersebut. |
| [agamfebryan/linkedin-job-alert](https://github.com/agamfebryan/linkedin-job-alert/blob/0b9a8d670ed7192216923d39096f4d33b5bc0ab6/job_alert.py) | Menggunakan jalur tamu LinkedIn dan akses JobStreet yang tidak memberi izin atau data independen. |
| [cariinkerja.id](https://github.com/jordanmaulana/cariinkerja.id/blob/d57501e6ce80a98773aff65c344ccbcb3f876d84/jobs/scrapers/linkedin.py) | Pencarian LinkedIn melalui halaman web tetap tunduk pada kebijakan akses platform. |
| [matheusfcs](https://github.com/matheusfcs/linkedin-jobs-rss/blob/cd07481d25e4a330bc53e2866c02869198a2d09f/linkedin_rss.py) dan [amonterod](https://github.com/amonterod/linkedin-jobs-rss/blob/65f758534c3a3255b68b9d352cacf8f91129c83f/linkedin_rss.py) | Mengubah hasil pembacaan HTML menjadi RSS. Tidak menyediakan API resmi LinkedIn. |
| [Job Seek](https://github.com/colophon-group/jobseek/tree/42e49e81773801b6cd8971efe2da6b1352b40d87) | API publik, data CC BY-NC 4.0. Pencarian Indonesia via resolve dan search, lalu pengecekan job. Tanggal pertama terlihat dan agregasi jabatan tidak cukup untuk membuktikan lamaran terbuka. |

## Pemeriksaan kualitas

[API Job Seek](https://jseek.co/api/openapi.json) mengembalikan nol perusahaan untuk pencarian actuarial. Pencarian actuary mencakup program Zurich yang pertama kali terlihat 13 Agustus 2026 dan tidak muncul di daftar perusahaan yang diperiksa. Detail Reserving Actuary di situs Zurich meminta lima tahun pengalaman. FedEx Graduate Trainee terindeks tetapi URL karier yang ditemukan mengembalikan 404. Hasil tersebut tidak digunakan untuk menambah angka. API SmartRecruiters dibatasi kebijakan akses. Pemeriksaan Prudential Workday terkendala 429. Tidak ada jalan pintas yang digunakan.

Uji RSS tambahan mencakup Info Loker Banten, Disnakerja dan LokerBUMN. Referensi melalui pemendek URL, iklan dengan persyaratan bertentangan, artikel umum dan hasil tanpa jalur lamaran yang cukup jelas tidak dianggap terverifikasi. Data JobStreet dari RSS serta LinkedIn dari indeks tetap diatribusikan ke penerbit dan sumber pengambilnya secara terpisah.

Dua feed XML proyek LinkedIn di atas memiliki 60 dan 120 entri. Tidak ada entri yang menyebut Indonesia, Jakarta atau Bandung. Dari delapan kueri RSS tambahan Info Loker Banten, 70 artikel menghasilkan 64 URL artikel dan 44 ID JobStreet berbeda. Tidak ada tambahan posisi yang lolos dibanding sampel RSS sebelumnya. Tidak menambah delapan permintaan itu ke jadwal produksi.

[Percobaan pertama](https://github.com/satria-d/satria-d.github.io/actions/runs/52726420822) menunjukkan perbedaan jaringan. Mandiri Utama Finance mengembalikan 403 di GitHub meski ada satu kandidat pada pemeriksaan lokal. Parser tetap tersedia untuk pengujian luring. **MUF tidak dijadwalkan di produksi** dan tidak dihitung. Satu detail ITS mengalami timeout. Jeda antarbacaan ITS dinaikkan menjadi minimal 20 detik dengan batas koneksi delapan detik dan baca 25 detik khusus ITS. Kode 404 atau 410 pada detail tidak menghentikan detail lain kecuali ada instruksi menunggu. Penolakan 403 selalu menghentikan pengambilan pada sumber tersebut.

## Metode pengukuran

Gunakan direktori bersih tanpa rahasia, Python 3.12 dan requirements.txt. Jalankan `python scripts/compare-public.py /lokasi/checkout-3139c5a`. Gunakan hanya checkout pembanding tepercaya. Freehire dan RSS dibaca satu kali. Versi lama dan baru memproses respons identik di memori. Tahap ORIGINAL memakai 33 kueri lama. BASELINE memperlihatkan kode lama dengan 38 kueri. MATCHER menggunakan kode baru dengan 38 kueri. Semua tahap ini mencakup RSS yang sudah aktif di PR #7. WITH_PORTALS menambahkan sumber baru. Angka checked pada tiga tahap pertama hanya menghitung iklan indeks yang diperiksa. Ringkasan dan syarat yang diverifikasi langsung dihitung terpisah. Tidak ada penjumlahan dengan jumlah historis.

## Perilaku dan pemulihan

Tes mencakup batas maksimal dibanding minimal pengalaman, gelar profesional, jabatan manajerial, jurusan, kedaluwarsa, keterkaitan formulir dan detail, verifikasi berulang, penolakan host serta sumber yang gagal di tengah pengambilan. Label Graduate Programs dan MT/ODP tetap terpisah. Verifikasi publik tidak sama dengan mencoba mengirim lamaran.

Untuk memulihkan versi kode, buat PR yang membalik perubahan kode di atas main terkini. Pertahankan web/data.enc.json yang paling baru dan jalankan tes lengkap sebelum publikasi. Jangan memulihkan data dari revisi lama. Setelah sinkronisasi, periksa penghitung SYNC_COUNTS dan kesamaan snapshot pada GitHub Pages dan main. Jeda Jooble tetap berlaku.

## Hasil pengukuran 30 Desember 2026

[Uji berpasangan di GitHub Actions](https://github.com/satria-d/satria-d.github.io/actions/runs/52771619433) selesai pukul 21.40 WIB. Sesudah dua percobaan dengan timeout ITS, jeda 20 detik, maksimal satu percobaan ulang dan berhenti pada 429 berhasil memproses empat detail. Satu pengujian berhasil belum membuktikan kestabilan jangka panjang.

| Ukuran | Konfigurasi PR #7 | Kode lama, 38 kueri | Kode baru, 38 kueri | Ditambah Indosat dan ITS |
| --- | ---: | ---: | ---: | ---: |
| Iklan indeks diperiksa | 1.071 | 1.152 | 1.152 | 1.152 |
| Estimasi unik lolos | 32 | 32 | 32 | 35 |
| MT / ODP | 1 | 1 | 1 | 4 |
| Aktuaria | 1 | 1 | 1 | 1 |
| Graduate Programs | 1 | 1 | 1 | 1 |
| Data & BI | 10 | 10 | 10 | 10 |
| Perbankan | 9 | 9 | 9 | 9 |
| Risk & Kredit | 7 | 7 | 7 | 7 |
| Consulting & Advisory | 2 | 2 | 2 | 2 |
| Asuransi | 1 | 1 | 1 | 1 |
| Perlu pemeriksaan terpisah | 11 | 11 | 11 | 11 |

Tambahan 3 posisi atau 9,4% berasal dari Indosat (1) dan ITS (2), semuanya menyebut lulusan baru. Terdapat 32 ringkasan dan 3 detail. Tidak ada tumpang tindih antar-URL setelah penyaringan dan tidak ada tambahan dengan bukti tanggal terbit dalam tujuh hari terakhir. Sebanyak 12 posisi berasal dari LinkedIn melalui Freehire. RSS mencakup 37 artikel dengan 19 ID JobStreet dan satu kandidat yang lolos. Tidak ada kenaikan dari kedua penerbit. Ini hanya sampel indeks, RSS dan dua portal, tidak mencakup semua sumber produksi atau Jooble. Penambahan di sampel tidak menjamin jumlah yang sama setelah digabungkan dengan riwayat.
