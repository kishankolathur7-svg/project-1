import { apiRequest } from "./api.js";
import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - ADMIN ORDER MANAGEMENT
// ==========================================

// 1. PAGE ELEMENTS

const ordersTableBody = document.getElementById("ordersTableBody");
const ordersMessage = document.getElementById("ordersMessage");

const totalOrdersElement = document.getElementById("totalOrders");
const newOrdersElement = document.getElementById("newOrders");
const preparingOrdersElement = document.getElementById("preparingOrders");
const completedOrdersElement = document.getElementById("completedOrders");

const orderSearch = document.getElementById("orderSearch");
const orderStatusFilter = document.getElementById("orderStatusFilter");
const orderPaymentFilter = document.getElementById("orderPaymentFilter");

const refreshOrdersButton = document.getElementById("refreshOrdersButton");

const orderModal = document.getElementById("orderModal");
const orderDetailsContent = document.getElementById("orderDetailsContent");
const closeOrderModal = document.getElementById("closeOrderModal");

let orders = [];
let selectedOrder = null;

const ORDER_STATUSES = [
  "Placed",
  "Preparing",
  "Ready",
  "Out for Delivery",
  "Delivered",
  "Cancelled",
];

const PAYMENT_STATUSES = ["Pending", "Paid"];

// 2. ADMIN AUTHENTICATION

async function verifyAdmin() {
  const {
    data: { user },
    error,
  } = await supabase.auth.getUser();

  if (error || !user) {
    window.location.href = "../templates/login.html";
    return false;
  }

  try {
    await apiRequest("/api/admin/verify");
    return true;
  } catch {
    alert("Access denied. Administrator account required.");
    window.location.href = "../templates/index.html";
    return false;
  }
}

// 3. LOAD ORDERS

async function loadOrders() {
  if (!ordersTableBody) return;

  ordersTableBody.innerHTML = `
        <tr>
            <td colspan="8">Loading orders...</td>
        </tr>
    `;

  if (ordersMessage) {
    ordersMessage.textContent = "Fetching orders from database...";
  }

  try {
    const result = await apiRequest("/api/admin/orders");
    orders = result?.orders || [];
    updateStatistics();
    displayOrders();
  } catch (error) {
    console.error("Orders loading error:", error);

    ordersTableBody.innerHTML = `
            <tr>
                <td colspan="8">Unable to load orders.</td>
            </tr>
        `;

    if (ordersMessage) {
      ordersMessage.textContent = error.message;
    }
  }
}

// 4. UPDATE STATISTICS

function updateStatistics() {
  const total = orders.length;

  const newOrders = orders.filter((order) =>
    ["pending", "placed"].includes(String(order.status || "").toLowerCase()),
  ).length;

  const preparing = orders.filter(
    (order) => String(order.status || "").toLowerCase() === "preparing",
  ).length;

  const completed = orders.filter((order) =>
    ["delivered", "completed"].includes(
      String(order.status || "").toLowerCase(),
    ),
  ).length;

  totalOrdersElement.textContent = total;
  newOrdersElement.textContent = newOrders;
  preparingOrdersElement.textContent = preparing;
  completedOrdersElement.textContent = completed;
}

// 5. DISPLAY ORDERS

