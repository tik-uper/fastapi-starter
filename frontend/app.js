const API_BASE = "";

const searchInput = document.getElementById("search-input");
const genderFilter = document.getElementById("gender-filter");
const sortSelect = document.getElementById("sort-select");
const resetBtn = document.getElementById("reset-btn");
const tbody = document.getElementById("participants-tbody");
const tableCount = document.getElementById("table-count");
const tableAlert = document.getElementById("table-alert");
const cityBreakdown = document.getElementById("city-breakdown");
const addForm = document.getElementById("add-participant-form");
const formMessage = document.getElementById("form-message");

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function getGenderBadgeClass(gender) {
  if (gender === "Male") return "badge-male";
  if (gender === "Female") return "badge-female";
  return "badge-unknown";
}

function getStatusBadgeClass(status) {
  if (status === "attended") return "badge-attended";
  if (status === "waitlisted") return "badge-waitlisted";
  return "badge-registered";
}

function showFormMessage(text, type) {
  formMessage.textContent = text;
  formMessage.className = `alert ${type === "error" ? "alert-error" : "alert-success"}`;
}

function showTableAlert(text, type) {
  tableAlert.textContent = text;
  tableAlert.className = `alert ${type === "error" ? "alert-error" : "alert-success"}`;
}

function hideTableAlert() {
  tableAlert.className = "alert hidden";
}

async function fetchParticipants() {
  hideTableAlert();
  const params = new URLSearchParams();
  const gender = genderFilter.value;
  const search = searchInput.value.trim();
  const [sortBy, order] = sortSelect.value.split(":");

  if (gender) {
    params.append("gender", gender);
  }
  if (search) {
    params.append("search", search);
  }
  if (sortBy) {
    params.append("sort_by", sortBy);
    params.append("order", order || "asc");
  }

  try {
    const queryString = params.toString();
    const url = `${API_BASE}/api/participant${queryString ? "?" + queryString : ""}`;
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: Gagal memuat data peserta`);
    }
    const participants = await response.json();
    renderTable(participants);
  } catch (err) {
    showTableAlert(err.message, "error");
    tbody.innerHTML = `<tr><td colspan="8" class="empty-cell">Gagal mengambil data dari server.</td></tr>`;
  }
}

function renderTable(participants) {
  tableCount.textContent = `${participants.length} peserta`;

  if (!participants.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-cell">Tidak ada peserta yang cocok dengan filter.</td></tr>`;
    return;
  }

  tbody.innerHTML = participants
    .map(
      (p) => `
      <tr>
        <td>${escapeHtml(p.name)}</td>
        <td>${escapeHtml(p.email)}</td>
        <td><span class="badge ${getGenderBadgeClass(p.gender)}">${escapeHtml(p.gender)}</span></td>
        <td>${escapeHtml(p.city)}</td>
        <td><span class="badge ${getStatusBadgeClass(p.status)}">${escapeHtml(p.status)}</span></td>
        <td>${escapeHtml(p.registered_at)}</td>
        <td>${escapeHtml(p.source)}</td>
        <td>
          <button type="button" class="btn-danger-sm cancel-btn" data-email="${escapeHtml(p.email)}">
            Cancel
          </button>
        </td>
      </tr>
    `
    )
    .join("");
}

async function fetchSummary() {
  try {
    const response = await fetch(`${API_BASE}/api/summary`);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const summary = await response.json();
    renderSummary(summary);
  } catch (err) {
    console.error("Gagal memuat summary:", err);
  }
}

function renderSummary(summary) {
  document.getElementById("stat-total").textContent = summary.total ?? "-";
  document.getElementById("stat-male").textContent = summary.gender_counts?.Male ?? "-";
  document.getElementById("stat-female").textContent = summary.gender_counts?.Female ?? "-";
  document.getElementById("stat-unknown").textContent = summary.gender_counts?.Unknown ?? "-";
  document.getElementById("stat-waitlisted").textContent = summary.waitlisted_participants ?? "-";
  document.getElementById("stat-attendance").textContent =
    typeof summary.attendance_rate === "number" ? `${summary.attendance_rate}%` : "-";

  const cities = Object.entries(summary.by_city || {});
  if (!cities.length) {
    cityBreakdown.innerHTML = `<span class="muted">Belum ada data kota.</span>`;
    return;
  }

  cityBreakdown.innerHTML = cities
    .sort((a, b) => b[1].total - a[1].total)
    .map(([city, stat]) => {
      const isFull = stat.active >= stat.quota;
      const waitlistText = stat.waitlisted > 0 ? ` (+${stat.waitlisted} waitlist)` : "";
      return `<span class="city-pill ${isFull ? "city-pill-full" : ""}">
        <strong>${escapeHtml(city)}</strong>: ${stat.active}/${stat.quota} aktif · ${stat.rate}% hadir${waitlistText}
      </span>`;
    })
    .join("");
}

async function handleCancelParticipant(email) {
  // TODO (Use Case 3):
  // 1. Kirim request DELETE ke /api/participants/${encodeURIComponent(email)}
  // 2. Jika error (misal 400 sudah attended atau 404), tampilkan pesan error via showTableAlert(..., "error").
  // 3. Jika sukses, refresh tabel & summary, lalu tampilkan notifikasi sukses (termasuk nama peserta waitlist yang naik jika ada!).
  showTableAlert("Fitur Cancel belum diimplementasikan (Use Case 3).", "error");
}

// Event delegation untuk tombol Cancel di dalam tabel
tbody.addEventListener("click", (event) => {
  const btn = event.target.closest(".cancel-btn");
  if (!btn) return;
  const email = btn.getAttribute("data-email");
  if (email) {
    handleCancelParticipant(email);
  }
});

// Filter & Sort listeners
genderFilter.addEventListener("change", fetchParticipants);
sortSelect.addEventListener("change", fetchParticipants);
searchInput.addEventListener("input", fetchParticipants);
resetBtn.addEventListener("click", () => {
  searchInput.value = "";
  genderFilter.value = "All";
  sortSelect.value = "registered_at:asc";
  fetchParticipants();
});

// Form submit listener (Use Case 3)
addForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  // TODO (Use Case 3):
  // 1. Ambil nilai dari form (input-name, input-email, input-gender, input-city, input-status).
  // 2. Kirim request POST ke /api/participants dengan Content-Type: application/json.
  // 3. Jika error (400 / 409 / 422), tampilkan pesan error dari backend via showFormMessage(..., "error").
  // 4. Jika sukses (201), tampilkan info status hasil pendaftaran (registered / waitlisted!),
  //    reset form, lalu refresh tabel & summary tanpa reload halaman.
  showFormMessage("Form submit belum diimplementasikan (Use Case 3).", "error");
});

// Initial load
fetchParticipants();
fetchSummary();
