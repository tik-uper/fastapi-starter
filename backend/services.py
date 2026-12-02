import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.database import DB_PATH, get_connection, init_db

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CABANG_A_PATH = DATA_DIR / "db_cabang_a.json"
CABANG_B_PATH = DATA_DIR / "db_cabang_b.json"

# Aturan Kuota Peserta Aktif (registered + attended) per Kota untuk Use Case 3
CITY_QUOTA: Dict[str, int] = {
    "Jakarta": 4,
    "Bandung": 3,
    "Surabaya": 3,
}
DEFAULT_CITY_QUOTA = 2


def get_city_quota(city: str) -> int:
    return CITY_QUOTA.get(city, DEFAULT_CITY_QUOTA)


def _read_json(path: Path) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_gender(raw_gender: Optional[str]) -> str:
    """
    TODO (Use Case 1):
    Normalisasi label gender dari berbagai sumber menjadi hanya 3 nilai baku:
    - "Male"    (misal: Pria, Laki-laki, L, cowo, cowok, Male, M, dll.)
    - "Female"  (misal: Wanita, Perempuan, P, cewe, cewek, Female, F, dll.)
    - "Unknown" (jika None, string kosong, "-", atau label tidak dikenali)

    Harus case-insensitive dan membersihkan spasi di awal/akhir.
    """
    if not raw_gender:
        return "Unknown"
    return str(raw_gender)


def normalize_city(raw_city: Optional[str]) -> str:
    """
    TODO (Use Case 1):
    Rapikan nama kota (trim spasi, format Title Case seperti "Jakarta", "Bandung").
    Jika kosong atau None, kembalikan "Unknown".
    """
    if not raw_city:
        return "Unknown"
    return str(raw_city)


def normalize_timestamp(raw_ts: Optional[str]) -> str:
    """
    TODO (Use Case 1):
    Parse tanggal dari beberapa format berbeda dan seragamkan ke format "YYYY-MM-DD HH:MM":
    - Format Cabang A: "DD/MM/YYYY HH:MM" (contoh: "15/10/2026 09:30")
    - Format Cabang B: "YYYY-MM-DDTHH:MM:SS" (contoh: "2026-10-15T14:20:00")
    - Format standar : "YYYY-MM-DD HH:MM"

    Jika raw_ts kosong/None, gunakan waktu saat ini (datetime.now()).
    """
    if not raw_ts:
        return datetime.now().strftime("%Y-%m-%d %H:%M")
    return str(raw_ts)


def load_and_merge_participants() -> List[Dict[str, Any]]:
    """
    TODO (Use Case 1 — Smart Conflict Merge):
    1. Baca data dari CABANG_A_PATH dan CABANG_B_PATH.
    2. Normalisasi setiap record ke format standar:
       {
           "name": str,
           "email": str,          # lowercase & trimmed
           "gender": str,         # hasil normalize_gender()
           "city": str,           # hasil normalize_city()
           "status": str,         # "attended" atau "registered"
           "source": str,         # "cabang_a", "cabang_b", atau "merged"
           "registered_at": str,  # hasil normalize_timestamp() -> "YYYY-MM-DD HH:MM"
       }
    3. Jika ditemukan email duplikat antar sumber, JANGAN hanya buang record kedua!
       Lakukan SMART MERGE dengan 4 aturan berikut:
       a. Status "attended" SELALU menang atas "registered".
       b. Jika field `gender` atau `city` bernilai "Unknown" di satu record,
          isi (backfill) dengan nilai valid dari record duplikatnya.
       c. Pertahankan `registered_at` yang PALING AWAL (earliest).
       d. Ubah `source` menjadi "merged".
    """
    raw_a = _read_json(CABANG_A_PATH)
    # Placeholder: saat ini hanya mengembalikan data mentah dari Cabang A
    result: List[Dict[str, Any]] = []
    for item in raw_a:
        result.append(
            {
                "name": item.get("full_name", ""),
                "email": item.get("email", ""),
                "gender": normalize_gender(item.get("gender")),
                "city": normalize_city(item.get("city")),
                "status": item.get("status", "registered"),
                "source": "cabang_a",
                "registered_at": normalize_timestamp(item.get("registered_at")),
            }
        )
    return result