function displayOrders() {
  if (!ordersTableBody) return;

  const searchText = orderSearch?.value.trim().toLowerCase() || "";
  const selectedStatus = orderStatusFilter?.value || "all";
  const selectedPayment = orderPaymentFilter?.value || "all";

  const filteredOrders = orders.filter((order) => {
    const matchesSearch =
      (order.order_number || "").toLowerCase().includes(searchText) ||
      (order.customer_name || "").toLowerCase().includes(searchText) ||
      (order.customer_phone || "").includes(searchText);

    const matchesStatus =
      selectedStatus === "all" ||
      String(order.status || "").toLowerCase() === selectedStatus.toLowerCase();

    const matchesPayment =
      selectedPayment === "all" ||
      String(order.payment_status || "").toLowerCase() ===
        selectedPayment.toLowerCase();

    return matchesSearch && matchesStatus && matchesPayment;
  });

  ordersTableBody.replaceChildren();

  if (filteredOrders.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = 8;
    cell.textContent = "No orders found.";

    row.appendChild(cell);
    ordersTableBody.appendChild(row);

    if (ordersMessage) {
      ordersMessage.textContent = "No matching orders.";
    }

    return;
  }

  filteredOrders.forEach((order) => {
    const row = document.createElement("tr");

    const values = [
      order.order_number,
      order.customer_name,
      order.customer_phone,
      formatDate(order.created_at),
      formatCurrency(order.total),
      order.payment_status,
      order.status,
    ];

    values.forEach((value, index) => {
      const cell = document.createElement("td");

      if (index === 0) {
        const strong = document.createElement("strong");
        strong.className = "order-number";
        strong.textContent = value || "-";
        cell.appendChild(strong);
      } else if (index === 5 || index === 6) {
        const badge = document.createElement("span");
        badge.className =
          "order-status " +
          String(value || "")
            .toLowerCase()
            .replaceAll(" ", "-");
        badge.textContent = value || "-";
        cell.appendChild(badge);
      } else {
        cell.textContent = value ?? "-";
      }

      row.appendChild(cell);
    });

    const actionCell = document.createElement("td");

    const viewButton = document.createElement("button");
    viewButton.type = "button";
    viewButton.className = "view-order-btn";
    viewButton.textContent = "View Order";

    viewButton.addEventListener("click", () => {
      openOrderDetails(order.id);
    });

    actionCell.appendChild(viewButton);
    row.appendChild(actionCell);

    ordersTableBody.appendChild(row);
  });

  if (ordersMessage) {
    ordersMessage.textContent = `Showing ${filteredOrders.length} of ${orders.length} orders.`;
  }
}

// 6. FORMAT VALUES

function formatCurrency(value) {
  return "₹" + Number(value || 0).toFixed(2);
}

