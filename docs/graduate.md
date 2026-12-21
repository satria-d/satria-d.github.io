# Radar Karier 2.0 · lowongan awal karier

21 Desember 2026 WIB · [PR #1](https://github.com/satria-d/satria-d.github.io/pull/1) · **Tahan rilis**

[Validasi lanjutan Jooble dengan API asli](jooble.md) dilakukan terpisah sesudah pengukuran ini.

## Pengukuran publik

- [Acuan 16 Desember](https://github.com/satria-d/satria-d.github.io/actions/runs/49742549113) menghasilkan 49 grup dari 50 tautan. Satu posisi aktuaria masih mensyaratkan Fellow.
- [Putaran pertama](https://github.com/satria-d/satria-d.github.io/actions/runs/50747023787/job/156595054955) menghasilkan 48 grup dari 48 tautan. 15 dari 18 sumber selesai penuh. Lokr memberi 20 hasil dan Jobs Every Hour 5 hasil meski ada data yang gagal dibaca. Glints menghentikan akses saat robots.txt memberi 403. Satu respons Lokr tidak punya daftar kualifikasi terpisah. Kode kini memeriksa deskripsi saat daftar itu tidak tersedia. Ada 8 grup dengan penerimaan lulusan baru, 17 menyebut 1–2 tahun, 13 indikasi awal karier dan 10 berdasarkan judul saja.
- [Putaran kedua](https://github.com/satria-d/satria-d.github.io/actions/runs/50747699454/job/156597177861) · [kode pengukuran](https://github.com/satria-d/satria-d.github.io/blob/c3c53f1e53b95c683bc0992a4620c4bedc2a3853/measure.py). Pencarian perbankan diperluas. Glints dan Jobs Every Hour dilewati untuk menghormati jeda. Kedua putaran mengecualikan JobStreet, LinkedIn, Kalibrr dan YubHub. Himalayas hanya memberi sinyal agregat. Jooble dan notifikasi tidak diaktifkan.

| Bidang utama | 16 Des | Putaran 1 | Putaran 2 | Lulusan baru eksplisit di putaran 2 | Menyebut 1–2 tahun |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aktuaria | 1 | 2 | 2 | 2 | 0 |
| Asuransi | — | 2 | 2 | 0 | 2 |
| Underwriting | 0 | 1 | 1 | 0 | 0 |
| Perbankan dan operasi keuangan | 9 | 6 | 8 | 0 | 4 |
| Risk & Kredit | 11 | 8 | 11 | 1 | 8 |
| MT / ODP | 10 | 16 | 16 | 5 | 2 |
| Data & BI | 18 | 13 | 13 | 0 | 6 |
| **Total** | **49** | **48** | **53** | **8** | **22** |

Putaran kedua mencatat 53 URL dan 53 estimasi grup, naik 4 grup atau 8,2% terhadap acuan. Tidak terdeteksi duplikat dengan kunci yang digunakan. Sebelumnya terdeteksi 1 dari 50. Sebanyak 30 grup memiliki sinyal eksplisit lulusan baru atau 1–2 tahun. Sebanyak 15 lainnya memiliki indikasi awal karier dan 8 hanya berdasarkan judul. Hanya dua posisi aktuaria yang terdeteksi, keduanya melalui Lokr. Periksa kembali kualifikasi di pemberi kerja. Kandidat bisa berupa program atau magang.

Kategori Perbankan masih satu di bawah acuan dan tidak semuanya di bank. Pemeriksaan terpisah atas nama pemberi kerja menemukan 17 grup dengan indikasi bank, termasuk 7 Risk & Kredit, 6 MT / ODP, 3 Data & BI, dan 1 Perbankan. Sampel 15 Desember melaporkan 9 dengan cara serupa. Daftar nama yang terdeteksi bisa berbeda dan beberapa nama bisa ambigu. Jangan menambahkan angka ini ke total. Jakarta muncul pada 38 grup, Bandung 2, Tangerang 4, Medan 2, Semarang 1 dan Surabaya 1. Ini penelusuran nama kota dan dapat tumpang tindih. Tanggal posting tersedia pada 43 grup dan 9 terbit dalam tujuh hari terakhir.

| Sumber putaran 2 | Diperiksa | Grup | Eksklusif dalam sampel |
| --- | ---: | ---: | ---: |
| Lokr | 55 dari 72 kandidat | 30 | 30 |
| Dealls | 35 dari 79 tautan | 11 | 11 |
| BCA | 9 | 3 | 3 |
| Amar Bank | 59 | 3 | 3 |
| Fungsi.id | 5 | 2 | 2 |
| Danamon | 10 | 1 | 1 |
| GoTo Group | 29 | 1 | 1 |
| ATI Business Group | 15 | 1 | 1 |
| PayJoy | 27 | 1 | 1 |
| Ninja Van, Lalamove, Nium, Xendit | 121, 136, 40, 8 | 0 | 0 |
| Jobicy, We Work Remotely, Remotive | 2, 174, 0 | 0 | 0 |

Putaran kedua selesai dalam 355,3 detik menurut pencatat waktu proses. Sebanyak 16 dari 22 konektor penghasil lowongan dicoba dan seluruh 16 selesai tanpa kesalahan. Sembilan memberi kandidat. Lokr menyumbang 56,6% dan Dealls 20,8%. Ketergantungan masih tinggi. Ulangi setelah jeda untuk mengukur variasi, dengan perhatian khusus pada Bandung, perbankan dan Glints. Batas proses utama 480 detik. Jika batas terlewati, penulisan snapshot dibatalkan.

Metode pengukuran memakai riwayat kosong dan tidak membuka arsip pengguna. Setiap grup memakai nama perusahaan, jabatan dan kota yang dinormalisasi. Nama PT dan Tbk, variasi Jakarta dan Bandung serta ejaan program dan programme disetarakan. Spesialisasi dan kota gabungan tetap terpisah. Satu posisi bisa muncul di beberapa tempat dengan nama berbeda. Dua kebutuhan tenaga yang mirip juga bisa masuk satu grup. ID asli tetap ada di riwayat. Angka ini bukan jumlah lowongan baru terhadap produksi. Hasil antarputaran tidak dijumlahkan. Perubahan kuota, cakupan dan waktu ikut memengaruhi hasil.

## Akses dan tindakan per sumber

Izin pemilik untuk mengumpulkan iklan publik diperhitungkan. Pengecualian khusus terhadap robots.txt, CAPTCHA, pembatasan jaringan, batas permintaan dan masa retensi belum diketahui. [Uji akses aktual](https://github.com/satria-d/satria-d.github.io/actions/runs/50745572851/job/156590460541) memakai identitas RadarKarier. Jeda di bawah adalah batas internal. Aturan yang lebih ketat dan Retry-After diutamakan. Penolakan akses memicu jeda minimal 24 jam pada sinkronisasi.

| Sumber | Hasil dan tindakan | Batas lokal |
| --- | --- | --- |
| JobStreet | Robots 200, daftar pertama 403 dengan penanda tantangan akses dan tanpa Retry-After. Alasan server tidak diketahui. Tidak ada percobaan lanjutan. [Notifikasi pencarian resmi](https://id.jobstreet.com/id/my-activity/saved-searches) lewat kotak khusus tetap tersedia. [SEEK](https://developer.seek.com/introduction) memerlukan jalur integrasi mitra yang sesuai. | 4 detik, maksimal 6 detail jika diizinkan |
| LinkedIn | Robots 200 melarang jalur pencarian. Tidak ada daftar yang diminta. [Notifikasi resmi](https://www.linkedin.com/help/linkedin/answer/a511279/job-alerts-on-linkedin) diproses terpisah jika dikonfigurasi. | 4 detik, maksimal 6 detail jika diizinkan |
| Kalibrr | Daftar pertama menghasilkan 15 kartu, 4 cocok Data & BI. Jalur daftar perusahaan berikutnya memberi 403. Jalur itu dihapus. Hanya daftar pencarian, tanpa permintaan detail. Empat kandidat ringkasan tidak dimasukkan ke angka di atas. Semua rute sesudah perubahan belum diuji bersama karena jeda. | 4 detik, 5 daftar |
| [Lokr](https://lokr.id/cari-kerja-pakai-ai) | Konektor publik baca saja, pencarian dan detail. [Ketentuan](https://lokr.id/terms) membatasi akses otomatis. Tidak memakai API internal, CV, model AI atau fungsi melamar. | 4 detik, 24 kueri, maksimal 55 detail, 365 detik |
| [Fungsi.id](https://fungsi.id/mcp) | Pencarian dan detail publik, tanpa kunci. Layanan mencantumkan 60 permintaan per menit per IP. | 4 detik, 24 kueri, maksimal 24 detail, 230 detik |
| Glints dan Dealls | Pembagian giliran per kategori dengan tambahan MT. Pencarian Dealls mencakup Bank Mega, Bank Mega Syariah, Toyota Astra Financial Services, MSIG, IFG Life, BNI Life dan Allianz. Hasil portal dihitung sekali meski berasal dari beberapa pencarian. | 3 detik, maksimal 44 dan 35 detail |
| [Jobs Every Hour](https://jobseveryhour.com/api/) | Kueri tambahan untuk program lulusan, corporate banking dan investment banking. Kesalahan sebagian tetap dilaporkan. | 4 detik, 12 kueri, maksimal 19 detail |
| Sumber lainnya | Aturan [matriks awal](automation.md) dan [catatan 15–16 Desember](finance.md) tetap berlaku bila tidak diperbarui di sini. BNP Paribas keluar dari pengumpulan, riwayat tetap utuh. | Jadwal utama tetap 6 jam, waktu mulai aktual bergantung pada Actions |

Dua konektor baru tidak membutuhkan kredensial. Hanya pencarian dan pemeriksaan lowongan publik, tanpa akun baru atau pembelian. Deskripsi dianalisis di memori. Simpan metadata, atribusi, tautan sumber dan hasil seleksi dalam arsip terenkripsi. Retensi metadata mengikuti riwayat Git. Jangan mendistribusikan ulang iklan. Konfirmasi ketentuan retensi khusus sebelum memperluas penggunaan. Untuk akses langsung JobStreet dan LinkedIn, informasi yang membantu adalah alamat feed atau rute yang disetujui, identitas pengumpul dan batas akses dari platform. Tidak ada klaim bahwa sumber pengganti memberi cakupan setara.

### Pengaturan satu kali setelah persetujuan

- [Jooble Indonesia](https://id.jooble.org/api/about) memerlukan kunci regional. Simpan hanya sebagai Actions secret `JOOBLE_ID_KEY` di repositori atau environment github-pages. Alur terjadwal membaca kunci saat sinkronisasi di main. Tanpa kunci, Jooble dilewati. Delapan kueri per enam jam, maksimal dua percobaan per kueri. Gunakan kunci khusus dan periksa kuota sebelum menjalankan ulang proses terputus.
- Bila izin mencakup pemrosesan notifikasi, aktifkan notifikasi harian langsung ke Gmail khusus, gunakan label RadarKarier dan ikuti [langkah konfigurasi](finance.md#aktivasi-satu-kali-setelah-persetujuan-rilis). Gunakan `RADAR_ALERT_USER` dan `RADAR_ALERT_APP_PASSWORD`. Akses sandi aplikasi lebih luas daripada label. Jangan gunakan kotak pribadi. Pemeriksaan pengirim, DMARC dan tujuan tautan tetap wajib. Teks polos harus memiliki kolom berlabel dan URL langsung. Pesan ambigu dilewati. Pengujian email menggunakan contoh sintetis.
- Jangan menaruh nilai rahasia di PR, chat atau log. Tidak ada perubahan pada kredensial. Pengujian PR tidak mengakses rahasia sinkronisasi.

## Perubahan dan verifikasi

- `radar/indonesia.py`, `published.py`, `feeds.py` dan `http_client.py` menambahkan dua antrean sumber independen. Hanya operasi baca yang terdaftar untuk setiap host. Validasi status buka, identitas detail, lokasi dan tanggal. Penolakan akses menghentikan sumber terkait tanpa menggugurkan hasil yang sudah sah.
- `radar/collect.py`, `boards.py`, `alerts.py` dan `jooble.py` memperluas jalur penemuan. Ringkasan tidak membuka kembali arsip dan tidak menimpa detail terverifikasi.
- `radar/core.py` dan `sync_jobs.py` memilah status pengalaman, menolak jabatan senior dan kualifikasi Fellow, serta menjaga tanggal posting lama. Kelompok 1–2 tahun mencakup syarat dan preferensi. Batas bawah rentang dipakai. Klasifikasi awal karier tidak membuktikan semua syarat pelamar terpenuhi.
- `web/index.html`, `style.css`, `app.mjs` dan `model.mjs` menambahkan kategori Asuransi dan filter pengalaman. Pilih **Fresh graduate** untuk indikasi penerimaan eksplisit. **Fresh grad atau 1–2 tahun** mencakup juga pengalaman singkat. Riwayat yang ditandai sudah tidak sesuai dapat ditemukan di **Semua**. Kegagalan akses tidak mengubah status menjadi tutup.
- `scripts/measure-coverage.py` melaporkan agregat per kategori dan per sumber tanpa isi iklan. Jalankan tanpa kredensial dengan riwayat kosong hanya setelah memeriksa jeda. Pengukuran sementara dari PR sudah dihapus. Workflow diagnostik kembali hanya atas permintaan.
- `tests/` mencakup transport, kartu parsial, jadwal coba ulang, status salah, penanda kelayakan lama, tanggal invalid, atribut email, enkripsi, arsip, filter, penguncian dan tata letak. Lihat hasil pada pemeriksaan commit terakhir di PR. Perubahan sesudah pengukuran kedua termasuk perlakuan pengalaman dalam bulan, header durasi, notifikasi teks, konsistensi riwayat dan tampilan. Pengukuran publik tidak diulang untuk perubahan penutup tersebut.

## Rilis dan pemulihan

Tetap tahan rilis. Uji navigasi melalui PR dan ulangi pengukuran setelah masa jeda. Sebelum persetujuan, pastikan PR tidak mengubah `web/data.enc.json` terhadap main terkini. Sesudah ada persetujuan terpisah, gunakan prosedur [rilis dan rollback](finance.md). Push kode memakai snapshot yang sudah diperiksa. Jika regresi ditemukan, buat PR pembalik khusus kode dengan snapshot terenkripsi terkini tetap utuh. Periksa pengemasan dan pembacaan dashboard sebelum persetujuan ulang. Jangan memulihkan snapshot lama di atas riwayat baru.
