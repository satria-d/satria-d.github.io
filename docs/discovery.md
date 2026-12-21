# Pemeriksaan penemuan otomatis · 21 Desember 2026 WIB

Rilis ditahan. Perubahan berada di PR #1. Angka ini mengukur respons publik saat pengembangan, tanpa membaca arsip pemilik. Tidak ada data iklan yang dimasukkan secara manual ke snapshot.

## Cara membaca hasil

Kolektor HTTP membaca daftar dan memeriksa detail atau ringkasan yang tersedia sesuai batas akses. Hasil diperiksa per sumber sebelum penggabungan. URL asli, identitas dan tanggal pertama terlihat tetap disimpan. Identitas perusahaan, jabatan dan lokasi digunakan untuk menghitung perkiraan posisi. Dua lowongan dengan identitas yang sama dapat berupa rekrutmen yang berbeda. Dashboard mempertahankan tautan alternatif dan mengutamakan detail pemberi kerja saat tersedia.

Pengukuran gabungan lokal mencakup 23 sumber yang dijalankan terpisah. Setelah perbaikan klasifikasi, aturan kelayakan dan pengelompokan diuji ulang pada hasil publik yang sudah diperoleh. Pengujian ini tidak mengulang seluruh jaringan dengan revisi terakhir. 16 sumber selesai penuh. 68 URL menghasilkan 62 kelompok, termasuk tiga ringkasan Kalibrr. Enam URL tambahan atau 8,8% berulang antarsumber. Ada 51 kelompok dengan tanggal pada iklan perwakilan dan 12 dalam tujuh hari terakhir. Pemetaan ini mengukur kecocokan awal. Tanggal portal dapat berbeda dari tanggal pemberi kerja.

| Sumber | URL | Eksklusif | Pengamatan |
| --- | ---: | ---: | --- |
| Lokr | 27 | 24 | Sebagian hasil, anggaran waktu lokal habis |
| Fungsi.id | 10 | 7 | Sebagian hasil, batas waktu |
| Dealls | 9 | 9 | Sebagian hasil, batas waktu |
| EY | 8 | 8 | Selesai |
| BCA | 3 | 3 | Selesai |
| Amar Bank | 3 | 2 | Selesai |
| Kalibrr | 3 | 3 | 15 kartu diperiksa, pengambilan berikutnya melewati batas waktu |
| GoTo Group | 1 | 1 | Selesai |
| Danamon, Bank Mandiri, ATI Business Group dan StraitsX | 4 | 0 | Selesai, masing-masing satu tautan untuk verifikasi langsung |
| Deloitte dan Jobs Every Hour | 0 | 0 | Batas waktu |
| Zurich | 0 | 0 | Lokasi tersimpan sebagai metadata. Perbaikan diuji pada HTML publik tersimpan tanpa menambah hasil |
| Xendit, Jobicy, Remotive, We Work Remotely, Ninja Van, Lalamove, Nium, PayJoy | 0 | 0 | Selesai tanpa kandidat |

Sebanyak 38 dari 62 kelompok masih ditemukan jika Lokr dikeluarkan. Empat dari 16 posisi riset tambahan terdahulu ditemukan kembali melalui pipeline. Sisanya belum terkonfirmasi. Rotasi berikutnya meliputi pencarian pemberi kerja, kota dan bidang. Tidak ada URL atau ID dari shortlist yang disuntikkan ke kolektor.

| Bidang | Kelompok |
| --- | ---: |
| Data & BI | 20 |
| Risk & Kredit | 13 |
| MT / ODP | 11 |
| Perbankan | 7 |
| Graduate Programs | 3 |
| Consulting & Advisory | 3 |
| Aktuaria | 2 |
| Asuransi | 2 |
| Underwriting | 1 |

Dari 62 kelompok ada 16 dengan indikasi eksplisit lulusan baru menurut aturan teks, 13 menyebut 1 tahun, 13 menyebut 2 tahun, 8 dengan indikasi awal karier, 9 berdasarkan judul dan 3 ringkasan. Syarat jurusan, sertifikasi dan pengalaman magang masih harus diperiksa. Sebanyak 46 kelompok menyebut lokasi Jakarta tunggal setelah normalisasi. Ada satu kelompok Bandung dan satu program multikota yang mencantumkan Bandung. Angka yang lebih tinggi dibanding sampel 53 sebelumnya memakai sumber dan aturan berbeda. Pengukuran lowongan baru terhadap riwayat produksi memerlukan sinkronisasi resmi. Kolom `newGroups` mengecualikan grup dan URL yang pernah dikenal.

