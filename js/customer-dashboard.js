
import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - CUSTOMER DASHBOARD
// ==========================================

const $ = (id) => document.getElementById(id);

let currentCustomer = null;

// ==========================================
// 1. HELPER FUNCTIONS
// ==========================================

function escapeHTML(value = "") {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[char]);
}

function formatDate(value) {
  if (!value) return "Date unavailable";

  return new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function formatDateTime(value) {
  if (!value) return "Date unavailable";

  return new Date(value).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatCurrency(value) {
  return `₹${Number(value || 0).toFixed(2)}`;
}

function showSection(sectionId) {
  document.querySelectorAll(".dashboard-section").forEach((section) => {
    section.classList.toggle(
      "active-section",
      section.id === sectionId
    );
  });

  document.querySelectorAll(".nav-item").forEach((button) => {
    button.classList.toggle(
      "active",
      button.dataset.section === sectionId
    );
  });
}

function updateCustomerDisplay(name) {
  const customerName = name || "Customer";

  if ($("sidebarName")) {
    $("sidebarName").textContent = customerName;
  }

  if ($("welcomeName")) {
    $("welcomeName").textContent = customerName;
  }

  if ($("userAvatar")) {
    $("userAvatar").textContent =
      customerName.charAt(0).toUpperCase();
  }
}

// ==========================================
// 2. SIDEBAR NAVIGATION
// ==========================================

document.querySelectorAll("[data-section]").forEach((button) => {
  button.addEventListener("click", () => {
    showSection(button.dataset.section);
  });
});

// ==========================================
// 3. LOAD AUTHENTICATED CUSTOMER
// ==========================================

async function loadCustomer() {
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError) throw authError;

  if (!user) {
    window.location.href = "login.html";
    return null;
  }

  const { data: customer, error } = await supabase
    .from("customers")
    .select(
      "id, user_id, full_name, phone, email, address, city, pincode"
    )
    .eq("user_id", user.id)
    .limit(1)
    .maybeSingle();

  if (error) throw error;

  if (!customer) {
    throw new Error(
      "Your customer profile is not linked to your login account."
    );
  }

  currentCustomer = {
    ...customer,
    email: user.email || customer.email || "",
  };

  const name = currentCustomer.full_name || "Customer";

  updateCustomerDisplay(name);

  if ($("profileName")) {
    $("profileName").value = currentCustomer.full_name || "";
  }

  if ($("profileEmail")) {
    $("profileEmail").value = currentCustomer.email;
  }

  if ($("profilePhone")) {
    $("profilePhone").value = currentCustomer.phone || "";
  }

  if ($("profileAddress")) {
    $("profileAddress").value = currentCustomer.address || "";
  }

  if ($("profileCity")) {
    $("profileCity").value = currentCustomer.city || "";
  }

  if ($("profilePincode")) {
    $("profilePincode").value = currentCustomer.pincode || "";
  }

  return currentCustomer;
}

// ==========================================
// 4. SAVE CUSTOMER PROFILE
// ==========================================

async function saveCustomerProfile(event) {
  event.preventDefault();

  if (!currentCustomer) {
    alert("Customer information is not loaded. Please refresh the page.");
    return;
  }

  const saveButton = $("saveProfileButton");
  const message = $("profileMessage");

  const fullName = $("profileName")?.value.trim() || "";
  const phone = $("profilePhone")?.value.trim() || "";
  const address = $("profileAddress")?.value.trim() || "";
  const city = $("profileCity")?.value.trim() || "";
  const pincode = $("profilePincode")?.value.trim() || "";

  if (!fullName) {
    message.textContent = "Please enter your full name.";
    message.style.color = "#d95d32";
    $("profileName")?.focus();
    return;
  }

  if (!phone) {
    message.textContent = "Please enter your phone number.";
    message.style.color = "#d95d32";
    $("profilePhone")?.focus();
    return;
  }

  if (!/^[0-9+\-\s()]{7,15}$/.test(phone)) {
    message.textContent = "Please enter a valid phone number.";
    message.style.color = "#d95d32";
    $("profilePhone")?.focus();
    return;
  }

  if (pincode && !/^[0-9]{4,10}$/.test(pincode)) {
    message.textContent = "Please enter a valid pincode.";
    message.style.color = "#d95d32";
    $("profilePincode")?.focus();
    return;
  }

  saveButton.disabled = true;
  saveButton.textContent = "Saving...";
  message.textContent = "Updating your profile...";
  message.style.color = "#817970";

  try {
    const { data, error } = await supabase
      .from("customers")
      .update({
        full_name: fullName,
        phone,
        address: address || null,
        city: city || null,
        pincode: pincode || null,
      })
      .eq("id", currentCustomer.id)
      .eq("user_id", currentCustomer.user_id)
      .select(
        "id, user_id, full_name, phone, email, address, city, pincode"
      )
      .single();

    if (error) throw error;

    currentCustomer = {
      ...currentCustomer,
      ...data,
      email: currentCustomer.email,
    };

    updateCustomerDisplay(data.full_name);

    $("profileName").value = data.full_name || "";
    $("profilePhone").value = data.phone || "";
    $("profileAddress").value = data.address || "";
    $("profileCity").value = data.city || "";
    $("profilePincode").value = data.pincode || "";

    message.textContent =
      "Your profile has been updated successfully.";
    message.style.color = "green";
  } catch (error) {
    console.error("Profile update error:", error);

    message.textContent =
      "Unable to update your profile: " + error.message;

    message.style.color = "#d95d32";
  } finally {
    saveButton.disabled = false;
    saveButton.textContent = "Save Changes";
  }
}

if ($("profileForm")) {
  $("profileForm").addEventListener("submit", saveCustomerProfile);
}

// ==========================================
// 5. CHANGE EMAIL WITH SUPABASE VERIFICATION
// ==========================================

async function requestEmailChange(event) {
  event.preventDefault();

  const emailInput = $("newEmail");
  const button = $("requestEmailChangeButton");
  const message = $("emailChangeMessage");

  if (!currentCustomer) {
    message.textContent =
      "Customer information is not loaded. Please refresh the page.";
    message.style.color = "#d95d32";
    return;
  }

  const newEmail = emailInput.value.trim().toLowerCase();
  const currentEmail = String(
    currentCustomer.email || ""
  ).toLowerCase();

  if (!newEmail) {
    message.textContent = "Please enter your new email address.";
    message.style.color = "#d95d32";
    emailInput.focus();
    return;
  }

  if (!emailInput.validity.valid) {
    message.textContent = "Please enter a valid email address.";
    message.style.color = "#d95d32";
    emailInput.focus();
    return;
  }

  if (newEmail === currentEmail) {
    message.textContent =
      "Your new email is the same as your current email.";
    message.style.color = "#d95d32";
    emailInput.focus();
    return;
  }

  button.disabled = true;
  button.textContent = "Sending Request...";
  message.textContent = "Sending your email change request...";
  message.style.color = "#817970";

  try {
    const redirectUrl =
      `${window.location.origin}/templates/customer-dashboard.html`;

    const { data, error } = await supabase.auth.updateUser(
      { email: newEmail },
      { emailRedirectTo: redirectUrl }
    );

    if (error) throw error;

    message.textContent =
      "Email change request submitted. Please check both your current " +
      "and new email inboxes and complete the verification steps. " +
      "Your login email will change only after verification is completed.";

    message.style.color = "green";

    emailInput.value = "";

    console.log("Email change request response:", data);
  } catch (error) {
    console.error("Email change request error:", error);

    let errorMessage =
      error.message || "Unable to request an email change.";

    if (
      errorMessage.toLowerCase().includes("already registered") ||
      errorMessage.toLowerCase().includes("already exists")
    ) {
      errorMessage = "This email address is already registered.";
    }

    message.textContent = errorMessage;
    message.style.color = "#d95d32";
  } finally {
    button.disabled = false;
    button.textContent = "Request Email Change";
  }
}

if ($("emailChangeForm")) {
  $("emailChangeForm").addEventListener(
    "submit",
    requestEmailChange
  );
}

// ==========================================
// 6. LOAD CUSTOMER ORDERS
// ==========================================

async function loadOrders() {
  const { data: orders, error } = await supabase
    .from("orders")
    .select(`
      id,
      order_number,
      customer_name,
      customer_phone,
      delivery_address,
      city,
      pincode,
      delivery_instructions,
      subtotal,
      delivery_fee,
      total,
      payment_method,
      payment_status,
      status,
      created_at
    `)
    .eq("customer_id", currentCustomer.id)
    .order("created_at", { ascending: false });

  if (error) throw error;

  const allOrders = orders || [];

  const activeStatuses = [
    "Placed",
    "Preparing",
    "Ready",
    "Out for Delivery",
  ];

  $("totalOrders").textContent = allOrders.length;

  $("activeOrders").textContent = allOrders.filter((order) =>
    activeStatuses.includes(order.status)
  ).length;

  renderOrders(allOrders);
}

// ==========================================
// 7. ORDER DETAILS MODAL
// ==========================================

function createOrderModal() {
  if ($("orderDetailsModal")) return;

  const modal = document.createElement("div");

  modal.id = "orderDetailsModal";
  modal.className = "order-modal";

  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");
  modal.setAttribute("aria-labelledby", "orderModalTitle");

  modal.innerHTML = `
    <div class="order-modal-content">

      <div class="order-modal-header">
        <div>
          <h2 id="orderModalTitle">Order Details</h2>
          <p id="orderModalDate"></p>
        </div>

        <button
          type="button"
          class="order-modal-close"
          id="closeOrderModal"
          aria-label="Close order details"
        >
          &times;
        </button>
      </div>

      <div id="orderModalBody">
        <p class="empty-message">Loading order details...</p>
      </div>

      <div class="order-modal-footer">
        <button type="button" id="closeOrderModalFooter">
          Close
        </button>
      </div>

    </div>
  `;

  document.body.appendChild(modal);

  $("closeOrderModal").addEventListener("click", closeOrderModal);
  $("closeOrderModalFooter").addEventListener(
    "click",
    closeOrderModal
  );

  modal.addEventListener("click", (event) => {
    if (event.target === modal) {
      closeOrderModal();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (
      event.key === "Escape" &&
      modal.classList.contains("is-open")
    ) {
      closeOrderModal();
    }
  });
}

function openOrderModal() {
  createOrderModal();

  const modal = $("orderDetailsModal");

  modal.classList.add("is-open");
  document.body.style.overflow = "hidden";

  $("orderModalBody").innerHTML =
    '<p class="empty-message">Loading order details...</p>';

  $("orderModalDate").textContent = "";
  $("orderModalTitle").textContent = "Order Details";

  $("closeOrderModal").focus();
}

function closeOrderModal() {
  const modal = $("orderDetailsModal");

  if (!modal) return;

  modal.classList.remove("is-open");
  document.body.style.overflow = "";
}

// ==========================================
// 8. FETCH SELECTED ORDER DETAILS
// ==========================================

async function loadOrderDetails(orderId) {
  if (!currentCustomer) return;

  openOrderModal();

  try {
    // Retrieve only this customer's selected order.
    const { data: order, error: orderError } = await supabase
      .from("orders")
      .select(`
        id,
        order_number,
        customer_name,
        customer_phone,
        delivery_address,
        city,
        pincode,
        delivery_instructions,
        subtotal,
        delivery_fee,
        total,
        payment_method,
        payment_status,
        status,
        created_at
      `)
      .eq("id", orderId)
      .eq("customer_id", currentCustomer.id)
      .single();

    if (orderError) throw orderError;

    if (!order) {
      throw new Error("Order not found.");
    }

    // Retrieve items belonging to the selected order.
    const { data: items, error: itemsError } = await supabase
      .from("order_items")
      .select(`
        id,
        item_name,
        quantity,
        unit_price,
        line_total
      `)
      .eq("order_id", order.id);

    if (itemsError) throw itemsError;

    renderOrderDetails(order, items || []);
  } catch (error) {
    console.error("Order details error:", error);

    $("orderModalBody").innerHTML = `
      <p class="empty-message">
        Unable to load order details:
        ${escapeHTML(error.message)}
      </p>
    `;
  }
}

// ==========================================
// 9. DISPLAY SELECTED ORDER DETAILS
// ==========================================

function renderOrderDetails(order, items) {
  const orderNumber =
    order.order_number || String(order.id).slice(0, 8);

  $("orderModalTitle").textContent =
    `Order #${orderNumber}`;

  $("orderModalDate").textContent =
    `Placed on ${formatDateTime(order.created_at)}`;

  const status = order.status || "Pending";

  const itemsHTML = items.length
    ? items.map((item) => `
        <tr>
          <td>${escapeHTML(item.item_name || "Food item")}</td>
          <td>${Number(item.quantity) || 0}</td>
          <td>${formatCurrency(item.unit_price)}</td>
          <td>${formatCurrency(item.line_total)}</td>
        </tr>
      `).join("")
    : `
        <tr>
          <td colspan="4">No food items found for this order.</td>
        </tr>
      `;

  const address = [
    order.delivery_address,
    order.city,
    order.pincode,
  ]
    .filter(Boolean)
    .join(", ");

  const paymentMethod = order.payment_method || "Not available";
  const paymentStatus = order.payment_status || "Not available";

  const subtotal = Number(order.subtotal || 0);
  const deliveryFee = Number(order.delivery_fee || 0);
  const total = Number(order.total || 0);

  $("orderModalBody").innerHTML = `
    <div class="order-status-panel">
      <span>Current Order Status</span>
      <strong class="order-status-badge">
        ${escapeHTML(status)}
      </strong>
    </div>

    <div class="order-detail-section">
      <h3>Ordered Food Items</h3>

      <div style="overflow-x:auto;">
        <table class="order-items-table">
          <thead>
            <tr>
              <th>Food Item</th>
              <th>Qty</th>
              <th>Price</th>
              <th>Total</th>
            </tr>
          </thead>

          <tbody>
            ${itemsHTML}
          </tbody>
        </table>
      </div>

      <div class="order-total-box">

        <div class="order-total-row">
          <span>Subtotal</span>
          <strong>${formatCurrency(subtotal)}</strong>
        </div>

        <div class="order-total-row">
          <span>Delivery Fee</span>
          <strong>${formatCurrency(deliveryFee)}</strong>
        </div>

        <div class="order-total-row grand-total">
          <span>Grand Total</span>
          <strong>${formatCurrency(total)}</strong>
        </div>

      </div>
    </div>

    <div class="order-detail-section">
      <h3>Payment Information</h3>

      <div class="order-info-grid">

        <div class="order-info-card">
          <span>Payment Method</span>
          <strong>${escapeHTML(paymentMethod)}</strong>
        </div>

        <div class="order-info-card">
          <span>Payment Status</span>
          <strong>${escapeHTML(paymentStatus)}</strong>
        </div>

      </div>
    </div>

    <div class="order-detail-section">
      <h3>Delivery Information</h3>

      <div class="order-info-grid">

        <div class="order-info-card">
          <span>Customer Name</span>
          <strong>${escapeHTML(order.customer_name || currentCustomer.full_name || "Not available")}</strong>
        </div>

        <div class="order-info-card">
          <span>Phone Number</span>
          <strong>${escapeHTML(order.customer_phone || currentCustomer.phone || "Not available")}</strong>
        </div>

        <div class="order-info-card" style="grid-column: 1 / -1;">
          <span>Delivery Address</span>
          <strong>${escapeHTML(address || "No delivery address available")}</strong>
        </div>

        <div class="order-info-card" style="grid-column: 1 / -1;">
          <span>Delivery Instructions</span>
          <strong>${escapeHTML(order.delivery_instructions || "No special instructions")}</strong>
        </div>

      </div>
    </div>
  `;
}

// ==========================================
// 10. DISPLAY CUSTOMER ORDERS
// ==========================================

function renderOrders(orders) {
  const recent = orders.slice(0, 3);

  const createOrderHTML = (order) => `
    <div class="dashboard-order-row">

      <div>
        <strong>
          Order #${escapeHTML(
            order.order_number || String(order.id).slice(0, 8)
          )}
        </strong>

        <p>${formatDate(order.created_at)}</p>

        <small>${escapeHTML(order.status || "Pending")}</small>

        <div>
          <button
            type="button"
            class="order-details-button"
            data-order-details="${escapeHTML(order.id)}"
          >
            View Details →
          </button>
        </div>
      </div>

      <strong>${formatCurrency(order.total)}</strong>

    </div>
  `;

  $("allOrders").innerHTML = orders.length
    ? orders.map(createOrderHTML).join("")
    : '<p class="empty-message">You have not placed any orders yet.</p>';

  $("recentOrders").innerHTML = recent.length
    ? recent.map(createOrderHTML).join("")
    : '<p class="empty-message">No recent orders found.</p>';
}

// Event delegation for both order lists.
function handleOrderDetailsClick(event) {
  const button = event.target.closest("[data-order-details]");

  if (!button) return;

  const orderId = button.dataset.orderDetails;

  if (!orderId) return;

  loadOrderDetails(orderId);
}

if ($("allOrders")) {
  $("allOrders").addEventListener(
    "click",
    handleOrderDetailsClick
  );
}

if ($("recentOrders")) {
  $("recentOrders").addEventListener(
    "click",
    handleOrderDetailsClick
  );
}

// ==========================================
// 11. LOAD CUSTOMER RESERVATIONS
// ==========================================

async function loadReservations() {
  const { data: reservations, error } = await supabase
    .from("reservations")
    .select(`
      id,
      customer_name,
      reservation_date,
      reservation_time,
      guests,
      special_request,
      status
    `)
    .eq("customer_id", currentCustomer.id)
    .order("reservation_date", { ascending: false });

  if (error) throw error;

  const allReservations = reservations || [];

  $("totalReservations").textContent = allReservations.length;

  renderReservations(allReservations);
}

// ==========================================
// 12. CHECK RESERVATION CANCELLATION
// ==========================================

function canCancelReservation(reservation) {
  const today = new Date();

  const todayString = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  return (
    String(reservation.status || "").toLowerCase() === "pending" &&
    reservation.reservation_date >= todayString
  );
}

// ==========================================
// 13. CREATE RESERVATION CARD
// ==========================================

function createReservationHTML(
  reservation,
  showCancelButton = true
) {
  const reservationId = escapeHTML(reservation.id);
  const status = reservation.status || "Pending";

  const canCancel =
    showCancelButton && canCancelReservation(reservation);

  return `
    <div class="dashboard-order-row reservation-card">

      <div class="reservation-details">

        <strong>
          Reservation #${escapeHTML(
            String(reservation.id).slice(0, 8).toUpperCase()
          )}
        </strong>

        <p>
          <strong>Date:</strong>
          ${formatDate(reservation.reservation_date)}
        </p>

        <p>
          <strong>Time:</strong>
          ${escapeHTML(
            String(reservation.reservation_time || "").slice(0, 5)
          )}
        </p>

        <p>
          <strong>Guests:</strong>
          ${Number(reservation.guests) || 0}
        </p>

        <p>
          <strong>Special request:</strong>
          ${escapeHTML(reservation.special_request || "None")}
        </p>

        <small class="reservation-status">
          Status: ${escapeHTML(status)}
        </small>

        ${
          canCancel
            ? `
              <div>
                <button
                  type="button"
                  class="cancel-reservation-btn"
                  data-cancel-reservation="${reservationId}"
                >
                  Cancel Reservation
                </button>
              </div>
            `
            : ""
        }

      </div>
    </div>
  `;
}

// ==========================================
// 14. DISPLAY RESERVATIONS
// ==========================================

function renderReservations(reservations) {
  const recent = reservations.slice(0, 3);

  $("allReservations").innerHTML = reservations.length
    ? reservations
        .map((reservation) => createReservationHTML(reservation))
        .join("")
    : '<p class="empty-message">No reservations linked to your account yet.</p>';

  $("recentReservations").innerHTML = recent.length
    ? recent
        .map((reservation) =>
          createReservationHTML(reservation, false)
        )
        .join("")
    : '<p class="empty-message">No upcoming reservations found.</p>';
}

// ==========================================
// 15. CANCEL RESERVATION
// ==========================================

async function cancelReservation(reservationId, button) {
  const confirmed = window.confirm(
    "Are you sure you want to cancel this reservation?"
  );

  if (!confirmed) return;

  button.disabled = true;
  button.textContent = "Cancelling...";

  try {
    const { data, error } = await supabase
      .from("reservations")
      .update({ status: "Cancelled" })
      .eq("id", reservationId)
      .eq("customer_id", currentCustomer.id)
      .eq("status", "Pending")
      .select("id")
      .maybeSingle();

    if (error) throw error;

    if (!data) {
      throw new Error(
        "This reservation could not be cancelled. It may already be updated or may no longer be eligible."
      );
    }

    alert("Your reservation has been cancelled successfully.");

    await loadReservations();
  } catch (error) {
    console.error("Reservation cancellation error:", error);

    alert("Unable to cancel reservation: " + error.message);

    button.disabled = false;
    button.textContent = "Cancel Reservation";
  }
}

// Handle cancellation button clicks.
if ($("allReservations")) {
  $("allReservations").addEventListener("click", (event) => {
    const button = event.target.closest(
      "[data-cancel-reservation]"
    );

    if (!button || !currentCustomer) return;

    const reservationId = button.dataset.cancelReservation;

    cancelReservation(reservationId, button);
  });
}

// ==========================================
// 16. LOGOUT
// ==========================================

if ($("logoutButton")) {
  $("logoutButton").addEventListener("click", async () => {
    const logoutButton = $("logoutButton");

    logoutButton.disabled = true;

    try {
      const { error } = await supabase.auth.signOut();

      if (error) throw error;

      window.location.href = "login.html";
    } catch (error) {
      console.error("Logout error:", error);

      alert("Unable to log out. Please try again.");

      logoutButton.disabled = false;
    }
  });
}

// ==========================================
// 17. INITIALIZE DASHBOARD
// ==========================================

async function initializeDashboard() {
  try {
    await loadCustomer();

    if (!currentCustomer) return;

    // Create modal once dashboard is ready.
    createOrderModal();

    await Promise.all([
      loadOrders(),
      loadReservations(),
    ]);
  } catch (error) {
    console.error("Dashboard error:", error);

    alert(error.message || "Unable to load your dashboard.");

    if (error.message?.includes("not linked")) {
      await supabase.auth.signOut();
      window.location.href = "login.html";
    }
  }
}

initializeDashboard();
