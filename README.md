# Laporan & Dokumentasi Praktikum Teori Graf

---
## Praktikum 1: Longest Increasing Subsequence (LIS) dengan Tree & DFS

### 1. Cara Penggunaan
Buka file Praktikum_Monotonically_Increasing_Number.cpp lalu lakukan debug dan run. 

### 2. Input Program
* Urutan bilangan didefinisikan langsung di dalam fungsi `main()` pada variabel `sequence` yaitu (`{4, 1, 13, 7, 0, 2, 8, 11, 3}`).
* Kalau mau menguji urutan bilangan lain, ubah isi `vector<int> sequence = { ... };` di `main()` lalu kompilasi ulang program.

### 3. Output Program
Program akan membangun pohon kemungkinan *increasing subsequence*, menelusurinya secara iteratif dengan `dfs()`, lalu menampilkan ke terminal:
* **Panjang LIS Maksimum**: jumlah elemen terpanjang yang berhasil ditemukan.
* **Subsequence Optimal**: daftar seluruh *subsequence* menaik yang panjangnya sama dengan panjang maksimum.

Contoh output untuk input `{4, 1, 13, 7, 0, 2, 8, 11, 3}`:
```text
Panjang LIS Maksimum: 4
Subsequence Optimal:
[ 0 2 8 11 ]
[ 1 2 8 11 ]
[ 1 7 8 11 ]
[ 4 7 8 11 ]
```

---
## Praktikum 2: The Knight's Tour (Open Tour & Closed Tour)

### 1. Cara Penggunaan
Buka file knights_tour.py lalu lakukan debug dan run. 

Di dalam antarmuka GUI, pengguna dapat:
* Memilih mode **Open Tour** atau **Closed Tour**, serta ukuran papan (`4`, `5`, `6`, `8`, `10`, `12`).
* Mengklik langsung kotak pada papan untuk memilih posisi awal, atau mengetik notasi catur / tombol **Acak**.
* Beralih gaya tampilan antara **Diagram Soal** (garis) dan **Papan Catur** (bernomor).
* Menggunakan kontrol animasi (**Play/Pause**, **Prev**, **Next**, **Awal**, **Semua**, pilihan kecepatan, dan *slider* langkah).
* Menjalankan **Benchmark N\*N** untuk menguji seluruh kotak awal dan tombol **Ekspor File** untuk menyimpan `.svg`, `.html`, dan `.txt`.

### 2. Input Program
* **Ukuran papan (`N`)**: bilangan bulat ukuran papan $N \times N$ (standar `8`). Pada GUI tersedia pilihan `4, 5, 6, 8, 10, 12`.
* **Posisi awal (`start`)**:
  * **Notasi catur** (untuk $N \le 26$, *case-insensitive*): contoh `'a1'`, `'e4'`, `'h8'`.
  * **Koordinat 0-based**: format `'r c'` atau `'r,c'`, contoh `'0 0'` atau `'0,0'`.
  * **Acak**: ketik `'acak'` atau `'random'` pada prompt CLI, atau klik tombol **Acak** pada GUI.
* **Jenis tour**: `Open Tour` atau `Closed Tour`.

### 3. Output Program
* **Tampilan Terminal (CLI)**:
  * **Status pencarian** (termasuk informasi bila tidak ada solusi, seperti papan $4\times4$).
  * **Matriks nomor langkah** (`01` hingga $N^2$) lengkap dengan label baris dan kolom.
  * **Urutan rute perjalanan** (mis. `01:a1 -> 02:b3 -> ...`, dan penanda kembali ke kotak awal untuk *Closed Tour*).
  * **Ringkasan eksekusi**: hasil verifikasi independen (`VALID`), mode, kotak awal -> akhir, status *attacking square*, jumlah *backtrack*, jumlah node yang dicek, dan waktu proses (ms).
* **Tampilan GUI**: visualisasi papan & rute interaktif dengan animasi langkah demi langkah, panel statistik, serta daftar urutan langkah.
* **Ekspor File (opsional / via `--export`)**:
  * `<prefix>.svg` — Diagram garis rute perjalanan kuda (titik awal, panah akhir, dan garis putus-putus merah untuk *Closed Tour*).
  * `<prefix>.html` — Visualisasi interaktif berbasis browser dengan kontrol *Play/Pause*, *slider* langkah, kecepatan, tombol unduh SVG, dan mode tampilan diagram/papan catur.
  * `<prefix>.txt` — Laporan teks gabungan berisi ringkasan eksekusi, matriks papan, dan daftar rute.
  catatan: prefixnya adalah `rute_open_ukuranpapan_kotakawal`
* **Output Benchmark**: tabel perbandingan **Open Tour** dan **Closed Tour** untuk seluruh $N^2$ kotak awal (jumlah valid/target, waktu Min/Avg/Max dalam ms, dan *Max Backtrack*).
````
