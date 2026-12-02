# Fullstack Developer Intern — Live Coding Test (60 Menit)

Selamat datang! Di sesi ini kita akan mengerjakan mini-project **Event Participant Analytics Dashboard** menggunakan **FastAPI (Python)**, **SQLite (`sqlite3` bawaan Python)**, dan **Frontend (HTML/CSS/Vanilla JS sudah disediakan — boleh pakai Vue/React jika lebih nyaman)**.

> **Catatan Penting:**
> Soal ini sengaja dirancang memiliki beberapa *business logic* & *edge case* nyata. Kamu **tidak wajib** menyelesaikan 100% semuanya dalam 60 menit — yang paling kami nilai adalah **nalar logic, penanganan edge case, SQL yang aman, cara debugging, dan cara kamu menjelaskan keputusan teknis**. Silakan *think out loud* sambil mengerjakan!

---

## Cara Menjalankan Project

1. Pastikan Python 3.10+ sudah terinstall.
2. Install dependency:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan server FastAPI dari folder `starter/`:
   ```bash
   uvicorn backend.main:app --reload
   ```
   Database SQLite otomatis dibuat di `data/event.db` (tabel `participants`).
4. Buka di browser:
   - Dashboard Frontend: `http://127.0.0.1:8000`
   - Swagger API Docs: `http://127.0.0.1:8000/docs`

---

## Konteks Masalah

Tim kita menerima data pendaftar event dari **2 cabang/database berbeda** (`data/db_cabang_a.json` dan `data/db_cabang_b.json`) yang harus disatukan ke dalam database terpusat **SQLite (`data/event.db`)**.

Masalahnya:
1. Nama kolom dan format tanggal antar cabang berbeda (`DD/MM/YYYY HH:MM` vs ISO `YYYY-MM-DDTHH:MM:SS`).
2. Label data tidak seragam (`"Pria"`, `"Laki-laki"`, `"cowo"`, `"  PEREMPUAN "`, `"cewe"`, `null`, `"-"`, dll.).
3. Ada peserta yang terdaftar di **kedua cabang sekaligus** dengan informasi saling melengkapi (misal: di satu cabang `gender`/`city`-nya kosong, atau di satu cabang statusnya `registered` sementara di cabang lain sudah `attended`).
4. Tiap kota memiliki **kuota maksimal peserta aktif** dan sistem **antrean Waitlist (FIFO)**.

---

## Daftar Tugas (3 Use Cases)

### Use Case 1 (Medium — Estimasi ~15–20 Menit)
**Smart Conflict Merge, Normalisasi Tanggal & Safe SQL Sorting (`GET /api/participants`)**

Lengkapi logic di `backend/services.py` (dan error handling di `backend/main.py`):
1. **`normalize_gender(raw_gender)`** → seragamkan ke `"Male"`, `"Female"`, atau `"Unknown"` (*case-insensitive* & trim spasi).
2. **`normalize_city(raw_city)`** → trim spasi & Title Case (`"jakarta "` → `"Jakarta"`), kosong/`None` → `"Unknown"`.
3. **`normalize_timestamp(raw_ts)`** → parse format Cabang A (`DD/MM/YYYY HH:MM`) & Cabang B (`YYYY-MM-DDTHH:MM:SS`) menjadi format baku `"YYYY-MM-DD HH:MM"`.
4. **`load_and_merge_participants()` — Smart Conflict Resolution:**
   - Gabungkan Cabang A dan Cabang B. Jika ditemukan **email duplikat** (case-insensitive & trimmed), lakukan **Smart Merge** dengan 4 aturan:
     1. Status `"attended"` **selalu menang** atas `"registered"`.
     2. **Backfill data kosong:** jika `gender` atau `city` bernilai `"Unknown"` di satu record, ambil nilai valid dari record duplikatnya.
     3. Pertahankan `registered_at` yang **paling awal** (*earliest*).
     4. Tandai `source` menjadi `"merged"`.
5. **`get_participants(gender, search, sort_by, order)`:**
   - Support filter SQL `gender` & `search` menggunakan parameterized query (`?`).
   - Support sorting dinamis `sort_by` (hanya boleh: `name`, `city`, `registered_at`, `status`) dan `order` (`asc` / `desc`) secara **aman dari SQL Injection** (jika nilai tidak valid → kembalikan **HTTP 400**).

