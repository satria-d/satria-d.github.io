# Kualitas lowongan dan interval sinkronisasi

## Pemeriksaan 31 Desember 2026 WIB

Tujuan utama adalah menemukan lowongan yang terbuka untuk lulusan Matematika. Sinyal fresh graduate, jurusan, tanggal terbit, dan tanggal verifikasi disimpan terpisah. Periksa kualifikasi tambahan seperti sertifikasi sebelum mendaftar.

### Akses dan sumber

- Lokr. Untuk iklan Aktuaria dan Graduate Programs berumur 31–90 hari tanpa tenggat, periksa maksimal tiga halaman tambahan dalam batas waktu sumber yang sama. Respons API harus aktif. Alamat kanonis, ID, pemberi kerja, judul, lokasi, tanggal, syarat jurusan dan pengalaman harus selaras dengan data terstruktur. Masa berlaku halaman harus mencakup hari ini. Lokr harus menyatakan pengecekan di perusahaan dalam tujuh hari kalender terakhir. Tanggal itu tidak mengubah tanggal iklan dan tidak membuktikan secara independen bahwa perusahaan masih menerima pelamar. Bukti kedaluwarsa kembali ke antrean verifikasi.
- Deloitte. Cari Amplify Jakarta langsung, cocokkan ID formulir dan halaman resmi, gabungkan alias perusahaan untuk program yang sama. Singkatan SR&T tidak menunjukkan senioritas. Program berbeda tetap dipisah.
- ButuhKerja.ID. Lima kueri RSS publik, tanpa akun. Hanya satu perusahaan, satu posisi dan satu URL tujuan yang cocok per artikel maksimal 30 hari. Tautan ke JobStreet Indonesia dan LinkedIn disimpan sebagai rujukan yang perlu dicek. Tidak ada permintaan ke halaman terlarang. Tanggal artikel tidak menjadi tanggal iklan. Ringkasan lintas sumber tidak boleh menurunkan kualitas bukti lama.
- Portal lain. Sampel RSS UGM (10), Mimu's Jobs Indonesia (11) dan Lowongankerja15 (32) tidak menambah tujuan lamaran yang lolos aturan rujukan tersebut. Akses CDC UI dibatasi, ITB mengembalikan 503 dan LPKIA 502. Di Marein tenggat sudah lewat. Indonesia Re mengarah ke halaman perusahaan JobStreet. MSIG Life mengarah ke Darwinbox yang memberi 403. Swiss Re dan Zurich belum memberi tambahan terverifikasi. Head of Pricing di BCA Life terlalu senior.
- [Skha](https://skha.co.id/join-the-team/) bisa dibaca di lingkungan riset. Halaman program graduate ditutup. Research Analyst menerima semua jurusan. Pada [uji pertama](https://github.com/satria-d/satria-d.github.io/actions/runs/52803051749) dan [uji diagnostik](https://github.com/satria-d/satria-d.github.io/actions/runs/52803610805) koneksi runner gagal ketika memeriksa robots.txt. Parser hanya untuk pengujian dengan respons tersimpan. Sumber ini tidak dijadwalkan dan tidak masuk hitungan.

### Peninjauan kode publik

Tidak ada jalur baru yang membuktikan akses langsung bisa digunakan dari runner sesuai aturan platform. Tidak ada kode pihak ketiga berikut yang dijalankan atau diimpor.

| Repositori dan revisi | Temuan |
| --- | --- |
| [FrancisCodex/RolePort](https://github.com/FrancisCodex/RolePort/tree/2ece1885188d7810faf7d3163e80019bc1c5b20f) | Menggunakan JobSpy untuk LinkedIn. |
| [galih752/linkedin-job-market-api](https://github.com/galih752/linkedin-job-market-api/tree/17c2262c0e5851192765e112a7d2f2a63c673bcd) | Memakai jalur tamu LinkedIn yang sudah ditinjau. |
| [bennekrouf/jobscout](https://github.com/bennekrouf/jobscout/tree/1a6c312e5ec351be6b5a04e29c18ceca26d0589a) | JobStreet Singapura dan jalur tamu LinkedIn. |
| [adin-alxndr/data-job-market-indonesia](https://github.com/adin-alxndr/data-job-market-indonesia/tree/1babcd06dacd13c33e86bd3d3d6bb122bbf3bfe0) | Analisis data dengan Selenium di situs yang sama. |
| [Arfiadi/jobstreet-data-analysis](https://github.com/Arfiadi/jobstreet-data-analysis/tree/36d2ba314ff800dd06bef1319ebfd148a924ca3a) | Berkas historis Juni 2025. |
| [IrvanDimetrio/Linkedin-Data-Jobs-Analysis-in-Indonesia](https://github.com/IrvanDimetrio/Linkedin-Data-Jobs-Analysis-in-Indonesia/tree/b30aa1f52d76e22796cb118c39ebf62ff2c2f0af) | Analisis historis berbasis Selenium. |

### Interval

Dari 30 eksekusi berkala terakhir 19–31 Desember WIB hingga [eksekusi acuan](https://github.com/satria-d/satria-d.github.io/actions/runs/52826357653), median 29 jarak antarmulai 8 jam 57 menit, maksimum 15 jam 45 menit. Median lama eksekusi 6 menit 55 detik. Waktu pembuatan dan mulai sama pada semua 30 eksekusi. Data ini tidak mengidentifikasi pemicu mana yang terlambat atau hilang. [Panduan GitHub](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows) menjelaskan keterlambatan dan kemungkinan antrean dibuang.

Pemicu menit ke-41 setiap jam menjalankan pemeriksaan singkat atas waktu commit terakhir yang menyentuh web/data.enc.json di main. Jadwal melewati pengujian, koleksi dan publikasi bila umur data kurang dari enam jam. Penyimpanan snapshot baru memulai interval berikutnya. Pull request, rilis dan permintaan manual tetap memakai aturan masing-masing. Batas Jooble delapan kueri per jendela enam jam dan Retry-After tetap berlaku. Tidak ada layanan eksternal berbayar. Jadwal GitHub tidak menjamin waktu mulai. Ukur ulang selisih waktu commit snapshot yang berhasil, keluarkan rilis manual dan jangan hitung pemeriksaan singkat sebagai sinkronisasi.

### Perlindungan dan pemulihan

Hanya penghitung agregat masuk log. previousReview menghitung ulang kelompok yang terakhir terlihat pada sinkronisasi sebelumnya dan memeriksa yang muncul lagi. Rekonstruksi bisa berbeda dari jumlah yang dilaporkan jika ada catatan terlindungi atau penggabungan baru. Data yang tidak terlihat tidak dinyatakan tutup. Untuk membatalkan rilis, buat PR pengembalian perubahan kode dari main terbaru, pertahankan hash berkas terenkripsi terbaru, jalankan seluruh pemeriksaan, lalu gabungkan tanpa awalan sinkronisasi rilis. Cocokkan kembali berkas Pages dengan commit yang diterbitkan.