def sync_sources_to_db(db_path: Path = DB_PATH) -> None:
    """
    Sinkronisasi hasil ETL (cabang_a, cabang_b, merged) ke SQLite saat server startup.
    Data yang ditambahkan manual lewat form (source = 'manual') tetap dipertahankan.
    """
    init_db(db_path)
    records = load_and_merge_participants()
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM participants WHERE source IN ('cabang_a', 'cabang_b', 'merged')"
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO participants
                (name, email, gender, city, status, source, registered_at)
            VALUES
                (:name, :email, :gender, :city, :status, :source, :registered_at)
            """,
            records,
        )
        conn.commit()


def get_participants(
    gender: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "registered_at",
    order: str = "asc",
    db_path: Path = DB_PATH,
) -> List[Dict[str, Any]]:
    """
    TODO (Use Case 1):
    Query daftar peserta dari tabel SQLite `participants` dengan:
    - Filter opsional `gender` (case-insensitive)
    - Filter opsional `search` (substring case-insensitive pada `name` atau `email`)
    - Sorting dinamis yang AMAN dari SQL Injection:
      * `sort_by` hanya boleh salah satu dari: "name", "city", "registered_at", "status"
      * `order` hanya boleh "asc" atau "desc" (case-insensitive)
      * Jika `sort_by` atau `order` tidak valid, raise error agar endpoint return HTTP 400!
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT name, email, gender, city, status, source, registered_at
            FROM participants
            ORDER BY id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def compute_summary(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """
    TODO (Use Case 2):
    Hitung statistik ringkasan dari tabel SQLite `participants`:
    {
        "total_participants": int,       # seluruh peserta (termasuk waitlisted)
        "active_participants": int,      # peserta berstatus "registered" + "attended"
        "waitlisted_participants": int,  # peserta berstatus "waitlisted"
        "by_gender": {"Male": int, "Female": int, "Unknown": int},
        "by_city": {
            "Jakarta": {
                "total": int,
                "active": int,
                "attended": int,
                "waitlisted": int,
                "quota": int,            # gunakan get_city_quota(city)
                "rate": float            # attended / active * 100 (2 desimal, 0.0 jika active == 0)
            },
            ...
        },
        "attendance_rate": float         # total_attended / active_participants * 100 (TIDAK menghitung waitlisted!)
    }
    """
    return {
        "total_participants": 0,
        "active_participants": 0,
        "waitlisted_participants": 0,
        "by_gender": {"Male": 0, "Female": 0, "Unknown": 0},
        "by_city": {},
        "attendance_rate": 0.0,
    }


def add_participant(payload: Dict[str, Any], db_path: Path = DB_PATH) -> Dict[str, Any]:
    """
    TODO (Use Case 3 — Quota & Auto-Waitlist):
    1. Validasi: `name` tidak kosong, `email` valid (`@` + `.`),
       `status` hanya boleh "registered" atau "attended" (jika invalid -> HTTP 400).
    2. Normalisasi `email`, `gender`, `city`, dan `registered_at` (reuse fungsi UC 1).
    3. Cek jumlah peserta AKTIF (`status IN ('registered', 'attended')`) di kota tersebut
       dibandingkan dengan `get_city_quota(city)`:
       - Jika kuota PENUH (`active_count >= quota`):
         * Jika request `status == "attended"` -> tolak dengan HTTP 400!
         * Jika request `status == "registered"` -> otomatis ubah status menjadi "waitlisted".
    4. INSERT ke SQLite dengan `source = "manual"`.
       Jika email duplikat (`sqlite3.IntegrityError`) -> HTTP 409 Conflict.
    5. Kembalikan data peserta yang tersimpan.
    """
    raise NotImplementedError("Use Case 3 (add_participant) belum diimplementasikan")


def cancel_participant(email: str, db_path: Path = DB_PATH) -> Dict[str, Any]:
    """
    TODO (Use Case 3 — Cancel & FIFO Waitlist Auto-Promotion):
    1. Normalisasi `email` (trim & lowercase) dan cari di tabel `participants`.
       - Jika tidak ditemukan -> HTTP 404 Not Found.
       - Jika status peserta == "attended" -> tolak dengan HTTP 400
         ("Peserta yang sudah hadir tidak dapat dibatalkan.").
    2. Hapus peserta tersebut dari tabel.
    3. ATURAN PROMOSI FIFO (dalam transaksi yang sama):
       - HANYA JIKA peserta yang dibatalkan berstatus "registered" (BUKAN "waitlisted")
         DAN setelah dihapus kuota aktif di kota tersebut tersedia (`active_count < quota`):
         * Cari 1 peserta berstatus "waitlisted" di kota yang SAMA dengan
           `registered_at` PALING AWAL (`ORDER BY registered_at ASC, id ASC LIMIT 1`).
         * Ubah status peserta tersebut menjadi "registered".
    4. Kembalikan:
       {
           "cancelled_email": str,
           "promoted_participant": dict | None
       }
    """
    raise NotImplementedError("Use Case 3 (cancel_participant) belum diimplementasikan")
