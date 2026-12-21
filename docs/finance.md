# Radar Karier 2.0 · cakupan aktuaria dan perbankan

> Catatan historis. Lihat [hasil dan konfigurasi 21 Desember](graduate.md) untuk status terbaru. BNP Paribas sudah keluar dari cakupan.

15 Desember 2026 WIB · [PR #1](https://github.com/satria-d/satria-d.github.io/pull/1) · [Uji langsung](https://github.com/satria-d/satria-d.github.io/actions/runs/49507825543/job/152414481885) · [Kode pengukuran](https://github.com/satria-d/satria-d.github.io/blob/963e2c205ace281565205e97e3148d03fdd1d47e/measure.py)

**Rekomendasi untuk pemilik.** Tinjau di branch pengembangan dan tahan rilis. Estimasi hasil unik meningkat 50% antara dua sampel. Satu posisi terkait aktuaria perlu verifikasi kualifikasi profesional. Empat jalur langsung yang bermasalah belum terbukti pulih. Belum ada bukti cakupan alternatif menyamai portal yang dibatasi.

## Uji ulang 16 Desember 2026, 14.21 WIB

[Diagnostic publik](https://github.com/satria-d/satria-d.github.io/actions/runs/49742549113) selesai sukses: 16 dari 16 konektor detail yang dicoba, 50 tautan, 49 estimasi posisi berbeda (sebelumnya 48), 40 tautan bertanggal, 45 dengan indikasi pengalaman, dan 3 tautan detail dengan sinyal eksplisit menerima lulusan baru/tanpa pengalaman. Sinyal terakhir tidak membuktikan kelayakan seluruh persyaratan. Kategori: Aktuaria 1, Perbankan 9, Risk & Kredit 11, MT / ODP 10, Data & BI 18, Underwriting 0. Sama seperti sampel kemarin, empat portal bermasalah dan YubHub dikecualikan. Tidak ada riwayat produksi, kredensial tambahan, atau unggahan data mentah. Tidak ada klaim pemulihan portal maupun tambahan terhadap arsip pengguna.

[CI pengembangan](https://github.com/satria-d/satria-d.github.io/actions/runs/49742549025) lulus 72 tes Python, 23 tes Node, dan Chromium pada 1366/390/320 px. Median refresh fixture 1,3/1,4/1,3 ms, tujuh respons 304 per ukuran, nol derivasi kunci ulang. Tidak ada deployment. Snapshot terenkripsi di cabang pengembangan telah diselaraskan dengan main terbaru (komit data `8b5ab1e`), tanpa dekripsi. Diagnostic berikutnya manual saja dan secara default melewati lima sumber yang ditahan; cek izin dan jendela retry sebelum memasukkan kembali sumber.

Status produksi: delapan run terjadwal terakhir sebelum pengujian ini sukses; jarak antarrun 16,27–23,63 jam, median 18,35 jam. Run terakhir mulai 15 Desember, 21.11 WIB, dan berhasil memublikasikan snapshot. Target enam jam belum terpenuhi.

## Bukti pengumpulan publik

| Revisi dan waktu | URL | Grup unik perkiraan | Keterangan |
| --- | ---: | ---: | --- |
| Produksi awal | — | — | Tidak memakai data privat atau membaca isi snapshot. |
| [PR awal, 11.03](https://github.com/satria-d/satria-d.github.io/actions/runs/49459782943) | 5 | 5 | Hanya Lever yang berkontribusi. |
| [PR sebelum iterasi, 15.33](https://github.com/satria-d/satria-d.github.io/actions/runs/49498143396/job/152381391534) | 35 | 32 | 14 sukses penuh dan 1 parsial. |
| [Perluasan awal, 16.15](https://github.com/satria-d/satria-d.github.io/actions/runs/49505045060/job/152404923461) | 44 | 43 | 15 sukses penuh. Ada 7 perbankan dan 0 aktuaria. |
| [Perluasan kedua, 16.30](https://github.com/satria-d/satria-d.github.io/actions/runs/49507825543/job/152414481885) | 49 | 48 | 16 sumber detail berhasil dari 16 yang dicoba. Durasi 134,8 detik. |

Pada sampel terakhir, empat sumber ditahan setelah penolakan teknis. YubHub sudah diuji terpisah, 10 baris Indonesia dan 0 cocok. Jadi 16 dari 21 konektor detail berjalan dalam pengukuran terakhir. Jooble dan notifikasi belum aktif. Himalayas memberi tiga sinyal Data & BI terpisah. Angka keberhasilan ini untuk satu putaran saja.

| Bidang utama | 15.33 | 16.30 | Bukti pengalaman tertulis pada grup terakhir |
| --- | ---: | ---: | ---: |
| Aktuaria termasuk pricing asuransi | 0 | 1 | 1 |
| Underwriting terpisah | — | 0 | 0 |
| Perbankan dan operasi keuangan | 0 | 9 | 8 |
| Risk & Kredit | 4 | 11 | 10 |
| MT / ODP | 14 | 10 | 8 |
| Data & BI | 14 | 17 | 16 |
| **Total** | **32** | **48** | **43** |

- Satu hasil aktuaria merupakan sinyal bidang. [Contoh pricing di Jakarta](https://jobseveryhour.com/job/pricing-strategy-specialist-manulife/) yang diperiksa mencantumkan sedikitnya dua tahun pengalaman sekaligus persyaratan Fellow. Tidak ada bukti satu pun posisi aktuaria di sampel menerima lulusan baru. Periksa syarat di pemberi kerja. Kategori Perbankan mencakup treasury dan operasi keuangan di luar bank. Dengan pemeriksaan nama pemberi kerja secara terpisah, sembilan grup terkait bank, termasuk lintas kategori. Kedua angka tidak boleh dijumlahkan.
- Jakarta disebut pada 35 grup, Bandung 5, Tangerang 4, Medan, Semarang dan Surabaya masing-masing 1. Satu grup bisa menyebut lebih dari satu kota. Tidak ada remote yang lolos. Tanggal posting tersedia di 38 grup, termasuk 6 terbit dalam tujuh hari terakhir, sebelumnya 22 dan 3. Lima grup hanya memiliki bukti awal karier dari judul.
- Satu dari 49 URL berpotensi tumpang tindih (2,0%), sebelumnya 3 dari 35 (8,6%). Estimasi grup memakai perusahaan, jabatan dan kota. Pengelompokan lama pada input terakhir juga menghasilkan 48. Ini bukan pengukuran jumlah lamaran, ID rekrutmen unik terverifikasi, atau penambahan terhadap arsip. Riwayat kosong digunakan untuk privasi. Tidak ada salinan isi lowongan atau email dalam log. Perubahan hasil juga dipengaruhi waktu, pilihan URL dan kuota detail. Sampel tidak mengisolasi pengaruh setiap perubahan.
- Kontribusi MT turun empat. Pantau hasil per kategori pada beberapa rotasi sebelum mengubah kuota lagi. Dua portal terbesar masih menyumbang 31/48 (64,6%), sebelumnya 22/32 (68,8%). Ketergantungan masih tinggi.

| Penyedia | Diperiksa | URL lolos | Grup unik | Hanya ditemukan di sini |
| --- | ---: | ---: | ---: | ---: |
| Glints | 30 dari 281 | 20 | 20 | 20 |
| Dealls | 25 dari 78 | 12 | 11 | 11 |
| Jobs Every Hour | 13 | 7 | 7 | 7 |
| BCA | 9 | 3 | 3 | 3 |
| Amar Bank | 57 | 3 | 3 | 3 |
| Danamon | 10 | 1 | 1 | 1 |
| GoTo Group | 30 | 1 | 1 | 1 |
| ATI Business Group | 16 | 1 | 1 | 1 |
| PayJoy | 27 | 1 | 1 | 1 |
| Xendit, Ninja Van, Lalamove, Nium | 8, 120, 130, 38 | 0 | 0 | 0 |
| Jobicy, We Work Remotely, Remotive | 7, 179, 0 | 0 | 0 | 0 |

**Perubahan alur.** PR lama mengambil daftar serta detail menurut peringkat global. Sekarang Glints dan Dealls membagi giliran menurut bidang. Kalibrr hanya membaca kartu. Dua pemasok independen dan jalur notifikasi opsional masuk ke proses validasi yang sama. Setelah seleksi, sistem menghitung grup, memperbarui riwayat per URL dan identitas, memeriksa hasil enkripsi balik, lalu menampilkan metrik dari snapshot. Tidak ada layanan AI atau biaya baru.

[Uji API publik](https://github.com/satria-d/satria-d.github.io/actions/runs/49506019837) membaca 1.302 entri ringkasan Jobs Every Hour, 122 menyebut lokasi Indonesia, 1 kandidat dari judul. [Uji format pencarian resmi](https://github.com/satria-d/satria-d.github.io/actions/runs/49507154408) membuktikan detail lengkap dapat dibaca. Implementasi akhir memilih pencarian dan pemeriksaan detail, menghasilkan 1 aktuaria, 2 perbankan dan 4 risiko pada pengujian 16.30. Hasil ringkasan awal tidak ditambahkan lagi. Setelah pengukuran, perubahan akhir menambah peringatan kualifikasi dan penyesuaian skor, memperketat perlindungan arsip, memperinci pengalihan dan menghapus diagnostik. Pengumpulan langsung tidak diulang untuk perubahan tersebut.

## Jalur akses dan pengaman

Konfirmasi pemilik mencakup lowongan publik sembilan situs pada [matriks sebelumnya](automation.md). Ketentuan tertulis per platform tentang pengecualian robots, alamat IP, kuota, atribusi dan retensi belum ditinjau. Jeda berikut adalah batas lokal, bukan ketentuan kontrak. Data pengguna, akun dan sesi platform tidak dipakai untuk memanggil situs. Atribusi dan tautan asli disertakan. Arsip dienkripsi dan ikut riwayat Git. Penghapusan dari versi berikutnya tidak menarik salinan lama.

| Sumber | Bukti dan tindakan | Batas |
| --- | --- | --- |
| JobStreet | [Daftar memberi 403](https://github.com/satria-d/satria-d.github.io/actions/runs/49466346767/job/152275623365). Penyebab server belum dapat ditentukan. Pencarian HTML tetap ada dengan jalur aktuaria. [Notifikasi pencarian](https://id.jobstreet.com/id/my-activity/saved-searches) bisa dibaca terpisah setelah konfigurasi. | 4 detik antarpermintaan, maksimal 6 detail. |
| LinkedIn | Aturan robot menghentikan permintaan sebelum daftar. Tetap cek izin saat jeda berakhir. [Notifikasi resmi](https://www.linkedin.com/help/linkedin/answer/a511279/job-alerts-on-linkedin) sebagai jalur terpisah. | 4 detik, 6 detail jika diizinkan. |
| Kalibrr | Daftar menghasilkan 15 tautan, detail pertama memberi 403. Jalur baru membaca judul, perusahaan, lokasi dan sinyal pengalaman dalam kartu yang sama. Konten tanpa identitas cukup ditolak. Tidak mengunjungi detail. | 5 daftar, 4 detik. Baru teruji dengan contoh lokal. |
| BNP Paribas | Robots situs global memberi 403. Pemeriksaan [APAC](https://github.com/satria-d/satria-d.github.io/actions/runs/49504652917) dan [Indonesia](https://github.com/satria-d/satria-d.github.io/actions/runs/49506019837) berhenti saat 301 gagal melewati pemeriksaan pengalihan. Belum dapat menentukan tujuan atau penyebab tepatnya. Pemantauan kini mengarah ke [arsip Indonesia](https://www.bnpparibas.co.id/en/jobs/) dan sitemap pada host yang sama jika diumumkan. | 4 detik, maksimal 5 halaman dan 6 detail. |
| Glints dan Dealls | Rotasi lintas bidang termasuk asuransi, treasury, kredit dan program lulusan. Pencarian perusahaan memakai halaman Dealls IFG Life, BNI Life dan Allianz Life Indonesia. | 3 detik, maksimal 30 dan 25 detail. |
| [YubHub](https://yubhub.co/api/) | API publik tanpa kunci. Filter negara tidak diterapkan pada [uji ID dan Indonesia](https://github.com/satria-d/satria-d.github.io/actions/runs/49505045060). Filter kota Jakarta dan validasi lokasi sendiri. Atribusi CC BY 4.0. Tidak menyalin deskripsi asli. | 10 pencarian tiap siklus, jarak 4 detik. Batas penyedia 30 per menit. |
| [Jobs Every Hour](https://jobseveryhour.com/api/) | Uji feed Indonesia, Manulife, MUFG, Moladin dan Kredivo hanya memberi ringkasan. Empat kanal lain memberi 404. Versi akhir menggunakan dua fungsi baca resmi melalui MCP, search_jobs dan get_job. Hanya data terstruktur, tanpa model AI. Tautan balik ke penyedia. | Jeda 4 detik, 9 kueri, maksimal 14 detail, jeda ulang sekurangnya satu jam. Tidak ada akun dan biaya. |
| [Jobiba](https://jobiba.com/job-feeds) | [Sampel](https://github.com/satria-d/satria-d.github.io/actions/runs/49506710269) Indonesia menghasilkan 1 judul actuarial, 2 pricing dan 3 treasury sebelum seleksi pengalaman. Tidak dimasukkan ke arsip permanen karena iklan yang menghilang harus ditarik. | Uji sekali. Tidak dihitung sebagai hasil Radar. |

Jalur lain tetap mengikuti matriks sebelumnya. Jadwal normal enam jam sekali. Kegagalan per host memicu jeda minimal enam jam, minimal 24 jam pada penolakan akses. Retry-After lebih panjang diutamakan. Kegagalan tidak menutup posisi. Akses portal dapat pulih jika platform memberi jalur yang disetujui untuk identitas RadarKarier, feed resmi, atau alamat yang diizinkan khusus. Tidak mengganti identitas, memutar proxy atau membuka halaman yang ditolak.

## Aktivasi satu kali setelah persetujuan rilis

Tidak ada pengaturan produksi yang diubah. Tanpa kredensial opsional, sinkronisasi sumber publik tetap berjalan. PR tidak membaca kredensial. Jangan menuliskan nilai rahasia dalam chat, tiket, kode atau log.

1. **Jooble Indonesia.** Daftarkan proyek di [portal Indonesia](https://id.jooble.org/api/about), periksa hak penggunaan dan retensi, lalu simpan kunci regional di Settings → Secrets and variables → Actions sebagai `JOOBLE_ID_KEY` atau di environment github-pages. [Dokumentasi](https://help.jooble.org/id/support/solutions/articles/60001448238-dokumentasi-rest-api) menetapkan 100 permintaan per hari UTC untuk paket gratis. [Perubahan 21 Desember](jooble.md) membatasi delapan pencarian per enam jam dengan maksimal dua percobaan per kueri, hingga 64 permintaan untuk empat siklus. Gunakan kunci khusus, hindari menjalankan ulang sinkronisasi yang terputus tanpa memeriksa kuota. Jika kunci tidak tersedia, konektor tidak dijalankan. Cek status Jooble dan jumlah hasil saat sinkronisasi pertama nanti.
2. **Notifikasi resmi JobStreet dan LinkedIn.** Opsional. Aktifkan hanya jika pemrosesan notifikasi untuk proyek ini diizinkan. Gunakan akun Gmail khusus notifikasi yang tidak berisi surat pribadi. Atur pencarian tersimpan serta notifikasi email harian untuk aktuaria, pricing, risiko, kredit, program lulusan dan treasury di Indonesia. Gunakan pengiriman langsung dan filter otomatis ke label `RadarKarier`. Diperlukan [IMAP Gmail](https://developers.google.com/workspace/gmail/imap/imap-smtp), verifikasi dua langkah dan [sandi aplikasi Google](https://support.google.com/accounts/answer/185833?hl=id) bila akun mendukungnya. Simpan alamat sebagai `RADAR_ALERT_USER` dan sandi aplikasi 16 huruf tanpa spasi sebagai `RADAR_ALERT_APP_PASSWORD` di environment github-pages. Jangan gunakan kata sandi utama. Kredensial aplikasi memberi akses lebih luas daripada label meskipun kode hanya meminta baca. Cabut setelah tidak diperlukan. Jangan aktifkan bila akun khusus tidak tersedia.
3. Penerima membaca maksimal 12 pesan terbaru per siklus, sejak dua hari kalender lalu, berukuran di bawah 384.000 byte per pesan. Memeriksa hasil DMARC, pengirim, domain tautan dan format kartu. Hanya ID tautan publik, judul, perusahaan, lokasi, atribusi dan klasifikasi yang boleh diteruskan. Tidak membuka tautan dari email, tidak meminta gambar, tidak menyimpan isi, alamat atau parameter pelacakan. Pesan yang diteruskan, format teks polos, tautan pengalihan dan kartu yang tidak dapat diverifikasi bisa terlewat. Status notifikasi terpisah dari status portal. Belum diuji dengan email asli.

## Perubahan dan risiko teknis

- **Penemuan.** `radar/boards.py`, `radar/cards.py` dan `radar/collect.py` mengatur prioritas bergantian agar satu bidang tidak memenuhi kuota, memeriksa status tutup pada halaman, dan mengambil bukti pengalaman dari bagian atas iklan. Batas waktu Glints dan Dealls 190 detik per sumber, masih di bawah pengaman proses 480 detik. Tidak ada kenaikan frekuensi jadwal. Pantau durasi putaran saat semua host lambat.
- **Pencocokan.** `radar/core.py` mencocokkan bahasa Indonesia dan Inggris. Pricing dan valuasi harus punya konteks asuransi. Underwriting kredit masuk Risk & Kredit. Underwriting asuransi terpisah. Persyaratan tingkat Fellow ditandai dan skornya diturunkan 15 poin, sehingga pemilik bisa mengenali posisi yang lebih sulit dijangkau. Ringkasan tidak boleh menimpa verifikasi lengkap atau membuka kembali arsip pada URL yang sama.
- **Jalur alternatif.** `radar/feeds.py`, `radar/finance_feeds.py`, `radar/published.py`, `radar/alerts.py`, `radar/jooble.py` dan `radar/http_client.py` membatasi host, tujuan dan operasi. Jobs Every Hour hanya menerima kueri tetap dan ID lowongan publik tervalidasi. Tidak ada isi email, CV, data lama atau kunci yang dikirim ke pencarian. Deskripsi lengkap dipakai di memori untuk seleksi, kemudian hanya metadata dan penilaian lokal yang masuk arsip dari layanan ini.
- **Tampilan dan integritas.** `sync_jobs.py` menghitung grup per kategori dan sumber. `web/model.mjs` dan `web/app.mjs` mempertahankan tautan lintas portal dan posisi dengan ID berbeda. Kota gabungan serta spesialisasi berbeda tetap terpisah. Jumlah kartu bisa melebihi estimasi grup. `scripts/sync-encrypted.mjs` dan `.github/workflows/pages.yml` membatasi penerusan kredensial opsional. AES-256-GCM dan PBKDF2-SHA256 600.000 iterasi tetap dipakai. Risiko terbesar adalah hak akses akun notifikasi, ketidaklengkapan iklan dan perbedaan ketentuan retensi per sumber.
- **Pengujian.** `tests/test_finance.py`, `tests/test_automation.py`, `tests/model.test.mjs`, `tests/sync.test.mjs` dan `tests/browser.py` meliputi format portal dan API, status HTTP, kegagalan parsial, pengalihan, email palsu, durasi tertulis, duplikasi, arsip, perubahan ciphertext, kebocoran penanda kredensial sintetis, kunci sesi serta layar 1366, 390 dan 320 piksel. Tes interupsi dan rollback memakai berkas atau repositori sementara.

## Verifikasi dan keputusan rilis

Pemeriksaan npm audit dan pip-audit tidak menemukan kerentanan yang dikenal pada dependensi yang diperiksa. Pada uji lokal, 71 tes Python dan 22 tes Node lulus. Pemeriksaan struktur bundel Pages, metadata enkripsi, pemeriksaan impor Python dan uji interaksi Chromium lulus. Untuk data sintetis 240 posisi, tujuh penyegaran per ukuran semuanya menerima 304 dan tidak memanggil derivasi kunci lagi. Median lokal 2,6 ms pada 1366 piksel, 2,5 ms pada 390 piksel dan 1,6 ms pada 320 piksel. [Putaran sebelum perubahan utama](https://github.com/satria-d/satria-d.github.io/actions/runs/49504652917) menghasilkan 2,3 / 1,4 / 1,6 ms pada runner berbeda. Pengukuran ini menguji regresi cache dan tidak membuktikan percepatan umum. Belum diuji di Safari atau perangkat fisik. Pengujian akses email dan Jooble memakai data sintetis.

1. Tahan penggabungan dan rilis. Periksa [CI terbaru](https://github.com/satria-d/satria-d.github.io/pull/1/checks). Pada PR, verifikasi tidak mendapat secret. Pembuatan artefak produksi dan publikasi harus berstatus skipped. Langkah ukur publik sementara sudah dihapus.
2. Hanya setelah persetujuan pemilik, tinjau perubahan, periksa head terbaru dan hash snapshot. Gunakan alur PR terpisah dari perubahan data. Push kode ke main menerbitkan snapshot yang sudah ada, sinkronisasi terjadwal berikutnya akan memperbarui data. Pantau 7–14 hari jumlah kandidat berbeda, umur posting, profesi, konsentrasi sumber dan kegagalan per host.
3. Jika terjadi regresi setelah rilis, hentikan sinkronisasi bermasalah. Buat cabang pemulihan dari main terbaru dan pulihkan hanya kode serta konfigurasi yang diketahui baik. Selalu bawa maju web/data.enc.json terbaru yang telah diverifikasi. Pastikan tidak ada diff pada berkas data. Jalankan tes ulang dan tinjau PR pemulihan sebelum meminta persetujuan rilis. Jangan reset main atau menerbitkan ulang snapshot lama. Jika keluaran data diragukan, pertahankan seluruh versi dan lakukan rekonsiliasi terpisah secara privat.

Dokumentasi lebih lanjut tersedia pada [audit awal](stability.md), [pengukuran sebelumnya](automation.md) dan [panduan pengujian](../README.md).