function formatDate(value) {
  if (!value) return "-";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

// 7. ORDER DETAILS

function openOrderDetails(orderId) {
  const order = orders.find((item) => item.id === orderId);

  if (!order) return;

  selectedOrder = order;

  orderDetailsContent.replaceChildren();

  const heading = document.createElement("h3");
  heading.textContent = order.order_number;
  orderDetailsContent.appendChild(heading);

  // Customer details

  const customerSection = createDetailSection("Customer Details");

  appendDetail(customerSection, "Name", order.customer_name);
  appendDetail(customerSection, "Phone", order.customer_phone);
  appendDetail(customerSection, "Address", order.delivery_address);
  appendDetail(customerSection, "City", order.city);
  appendDetail(customerSection, "PIN Code", order.pincode);

  appendDetail(
    customerSection,
    "Delivery Instructions",
    order.delivery_instructions || "No special instructions",
  );

  appendDetail(customerSection, "Order Date", formatDate(order.created_at));

  orderDetailsContent.appendChild(customerSection);

  // Ordered food items

  const itemsSection = createDetailSection("Ordered Food Items");

  (order.order_items || []).forEach((item) => {
    const row = document.createElement("div");
    row.className = "order-item-row";

    const description = document.createElement("span");
    description.textContent = `${item.item_name} × ${item.quantity}`;

    const amount = document.createElement("strong");
    amount.textContent = formatCurrency(item.line_total);

    row.append(description, amount);
    itemsSection.appendChild(row);
  });

  orderDetailsContent.appendChild(itemsSection);

  // Payment summary

  const summarySection = createDetailSection("Payment Summary");

  appendDetail(summarySection, "Subtotal", formatCurrency(order.subtotal));
  appendDetail(
    summarySection,
    "Delivery Fee",
    formatCurrency(order.delivery_fee),
  );
  appendDetail(summarySection, "Payment Method", order.payment_method);

  appendDetail(summarySection, "Total", formatCurrency(order.total));

  orderDetailsContent.appendChild(summarySection);

  // Order status

  const statusSection = createDetailSection("Update Order Status");

  const statusLabel = document.createElement("label");
  statusLabel.textContent = "Order Status";

  const statusSelect = document.createElement("select");
  statusSelect.id = "updateOrderStatus";
  statusSelect.className = "order-payment-select";

  ORDER_STATUSES.forEach((status) => {
    const option = document.createElement("option");
    option.value = status;
    option.textContent = status;
    option.selected =
      String(order.status || "").toLowerCase() === status.toLowerCase();
    statusSelect.appendChild(option);
  });

  statusSection.append(statusLabel, statusSelect);

  // Payment status

  const paymentLabel = document.createElement("label");
  paymentLabel.textContent = "Payment Status";

  const paymentSelect = document.createElement("select");
  paymentSelect.id = "updatePaymentStatus";
  paymentSelect.className = "order-payment-select";

  PAYMENT_STATUSES.forEach((status) => {
    const option = document.createElement("option");
    option.value = status;
    option.textContent = status;
    option.selected =
      String(order.payment_status || "").toLowerCase() === status.toLowerCase();
    paymentSelect.appendChild(option);
  });

  statusSection.append(paymentLabel, paymentSelect);

  const updateButton = document.createElement("button");
  updateButton.type = "button";
  updateButton.className = "order-update-btn";
  updateButton.textContent = "Save Changes";

  updateButton.addEventListener("click", updateOrder);

  const controls = document.createElement("div");
  controls.className = "order-update-controls";
  controls.appendChild(updateButton);

  statusSection.appendChild(controls);

  orderDetailsContent.appendChild(statusSection);

  orderModal.classList.add("active");
}

// 8. CREATE DETAILS SECTION

function createDetailSection(title) {
  const section = document.createElement("div");
  section.className = "order-detail-section";

  const heading = document.createElement("h3");
  heading.textContent = title;

  section.appendChild(heading);

  return section;
}

function appendDetail(container, label, value) {
  const paragraph = document.createElement("p");
  paragraph.textContent = `${label}: ${value ?? "-"}`;
  container.appendChild(paragraph);
}

// 9. UPDATE ORDER

async function updateOrder(event) {
  if (!selectedOrder) return;

  const button = event.currentTarget;

  const newStatus = document.getElementById("updateOrderStatus").value;

  const newPaymentStatus = document.getElementById("updatePaymentStatus").value;

  button.disabled = true;
  button.textContent = "Saving...";

  try {
    await apiRequest(
      `/api/orders/${encodeURIComponent(selectedOrder.id)}/status`,
      {
        method: "PATCH",
        body: JSON.stringify({
          status: newStatus,
          payment_status: newPaymentStatus,
        }),
      }
    );

    alert("Order updated successfully!");

    orderModal.classList.remove("active");

    await loadOrders();
  } catch (error) {
    console.error("Order update error:", error);
    alert("Unable to update order: " + error.message);

    button.disabled = false;
    button.textContent = "Save Changes";
  }
}

// 10. EVENT LISTENERS

orderSearch?.addEventListener("input", displayOrders);

orderStatusFilter?.addEventListener("change", displayOrders);

orderPaymentFilter?.addEventListener("change", displayOrders);

refreshOrdersButton?.addEventListener("click", loadOrders);

closeOrderModal?.addEventListener("click", () => {
  orderModal.classList.remove("active");
});

orderModal?.addEventListener("click", (event) => {
  if (event.target === orderModal) {
    orderModal.classList.remove("active");
  }
});

// 11. INITIALIZE

async function initializeOrdersDashboard() {
  const isAdmin = await verifyAdmin();

  if (!isAdmin) return;

  await loadOrders();
}

initializeOrdersDashboard();
