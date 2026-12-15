# Radar Karier 2.0 · cakupan dan tinjauan kedua PR #1

> Catatan historis. Untuk konfigurasi, izin dan hasil uji terkini, gunakan [laporan otomatisasi](automation.md).

15 Desember 2026 WIB · [PR dan pemeriksaan terbaru](https://github.com/satria-d/satria-d.github.io/pull/1/checks) · [audit awal dan kegagalan Actions](stability.md) · [kode PR sebelum tinjauan](https://github.com/satria-d/satria-d.github.io/tree/f12dd9bad06cc9c1306e482a0b44beed8eea25d9)

## Keputusan untuk pemilik

**Siap ditinjau. Tunda rilis sampai risiko cakupan diterima.** Pada dua perusahaan yang dapat dibandingkan langsung, hasil penyaringan naik dari tiga ke empat kandidat. ATI menambah satu. Kelimanya terkait Jakarta. Belum ada bukti bahwa kehilangan cakupan JobStreet, LinkedIn dan Glints sudah tertutup. Tidak ada data pembanding yang setara untuk tiga portal tersebut. Tidak ada akses ke isi riwayat produksi, sandi, atau repositori privat lama.

Risiko terbesar adalah ketergantungan pada satu penyedia. Seluruh lima kandidat berasal dari Lever. Dua indikasi remote dari Himalayas ditampilkan terpisah dan mungkin tumpang tindih. Prioritaskan izin sumber Indonesia untuk Bandung, aktuaria dan program MT/ODP sebelum menambah lebih banyak feed global.

## Arsitektur dan perubahan cakupan

| Kelompok | main pada awal audit | Awal PR | Usulan saat ini |
| --- | --- | --- | --- |
| LinkedIn, JobStreet, Glints | Pembacaan web otomatis dengan risiko penolakan | Manual | Manual, tautan pencarian dengan label bidang atau lokasi |
| Kalibrr, Dealls, BCA, Danamon, BNP Paribas | Otomatis, tiga perusahaan dalam satu status | Lima status otomatis | Manual sampai izin penggunaan agregator jelas |
| Xendit melalui Greenhouse | Tidak ada | Otomatis | Manual sampai izin jelas |
| GoTo Group dan Amar Bank | Lever | Lever | Lever dengan lokasi negara, aturan pengalaman baru dan pembatasan bersama |
| ATI Business Group, Ninja Van, Lalamove, Nium, PayJoy | Tidak ada | Tidak ada | Lima papan Lever tambahan |
| Jobicy, We Work Remotely, Remotive | Tidak ada | Tidak ada | API JSON dan dua RSS, tersaring untuk Indonesia atau global |
| Himalayas | Tidak ada | Tidak ada | Hitung kandidat otomatis dan tautkan ke pencarian. Tanpa salinan posisi |
| Karirhub, ITB Career Center, Cermati | Tidak ada | Tidak ada | Tiga tujuan pencarian manual |
| Total konfigurasi | 10 tujuan otomatis dalam 8 kelompok | 8 otomatis, 3 manual | 10 pemasok detail di 4 host, 1 pemantauan agregat, 12 manual |

Jumlah konfigurasi tidak mengukur banyaknya kesempatan. Pencarian manual tidak mengirim permintaan dari pengumpul. Hasil lama tetap disimpan dan dapat kedaluwarsa tanpa konfirmasi. Perubahan dari awal PR juga mengurangi enam integrasi otomatis lain karena izin penggunaan ulang belum terverifikasi. Itu keputusan konservatif yang bisa dibalik setelah izin terdokumentasi.

Empat pekerja menjalankan pengumpulan. Semua perusahaan Lever berjalan bergantian di satu klien. Setiap sumber menghasilkan daftar tervalidasi dan status. Python menggabungkannya dengan riwayat dalam berkas sementara. Node memeriksa identitas, mengenkripsi, menguji dekripsi balik dan mengganti berkas secara atomik. Browser hanya meminta berkas terenkripsi dari asal sendiri. Dua tahap produksi dipisahkan dari pengujian PR. Tidak ada layanan baru, akun baru, atau perubahan format enkripsi.

## Pengukuran langsung

[Sampel hanya-baca 11.03 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49459782943/job/152253683749) menggunakan [pembanding satu kali](https://github.com/satria-d/satria-d.github.io/blob/65688301cd2902c621855d71ac538aca2f059a44/coverage_sample.py). Pengujian ini menggunakan respons publik di memori dan mencatat angka agregat. Pemicu uji langsung dan skrip sementara sudah dilepas dari CI. Perbandingan memakai penyaring lama pada **respons yang sama** untuk dua papan lama, termasuk perilaku lokasi lama.

| Sumber | Entri dibaca | Indikasi lokasi cocok | Lolos aturan awal PR | Lolos aturan baru |
| --- | ---: | ---: | ---: | ---: |
| GoTo Group | 30 | 19 | 0 | 1 |
| Amar Bank | 57 | 57 | 3 | 3 |
| ATI Business Group | 16 | 16 | — | 1 |
| Ninja Van | 120 | 2 | — | 0 |
| Lalamove | 133 | 4 | — | 0 |
| Nium | 38 | 1 | — | 0 |
| PayJoy | 27 | 5 | — | 0 |
| We Work Remotely | 182 | Tidak dicatat | — | 0 |
| Jobicy | 7 | Tidak dicatat | — | 0 |
| Remotive RSS umum | HTTP 404 | — | — | — |

- Pada 87 entri yang sebanding, ada 3 URL unik sebelumnya dan 4 sekarang. Di seluruh sampel berhasil dibaca 610 entri, termasuk 421 dari Lever dan 104 dengan indikasi lokasi Indonesia atau global di Lever. Ada 5 URL unik dan 5 kombinasi perusahaan, jabatan dan kota setelah normalisasi. Duplikasi teramati 0 dari 5. Ukuran sampel kecil. URL unik tidak menjamin satu rekrutmen unik.
- Data & BI naik dari 2 menjadi 4 pada cakupan yang diperluas. Risk & Kredit tetap 1. Empat kandidat punya penanda pengalaman dari teks, satu dari judul. Jakarta 5, Bandung 0. Tidak ditemukan kandidat berlabel MT/ODP, Aktuaria atau Perbankan tersendiri dalam sampel. Kategori peran tunggal dapat menyembunyikan sektor pemberi kerja. Angka ini belum diverifikasi satu per satu terhadap syarat pelamar.
- Tanggal posting yang diketahui 0 dari 5. Tidak ada perkiraan usia dari waktu pertama kali dilihat, tanggal pembuatan internal atau pembaruan. Jumlah yang benar-benar baru dibanding arsip produksi belum diketahui.
- Keberhasilan pembacaan pertama 9 dari 10. [Uji 11.06 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49460346434) mendapatkan XML sah berisi nol entri dari RSS kategori data Remotive, pengganti feed umum yang 404. Dua pengukuran terpisah tidak membuktikan ketersediaan 100% atau tingkat keberhasilan jangka panjang.
- [Uji terpisah 11.09 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49460629220) pada Himalayas dengan negara ID, Entry-level dan halaman pertama masing-masing kata analyst, actuarial, trainee menghasilkan 23 ID unik, 2 kandidat Data & BI setelah pemeriksaan kedaluwarsa dan bidang. Tidak ada detail yang disimpan. Tautan membuka pencarian di situs asal sehingga hasil dapat berubah.
- Panel **Sumber & sinkron** mengukur keberhasilan dari pemasok detail yang dicoba, jeda, URL relevan yang teramati, URL baru terhadap riwayat, bukti pengalaman dan jumlah tanggal tersedia. Pembaruan status lama, sumber manual dan pemantauan Himalayas dikeluarkan dari hitungan peluang. Sumber dapat berhasil mengembalikan nol hasil. Hasil parsial ditandai. Status per sumber lebih bermakna dibanding waktu sukses global.

## Dasar akses dan pilihan integrasi

Evaluasi teknis per 15 Desember 2026. “Belum diketahui” berarti angka, harga atau izin belum dikonfirmasi sehingga tidak digunakan sebagai dasar otomasi. Relevansi di luar sampel adalah penilaian kualitatif. Tidak ada jaminan waktu aktif atau frekuensi penerbitan. Jadwal aplikasi meminta sinkronisasi tiap enam jam, yang bisa terlambat. Semua koneksi otomatis mengikuti robots.txt, pembatasan sumber dan Retry-After. Periksa kembali syarat sebelum perluasan atau distribusi.

| Sumber dan dokumentasi | Hak akses, biaya dan batas | Sasaran, pembaruan dan pemeliharaan |
| --- | --- | --- |
| [Lever Postings API](https://github.com/lever/postings-api) | Izin eksplisit untuk posting published. GET tanpa kunci, biaya baca dan kuota GET numerik tidak disebut. Tidak memakai fitur lamaran. XML khusus pemberi kerja perlu aktivasi tersendiri. | 7 papan pada tabel, lowongan Indonesia terukur. Baca daftar setiap siklus. Beban rendah, ketergantungan host tinggi. |
| [Jobicy](https://jobicy.com/jobs-rss-feed) | Penggunaan di aplikasi sendiri dengan kredit dan tautan asli. Akses publik tanpa kunci, gunakan batas konservatif 1 permintaan/detik per IP, termasuk status. | Jendela tujuh hari, hingga 3 halaman berisi maksimal 100 entri per halaman, status hingga 100 ID lama per siklus. Prioritas junior, cakupan Indonesia belum terbukti. Beban sedang, unknown tetap belum terkonfirmasi. |
| [We Work Remotely](https://weworkremotely.com/remote-job-rss-feed) | RSS terbuka dengan tautan kembali dan atribusi. Tanpa akun atau pembayaran yang diminta. Kuota numerik tidak dicantumkan. | Manajemen dan keuangan global. Satu feed per siklus. Risiko perubahan tag XML dan wilayah. Beban sedang. |
| [Remotive](https://remotive.com/remote-jobs/rss-feed) | RSS diperbolehkan di aplikasi sendiri dengan nama dan URL sumber. Tidak disalurkan ke agregator lain. Tanpa kunci atau tarif RSS tertera. [Aturan robot](https://remotive.com/robots.txt) membatasi jalur API. | RSS kategori data sekali per siklus. Nol entri pada uji pengganti. Reliabilitas belum terbukti, beban sedang. |
| [Himalayas API](https://himalayas.app/api) dan [pasal 113](https://himalayas.app/terms) | Gratis tanpa kunci, kuota anonim lebih rendah dari 60/menit dan 10.000/hari dengan kunci. Atribusi, URL lamaran asli, larangan redistribusi dan penghapusan saat kedaluwarsa. | Tiga pencarian per siklus. Cache sumber dapat menunda hasil. Hanya angka dan tautan pencarian, tanpa tombol lamaran, arsip atau penandaan sebagai hasil baru. Beban rendah. |
| [JobStreet](https://id.jobstreet.com/terms) dan [SEEK](https://developer.seek.com/) | Otomasi memerlukan izin. Integrasi mitra harus disetujui dan penerimaan baru dijeda saat diperiksa. Biaya, kuota dan hak pencarian kembali perlu kesepakatan. | Potensi tinggi lokal. Pencarian Jakarta dan Bandung manual. Integrasi mitra kompleks. |
| [LinkedIn](https://www.linkedin.com/legal/user-agreement) dan [Job Posting API](https://learn.microsoft.com/en-us/linkedin/talent/job-postings/api/overview) | Akses mitra penerbitan tidak memberikan hak memanen hasil pencarian. Syarat, biaya dan kuota tergantung produk. | Potensi tinggi data dan banking. Gunakan pencarian atau pemberitahuan resmi pengguna. Tidak mengakses akun atau surel. |
| [Glints](https://assets.glints.com/docs/GlintsTermsAndConditions.pdf) | Perlu izin tertulis untuk pengambilan otomatis. Feed agregasi, biaya dan batas belum terverifikasi. | Potensi tinggi lulusan baru. Pencarian manual Bandung dan Jakarta, tunggu mitra. |
| [Greenhouse](https://docs.greenhouse.io/job-board.html) dan [Xendit](https://job-boards.greenhouse.io/xendit) | GET papan tanpa kunci, pembatasan trafik dapat berlaku. Izin agregasi ulang dan tarif pihak ketiga belum jelas. | Fintech potensial. Papan perusahaan manual, konektor lama hanya diuji secara lokal dengan data buatan. Beban teknis rendah setelah izin. |
| [Ashby](https://developers.ashbyhq.com/docs/integration-partners) | Tidak mendukung agregator yang memakai Job Postings API. Evaluasi feed mitra atau API resmi dengan persetujuan, tarif dan kuota sesuai perjanjian. | Cakupan ID belum diukur. Beban integrasi dan pembaruan mengikuti kontrak. |
| [SmartRecruiters](https://developers.smartrecruiters.com/docs/posting-api) dan [Job Board API mitra](https://developers.smartrecruiters.com/docs/partners-job-board-api) | Posting API untuk situs karier pelanggan. Jalur mitra melayani publikasi yang dibeli pelanggan. Perlu kredensial dan cakupan persetujuan mitra. Tarif dan kuota sesuai kontrak. | Cermati relevan untuk risiko dan fintech. Manual. Integrasi sedang hingga tinggi. |
| [Workday](https://doc.workday.com/workday-education/en-us/course-manuals/recruiting-for-administrators/career-sites.html) | Tergantung izin pemberi kerja dan akses tenant. Tidak memakai endpoint internal. Kuota dan biaya belum diketahui. | Potensi institusi keuangan, cakupan dan interval belum diukur. Beban tinggi per perusahaan. |
| [Kalibrr](https://www.kalibrr.id/) dan [Dealls](https://dealls.com/) | Belum ditemukan izin agregasi, kunci resmi, tarif atau batas terbuka yang dapat diterapkan. | Potensi tinggi posisi analis di Indonesia. Manual, HTML mudah berubah. |
| [BCA](https://karir.bca.co.id/), [Danamon](https://careers.danamon.co.id/content/Fresh-Graduate/?locale=bs_ID), [BNP Paribas](https://group.bnpparibas/en/rss) | Belum ada izin feed lowongan yang dikonfirmasi. RSS berita tidak dijadikan feed lowongan. Tarif, akses dan batas belum diketahui. | Perbankan dan program lulusan, prioritas tinggi untuk izin ekspor XML/JSON. Manual, interval tiap perusahaan berbeda. |
| [Karirhub dan kemitraan Kemnaker](https://paskerid.kemnaker.go.id/news/73), [ITB Career Center](https://karir.itb.ac.id/vacancy) | Portal publik dan kerja sama institusi. Belum terverifikasi izin API agregator, kredensial, biaya atau kuota. | Target Indonesia dan lulusan Bandung. Manual, ketentuan tiap institusi perlu dikonfirmasi. |
| [Jooble Indonesia](https://help.jooble.org/id/support/solutions/articles/60001448238-dokumentasi-rest-api) dan [batas akses](https://help.jooble.org/en/support/solutions/articles/60001448238) | Perlu registrasi dan kunci regional. Paket gratis hingga 100 permintaan/hari/kunci negara. Pastikan atribusi, hak arsip dan persetujuan penggunaan sebelum integrasi. | Prioritas uji berikutnya untuk pencarian lintas perusahaan di Indonesia. Hasil, duplikasi dan usia belum terukur. Beban sedang. |
| [Adzuna](https://developer.adzuna.com/docs/terms_of_service) | Kunci evaluasi lewat registrasi. Atribusi, batas akun, perjanjian dan kemungkinan biaya sesuai penggunaan. | Dukungan Indonesia belum terkonfirmasi. Tunda sampai cakupan dan biaya jelas. |

## Hasil tinjauan independen dan berkas yang berubah

| Prioritas dan masalah | Dampak dan perubahan | Bukti uji |
| --- | --- | --- |
| P0 · penolakan dan kebijakan per host | Klien terpisah bisa mengulang permintaan setelah penolakan. radar/http_client.py, sync_jobs.py dan requirements.txt menambahkan Protego untuk pola wildcard, jeda per host, dua pengulangan maksimum untuk gangguan sementara dengan variasi acak, dan penghentian setelah penolakan. Penolakan menunggu mulai 24 jam, gangguan lain 6 jam, hingga 72 jam atau lebih sesuai Retry-After. | tests/test_pipeline.py dan tests/test_coverage.py menguji 403 JobStreet secara simulasi, 404 satu papan, 429, 5xx, timeout, redirect, robots gagal, pemulihan dan nol permintaan ke seluruh sumber manual. |
| P0 · riwayat bisa terganti tanpa mengubah jumlah | radar/core.py dan scripts/sync-encrypted.mjs menjaga URL asli dan waktu penemuan menurut indeks. Perubahan identitas pada URL lama menambah baris. Bila semua pemasok detail gagal, daftar dan waktu sukses harus identik. Berkas sementara diperiksa sebelum penggantian atomik. | tests/sync.test.mjs memeriksa sandi salah, interupsi, perubahan identitas, pencatatan rahasia dan gangguan total. Tes Python meliputi benturan URL, riwayat rusak dan kegagalan penggantian berkas. |
| P0 · pengulangan workflow dapat menerbitkan paket lama | .github/workflows/pages.yml memeriksa kepala main sebelum koleksi, sebelum deploy dan sebelum percobaan ulang. Push data normal menolak riwayat bercabang. Hanya web/data.enc.json yang boleh masuk commit otomatis. scripts/check-pages.mjs menolak berkas tambahan, symlink dan Base64 rusak. | tests/deployment.test.mjs menjalankan potongan workflow pada Git lokal sementara dengan protokol file saja. Menguji konflik, pemisahan hak, revisi kedaluwarsa dan paket rusak. Uji artefak mensyaratkan ID tepat. Tidak ada push produksi. |
| P1 · lowongan terlewat, tanggal dan penutupan keliru | radar/collect.py, radar/feeds.py, radar/core.py dan sync_jobs.py memisahkan sumber manual dari API/RSS, membaca negara ID, memeriksa indikasi pengalaman dan memisahkan penutupan eksplisit dari hasil kosong. defusedxml membatasi XML berbahaya. Status Jobicy hanya berlaku untuk ID yang diminta. | Sampel publik dan pengujian format, pagination, hasil parsial, status unknown, tenggat WIB, indikator pengalaman serta lokasi remote. |
| P1 · kartu dengan judul sama dan tautan sumber hilang | web/model.mjs membedakan tautan rekrutmen berbeda pada sumber yang sama. web/app.mjs, web/index.html dan web/style.css memuat tautan silang, peringatan sumber manual, indikator pengalaman dan hasil per pemasok. | tests/model.test.mjs dan tests/browser.py menguji arsip, URL aktif lain, filter, layar sempit, penguncian sesi dan perubahan isi terenkripsi. |
| P2 · dokumentasi dan hasil lama berpotensi disalahartikan | README.md, docs/stability.md dan laporan ini membedakan audit awal, pengukuran sumber dan cara rilis terkini. | Periksa [perubahan PR](https://github.com/satria-d/satria-d.github.io/pull/1/files) dan pastikan data tidak termasuk. |

### Batas keamanan dan CI

[Verifikasi kode 8b0a38b](https://github.com/satria-d/satria-d.github.io/actions/runs/49461622558) lulus dengan 35 tes Python dan 19 Node, Chromium pada tiga lebar serta paket Pages. Dua pekerjaan produksi dilewati. Sebelum tinjauan kedua ada 17 tes Python dan 14 Node. Perintah ada di [README](../README.md). npm audit dan pip-audit terhadap requirements.txt tidak menemukan kerentanan yang diketahui saat uji lokal. Ini belum mencakup seluruh rantai pasok sistem operasi, runner atau semua alat pengujian.

- PR hanya membaca kode. Kredensial checkout tidak disimpan. Saat rilis yang disetujui, prepare mendapat hak tulis isi dan kredensial sinkronisasi hanya di langkah terkait. Publish mendapat hak Pages dan OIDC tanpa hak tulis kode. Environment prepare memakai [deployment false](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax-for-github-actions#jobsjob_idenvironment) agar tidak mencatat deployment kedua. Tinjau aturan environment khusus sebelum rilis.
- Push kode ke main menggunakan snapshot yang sudah ada. Jadwal atau pemicu manual main mengizinkan sinkronisasi. [Push dengan GITHUB_TOKEN](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow) tidak memicu workflow push berikutnya. Karena itu paket dibuat, diperiksa dan diterbitkan dalam eksekusi yang sama. Revisi paket mengikuti commit data yang berhasil didorong. SHA pemicu di antarmuka Actions bisa lebih lama. Tanpa push yang berhasil, langkah publikasi tidak berjalan.
- Masih ada celah waktu singkat setelah pemeriksaan revisi terakhir hingga layanan Pages menerima permintaan. Izin bot, autentikasi GitHub, aturan environment, visibilitas artefak dan deploy sebenarnya belum diuji ujung ke ujung. Jika main sudah berubah, hentikan pengulangan run lama.
- AES-256-GCM dengan PBKDF2-SHA256 600.000 iterasi dipertahankan. Python tidak menerima sandi atau seed dalam environment. Log kolektor hanya memuat status umum dan angka. Data sementara berada di luar web. Uji memakai penanda buatan untuk mendeteksi kebocoran. Sandi sesi ada di memori sampai dikunci atau halaman ditinggalkan. Hindari perangkat bersama tanpa mengunci. Cache berisi ciphertext publik yang dapat diuji tebak sandi secara luring.
- main belum dilindungi saat pemeriksaan. Prioritaskan review wajib untuk kode dan workflow. Rancang izin commit data bot secara terbatas sebelum mengaktifkan aturan yang dapat memutus sinkronisasi. Jangan memberikan pengecualian umum kepada bot. Pengaturan repositori tidak diubah.

### Pengukuran ulang browser

Chromium lokal, tinggi 844 px, 240 baris sintetis dan 215.391 byte terenkripsi, server loopback dengan ETag, tujuh refresh setelah membuka sesi untuk masing-masing lebar. Perbandingan memakai berkas web PR sebelum tinjauan kedua dan kode baru dengan fixture berukuran sama. Angka adalah median dari klik hingga tombol aktif. Waktu tugas adalah akumulasi TaskDuration selama tujuh refresh.

| Lebar | Median awal PR → sesudah | Total waktu tugas awal → sesudah | Heap JS sesudah, sebelum → akhir uji |
| --- | --- | --- | --- |
| 1366 px | 2,8 → 2,7 ms | 25,3 → 22,5 ms | 2485 → 2501 KiB |
| 390 px | 2,4 → 2,8 ms | 24,9 → 25,7 ms | 2514 → 2530 KiB |
| 320 px | 3,8 → 2,7 ms | 44,7 → 26,1 ms | 2514 → 2530 KiB |

Kedua versi memakai 7 permintaan, 7 respons 304 tanpa isi dan 0 derivasi kunci tambahan per lebar. Hasil bervariasi dan uji pendek ini tidak membuktikan peningkatan kecepatan baru maupun ketiadaan kebocoran memori. ETag berubah dengan isi sama melewati dekripsi. Perubahan isi membutuhkan autentikasi lengkap. Berkas rusak tidak mengganti sesi sah. Uji meliputi putus jaringan, data kosong, sandi salah, kunci saat permintaan berlangsung dan kunci seluler. Perangkat fisik dan Safari belum diuji.

## Rencana rilis dan pemulihan

1. **Sebelum menyetujui**, tinjau hilangnya enam sumber otomatis lain, periksa hasil CI terbaru, hak bot dan environment Pages. Catat SHA main, hash web/data.enc.json dan run Pages terakhir yang sehat. Pastikan diff PR bebas perubahan data. Jangan merge bila kondisi ini belum jelas.
2. **Hanya setelah persetujuan pemilik**, gabungkan kode melalui PR. Push kode menggunakan ciphertext lama. Periksa verify, prepare, ID artefak, revisi dan publish. Verifikasi halaman kunci, dekripsi oleh pemilik, riwayat, filter, refresh dan kunci ulang. Panel cakupan baru membutuhkan sinkronisasi pertama dengan kode baru.
3. **Selama 7–14 hari**, bandingkan hasil per hari dengan pencarian atau notifikasi resmi di filter lokasi dan pengalaman yang sama. Catat penemuan unik setelah pencocokan manual, duplikasi, umur posting yang diketahui, sumber gagal, jam antar-run dan kekosongan tiap kategori. Hindari mencatat detail kandidat di log. Jangan simpulkan kesetaraan dari jumlah feed. Prioritas berikutnya adalah akses Jooble ID dan feed resmi perusahaan perbankan atau asuransi setelah izin. Tidak ada registrasi yang dilakukan.
4. **Jika ada regresi**, hentikan pengulangan run bermasalah. Buat branch pemulihan dari main terbaru. Pulihkan hanya kode terkait dari revisi sehat. Pertahankan batas akses sumber, pemeriksaan keamanan dan ciphertext terbaru. Ulangi tes dan ajukan PR pemulihan untuk persetujuan terpisah. Jangan reset paksa, memulihkan seluruh direktori web atau menjalankan ulang artefak lama. Bila data diduga rusak, pertahankan kedua versi terenkripsi dan lakukan rekonsiliasi terpisah dengan persetujuan pemilik.
