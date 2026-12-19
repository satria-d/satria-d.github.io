# Radar Karier 2.0 · otomatisasi pencarian

> Catatan historis untuk sampel pukul 15.33 WIB. Lihat [pengukuran terbaru, perubahan batas dan aktivasi](finance.md) sebelum menggunakan panduan di bawah.

15 Desember 2026 WIB · [PR #1](https://github.com/satria-d/satria-d.github.io/pull/1) · [CI terkini](https://github.com/satria-d/satria-d.github.io/pull/1/checks) · [sampel sebelumnya](coverage.md) · [audit awal](stability.md)

## Rekomendasi

Siap untuk tinjauan pemilik. Tahan rilis sampai disetujui. Sistem dapat mencari, memilih, menyimpan dan menampilkan lowongan secara terjadwal tanpa penyalinan rutin. Empat jalur masih dibatasi. Tidak ada jaminan bahwa seluruh lowongan portal besar ditemukan. Hasil utama adalah perluasan dari lima ke sekitar 32 posisi berbeda pada dua sampel terpisah. Belum ada bukti manfaat jangka panjang atau kelengkapan keseluruhan pasar.

## Bukti yang dapat diperiksa

| Tahap | Konfigurasi | Hasil |
| --- | --- | --- |
| [Produksi awal](https://github.com/satria-d/satria-d.github.io/tree/2429bcf675a3899311114ff5a3555ade0d46220d) | 8 kelompok, 10 tujuan. Tiga perusahaan berbagi status. | Tidak ada hitungan unik yang sebanding. Tidak membuka data produksi. |
| [PR cad1e64](https://github.com/satria-d/satria-d.github.io/tree/cad1e648a812ed396d31d3eb40be67b220715ee0) | 10 pemasok detail, 1 pemantauan agregat, 12 tujuan manual | [Sampel 11.03 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49459782943) menghasilkan 5 kandidat, semua dari Lever dan terkait Jakarta. |
| [Pemeriksaan format](https://github.com/satria-d/satria-d.github.io/actions/runs/49466346767) | Sembilan jalur HTML tercakup konfirmasi pemilik | Lima jalur daftar dan detail terbaca. Empat jalur dihentikan saat akses dibatasi. |
| [Uji 11.57 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49466862779) | HTML publik, JSON-LD, Lever, RSS dan Jobicy. Empat sumber dalam jeda. | 30 URL, 27 kelompok. Danamon belum terbaca, Dealls parsial. |
| [Uji 15.33 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49498143396/job/152381391534) | 19 pemasok detail terkonfigurasi, 15 dicoba, 14 berhasil penuh, 1 parsial. Himalayas terpisah. Jooble nonaktif. | 35 URL, 32 kelompok. Danamon pulih. Dealls menghasilkan 11 tautan meski dua halaman pencarian tidak dikenali. |

**Metode.** [Skrip pada revisi pengukuran](https://github.com/satria-d/satria-d.github.io/blob/832a5ee6d5fd310fb2a559bc6c2c6ebec77f6aee/sample_public.py) memproses hasil publik di memori, tanpa kunci, sandi, riwayat atau penyimpanan lowongan. Empat host yang menolak pemeriksaan awal secara eksplisit dilewati dalam kedua sampel berikutnya. Skrip dan langkah pengumpulan langsung kemudian dihapus. Revisi akhir juga menghapus dua URL pencarian Dealls yang tidak terbaca serta memperketat penanganan tanggal dan halaman login. Angka ini berasal dari revisi pengukuran, belum diukur kembali pada perubahan terakhir. Data berubah antarjam, sehingga selisih tidak bisa seluruhnya dianggap efek kode. Tidak ada A/B serentak dengan produksi. Nilai baru pada sampel dengan riwayat kosong tidak mengukur penambahan terhadap arsip pemilik.

- 14/15 atau 93,3% sukses penuh pada percobaan terakhir. Jika memasukkan semua konektor terkonfigurasi, 14/19 berhasil penuh, 1 parsial dan 4 ditunda. Ini satu putaran, bukan tingkat ketersediaan tahunan.
- 35 tautan lolos syarat dan pemeriksaan tenggat. Ada 32 kombinasi perusahaan, posisi dan kota setelah normalisasi. Selisih 3/35 atau 8,6% adalah potensi tumpang tindih. ID berbeda dalam satu perusahaan bisa saja lowongan berbeda. Tidak ada penghapusan arsip berdasarkan kemiripan.
- Dari 32 kelompok, 14 Data & BI, 14 MT/ODP, 4 Risk & Kredit dan 0 berlabel khusus Aktuaria atau Perbankan. Pemberi kerja bank menyumbang setidaknya tujuh kelompok dari Amar Bank, BCA dan Danamon. Setiap posisi diberi satu kategori utama. Penanda pengalaman eksplisit ada pada 25 kelompok, 7 hanya berdasarkan judul. Sinyal tersebut belum membuktikan kesesuaian semua syarat atau penerimaan lamaran.
- 22 kelompok memiliki tanggal posting. Tiga di antaranya terbit dalam tujuh hari terakhir, 10 kelompok tidak diketahui umurnya. Periode pendaftaran BCA dipisahkan dari tanggal publikasi. Tanggal pertama terlihat tidak digunakan untuk mengisi tanggal posting.
- Lokasi yang disebut dalam perwakilan kelompok mencakup Jakarta 19, Bandung 3, Tangerang 4, Bogor 1, Medan 1, Surabaya 1 dan Semarang 1. Satu posisi bisa mencantumkan beberapa kota. Tidak ada remote yang masuk sampel detail. Tiga sinyal Himalayas tidak dijumlahkan. Tidak ada usaha menambah jumlah hasil dengan melonggarkan batas lokasi global.
- Sumbangan Lever berkurang secara proporsional dari 5/5 ke 6/32. Glints dan Dealls kini menyumbang 22/32. Ketergantungan dua portal ini tetap perlu dipantau.

## Matriks sumber dan batas akses

Konfirmasi pemilik pada 15 Desember 2026 meliputi pembacaan lowongan publik untuk Radar Karier pada sembilan tujuan pertama. Korespondensi, kuota kontraktual, kewajiban atribusi spesifik, batas retensi dan hak redistribusi terpisah belum ditinjau. Konfirmasi ini dipakai untuk HTML dan data terstruktur yang dikirim di halaman publik. Tidak diperluas ke login, cookie sesi, endpoint privat, pengecualian aturan robot, atau izin penyedia lain. Tidak ada akun, kontrak maupun biaya baru. Gunakan hanya untuk tujuan proyek ini.

Batas adalah pengaturan konservatif aplikasi. Kolom terakhir memakai jumlah kelompok yang hanya ditemukan pada sumber itu menurut sampel terakhir. Setiap sumber menyertakan nama dan tautan asli, dengan normalisasi parameter pelacakan untuk pencocokan. Arsip proyek menyimpan detail terbatas dan kutipan secara terenkripsi di riwayat Git. Ciphertext dapat diunduh publik dan tidak dapat ditarik kembali dari salinan lama. Jika ada kewajiban hapus atau batas waktu, hentikan sumber terkait sebelum rilis dan selaraskan retensi. Hindari menerbitkan korespondensi atau data rahasia di PR.

| Papan publik dan metode | Batas lokal per putaran | Kondisi, kualitas dan pemeliharaan | URL cocok / kelompok eksklusif |
| --- | --- | --- | ---: |
| [JobStreet](https://id.jobstreet.com/terms) · HTML dan JSON-LD | 4 dtk, 6 detail | Daftar HTTP 403. Penyebab spesifik belum terkonfirmasi. [SEEK](https://developer.seek.com/) memerlukan persetujuan integrasi, penerimaan baru dijeda saat diperiksa. Tinggi. | Ditunda |
| [LinkedIn](https://www.linkedin.com/jobs/) · pencarian publik | 4 dtk, 6 detail | robots.txt membatasi jalur daftar. Tidak menghubungi URL yang ditolak. Integrasi penerbitan iklan tidak menyediakan pencarian umum. Tinggi. | Ditunda |
| [Glints](https://glints.com/id/explore/aktuaria) · JSON-LD | 3 dtk, 18 detail | 148 tautan terdeteksi. MT, risiko dan Bandung, 14 bertanggal. Rawan perubahan format. Sedang. | 14 / 12 |
| [Kalibrr](https://www.kalibrr.id/) · HTML dan JSON-LD | 4 dtk, 6 detail | Daftar terbaca, detail pertama HTTP 403. Tidak menerbitkan kartu tanpa persyaratan. Tinggi. | Ditunda |
| [Dealls](https://dealls.com/loker/posisi/loker-data-analyst) · JSON-LD | 3 dtk, 16 detail | 35 tautan, 11 cocok bertanggal. Tiga halaman dipertahankan. Dua pencarian tambahan berbasis parameter tidak dikenali. Sedang. | 11 / 10 |
| [BCA](https://karir.bca.co.id/candidate/id/career?experience=Fresh+Graduate) · HTML | 3 dtk, 9 detail | 9 detail. Persyaratan, tenggat Indonesia dan lokasi penempatan. Lokasi tes diabaikan. Sedang. | 3 / 3 |
| [Danamon](https://careers.danamon.co.id/search/) · HTML dan microdata | 3 dtk, 10 detail | 10 detail. Laman memakai elemen deskripsi dan lokasi khusus. Terbaca setelah perbaikan. Sedang. | 1 / 1 |
| [BNP Paribas](https://group.bnpparibas/en/careers/all-job-offers/indonesia) · HTML | 4 dtk, 6 detail | HTTP 403 saat membaca robots.txt. Pengambilan daftar tidak diteruskan. RSS berita tidak dipakai sebagai lowongan. Tinggi. | Ditunda |
| [Xendit](https://job-boards.greenhouse.io/xendit) · papan web Greenhouse | 3 dtk, 8 detail | 18 tautan, 8 diperiksa. Hanya rute Xendit, tidak mengakses API internal atau mengirim lamaran. Sedang. | 0 / 0 |

Semua konektor terjadwal mengikuti jadwal enam jam, waktu eksekusi aktual bergantung pada GitHub. Setiap host membaca aturan robot sebelum halaman. Jeda yang lebih ketat diutamakan. Kegagalan sementara memiliki maksimal dua pengulangan dengan jeda eksponensial dan variasi acak. Penolakan atau larangan menunda setidaknya 24 jam, kegagalan lain mulai enam jam dan naik hingga 72 jam. Retry-After lebih lama diutamakan. Tidak ada pengulangan langsung setelah 403. Saat ditolak, sumber lain berjalan independen. Sistem tidak menjamin adanya jalur alternatif untuk setiap lowongan. Jooble dapat memperluas pencarian lintas penerbit setelah diaktifkan, tanpa jaminan mencakup portal yang ditolak.

| Feed dan akses | Entri diperiksa | URL / eksklusif | Cakupan, beban dan biaya |
| --- | ---: | ---: | --- |
| GoTo Group | 30 | 1 / 1 | Data & BI Jakarta |
| Amar Bank | 57 | 3 / 3 | Kredit dan data Jakarta |
| ATI Business Group | 16 | 1 / 1 | Data & BI Jakarta |
| Ninja Van | 120 | 0 / 0 | Regional, nilai lokal belum terbukti |
| Lalamove | 129 | 0 / 0 | Regional, nilai lokal belum terbukti |
| Nium | 38 | 0 / 0 | Fintech, nilai lokal belum terbukti |
| PayJoy | 27 | 1 / 1 | Program awal karier Jakarta |
| [Jobicy](https://jobicy.com/jobs-rss-feed) | 7 | 0 / 0 | JSON publik, batas lokal 1/detik, maksimal tiga halaman dan 100 ID status, jendela tujuh hari. Beban sedang. |
| [We Work Remotely](https://weworkremotely.com/remote-job-rss-feed) | 176 | 0 / 0 | RSS manajemen dan keuangan. Satu feed per siklus dengan atribusi. Beban sedang. |
| [Remotive](https://remotive.com/remote-jobs/rss-feed) | 0 | 0 / 0 | RSS data. Satu feed per siklus dengan atribusi tanpa distribusi ulang. Respons kosong valid, kontribusi belum terbukti. |
| [Himalayas](https://himalayas.app/api) | 23 | Di luar total | 3 indikasi Data & BI dari tiga pencarian. Tanpa arsip. Beban rendah. |
| [Jooble ID](https://id.jooble.org/api/about) | Belum aktif | Belum diukur | REST regional dengan kunci, maksimal 6 pencarian per jendela enam jam. Kuota gratis 100 permintaan per hari per kunci. Kesepakatan publikasi dan retensi perlu diperiksa saat pendaftaran. |

Tujuh baris pertama menggunakan [Lever Postings API](https://github.com/lever/postings-api) untuk posting published. Tanpa autentikasi pembacaan atau pembayaran baru. Tidak ada kuota GET numerik yang dijadikan asumsi. Permintaan satu per satu dengan jeda minimal satu detik antarpermintaan dan penghentian bersama ketika host menolak. Beban per papan rendah, risiko gangguan bersama tinggi. Feed remote menggunakan akses tanpa kunci dan atribusi ke sumber. Hanya Indonesia atau penanda global yang jelas yang diterima. [Ketentuan Himalayas](https://himalayas.app/terms) mensyaratkan penghapusan posisi kedaluwarsa. Hanya jumlah per kategori dan tautan pencarian ditampilkan, tanpa arsip atau tombol lamaran.

### Opsi lain yang dievaluasi

| Opsi | Alasan dan ketergantungan |
| --- | --- |
| [Greenhouse](https://docs.greenhouse.io/job-board.html) di luar Xendit | GET tanpa autentikasi tidak menjamin hak agregasi semua pemberi kerja. Perlu izin sesuai papan. |
| [Ashby](https://developers.ashbyhq.com/docs/integration-partners) | Gunakan feed mitra yang disetujui. Agregasi Job Postings API tidak didukung. |
| [SmartRecruiters](https://developers.smartrecruiters.com/docs/partners-job-board-api), Cermati | API mitra terkait publikasi pelanggan. Perlu kredensial dan lingkup kerja sama. Potensi risiko dan kredit. |
| Workday, bank dan asuransi lain termasuk Allianz dan AXA | Tinjau ekspor resmi atau izin per perusahaan. Endpoint aplikasi internal tidak dipakai. Prioritas aktuaria dan program perbankan. |
| [Adzuna](https://developer.adzuna.com/docs/terms_of_service) | Perlu akun, persyaratan atribusi dan konfirmasi cakupan ID serta biaya setelah evaluasi. |
| [Karirhub](https://paskerid.kemnaker.go.id/news/73) dan [ITB](https://karir.itb.ac.id/vacancy) | Potensi Indonesia dan Bandung. Belum terkonfirmasi akses feed agregasi. Tinjau kerja sama institusi. |

Ketersediaan, volume unik Indonesia, interval penerbitan, kualitas data, batas dan tarif yang tidak terdokumentasi untuk opsi ini masih belum diketahui. Biaya pemeliharaan cenderung sedang untuk feed terstruktur dan tinggi untuk koneksi per institusi. Tiga pintasan lama Karirhub, ITB dan Cermati tidak lagi didaftarkan dalam siklus baru. Tautan arsip versi lama tetap bisa dibaca.

### Aktivasi opsional Jooble Indonesia

1. Pemilik dapat mendaftar sekali di [portal regional](https://id.jooble.org/api/about) dengan situs proyek dan alamat surel sendiri. Periksa syarat penggunaan termasuk penyimpanan terenkripsi. Jangan meneruskan kunci melalui chat, kode atau tiket.
2. Bila disetujui, pemilik menyimpan kunci regional sebagai Actions secret bernama `JOOBLE_ID_KEY` pada repositori atau environment github-pages. Tidak ada kunci yang dibuat atau diubah selama pekerjaan ini.
3. Hanya pada sinkronisasi main yang sudah disetujui, kunci diteruskan ke kolektor. Tanpa kunci, pemasok dilewati. [REST ID](https://help.jooble.org/id/support/solutions/articles/60000922689-cara-menghubungkan-ke-jooble-rest-api) memerlukan kunci pada jalur URL. Permintaan hanya menuju host regional melalui HTTPS tanpa redirect. Tidak ada URL permintaan atau teks pengecualian di log.
4. Periksa status pada dashboard setelah sinkronisasi. Respons berupa cuplikan. Tanggal pembaruan bukan tanggal posting. Enam pencarian, maksimal tiga upaya per pencarian, dengan jeda enam jam yang disimpan pada sinkronisasi normal. Pantau kuota bila run terputus sebelum status tersimpan atau kunci digunakan di tempat lain. Pengujian lokal hanya memakai kunci sintetis.

## Arsitektur, risiko dan verifikasi

| Masalah dan dampak | Perubahan dan berkas | Verifikasi |
| --- | --- | --- |
| Sumber lama hanya berupa pintasan, format portal berbeda | radar/boards.py dan radar/collect.py menerapkan daftar host dan pola jalur per sumber, prioritas posisi, rotasi sebagian kapasitas serta pembacaan JSON-LD dan HTML pemberi kerja. | Halaman publik diukur dua kali setelah pemeriksaan format. tests/test_automation.py mencakup sembilan papan dan tujuh perusahaan Lever. |
| Penolakan atau perubahan markup bisa menyamarkan hasil parsial | radar/http_client.py membedakan penolakan, jaringan, timeout, kode HTTP dan kegagalan baca. sync_jobs.py memisahkan tugas dan meneruskan jeda. radar/jooble.py opsional. | tests/test_pipeline.py, tests/test_coverage.py dan tests/test_automation.py menguji 403, 404, 429, 5xx, redirect, aturan robot, jaringan, jeda, pemulihan dan semua sumber gagal. Pengujian default tidak mengakses situs lowongan. |
| Persyaratan dan jabatan beragam, arsip bisa tertimpa | radar/core.py memperluas variasi jabatan dan bahasa, memeriksa pengalaman serta format bidang. URL lama, waktu penemuan, bukti lama saat penutupan dan kolom yang tidak terisi dilindungi. | Tenggat, tanggal rusak, lokasi tes, judul sama, arsip dan identitas URL diuji. Kegagalan dan hilangnya iklan dari pencarian tidak menutup posisi. |
| Duplikat lintas portal dan ketidakpastian sulit terlihat | web/model.mjs, web/app.mjs dan web/index.html mengelompokkan alias perusahaan, mempertahankan tautan lain, menambahkan filter Jabodetabek, status aksesibilitas saat pembaruan serta perkiraan kontribusi eksklusif. | tests/model.test.mjs dan tests/browser.py menguji identitas, usia, lokasi, data kosong, sandi salah, ETag, pergantian snapshot, putus jaringan dan kunci sesi. Statistik dihitung per pencarian. Kartu bisa lebih banyak karena nomor rekrutmen dipertahankan. |
| Risiko kredensial dan publikasi | .github/workflows/pages.yml hanya memberikan kunci opsional pada langkah sinkronisasi. scripts/sync-encrypted.mjs memeriksa kebocoran penanda, identitas arsip dan dekripsi balik sebelum penggantian atomik. | tests/sync.test.mjs dan tests/deployment.test.mjs mencakup interupsi, perubahan sah, kunci yang dipantulkan, benturan Git, artefak tidak aman serta rollback khusus kode. |
| Panduan lama berpotensi disalahartikan | README.md, docs/stability.md dan docs/coverage.md menunjuk ke dokumen ini. | [Diff PR](https://github.com/satria-d/satria-d.github.io/pull/1/files) tidak boleh mengandung perubahan web/data.enc.json. |

[GitHub Actions untuk kode akhir](https://github.com/satria-d/satria-d.github.io/actions/runs/49499062920) meluluskan 53 tes Python dan 21 Node, browser serta pemeriksaan paket. prepare dan publish dilewati. Versi cad1e64 memiliki 35 dan 19 tes. npm audit serta pip-audit terhadap requirements.txt tidak melaporkan kerentanan yang diketahui saat pemeriksaan. Tidak ada dependensi aplikasi baru sejak cad1e64.

Enkripsi tetap AES-256-GCM, PBKDF2-SHA256 600.000 iterasi, salt 32 byte dan nonce 12 byte. Browser menyimpan sandi dalam memori sesi. Penguncian membersihkan tampilan dan membatalkan permintaan. Tidak ada penyimpanan aplikasi ke localStorage atau sessionStorage. Hanya ciphertext yang boleh berada di cache HTTP. Sandi lemah rentan ditebak secara luring. Kode berbahaya dengan akses tulis ke halaman dapat membaca masukan, sehingga proteksi main dan review kode menjadi prioritas. Main belum dilindungi saat pemeriksaan. Pengetatan aturan harus mempertimbangkan commit bot terbatas pada data. Pengaturan repositori tidak diubah.

### Pengukuran browser lokal

Chromium 158, server loopback, 240 rekaman sintetis, ciphertext 215.479 byte, tinggi 844 px. Tujuh refresh setelah login per ukuran. Perbandingan kode web cad1e64 dengan revisi baru menggunakan fixture yang sama ukurannya.

| Lebar | Median klik sampai tombol aktif, lama → baru | Total waktu tugas, lama → baru | Heap JS versi baru, awal → akhir |
| --- | --- | --- | --- |
| 1366 px | 4,6 → 3,6 ms | 25,2 → 29,8 ms | 2530 → 2546 KiB |
| 390 px | 2,4 → 2,5 ms | 20,5 → 20,5 ms | 2559 → 2575 KiB |
| 320 px | 2,4 → 2,4 ms | 19,4 → 33,8 ms | 2559 → 2575 KiB |

Masing-masing versi mendapat 7 respons 304, 0 isi dataset tambahan dan 0 derivasi kunci tambahan per ukuran. Penghitung waktu kedaluwarsa berikutnya menggantikan pemindaian semua baris saat respons tidak berubah. Ada kenaikan waktu tugas terutama di 320 px. Pengukuran singkat belum membuktikan percepatan keseluruhan atau stabilitas memori jangka panjang. Belum menguji perangkat fisik, Safari, trafik produksi dan data pribadi.

## Rilis, pemulihan dan tindak lanjut

1. Sebelum rilis, konfirmasi risiko retensi dan cakupan, periksa hasil CI di kepala PR, catat SHA main dan hash ciphertext terkini, serta verifikasi hak commit bot dan pengaturan environment. Jangan gabungkan tanpa persetujuan pemilik.
2. Setelah persetujuan, merge kode melalui PR. Push kode memakai ciphertext yang ada. Sinkronisasi berikutnya di main menjalankan pengumpulan, enkripsi dan commit khusus data. Push bot dengan GITHUB_TOKEN tidak memicu workflow push baru. Pembuatan paket dan publikasi harus selesai di run yang sama. Periksa ID artefak dan revisi terkini. Jika main berubah, jangan menjalankan ulang paket yang lama.
3. Periksa halaman kunci, riwayat, tautan, filter dan waktu sinkronisasi. Tinjau selama 7–14 hari jumlah tautan baru, posisi unik, umur, kontribusi kota serta kegagalan per host. Prioritaskan feed resmi asuransi untuk aktuaria. Alternatif empat portal dibatasi memerlukan feed atau jalur mitra yang dinyatakan boleh. Hindari klaim cakupan lengkap hingga ada pembanding.
4. Bila regresi muncul, buat branch pemulihan dari main terkini. Ambil hanya berkas kode yang bermasalah dari revisi sehat dan pertahankan web/data.enc.json terkini. Ulangi pengujian dan minta persetujuan PR pemulihan. Jangan force-push atau memulihkan seluruh direktori web. Bila data dicurigai rusak, simpan kedua ciphertext untuk rekonsiliasi terpisah.

Deployment nyata, persetujuan environment dan autentikasi bot produksi tidak dijalankan pada PR. Masih ada selang waktu antara pemeriksaan SHA terakhir dan penerimaan deployment oleh Pages. Panduan pengujian dapat dilihat di [README](../README.md).