[Uji Jooble rotasi 2](https://github.com/satria-d/satria-d.github.io/actions/runs/50826066501/job/156860837131) memakai kunci regional melalui Actions dan tidak membaca password atau snapshot. Delapan kueri, 320 baris, tiga baris tanpa perusahaan, 17 kecocokan, tiga ID berulang, 14 posisi pada delapan domain. Rinciannya empat risiko dan kredit, masing-masing dua Graduate Programs, MT/ODP, perbankan dan underwriting, masing-masing satu asuransi dan Data & BI. Nol aktuaria. Seluruh 14 URL adalah halaman Jooble. Sebuah domain penerbit tidak cukup untuk menyimpulkan URL asli. Pemrosesan ulang stabil. Jangan menambahkannya ke 62 kelompok. [Kuota dan verifikasi](jooble.md) tetap berlaku. Pemicu uji sementara telah dihapus.

## Jalur akses

- Izin pengambilan lowongan publik untuk proyek dikonfirmasi pemilik. Gunakan jalur yang dicakup izin dan patuhi robots.txt. JobStreet sebelumnya mengirim 403. Tidak ada permintaan ulang ke daftar yang ditolak dalam uji ini. Pencarian LinkedIn tetap dibatasi robots.txt. [SEEK](https://developer.seek.com/introduction) dan [LinkedIn](https://learn.microsoft.com/en-us/linkedin/talent/job-postings/api/overview) mendokumentasikan integrasi mitra. Akses pencarian umum belum terkonfirmasi. Bila ada feed khusus atau kebijakan untuk identitas RadarKarier, validasi rute, kuota dan retensi sebelum mengaktifkan.
- Kalibrr hanya menggunakan hasil publik dan metadata yang disertakan pada HTML yang sama. Cocokkan ID, perusahaan, kode dan judul. Abaikan entri privat, kedaluwarsa dan tidak konsisten. Jeda empat detik, delapan daftar bergiliran, tanpa membuka endpoint detail yang ditolak. Tanggal aktivasi tidak digunakan sebagai tanggal posting. Ringkasan tidak boleh mengganti detail atau membuka kembali riwayat tertutup.
- Lokr dan Fungsi.id memakai operasi pencarian dan detail publik. Setiap empat pencarian diselingi pengambilan detail, sehingga pencarian yang lambat tidak membatalkan seluruh putaran. Rotasi disimpan per sumber. Maksimal 24 kueri dan 55 atau 24 detail. Jeda minimum empat detik.
- [Bank Mandiri](https://jobs.talentics.id/pt-bank-mandiri-persero-tbk) menggunakan halaman pemberi kerja dengan pengecekan URL kanonis serta penanda terbit, tutup, tenggat, dan slug. Hanya halaman pertama. Tidak memakai API internal atau formulir. [StraitsX](https://job-boards.eu.greenhouse.io/straitsx) memakai [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html), termasuk domain lowongan Eropa dengan validasi perusahaan dan lokasi.
- [EY](https://careers.ey.com/ey/search/?q=&locationsearch=Jakarta), [Deloitte](https://jobs.sea.deloitte.com/search/?q=&locationsearch=Jakarta) dan [Zurich](https://www.careers.zurich.com/search/?q=&locationsearch=Jakarta) membaca daftar publik Jakarta serta detail di host yang sama. Batas empat, lima dan satu halaman daftar yang ditautkan, masing-masing maksimal sembilan detail dengan jeda minimum empat detik. Tidak ada akun atau layanan berbayar yang dibuat. Pastikan ketentuan penggunaan dan retensi portal tambahan sebelum rilis terjadwal.
- Pemeriksaan lain tidak membuka jalur baru untuk WTW dan SmartRecruiters karena kebijakan robots, serta UOB karena 503 pada pemeriksaan awal. Pencarian di portal eksternal tidak menambah hitungan otomatis.

## Notifikasi resmi melalui OAuth baca-saja

Opsional, khusus kotak Gmail terpisah. Jangan gunakan akun pribadi, cookie atau sandi aplikasi. Jalur ini belum diuji dengan akun nyata. Gunakan hanya jika pengolahan notifikasi diizinkan.

1. Atur [notifikasi JobStreet](https://id.jobstreet.com/id/my-activity/saved-searches) dan [LinkedIn](https://www.linkedin.com/help/linkedin/answer/a511279) agar sampai langsung ke kotak khusus. Gunakan filter untuk memberi label tepat `RadarKarier`. Penerusan dapat memengaruhi validasi pengirim.
2. Aktifkan Gmail API dalam proyek Google milik pemilik. Otorisasi klien OAuth dengan akses offline dan hanya cakupan `https://www.googleapis.com/auth/gmail.readonly`. Ikuti [alur Google](https://developers.google.com/identity/protocols/oauth2/web-server#offline). Cakupan dapat membaca seluruh kotak, sehingga akun terpisah penting. Periksa masa berlaku refresh token jika aplikasi OAuth masih dalam pengujian.
3. Simpan alamat kotak pada `RADAR_ALERT_USER` serta nilai OAuth pada `RADAR_ALERT_CLIENT_ID`, `RADAR_ALERT_CLIENT_SECRET`, `RADAR_ALERT_REFRESH_TOKEN` di Actions Secrets. Jangan mengirim nilai melalui chat atau PR. Tanpa keempat nilai, tidak ada akses ke kotak. Konfigurasi parsial menghasilkan pemberitahuan konfigurasi.
4. Verifikasi kecocokan akun, cakupan, label, pengirim dan DMARC. [Daftar](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list) dan [isi](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get) dibatasi 12 pesan berlabel selama dua hari, di bawah 384.000 byte per pesan. Jangan mengikuti tautan pelacak, menyimpan isi email atau mengubah pesan. Hanya metadata iklan yang lolos validasi masuk ke riwayat terenkripsi.

## Pemeriksaan dan rilis

Gunakan perintah pengujian di README. Pilihan **Top 30 pilihan** pada dashboard hanya menyertakan detail aktif yang diperiksa dalam tujuh hari terakhir, bertautan HTTPS dan memiliki skor. Iklan lebih dari 180 hari tanpa tenggat tidak masuk. Pilihan tetap tunduk pada filter. Peringkat menggabungkan bidang, pengalaman, kompetensi dan kebaruan. Tetap periksa persyaratan di sumber.

Jangan rilis tanpa persetujuan. Periksa ulang SHA main, selaraskan cabang pengembangan tanpa force-push, dan verifikasi blob terbaru `web/data.enc.json` sama dengan main sebelum penggabungan. Jalankan kembali CI. Bila perlu pemulihan, gunakan PR pembalik kode saja dan pertahankan snapshot terenkripsi terbaru.