---

### Use Case 2 (Medium — Estimasi ~15 Menit)
**Waitlist-Aware Dashboard Summary (`GET /api/summary`) & Debug 3 Bug Frontend**

1. **Backend (`compute_summary` di `backend/services.py`):**
   - Kembalikan statistik dari SQLite:
     - `total_participants` (semua peserta), `active_participants` (`registered` + `attended`), `waitlisted_participants` (`waitlisted`).
     - `by_gender`: jumlah `Male`, `Female`, `Unknown`.
     - `by_city`: untuk tiap kota kembalikan `{ total, active, attended, waitlisted, quota, rate }` (gunakan `get_city_quota(city)`).
     - `attendance_rate`: persentase `attended / active_participants * 100` dibulatkan 2 desimal (**peserta `waitlisted` tidak ikut jadi pembagi**, dan aman dari pembagian nol → `0.0`).
2. **Debugging Frontend (`frontend/app.js`):**
   - Buka `http://127.0.0.1:8000` dan gunakan **Browser DevTools (Network & Console)**.
   - Temukan dan perbaiki **3 bug integrasi FE–BE** yang membuat tabel, filter "Semua Gender", dan kartu ringkasan belum tampil dengan benar.

---

### Use Case 3 (Hard — Estimasi ~25 Menit)
**City Quota Auto-Waitlist (`POST`) + Cancel & FIFO Auto-Promotion (`DELETE`)**

Aturan kuota peserta aktif (`registered` + `attended`) per kota (sudah ada di `CITY_QUOTA` pada `services.py`):
- **Jakarta:** 4 | **Bandung:** 3 | **Surabaya:** 3 | **Kota lainnya:** 2

1. **Backend — Tambah Peserta dengan Kuota (`POST /api/participants` & `add_participant`):**
   - Validasi `name` tidak kosong, `email` valid (`@` + `.`), `status` hanya `"registered"` atau `"attended"` (jika invalid → **HTTP 400**).
   - Normalisasi `email`, `gender`, `city`, dan `registered_at` **sebelum** cek kuota (jadi input `"  JAKARTA "` tetap kena kuota Jakarta!).
   - Jika email sudah terdaftar → **HTTP 409 Conflict**.
   - **Aturan Kuota:** Jika jumlah peserta aktif di kota tersebut sudah `>= quota`:
     - Jika request `status == "attended"` → tolak dengan **HTTP 400**.
     - Jika request `status == "registered"` → otomatis simpan dengan status **`"waitlisted"`** (HTTP **201 Created**).
   - Simpan ke SQLite dengan `source = "manual"` (persist lintas restart).
2. **Backend — Cancel & FIFO Waitlist Promotion (`DELETE /api/participants/{email}` & `cancel_participant`):**
   - Jika email tidak ditemukan → **HTTP 404 Not Found**.
   - Jika peserta sudah berstatus `"attended"` → tolak dengan **HTTP 400** (peserta yang sudah hadir tidak bisa dibatalkan).
   - Hapus peserta dari SQLite.
   - **Aturan Promosi FIFO (dalam transaksi yang sama):**
     - **Hanya jika** peserta yang dibatalkan berstatus `"registered"` (BUKAN `"waitlisted"`) **dan** kuota kota kini tersedia:
     - Cari 1 peserta `"waitlisted"` di **kota yang sama** dengan `registered_at` **paling awal** (`ORDER BY registered_at ASC, id ASC LIMIT 1`), lalu naikkan statusnya menjadi `"registered"`.
   - Kembalikan `{"cancelled_email": ..., "promoted_participant": ... | null}`.
3. **Frontend (`frontend/app.js`):**
   - Lengkapi submit handler form **Tambah Peserta Baru** (tampilkan info jika masuk waitlist, tampilkan error jika 400/409, reset form & auto-refresh tabel + summary).
   - Lengkapi fungsi `handleCancelParticipant(email)` pada tombol **Cancel** (tampilkan error jika 400/404, refresh tabel + summary, dan beri tahu jika ada peserta waitlist yang otomatis naik!).
