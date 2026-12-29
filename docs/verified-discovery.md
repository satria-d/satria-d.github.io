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

Pemulihan rilis dilakukan lewat PR pembalikan kode yang mempertahankan web/data.enc.json terbaru. Jangan mengembalikan snapshot lama. Jalankan pemeriksaan CI dan periksa hash snapshot sebelum publikasi.
