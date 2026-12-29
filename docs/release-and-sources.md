# Rilis dan pengukuran sumber · 22 Desember 2026 WIB

## Produksi

[PR #1](https://github.com/satria-d/satria-d.github.io/pull/1) dirilis dengan persetujuan pemilik. Sebelum merge, 17 commit data baru masuk dari main. Cabang diselaraskan dengan f55113e. Perbandingan tidak lagi menyertakan perubahan pada web/data.enc.json. [CI](https://github.com/satria-d/satria-d.github.io/actions/runs/50998451722) lulus. Commit rilis e2bd9fc memakai awalan pesan `[radar-sync] `. Hanya gunakan penanda tersebut saat pemilik meminta sinkronisasi pada rilis. Push biasa menerbitkan salinan yang sudah tersimpan.

[Sinkronisasi dan deployment](https://github.com/satria-d/satria-d.github.io/actions/runs/50998636322) memakai kredensial di Actions. Proses memeriksa urutan, URL dan penanda pertama dilihat milik entri lama, memeriksa enkripsi dengan membuka kembali hasil, lalu menulis secara atomik. Commit 185a8dc hanya mengubah data terenkripsi. [Pengujian produksi](https://github.com/satria-d/satria-d.github.io/actions/runs/51000326587) mencocokkan isi aset utama dan data dengan berkas rilis pada 1366, 390 dan 320 piksel, serta menguji penguncian saat masukan acak salah. Sesi pengguna dengan kata sandi asli tidak dibuka. Percobaan pertama gagal karena CSP menolak evaluasi string oleh alat uji. Pengujian ulang memakai pencarian elemen biasa. CSP tetap sama.

- 28 sumber dicoba dan 18 selesai penuh. Sepuluh sumber perlu diperiksa lewat Sumber & sinkron. Log publik hanya memuat total dan ringkasan angka Jooble.
- 119 tautan relevan, 107 estimasi posisi, 12 pengulangan (10,1%). 80 kelompok belum dikenali di riwayat. Ini menghitung kombinasi perusahaan, jabatan dan lokasi serta memeriksa URL lama. Pergantian judul atau lokasi bisa memengaruhi hasil.
- 17 kelompok bertanggal dalam tujuh hari. 25 sinyal penerimaan lulusan baru dihitung menurut aturan teks pada URL. Syarat jurusan dan kredensial tetap perlu diperiksa.
- Jooble menyelesaikan delapan kueri dengan 293 baris, satu baris tidak lengkap, 15 kecocokan dan lima ID berulang. Sepuluh posisi unik mencakup delapan eksklusif dan sudah termasuk dalam total.
- Pemulihan memakai PR pembalik perubahan aplikasi dari main terbaru, mengecualikan data. Cocokkan blob terenkripsi dengan main saat itu, ulangi CI dan uji situs. Jangan mengembalikan data lama atau memakai awalan sinkronisasi pada rilis pemulihan.

## Pemeriksaan akses

Izin untuk lowongan publik sudah dikonfirmasi pemilik. Aktivasi rute lain perlu mencakup host, metode, kuota, atribusi, dan retensi yang berlaku. Tidak ada penggunaan surel, cookie, token akun pelamar atau layanan berbayar dalam pengujian.

| Proyek | Hasil pemeriksaan dan keputusan |
| --- | --- |
| [JobSpy 1.5.0](https://github.com/speedyapply/JobSpy/tree/c1be997b61d6acefec8328f5f56c968ceef7e28a) | Pasar Indonesia tersedia di kelas Seek. Permintaan pencarian diarahkan ke host SEEK Australia, sementara tautan hasil memakai JobStreet Indonesia. LinkedIn memakai rute tamu. [Tes Actions](https://github.com/satria-d/satria-d.github.io/actions/runs/51000095114/job/157450856136) menjalankan kedua kelas dengan pengaman jaringan dan membaca robots.txt langsung. Kedua jalur ditolak. Nol permintaan daftar dikirim. Status ini berbeda dari laporan 403 HTML JobStreet sebelumnya. Tidak menjadi dependensi produksi. |
| [id-jobs](https://github.com/ceroberoz/id-jobs/tree/bb64daef2806918c95344fff1546e5943b318084) | Konfigurasi Scrapy memeriksa robots. Jalur data JobStreet dan Kalibrr yang digunakan belum terkonfirmasi sebagai API publik bagi Radar Karier. Tidak digunakan. |
| [crawling-loker-indonesia](https://github.com/yasirabd/crawling-loker-indonesia/tree/a16ae4689cb542200e1730b6df50d30b83db5114) | Menggunakan domain JobStreet lama dan menonaktifkan pemeriksaan robots. Domain lama mengalihkan pemeriksaan awal ke host lain. Tidak diadopsi. |
| [job-radar](https://github.com/amindraa05/job-radar/tree/6a0a68c79c110861c0801acf2b499aa60c987d39) | Pendekatan koleksi dari papan perusahaan digunakan sebagai acuan untuk pengujian Workable. Tidak mengimpor data repositori, akun atau profil pencari kerja proyek lain. |

Alternatif resmi meliputi [SEEK](https://developer.seek.com/) dan [LinkedIn Talent](https://learn.microsoft.com/en-us/linkedin/talent/job-postings/api/overview). Akses penerbitan iklan tidak membuktikan hak mengakses pencarian umum. Jika penerbit dalam hasil Jooble cocok dengan domain sumber sasaran, jumlah tidak langsung ditampilkan terpisah. Nama domain tidak dijadikan URL rekaan.

## Pengembangan setelah rilis

[Uji langsung enam sumber](https://github.com/satria-d/satria-d.github.io/actions/runs/51001275314/job/157454726729) memakai riwayat kosong, tanpa Jooble, tanpa sandi, dan tanpa menulis data produksi. Keenamnya berhasil. Tidak ada pengulangan di antara 21 posisi. Hasil tidak boleh ditambahkan langsung ke angka produksi.

| Sumber | Diperiksa | Lolos | Batas |
| --- | ---: | ---: | --- |
| Kalibrr | 85 kartu | 13 | Ringkasan saja. Lima Data & BI, empat Risk & Kredit, dua MT/ODP, satu perbankan dan satu underwriting. |
| Allianz Indonesia | 9 entri, 1 detail | 1 | Daftar Jakarta dan JSON-LD. Hanya posisi terbuka di tingkat awal dengan identitas yang cocok. |
| Igloo | 65 | 1 | Asuransi |
| Funding Societies | 89 | 2 | Data dan treasury |
| Techconnect | 139 | 3 | Keuangan dan MDP |
| Cube | 8 | 1 | Data |

Empat dari delapan posisi berdetail menunjukkan jalur lulusan baru secara eksplisit. Satu dari delapan bertanggal dalam sepekan terakhir. Sampel lokal terpisah pada lima perusahaan menghasilkan delapan posisi juga. Tujuh tidak ada di sampel pembanding lokal dua agregator dan satu halaman Kalibrr. Angka tujuh terbatas pada sampel itu.

- Kalibrr memutar 12 istilah dengan maksimum delapan halaman per siklus. Negara pada metadata harus cocok bila dicantumkan. Label pemula dipisahkan dari penerimaan lulusan baru. Detail yang pernah diblokir tidak diminta. Ringkasan tidak membuka kembali riwayat tertutup atau masuk Top 30 terverifikasi.
- [Workable](https://workable.readme.io/reference/jobs-1) mendokumentasikan daftar lowongan publik. Tujuan pengalihan resmi ke widget publik diverifikasi saat investigasi. Empat perusahaan memakai klien yang sama, jeda minimum empat detik dan penghentian bersama bila akses ditolak. Setiap akun memiliki status tersendiri. Hanya baris Indonesia dengan URL dan kode cocok yang dapat disimpan. Nama pemberi kerja dan URL iklan dipertahankan. Gunakan hanya untuk pemantauan pribadi. Tinjau ketentuan penggunaan dan retensi sebelum memperluas distribusi.
- [Allianz](https://careers.allianz.com/global/en/search-results?qcity=Jakarta) menggunakan daftar publik halaman pertama. Maksimum lima detail dengan jeda minimum empat detik. Halaman harus sesuai dengan URL kanonis, ID, judul, lokasi dan tanggal. Tidak ada permintaan ke formulir.
- Tanggal akhir tertulis diperiksa bila formatnya dikenali. Tanggal lewat tidak menutup riwayat akibat hilangnya iklan. Syarat mahasiswa aktif tanpa jalur lulusan disaring. Jangka kurang dari setahun dibaca sebagai batas atas. Lokr dan Fungsi.id membagi kuota waktu agar pencarian berikutnya tetap mendapat giliran, dengan batas maksimum 55 dan 24 detail.

## Cara mengulangi

Gunakan lingkungan uji terpisah. Jalankan tes di README. Untuk pengukuran publik tanpa data pemilik gunakan `python scripts/measure-coverage.py --employer-check`. Tambahkan `--include-paused Kalibrr` hanya setelah jendela jeda berakhir dan izin sesuai. Skrip melaporkan angka agregat. Untuk pengujian produksi jalankan `python scripts/check-live.py` di revisi yang sedang disajikan setelah memasang Playwright dan Chromium. Uji JobSpy terpisah menggunakan wheel python-jobspy 1.5.0 dengan SHA-256 `83deebd0e50493cec0f2211b522a341a161b70db208e935806b2c6802f13d053` dan `python scripts/check-routes.py` tanpa akses rahasia. Pemicu sementara dihapus setelah uji.

## Pemeriksaan ulang 29 Desember 2026 WIB

### Produksi setelah rilis

Semua 18 eksekusi terjadwal sejak rilis sampai [29 Desember 14.25 WIB](https://github.com/satria-d/satria-d.github.io/actions/runs/52472709489) selesai. Pada putaran terakhir 17 dari 18 sumber yang dicoba berhasil penuh. Terlihat 56 URL dan 55 kelompok, enam bertanggal dalam tujuh hari. Angka per putaran tidak mewakili isi arsip. Aset utama dan salinan terenkripsi yang diunduh dari situs cocok dengan main 6d4d8f0. Uji lokal Chromium memakai respons tersebut di tiga ukuran. Akses langsung Chromium ke situs terputus sehingga pemeriksaan jaringan dilakukan terpisah.

Jooble muncul di sembilan putaran. Sebanyak 72 permintaan menyelesaikan 72 kueri dengan 2.585 baris dan 166 baris dilewati. [Putaran terakhir dengan hasil Jooble](https://github.com/satria-d/satria-d.github.io/actions/runs/52243968603) menghasilkan sepuluh kelompok eksklusif. Log lama tidak menjelaskan alasan semua jeda. Kesalahan satu baris dapat memicu jeda hingga 72 jam walaupun semua kueri selesai. PR ini menjaga peringatan kesalahan data dan waktu keberhasilan penuh sebelumnya, sambil mempertahankan jendela enam jam bagi hasil parsial Jooble, Lokr dan Fungsi.id yang menyelesaikan semua kueri dan menghasilkan rekaman valid. Kegagalan transportasi dan instruksi waktu tunggu tetap didahulukan. Hanya angka dari daftar tetap yang dicatat, termasuk status konfigurasi dan jeda Jooble. Kode baru diuji tanpa kredensial produksi.

### Sampel publik independen

Uji lokal menggunakan 19 sumber terpilih tanpa arsip, email, Jooble, Lokr atau Fungsi.id. Gabungkan hasil terakhir setiap sumber dengan fungsi coverage. Uji ulang menggunakan respons asli yang disimpan sementara untuk memeriksa kategori dan penggabungan. Waktu pengambilan berbeda. Jangan menambahkan hasil ini ke total produksi.

- Enam sumber pada pengukuran 22 Desember menghasilkan 22 posisi pada 29 Desember sebelum perbaikan. Papan Amartha di Workable menambahkan satu posisi dari 552 entri. Pencocokan rekonsiliasi memerlukan konteks transaksi keuangan.
- Pencarian umum Deloitte awalnya menghasilkan nol dan peringatan format. Satu dari lima halaman daftar dialokasikan untuk [program mahasiswa dan lulusan](https://jobs.sea.deloitte.com/go/Students/4636010/?location=jakarta). Pemeriksaan sembilan detail menghasilkan empat posisi, dua Graduate Programs dan dua konsultasi. SR&T adalah singkatan divisi. Syarat batas atas pengalaman dibaca terpisah dari minimum. Batas tetap sembilan detail.
- Sumber lainnya menyumbang EY 8, Amar Bank 3, BCA 3, Zurich 2, GoTo 1 dan ATI 1. Tidak ada kecocokan di Danamon, Ninja Van, Lalamove, Nium atau PayJoy. Dari 45 URL, tiga program nasional BCA muncul juga di Kalibrr. Pencocokan terbatas pada nama program dan penempatan yang diamati. Jumlah menjadi 42 kelompok termasuk 31 dengan detail, 11 hanya ringkasan. Penggabungan kedua mempertahankan 45 URL. Sebelas dari 31 detail menunjukkan jalur lulusan, tanpa menjamin kecocokan jurusan.
- Kalibrr memberi 14 ringkasan berdeskripsi dari 66 kartu, tujuh ditandai terbuka bagi lulusan baru. LinkedIn melarang ketiga jalur daftar untuk agen ini. JobStreet mengizinkan jalur daftar dalam robots.txt, tetapi satu permintaan daftar aktuaria menghasilkan 403. Tidak dicoba ulang. Tidak ada jalur privat yang diakses.
