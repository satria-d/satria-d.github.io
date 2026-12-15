# Audit dan pemulihan Radar Karier · tahap pertama

> Catatan historis sebelum tinjauan kedua. Daftar sumber, hasil uji dan prosedur terbaru tersedia di [laporan cakupan dan tinjauan PR](coverage.md).

15 Desember 2026 WIB · [Versi awal 2429bcf](https://github.com/satria-d/satria-d.github.io/tree/2429bcf675a3899311114ff5a3555ade0d46220d) · [PR #1 dan pemeriksaan terkini](https://github.com/satria-d/satria-d.github.io/pull/1/checks)

## Kesimpulan untuk pemilik

Aplikasi statis ini masih sesuai untuk pemakaian pribadi. Biaya pengoperasian rendah dan dekripsi tetap di perangkat pengguna. Risiko utama ada pada kualitas bukti dari sumber luar, keterlambatan pembaruan, dan hak tulis ke kode yang menjalankan dekripsi. Pertahankan arsitektur ini sambil memantau hasil tiap sumber. Tinjau dampak pengurangan cakupan otomatis sebelum menyetujui rilis.

Pada versi usulan, JobStreet, LinkedIn dan Glints hanya menyediakan tautan pencarian manual. Riwayat ketiganya tetap ada. Posisi tanpa tenggat bisa terlihat aktif walaupun sudah tutup di situs asal. Periksa kembali sebelum melamar. Integrasi Greenhouse untuk Xendit memperluas daftar sumber resmi, tetapi jumlah posisi yang sesuai belum terukur.

## Bukti awal dan penyebab

- [Eksekusi 14 Desember pukul 21.33 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/49310316773) sukses dengan 11 tes JavaScript. Dua eksekusi sebelumnya juga sukses. Skrip Node menangkap keluaran Python dan hanya mensyaratkan setidaknya satu sumber berhasil. Karena itu log tidak dapat mengonfirmasi alasan server JobStreet memberi 403. Penolakan dilaporkan dari dashboard. Tidak ada bukti bahwa 403 itu sendiri merusak seluruh aplikasi.
- Simulasi kode awal dengan dua URL pencarian JobStreet dan satu URL historis menghasilkan tiga panggilan walau semuanya ditolak. Tidak ada jeda antarsinkronisasi. Pesan umum pada halaman pendek tanpa judul yang cocok juga bisa menutup lowongan. Satu baris null memicu TypeError saat normalisasi.
- [Eksekusi gagal pada 21 November pukul 03.33 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/44812426168) berhasil mengunggah paket Pages. Tahap deploy langsung sesudahnya tidak menemukan metadata paket. Gejalanya konsisten dengan keterlambatan visibilitas. Pemeriksaan ID dan percobaan ulang sudah ada pada versi awal audit dan dipertahankan.
- Eksekusi terjadwal nomor 36–47 memiliki 11 selang waktu mulai sepanjang 11,89–19,80 jam, median 16,89 jam. Cron meminta setiap enam jam. Penyebab selisih belum terbukti. Waktu berhasil terakhir dan waktu percobaan terakhir ditampilkan terpisah. Periksa peringatan setelah 24 jam tanpa keberhasilan.
- GitHub melaporkan main tanpa proteksi dan daftar ruleset kosong saat audit. Pengaturan repositori tidak diubah.

## Arsitektur sebelum dan sesudah

| Bagian | Sebelum | Perubahan dan cara verifikasi |
| --- | --- | --- |
| Permintaan HTTP | Satu kali per URL, detail paralel, respons dibaca penuh sebelum dicek | radar/http_client.py membatasi respons sampai 6 MB, HTTPS pada host dan port yang sama, dua pengalihan, maksimal tiga upaya untuk kegagalan sementara. Tes memeriksa timeout, 403, 404, 429, 5xx, pengalihan dan robots.txt. |
| Sumber | Tiga perusahaan berbagi status. Kegagalan tak tertangani bisa menghentikan seluruh proses. | radar/collect.py dan sync_jobs.py memisahkan perusahaan, memproses sumber secara paralel dengan empat pekerja, membaca detail secara berurutan dan menyimpan hasil parsial. Tes memeriksa sumber tunggal gagal, semua gagal, format berubah, halaman kosong dan Greenhouse. |
| Riwayat | URL ganda lama berpotensi tertimpa. Penutupan mengandalkan teks terlalu luas. | radar/core.py memvalidasi pembaruan, mempertahankan baris lama dan tanggal penemuan, mengutamakan tanggal pasti serta memakai WIB. Uji tenggat, tanggal rusak, duplikat dan kecocokan judul. Rentang pengalaman 1–3 tahun kini memakai batas bawah. |
| Penyimpanan | Berkas terenkripsi ditulis langsung. Saat semua gagal, status gangguan tidak sampai ke dashboard. | scripts/sync-encrypted.mjs memeriksa hasil dekripsi balik dan mengganti berkas secara atomik. Saat semua gagal, daftar dan waktu sukses harus identik. Hanya metadata gangguan yang diperbarui. Jika semua menunggu jeda, berkas dipertahankan. Uji interupsi, sandi salah, daftar menyusut dan log. |
| Dashboard | Unduh penuh, dekripsi dan render ulang tiap refresh. Data rusak bisa menggagalkan pembukaan. | web/app.mjs, web/model.mjs dan web/style.css memvalidasi ETag serta isi terenkripsi, membatalkan permintaan saat dikunci dan memisahkan kegagalan dari hasil kosong. Baris tanpa judul atau perusahaan dilewati di tampilan. Filter mempertahankan nama sumber ganda. Chromium menguji tiga lebar layar. |
| Rilis | Satu pekerjaan memegang hak tulis kode dan publikasi. Beberapa Actions lama memicu peringatan Node 20. | .github/workflows/pages.yml memisahkan verify, prepare dan publish. PR hanya membaca repo. Actions dikunci berdasarkan SHA dan memakai Node 24. scripts/check-pages.mjs memeriksa aset, CSP dasar dan struktur enkripsi. requirements.txt mengunci delapan paket. |

### Cara membaca status

- Penolakan akses menghentikan pemeriksaan sumber itu. Jeda awal 24 jam berlaku untuk penolakan atau pembatasan kebijakan. Gangguan lain mulai dari enam jam. Jeda naik dua kali lipat sampai 72 jam. Retry-After yang lebih lama diutamakan. Waktu berikutnya menunjukkan batas paling awal, bergantung pada jadwal Actions.
- Timeout, putus koneksi, HTTP 408, 429 dan 5xx dapat dicoba ulang dengan jeda eksponensial dan variasi acak. Penundaan lebih dari delapan detik diteruskan ke siklus berikutnya. Sumber HTML juga diperiksa terhadap robots.txt. Izin penggunaan tetap harus ditinjau terpisah.
- Hasil kosong yang dikenali berbeda dari struktur yang gagal dibaca. Kegagalan atau hilangnya hasil pencarian tidak menutup posisi. Tenggat sumber yang sudah lewat atau status penutupan eksplisit pada halaman detail dengan judul sesuai dapat mengarsipkannya. Label aktif bukan jaminan lowongan masih dibuka.
- Nol hasil dapat tetap menghitung sebagai sinkronisasi berhasil. Hasil parsial juga bisa memajukan waktu sinkronisasi global. Periksa panel masing-masing sumber. Saat semua sumber gagal, Actions mengeluarkan peringatan dan tetap dapat menerbitkan status gangguan bersama riwayat yang sama.

### Kebijakan dan cakupan

[JobStreet pasal 7 dan 9](https://id.jobstreet.com/terms), [LinkedIn pasal 8.2](https://www.linkedin.com/legal/user-agreement) dan [ketentuan Glints](https://assets.glints.com/docs/GlintsTermsAndConditions.pdf) membatasi pengambilan otomatis. [SEEK Developer](https://developer.seek.com/) mensyaratkan persetujuan integrasi. Jangan mengaktifkan kembali otomatisasi tanpa dasar izin yang jelas. Gunakan dua tautan pencarian per sumber di panel.

Sumber otomatis yang dikonfigurasi adalah Kalibrr, Dealls, BCA, Danamon, BNP Paribas, dua [feed Lever](https://github.com/lever/postings-api) untuk GoTo Group dan Amar Bank, serta [Xendit](https://job-boards.greenhouse.io/xendit) lewat [Greenhouse Job Board API](https://docs.greenhouse.io/job-board.html). Pembacaan API dan HTML diuji dengan respons sintetis. Ketersediaan feed nyata dan kelengkapan hasil dari jaringan runner belum diverifikasi. Tinjau kembali ketentuan masing-masing situs sebelum rilis dan saat kebijakannya berubah.

## Pengujian dan pengukuran

Perintah ada di [README](../README.md). Tes tidak membuka riwayat produksi. Halaman publik dapat dimuat sampai layar sandi. Pada [pemeriksaan PR awal](https://github.com/satria-d/satria-d.github.io/actions/runs/49454111885), verify lulus, prepare dan publish dilewati. Gunakan hasil pemeriksaan commit terakhir pada PR sebagai syarat rilis.

| Bukti | Cakupan |
| --- | --- |
| 14 tes Node | Tes awal ditambah tests/model.test.mjs dan tests/sync.test.mjs untuk data rusak, sumber ganda, kerahasiaan keluaran dan kegagalan penulisan. |
| 17 tes Python | tests/test_pipeline.py mencakup simulasi HTTP, validasi, kecocokan, isolasi sumber, rotasi status jeda, penutupan dan riwayat. |
| Chromium | tests/browser.py memeriksa sandi salah dan benar, filter, detail terbuka, muat lebih banyak, klik ganda, kegagalan jaringan, ganti ETag, data rusak atau kosong, penguncian saat refresh, penyimpanan sesi dan lebar halaman. |
| Rilis dan dependensi | Pemeriksaan paket Pages, npm audit dan pip-audit untuk requirements.txt lulus saat audit. Pemindaian tidak menjamin semua kerentanan diketahui. Playwright hanya dependensi tes. |

Chromium 158 lokal, tinggi 844 piksel, 240 baris sintetis, berkas 215.151 byte. Tujuh refresh per ukuran setelah membuka dashboard, server loopback dengan ETag. Median dihitung dari klik hingga tombol aktif kembali. Waktu tugas adalah total TaskDuration Chromium selama tujuh refresh, termasuk instrumentasi. Ini bukan pengukuran seluruh CPU perangkat.

| Lebar | Median awal | Median usulan | Total waktu tugas awal → usulan |
| --- | ---: | ---: | ---: |
| 1366 px | 157,4 ms | 2,9 ms | 673,3 → 34,1 ms |
| 390 px | 133,4 ms | 1,7 ms | 449,1 → 20,5 ms |
| 320 px | 143,2 ms | 2,4 ms | 535,2 → 23,4 ms |

Per ukuran, jumlah permintaan tetap tujuh. Respons 304 meningkat dari nol ke tujuh, isi respons turun dari 1.506.057 byte ke nol di luar header, dan PBKDF2 turun dari tujuh ke nol. Sandi baru atau isi berbeda tetap memerlukan dekripsi penuh. Heap JavaScript desktop setelah pembersihan memori bergerak dari 2.418 ke 2.460 KiB pada versi awal dan 2.456 ke 2.470 KiB pada usulan. Penyimpanan salinan terenkripsi memakai memori tambahan. Sampel pendek ini belum membuktikan bebas kebocoran memori jangka panjang. Uji layar kecil memakai emulasi Chromium, belum perangkat fisik atau Safari.

## Keamanan dan prioritas lanjutan

1. **Sebelum rilis** tinjau hak tulis dan perubahan workflow. Kode JavaScript yang disusupi bisa membaca sandi ketika diketik. Pertimbangkan tinjauan wajib untuk kode, dengan jalur khusus yang ditinjau untuk commit data bot. Aturan yang memblokir semua push langsung akan memutus sinkronisasi saat ini. Jangan memberikan pengecualian luas kepada bot.
2. **Pada rilis yang disetujui** verifikasi sumber nyata serta pengaruh perubahan cakupan. Catat jumlah sumber sehat dan selang sinkronisasi selama tujuh hari. Periksa apakah persetujuan environment github-pages diperlukan pada kedua pekerjaan. Jangan memaksa pengulangan permintaan yang ditolak.
3. **Selanjutnya** tambah contoh halaman yang disanitasi tiap kali format berubah, pengujian Safari dan Android, serta jadwal audit dependensi dan peninjauan SHA Actions. Kelompok tampilan berdasarkan perusahaan, posisi dan lokasi masih bisa menyatukan dua rekrutmen berbeda. URL historis tetap terpisah. Evaluasi ID lowongan resmi sebelum mengubah skema.
4. **Jika volume tumbuh** ukur lagi waktu membuka, pencarian dan penggunaan memori. Seluruh snapshot masih didekripsi di perangkat. Belum ada alasan terukur untuk migrasi framework atau layanan berbayar.

AES-256-GCM, salt 32 byte, nonce 12 byte, PBKDF2-SHA256 600.000 iterasi dan format v1 dipertahankan. Sandi sesi berada di memori hingga dikunci. Cache HTTP dapat memuat ciphertext publik. Tidak ada penyimpanan sandi atau data terbuka oleh aplikasi di localStorage atau sessionStorage. CSP membatasi skrip dan koneksi ke origin sendiri. Deskripsi dibangun ulang dari daftar elemen yang diizinkan. Berkas terenkripsi publik tetap memungkinkan tebakan sandi secara offline. Riwayat Git menyimpan versi lama. Log sinkronisasi hanya berisi pesan operasional dan hitungan gangguan, tanpa isi baris atau pesan mentah sumber.

## Prosedur rilis dan pemulihan

1. Tunggu persetujuan eksplisit pemilik. Sebelum merge, catat SHA main terkini, SHA berkas web/data.enc.json dan eksekusi Pages terakhir yang sukses. Pastikan PR terbaru lulus, kedua tahap produksi dilewati, dan diff tidak memuat data. Jika bot telah memperbarui data, pertahankan versi main paling baru.
2. Setelah disetujui, merge PR ke main akan memicu publikasi kode dengan snapshot yang sudah ada. Pengambilan data baru hanya pada jadwal atau pemicu manual main. Pantau verify, prepare, pemeriksaan ID artefak, lalu publish. Jika pemeriksaan artefak gagal, periksa status GitHub dan ID sebelum mengulangi pekerjaan gagal.
3. Periksa halaman publik di desktop dan ponsel. Pemilik dapat membuka dashboard di perangkat sendiri, memeriksa riwayat, sumber, tenggat, pencarian, refresh dan kunci. Lihat hasil sinkronisasi terjadwal pertama sebelum menilai cakupan.
4. Bila ada regresi, buat branch pemulihan dari main terbaru. Pulihkan hanya berkas kode bermasalah dari SHA baik terakhir dengan git restore --source=SHA_BAIK -- DAFTAR_BERKAS. Pertahankan web/data.enc.json terbaru, pembatasan akses sumber dan pemisahan publikasi. Jika kolektor bermasalah, hentikan sementara jadwal dengan persetujuan pemilik. Jangan menjalankan pemicu manual selama investigasi.
5. Periksa diff, ulangi tes dan buka PR pemulihan. Setelah persetujuan, merge dan periksa ulang situs. Hindari reset paksa dan pemulihan seluruh folder web. Bila masalah ada pada data, simpan kedua ciphertext dan lakukan rekonsiliasi terpisah dengan persetujuan. Mengganti dataset secara langsung dapat menghilangkan riwayat baru.

Pemeriksaan paket dan jalur gagal diuji secara lokal. Publikasi dan rollback produksi belum dijalankan.
