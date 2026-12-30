# Iklan dari penerbit dan portal perusahaan

Pengukuran 30 Desember 2026 WIB. Perbandingan ini mengukur penemuan pada sampel. Hasilnya tidak bisa langsung ditambahkan ke jumlah produksi karena sebagian posisi mungkin sudah ada dalam arsip atau sumber lain.

## Validasi Jooble

Pada [putaran produksi](https://github.com/satria-d/satria-d.github.io/actions/runs/52628179826/job/162860031513), 55 tautan dan dua baris tanpa perusahaan ditolak dari 320 baris. Diagnostik saat itu hanya menyimpan jumlah. Penyebab per tautan tidak dapat direkonstruksi. Pemeriksaan ulang menemukan bentuk /away/ yang tidak dikenali oleh validator lama.

[Uji berpasangan melalui API regional](https://github.com/satria-d/satria-d.github.io/actions/runs/52713143892/job/163140078462) memakai empat permintaan. Kedua versi menerima respons yang sama. Dari 160 baris, jumlah yang dapat dibaca naik dari 145 menjadi 160. Setelah seleksi dan pengelompokan, estimasi posisi unik naik dari tiga ke enam. Hasil ini tidak menjamin tujuan akhir tautan aktif.

- Hanya izinkan /away/ di host HTTPS id.jooble.org. Wajib ada ID di respons API yang sama persis dengan ID di jalur. Izinkan hanya parameter atribusi yang diketahui dan divalidasi satu per satu. Tolak fragmen, parameter berulang, tujuan bebas dan pengodean pemisah.
- Simpan tautan beratribusi untuk pengguna, gunakan ID yang sama untuk /away/, /desc/ dan /jdp/ dalam deduplikasi. Kolektor tidak mengikuti pengalihan. Dashboard memperingatkan sebelum tautan dibuka.
- Kuota, jeda, batas percobaan dan penanganan HTTP 429 tidak berubah. Jangan mengulangi pengambilan untuk membandingkan validator. Jangan menyimpan URL mentah atau kunci dalam log.

## Batas sumber baru

| Sumber | Yang diperiksa | Batas interpretasi |
| --- | --- | --- |
| Info Loker Banten | Tujuh kueri RSS. Artikel dan kualifikasi terstruktur, satu tautan JobStreet Indonesia dengan ID numerik, tanggal dalam 14 hari, tanpa tanda penutupan | Ringkasan. Artikel dan URL asli ditampilkan terpisah. Tujuan JobStreet tidak dibuka oleh kolektor |
| Freehire | 33 kueri publik yang sama. Tambahan magang riset kuantitatif dengan bukti pembersihan dan analisis data | Atribusi LinkedIn berasal dari indeks. Posisi aktuaria untuk lulusan Matematika yang terakhir terlihat 8–14 hari lalu hanya masuk pemeriksaan ulang |
| PFI Mega Life | Daftar posisi, uraian dan formulir pada halaman perusahaan | Tanpa tanggal terbit, jangan gunakan tanggal ditemukan sebagai pengganti |
| CAR Life Insurance | Program magang dan tautan formulir | Beberapa divisi menerima peserta. Tidak dihitung sebagai posisi aktuaria khusus |
| RWI Consulting | Uraian program, kualifikasi dan tombol lamaran | Penerimaan lulusan baru dinilai dari persyaratan |
| MSIG Indonesia | Maksimal tiga halaman dan tujuh detail, dahulukan aktuaria dan reasuransi | Penerimaan CV untuk kesempatan mendatang masuk antrean pemeriksaan |
| Atlas Reinsurance Broker | Kartu karier dengan tanggal dan tombol lamaran | Iklan lebih dari 30 hari tanpa tenggat masuk antrean pemeriksaan |
| Bank Sinarmas | Detail yang masih tercantum pada daftar sekarang. Cocokkan judul dan tenggat dengan periode lamaran | Abaikan tanggal yang berlalu, lamaran yang belum dimulai dan penanda tidak aktif. Tanpa tombol yang jelas perlu pemeriksaan |

[Percobaan dengan Maybank](https://github.com/satria-d/satria-d.github.io/actions/runs/52714429187) gagal pada HTTP 403 dari peladen GitHub meski direktori program dapat dibaca pada uji lokal. Parser dipertahankan untuk uji terpisah. Maybank tidak dijadwalkan dan tidak menyumbang posisi. Akses langsung LinkedIn dan JobStreet tetap dibatasi. Tidak ada login, cookie pribadi, pengiriman formulir atau layanan berbayar baru.

## Cara membandingkan

Dari direktori utama jalankan `python scripts/compare-public.py /lokasi/checkout-pembanding` dengan checkout tepercaya dari revisi 6c4f973. Gunakan lingkungan tanpa rahasia. Respons Freehire dibaca sekali dan diputar ulang di memori untuk versi lama. Tahap pertama mengisolasi perubahan aturan seleksi. Tahap kedua menambahkan portal yang sebelumnya tidak dibaca. Penghitungan memisahkan antrean pemeriksaan, mengelompokkan perusahaan, posisi dan lokasi, serta menguji bahwa pemrosesan dua kali tidak menambah baris. Sampel tidak memuat arsip pengguna. Jika data tidak lengkap, periksa status per sumber dan jangan menyebut selisihnya sebagai peningkatan seluruh sistem.

## Hasil uji berpasangan

[GitHub Actions](https://github.com/satria-d/satria-d.github.io/actions/runs/52722432800/job/163171278019) menyelesaikan 33 kueri Freehire dengan 1.058 iklan yang sama untuk kedua versi. Enam portal perusahaan memeriksa 20 entri. Tujuh kueri RSS memeriksa 37 artikel dengan 19 ID JobStreet berbeda. Satu posisi teratribusi JobStreet lolos sebagai ringkasan, satu perlu pemeriksaan. Atribusi LinkedIn pada indeks naik dari 11 ke 12.

| Kelompok | Versi lama | Filter baru saja | Dengan portal dan RSS |
| --- | ---: | ---: | ---: |
| Data dan BI | 8 | 9 | 11 |
| Konsultasi | 2 | 2 | 3 |
| Asuransi | 1 | 1 | 2 |
| Aktuaria | 1 | 1 | 1 |
| Perbankan | 9 | 9 | 9 |
| Risiko dan kredit | 7 | 7 | 7 |
| Graduate Programs | 1 | 1 | 1 |
| MT dan ODP | 1 | 1 | 1 |
| Estimasi unik lolos | 30 | 31 | 35 |
| Terpisah untuk pemeriksaan | 8 | 10 | 18 |

Tiga dari 35 posisi berasal langsung dari perusahaan dengan syarat yang menyebut lulusan baru. Sisanya 32 ringkasan. Tidak ada tumpang tindih antar-URL yang lolos dalam sampel ini. Angka tersebut tidak mengukur duplikasi sebelum filter. Hasil Jooble merupakan eksperimen terpisah.

## Rilis dan pemulihan

Rilis kode biasa mempertahankan snapshot terenkripsi saat ini. Penjadwal mengisi data pada sinkronisasi berikut yang memenuhi jeda setiap sumber. Periksa angka per kategori, penerbit dan penolakan Jooble di SYNC_COUNTS. Jika diperlukan, buat PR pembalikan perubahan kode di atas main terbaru, pertahankan web/data.enc.json yang terkini, jalankan tes dan verifikasi paket Pages. Jangan memulihkan seluruh pohon revisi lama.
