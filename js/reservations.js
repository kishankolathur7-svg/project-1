import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - RESERVATION MANAGEMENT
// ==========================================

const tableBody = document.getElementById("reservationsTableBody");
const searchInput = document.getElementById("reservationSearch");
const statusFilter = document.getElementById("reservationStatusFilter");
const refreshButton = document.getElementById("refreshReservations");
const message = document.getElementById("reservationMessage");

const STATUSES = ["Pending", "Confirmed", "Cancelled", "Completed"];

let reservations = [];

// 1. VERIFY ADMIN

async function verifyAdmin() {
  const { data: authData, error: authError } = await supabase.auth.getUser();

  if (authError || !authData.user) {
    window.location.replace("../templates/login.html");
    return false;
  }

  const { data: profile, error } = await supabase
    .from("profiles")
    .select("role")
    .eq("id", authData.user.id)
    .single();

  if (error || profile?.role !== "admin") {
    await supabase.auth.signOut();
    window.location.replace("../templates/login.html");
    return false;
  }

  return true;
}

// 2. LOAD RESERVATIONS

async function loadReservations() {
  message.textContent = "Loading reservations...";
  refreshButton.disabled = true;

  try {
    const { data, error } = await supabase
      .from("reservations")
      .select(
        `
                id,
                customer_name,
                phone,
                email,
                reservation_date,
                reservation_time,
                guests,
                special_request,
                status,
                created_at
            `,
      )
      .order("created_at", { ascending: false });

    if (error) throw error;

    reservations = data || [];

    updateStatistics();
    displayReservations();

    message.textContent = `Successfully loaded ${reservations.length} reservations.`;
  } catch (error) {
    console.error("Reservation loading error:", error);

    message.textContent = "Unable to load reservations: " + error.message;

    tableBody.innerHTML = `
            <tr>
                <td colspan="8" class="reservation-empty">
                    Unable to load reservation records.
                </td>
            </tr>
        `;
  } finally {
    refreshButton.disabled = false;
  }
}

// 3. UPDATE STATISTICS

function updateStatistics() {
  const today = [
    new Date().getFullYear(),
    String(new Date().getMonth() + 1).padStart(2, "0"),
    String(new Date().getDate()).padStart(2, "0"),
  ].join("-");

  const todayCount = reservations.filter(
    (item) => item.reservation_date === today,
  ).length;

  const pendingCount = reservations.filter(
    (item) => item.status === "Pending",
  ).length;

  document.getElementById("totalReservations").textContent =
    reservations.length;

  document.getElementById("todayReservations").textContent = todayCount;

  document.getElementById("pendingReservations").textContent = pendingCount;
}

// 4. DISPLAY RESERVATIONS

function displayReservations() {
  const search = searchInput.value.trim().toLowerCase();
  const selectedStatus = statusFilter.value;

  const filtered = reservations.filter((item) => {
    const matchesSearch =
      (item.customer_name || "").toLowerCase().includes(search) ||
      (item.phone || "").toLowerCase().includes(search) ||
      (item.email || "").toLowerCase().includes(search);

    const matchesStatus =
      selectedStatus === "all" || item.status === selectedStatus;

    return matchesSearch && matchesStatus;
  });

  tableBody.replaceChildren();

  if (filtered.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = 8;
    cell.className = "reservation-empty";
    cell.textContent = "No reservations found.";

    row.appendChild(cell);
    tableBody.appendChild(row);
    return;
  }

  filtered.forEach((item) => {
    const row = document.createElement("tr");

    const name = document.createElement("td");
    const strong = document.createElement("strong");
    strong.textContent = item.customer_name || "Unknown";
    name.appendChild(strong);

    const phone = document.createElement("td");
    phone.textContent = item.phone || "Not provided";

    const date = document.createElement("td");
    date.textContent = item.reservation_date || "Not set";

    const time = document.createElement("td");
    time.textContent = item.reservation_time || "Not set";

    const guests = document.createElement("td");
    guests.textContent = String(item.guests || 0);

    const request = document.createElement("td");
    request.textContent = item.special_request || "None";

    const status = document.createElement("td");
    status.textContent = item.status || "Pending";

    const action = document.createElement("td");

    // PENDING RESERVATIONS: ACCEPT / REJECT BUTTONS

    if (item.status === "Pending") {
      const acceptButton = document.createElement("button");

      acceptButton.type = "button";
      acceptButton.textContent = "Accept";
      acceptButton.className = "reservation-accept-btn";

      acceptButton.addEventListener("click", () => {
        updateReservationStatus(item.id, "Confirmed", acceptButton);
      });

      const rejectButton = document.createElement("button");

      rejectButton.type = "button";
      rejectButton.textContent = "Reject";
      rejectButton.className = "reservation-reject-btn";

      rejectButton.addEventListener("click", () => {
        updateReservationStatus(item.id, "Cancelled", rejectButton);
      });

      action.append(acceptButton, rejectButton);
    } else {
      // OTHER RESERVATIONS: STATUS MANAGEMENT

      const select = document.createElement("select");

      select.className = "reservation-status-select";

      STATUSES.forEach((statusOption) => {
        const option = document.createElement("option");

        option.value = statusOption;
        option.textContent = statusOption;
        option.selected = statusOption === item.status;

        select.appendChild(option);
      });

      select.addEventListener("change", () => {
        updateReservationStatus(item.id, select.value, select);
      });

      action.appendChild(select);
    }

    row.append(name, phone, date, time, guests, request, status, action);

    tableBody.appendChild(row);
  });
}

// 5. UPDATE RESERVATION STATUS

async function updateReservationStatus(id, newStatus, control) {
  const previousText = control.textContent;

  control.disabled = true;
  control.textContent = "Updating...";

  try {
    const { data, error } = await supabase
      .from("reservations")
      .update({ status: newStatus })
      .eq("id", id)
      .select("id, status")
      .single();

    if (error) throw error;

    const reservation = reservations.find((item) => item.id === id);

    if (reservation) {
      reservation.status = data.status;
    }

    updateStatistics();
    displayReservations();

    message.textContent = `Reservation successfully updated to ${data.status}.`;
  } catch (error) {
    console.error("Reservation update error:", error);

    message.textContent = "Unable to update reservation: " + error.message;

    control.disabled = false;
    control.textContent = previousText;

    await loadReservations();
  }
}

// 6. SEARCH AND FILTER

searchInput.addEventListener("input", displayReservations);

statusFilter.addEventListener("change", displayReservations);

refreshButton.addEventListener("click", loadReservations);

// 7. INITIALIZE

async function initialize() {
  try {
    const allowed = await verifyAdmin();

    if (allowed) {
      await loadReservations();
    }
  } catch (error) {
    console.error("Initialization error:", error);

    message.textContent = "Unable to initialize reservations: " + error.message;
  }
}

initialize();
