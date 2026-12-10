import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - ADMIN RESERVATION MANAGEMENT
// ==========================================

const $ = (id) => document.getElementById(id);

const tableBody = $("reservationsTableBody");
const searchInput = $("reservationSearch");
const statusFilter = $("reservationStatusFilter");
const dateFilter = $("reservationDateFilter");
const refreshButton = $("refreshReservations");
const message = $("reservationMessage");

const STATUSES = ["Pending", "Confirmed", "Cancelled", "Completed"];

let reservations = [];
let isAdmin = false;

// ==========================================
// 1. VERIFY ADMINISTRATOR
// ==========================================

async function verifyAdmin() {
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    window.location.replace("../templates/login.html");
    return false;
  }

  const { data: profile, error } = await supabase
    .from("profiles")
    .select("role")
    .eq("id", user.id)
    .single();

  if (error || profile?.role !== "admin") {
    await supabase.auth.signOut();
    window.location.replace("../templates/login.html");
    return false;
  }

  return true;
}

// ==========================================
// 2. LOAD RESERVATIONS
// ==========================================

async function loadReservations() {
  message.textContent = "Loading reservations...";
  refreshButton.disabled = true;

  try {
    const { data, error } = await supabase
      .from("reservations")
      .select(
        `
        id,
        customer_id,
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
        <td colspan="9" class="reservation-empty">
          Unable to load reservation records.
        </td>
      </tr>
    `;
  } finally {
    refreshButton.disabled = false;
  }
}

// ==========================================
// 3. UPDATE STATISTICS
// ==========================================

function updateStatistics() {
  const now = new Date();

  const today = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");

  const todayCount = reservations.filter(
    (item) => item.reservation_date === today,
  ).length;

  const pendingCount = reservations.filter(
    (item) => item.status === "Pending",
  ).length;

  const confirmedCount = reservations.filter(
    (item) => item.status === "Confirmed",
  ).length;

  $("totalReservations").textContent = reservations.length;
  $("todayReservations").textContent = todayCount;
  $("pendingReservations").textContent = pendingCount;
  $("confirmedReservations").textContent = confirmedCount;
}

// ==========================================
// 4. FORMAT DATE AND TIME
// ==========================================

function formatDate(value) {
  if (!value) return "Not set";

  const [year, month, day] = value.split("-");

  return new Date(
    Number(year),
    Number(month) - 1,
    Number(day),
  ).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatTime(value) {
  if (!value) return "Not set";

  const [hours, minutes] = value.slice(0, 5).split(":");

  const date = new Date();
  date.setHours(Number(hours), Number(minutes), 0, 0);

  return date.toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

// ==========================================
// 5. DISPLAY RESERVATIONS
// ==========================================

function displayReservations() {
  const search = searchInput.value.trim().toLowerCase();
  const selectedStatus = statusFilter.value;
  const selectedDate = dateFilter.value;

  const filtered = reservations.filter((item) => {
    const matchesSearch = [
      item.customer_name,
      item.phone,
      item.email,
      item.id,
    ].some((value) =>
      String(value || "")
        .toLowerCase()
        .includes(search),
    );

    const matchesStatus =
      selectedStatus === "all" || item.status === selectedStatus;

    const matchesDate = !selectedDate || item.reservation_date === selectedDate;

    return matchesSearch && matchesStatus && matchesDate;
  });

  tableBody.replaceChildren();

  if (filtered.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = 9;
    cell.className = "reservation-empty";
    cell.textContent = "No reservations found.";

    row.appendChild(cell);
    tableBody.appendChild(row);
    return;
  }

  filtered.forEach((item) => {
    const row = document.createElement("tr");

    // Reservation ID
    const idCell = document.createElement("td");
    const shortId = document.createElement("strong");
    shortId.textContent = item.id.slice(0, 8).toUpperCase();

    const fullId = document.createElement("small");
    fullId.className = "reservation-id";
    fullId.textContent = item.id;

    idCell.append(shortId, fullId);

    // Customer
    const customerCell = document.createElement("td");
    const customerName = document.createElement("strong");
    customerName.textContent = item.customer_name || "Unknown";
    customerCell.appendChild(customerName);

    // Contact
    const contactCell = document.createElement("td");

    const phone = document.createElement("div");
    phone.textContent = item.phone || "No phone";

    const email = document.createElement("small");
    email.textContent = item.email || "No email";

    contactCell.append(phone, email);

    // Date
    const dateCell = document.createElement("td");
    dateCell.textContent = formatDate(item.reservation_date);

    // Time
    const timeCell = document.createElement("td");
    timeCell.textContent = formatTime(item.reservation_time);

    // Guests
    const guestsCell = document.createElement("td");
    guestsCell.textContent = `${Number(item.guests) || 0} guests`;

    // Special request
    const requestCell = document.createElement("td");
    requestCell.textContent = item.special_request || "None";

    // Status badge
    const statusCell = document.createElement("td");
    const badge = document.createElement("span");

    const currentStatus = STATUSES.includes(item.status)
      ? item.status
      : "Pending";

    badge.className =
      "reservation-status status-" + currentStatus.toLowerCase();

    badge.textContent = currentStatus;

    statusCell.appendChild(badge);

    // Actions
    const actionCell = document.createElement("td");
    const actions = document.createElement("div");

    actions.className = "reservation-actions";

    if (currentStatus === "Pending") {
      const acceptButton = document.createElement("button");

      acceptButton.type = "button";
      acceptButton.textContent = "Confirm";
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

      actions.append(acceptButton, rejectButton);
    } else if (currentStatus === "Confirmed") {
      const completeButton = document.createElement("button");

      completeButton.type = "button";
      completeButton.textContent = "Complete";
      completeButton.className = "reservation-accept-btn";

      completeButton.addEventListener("click", () => {
        updateReservationStatus(item.id, "Completed", completeButton);
      });

      const cancelButton = document.createElement("button");

      cancelButton.type = "button";
      cancelButton.textContent = "Cancel";
      cancelButton.className = "reservation-reject-btn";

      cancelButton.addEventListener("click", () => {
        updateReservationStatus(item.id, "Cancelled", cancelButton);
      });

      actions.append(completeButton, cancelButton);
    } else {
      actions.textContent = "No actions available";
    }

    row.append(
      idCell,
      customerCell,
      contactCell,
      dateCell,
      timeCell,
      guestsCell,
      requestCell,
      statusCell,
      actionCell,
    );

    actionCell.appendChild(actions);
    tableBody.appendChild(row);
  });
}

// ==========================================
// 6. UPDATE RESERVATION STATUS
// ==========================================

async function updateReservationStatus(id, newStatus, button) {
  if (!isAdmin || !STATUSES.includes(newStatus)) return;

  const reservation = reservations.find((item) => item.id === id);

  if (!reservation) return;

  const confirmed = window.confirm(
    `Change reservation status from ${reservation.status} to ${newStatus}?`,
  );

  if (!confirmed) return;

  button.disabled = true;
  button.textContent = "Updating...";

  try {
    const { data, error } = await supabase
      .from("reservations")
      .update({ status: newStatus })
      .eq("id", id)
      .select("id, status")
      .single();

    if (error) throw error;

    reservation.status = data.status;

    updateStatistics();
    displayReservations();

    message.textContent = `Reservation successfully updated to ${data.status}.`;
  } catch (error) {
    console.error("Reservation update error:", error);

    message.textContent = "Unable to update reservation: " + error.message;

    await loadReservations();
  }
}

// ==========================================
// 7. SEARCH AND FILTER
// ==========================================

searchInput.addEventListener("input", displayReservations);
statusFilter.addEventListener("change", displayReservations);
dateFilter.addEventListener("change", displayReservations);

refreshButton.addEventListener("click", loadReservations);

// ==========================================
// 8. INITIALIZE
// ==========================================

async function initialize() {
  try {
    isAdmin = await verifyAdmin();

    if (!isAdmin) return;

    await loadReservations();
  } catch (error) {
    console.error("Initialization error:", error);

    message.textContent = "Unable to initialize reservations: " + error.message;
  }
}

initialize();
