# Pemeriksaan portal dan pemulihan Jooble

Pengukuran 30 Desember 2026 WIB. Gunakan angka per putaran, jangan menjumlahkannya dengan total produksi atau dengan arsip.

## Perbandingan terbatas

Hasil publik dalam sesi yang sama, tanpa email, login, arsip atau API berbayar. Jalankan kolektor Freehire dengan 28 kueri awal lalu 33 kueri pada respons yang sama. Gabungkan dua portal baru dengan fungsi coverage. Kueri eksperimen yang tidak dipilih tidak dihitung.

| Sampel | Iklan indeks diperiksa | Kelompok unik lolos | Atribusi LinkedIn | Atribusi JobStreet | Sinyal lulusan baru |
| --- | ---: | ---: | ---: | ---: | ---: |
| Freehire awal | 913 | 24 | 9 | 0 | 9 |
| Freehire baru | 1.069 | 31 | 11 | 0 | 9 |
| Ditambah FLIN dan KPMG | 1.069 | 34 | 11 | 0 | 11 |

Empat detail perusahaan diperiksa. Dua posisi menyebut lulusan baru, satu menyebut pengalaman 2–3 tahun. Syarat jurusan tetap perlu dicocokkan. Kedua versi menemukan satu kandidat aktuaria dari indeks. Agregator hanya menyumbang sinyal. Hasil dapat berubah menurut waktu pengambilan, batas tujuh hari dan urutan penerbit. Pengukuran baru terhadap seluruh riwayat hanya ada di SYNC_COUNTS pada job prepare produksi.

## Batas akses dan kualitas

- [KPMG Siddharta Advisory](https://careersatadvisory.kpmg.co.id/) memakai pencarian publik Jakarta dan tautan detail dalam domain yang sama. Cocokkan URL kanonis dan nomor lamaran. Abaikan talent pool. Jeda minimal enam detik dan maksimum lima detail. [Ketentuan](https://kpmg.com/id/en/misc/legal.html) terkait penggunaan pribadi berlaku.
- [FLIN](https://flin.co.id/karir/) memakai daftar karier publik serta maksimal lima detail, jeda minimal enam detik. Periksa judul, lokasi dan ID lamaran. Simpan metadata untuk penggunaan pribadi tanpa menyalin deskripsi. [Ketentuan](https://flin.co.id/syarat-dan-ketentuan/). Kedua portal diperiksa dengan robots.txt. Tidak membuka formulir, mengambil sesi, atau mengirim lamaran. Tanpa pemeriksaan ulang dalam tujuh hari, pindahkan hasil ke Perlu dicek.
- [Freehire](https://freehire.me/docs/api/data) untuk pemakaian pribadi nonkomersial. Tambahan lima kueri dan maksimal lima pemeriksaan ulang. Jeda empat detik, maksimal 240 detik. Hanya metadata. Penerbit LinkedIn dan JobStreet dihitung terpisah dari akses langsung. [SEEK](https://developer.seek.com/use-cases/job-posting/reflecting-job-ads) tidak menyediakan pencarian umum melalui API ini.
- Indonesia Re menautkan profil JobStreet. OCBC menautkan pencarian Oracle. Mandiri menandai ODP tutup, Bank Muamalat meminta pemeriksaan browser, UOB dan Skha gagal pada pemeriksaan awal. Tidak melewati pembatasan atau mengambil API internal. Tidak ada hasil yang ditambahkan dari halaman promosi.
- Lokr merotasi istilah khusus pada 24 kueri. Sampel riil mencakup iklan lama dan persyaratan aktuaria senior. Pertahankan ambang waktu dan pengalaman. Arsip tetap tersimpan. Semua sumber mematuhi jeda server yang lebih panjang.

## Jooble

[Putaran sebelum perbaikan](https://github.com/satria-d/satria-d.github.io/actions/runs/52243968603) menyelesaikan delapan permintaan, 282 baris, 19 baris dilewati dan sepuluh posisi unik. Kode lama memberi jeda berlipat hingga 72 jam ketika satu batch berstatus parse_error. Jumlah baris yang dilewati sendiri tidak membuktikan penyebab setiap kesalahan.

Koreksi hanya untuk status lokal lama yang menyimpan delapan respons lengkap tanpa pengulangan, hasil unik dan baris rusak, serta durasi sesuai perhitungan lama hingga toleransi delapan menit proses. Tunggu minimal enam jam. Jangan memperpendek Retry-After, kegagalan HTTP, penolakan, kueri terputus, atau batas host. recoveredLocalDelay=1 membuktikan koreksi terjadi. Periksa apiRequests dan completedQueries secara terpisah. usableRows menghitung baris yang dapat diproses sebelum penyaringan relevansi dan estimatedUnique menghitung hasil setelah penyaringan. Jeda enam jam dan maksimum dua percobaan per kueri tetap berlaku.

[Putaran pemulihan 30 Desember](https://github.com/satria-d/satria-d.github.io/actions/runs/52628179826/job/162860031513) menyelesaikan 8 dari 8 kueri. Dari 320 baris, 263 dapat diproses dan lima posisi unik lolos pemeriksaan akhir. Sebanyak 55 tautan tidak lolos dan dua baris kehilangan nama perusahaan. Rincian 55 penolakan belum tersedia. Pada putaran berikutnya, linkTypes memisahkan URL tidak aman, domain Jooble lain, domain luar, jalur pengalihan yang dikenal dan jalur lain. Angka tersebut merupakan bagian dari issues.link. Jangan menjumlahkannya lagi dengan invalidRows. Tidak ada URL ditolak yang dikunjungi atau dicetak.

Pemulihan rilis dilakukan lewat PR pembalikan kode yang mempertahankan web/data.enc.json terbaru. Jangan mengembalikan snapshot lama. Jalankan pemeriksaan CI dan periksa hash snapshot sebelum publikasi.

## Pemeriksaan duplikasi dan tanggal

Uji 30 Desember pada dua respons publik dengan tanggal yang sama menemukan satu posisi modelling ditulis dengan nama perusahaan induk dan unit syariahnya. Rincian keduanya sesuai untuk perangkat lunak, nama model, sistem konversi, dan tugas pemodelan. Sebelumnya dihitung dua kali. Setelah perbaikan, dua URL membentuk satu posisi pada pengukuran dan pada dashboard untuk kedua urutan masukan. Nama, URL dan riwayat asli tetap terpisah. Aturan khusus ini memerlukan pasangan penerbit yang sesuai, jabatan, kota dan tanggal publikasi yang cocok. Jangan menyamakan kedua entitas secara umum.

Umur pemeriksaan terakhir menggunakan hari kalender WIB. Pengujian mencakup perubahan tanggal pada pukul 17.00 UTC dan batas tujuh hari. Salinan lama atau ditarik tetap tersedia sebagai referensi tanpa mengubah kelayakan lowongan lain yang masih berlaku. Riwayat hitungan per putaran tidak dihitung ulang saat rilis kode. Angka kolektor yang sudah dikoreksi tersedia pada sinkronisasi berikutnya.
