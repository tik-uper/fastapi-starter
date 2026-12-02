# Fullstack Developer Intern — Live Coding Test (60 Menit)

Di sesi ini kamu akan menyelesaikan fitur-fitur utama pada mini-project **Event Participant Dashboard** menggunakan **FastAPI (Python)**, **SQLite**, dan **Frontend** (starter HTML/CSS/JS sudah disediakan, namun kamu bebas memakai framework lain jika lebih nyaman).

> Kamu tidak wajib menyelesaikan seluruh use case 100%. Kami menilai cara kamu memahami kebutuhan, merancang logic, menangani *edge case*, dan melakukan debugging. Silakan jelaskan alur pikirmu sambil mengerjakan.

---

## Cara Menjalankan Project

1. Pastikan Python 3.10+ terinstall, lalu buat virtual environment dan install dependency:
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan server dari root folder project:
   ```bash
   uvicorn backend.main:app --reload
   ```
3. Akses di browser:
   - Dashboard: `http://127.0.0.1:8000`
   - API Docs (Swagger): `http://127.0.0.1:8000/docs`

---

## Konteks

Tim operasional menerima data pendaftar event dari **2 cabang berbeda** (`data/db_cabang_a.json` dan `data/db_cabang_b.json`) yang perlu disatukan ke database terpusat (`data/event.db`).

Kondisi data saat ini:
- Struktur kolom, format tanggal, dan penamaan label (seperti gender dan kota) tidak konsisten antar cabang.
- Beberapa peserta tercatat ganda di kedua cabang dengan kelengkapan informasi yang berbeda.
- Event memiliki batasan kuota peserta aktif per kota beserta sistem *waitlist*.

---

## Kebutuhan Fitur (3 Use Cases)

### Use Case 1 — Konsolidasi Data & Daftar Peserta (`GET /api/participants`)
1. Satukan data dari Cabang A dan Cabang B ke format yang seragam:
   - `gender` dibakukan menjadi `Male`, `Female`, atau `Unknown`.
   - `city` dirapikan (Title Case, atau `Unknown` jika kosong).
   - `email` diseragamkan dan tidak boleh duplikat.
   - `registered_at` diseragamkan ke format `YYYY-MM-DD HH:MM`.
2. Jika ditemukan peserta dengan email yang sama di kedua cabang, gabungkan datanya dengan aturan:
   - Status `attended` diprioritaskan dibanding `registered`.
   - Field `gender` atau `city` yang kosong/`Unknown` dilengkapi dari sumber lain jika tersedia.
   - `registered_at` menggunakan waktu pendaftaran yang paling awal.
   - `source` ditandai sebagai `merged`.
3. Endpoint `GET /api/participants` harus mendukung:
   - Filter berdasarkan `gender` dan pencarian (`search`) pada nama atau email.
   - Pengurutan (`sort_by`: `name`, `city`, `registered_at`, `status`; `order`: `asc`, `desc`). Parameter pengurutan di luar daftar tersebut harus ditolak (`400`).

---

### Use Case 2 — Ringkasan Dashboard (`GET /api/summary`) & Integrasi Tampilan
1. Lengkapi endpoint `GET /api/summary` agar mengembalikan statistik sesuai schema response yang tersedia (`total_participants`, `active_participants`, `waitlisted_participants`, `by_gender`, `by_city`, dan `attendance_rate`):
   - Peserta aktif adalah peserta berstatus `registered` dan `attended`.
   - Persentase kehadiran (`attendance_rate` keseluruhan maupun `rate` per kota) hanya dihitung terhadap peserta aktif (dibulatkan 2 desimal).
2. Pastikan halaman Dashboard di `http://127.0.0.1:8000` dapat menampilkan kartu ringkasan, distribusi kota, daftar peserta, serta fungsi filter & sorting dengan normal tanpa error.

---

### Use Case 3 — Manajemen Kuota, Pendaftaran & Pembatalan
Aturan kuota peserta aktif per kota: **Jakarta (4)**, **Bandung (3)**, **Surabaya (3)**, dan **kota lainnya (2)**.

1. **Tambah Peserta (`POST /api/participants`):**
   - Validasi input (nama tidak kosong, format email valid, status awal hanya `registered` atau `attended` — tolak dengan `400` jika tidak valid).
   - Tolak dengan `409` jika email sudah terdaftar.
   - Simpan data secara permanen ke database dengan `source = "manual"` (`201`).
   - Jika kuota aktif di kota tersebut sudah penuh:
     - Pendaftar `registered` otomatis masuk ke status `waitlisted`.
     - Pendaftar yang langsung memilih `attended` harus ditolak (`400`).
2. **Batalkan Peserta (`DELETE /api/participants/{email}`):**
   - Kembalikan `404` jika peserta tidak ditemukan.
   - Tolak dengan `400` jika peserta sudah berstatus `attended`.
   - Jika pembatalan membuka kembali slot kuota aktif di kota tersebut, peserta `waitlisted` yang mendaftar paling awal di kota yang sama harus otomatis naik menjadi `registered`.
   - Kembalikan email yang dibatalkan beserta data peserta yang dipromosikan (jika ada).
3. **Frontend Dashboard:**
   - Hubungkan form **Tambah Peserta Baru** dan tombol **Cancel** pada tabel ke API.
   - Tampilkan pesan sukses/error yang jelas ke pengguna (termasuk informasi saat masuk waitlist atau saat ada peserta yang otomatis naik dari waitlist), serta perbarui tabel dan ringkasan secara otomatis tanpa reload halaman.
