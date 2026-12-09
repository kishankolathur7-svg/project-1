import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - SUPABASE ADMIN DASHBOARD
// ==========================================

let allOrders = [];
let currentUser = null;

const tableBody = document.getElementById("ordersTableBody");
const searchInput = document.getElementById("orderSearch");
const statusFilter = document.getElementById("statusFilter");
const refreshButton = document.getElementById("refreshOrders");
const adminMessage = document.getElementById("adminMessage");

const STATUSES = ["Placed", "Preparing", "Ready", "Completed", "Cancelled"];

// 1. MESSAGE DISPLAY

function showMessage(message, isError = false) {
  if (!adminMessage) return;

  adminMessage.textContent = message;
  adminMessage.style.color = isError ? "#c0392b" : "#27834b";
}

// 2. CURRENCY FORMAT

function formatCurrency(amount) {
  return (
    "₹" +
    Number(amount || 0).toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })
  );
}

// 3. VERIFY ADMIN SESSION

async function verifyAdmin() {
  const { data: authData, error: authError } = await supabase.auth.getUser();

  if (authError || !authData.user) {
    window.location.replace("../templates/login.html");
    return false;
  }

  currentUser = authData.user;

  const { data: profile, error: profileError } = await supabase
    .from("profiles")
    .select("role, full_name")
    .eq("id", currentUser.id)
    .single();

  if (profileError || !profile || profile.role !== "admin") {
    await supabase.auth.signOut();
    window.location.replace("../templates/login.html");
    return false;
  }

  const nameElement = document.querySelector(".admin-profile strong");

  if (nameElement) {
    nameElement.textContent = profile.full_name || "Administrator";
  }

  showMessage("Connected securely to Supabase.");
  return true;
}

// 4. FETCH ORDERS FROM SUPABASE

async function fetchOrders() {
  showMessage("Loading orders...");

  if (refreshButton) {
    refreshButton.disabled = true;
  }

  try {
    const { data: orders, error: orderError } = await supabase
      .from("orders")
      .select(
        `
                id,
                order_number,
                customer_name,
                customer_phone,
                delivery_address,
                city,
                pincode,
                subtotal,
                delivery_fee,
                total,
                payment_method,
                payment_status,
                status,
                created_at
            `,
      )
      .order("created_at", { ascending: false });

    if (orderError) throw orderError;

    const orderIds = (orders || []).map((order) => order.id);

    let orderItems = [];

    if (orderIds.length > 0) {
      const { data: items, error: itemsError } = await supabase
        .from("order_items")
        .select(
          `
                    id,
                    order_id,
                    item_name,
                    quantity,
                    unit_price,
                    line_total
                `,
        )
        .in("order_id", orderIds);

      if (itemsError) throw itemsError;

      orderItems = items || [];
    }

    allOrders = (orders || []).map((order) => ({
      ...order,
      items: orderItems.filter((item) => item.order_id === order.id),
    }));

    updateStatistics();
    displayOrders();

    showMessage(
      `Successfully loaded ${allOrders.length} orders from Supabase.`,
    );
  } catch (error) {
    console.error("Unable to load orders:", error);

    showMessage("Unable to load orders: " + error.message, true);

    tableBody.innerHTML = `
            <tr>
                <td colspan="6" class="empty-orders">
                    Unable to load orders. Check your connection and permissions.
                </td>
            </tr>
        `;
  } finally {
    if (refreshButton) {
      refreshButton.disabled = false;
    }
  }
}

// 5. UPDATE DASHBOARD STATISTICS

function updateStatistics() {
  const totalOrders = allOrders.length;

  const totalRevenue = allOrders.reduce((total, order) => {
    if (order.status === "Cancelled") return total;

    return total + Number(order.total || 0);
  }, 0);

  const pendingOrders = allOrders.filter((order) =>
    ["Placed", "Preparing", "Ready"].includes(order.status),
  ).length;

  const completedOrders = allOrders.filter(
    (order) => order.status === "Completed",
  ).length;

  document.getElementById("totalOrders").textContent = totalOrders;

  document.getElementById("totalRevenue").textContent =
    formatCurrency(totalRevenue);

  document.getElementById("pendingOrders").textContent = pendingOrders;

  document.getElementById("completedOrders").textContent = completedOrders;
}

// 6. CREATE TABLE CELL

function createCell(text, className = "") {
  const cell = document.createElement("td");
  cell.textContent = text;

  if (className) {
    cell.className = className;
  }

  return cell;
}

// 7. DISPLAY ORDERS

function displayOrders() {
  if (!tableBody) return;

  const searchText = searchInput?.value.trim().toLowerCase() || "";

  const selectedStatus = statusFilter?.value || "all";

  const filteredOrders = allOrders.filter((order) => {
    const orderNumber = order.order_number || "";
    const customerName = order.customer_name || "";
    const customerPhone = order.customer_phone || "";

    const matchesSearch =
      orderNumber.toLowerCase().includes(searchText) ||
      customerName.toLowerCase().includes(searchText) ||
      customerPhone.includes(searchText);

    const matchesStatus =
      selectedStatus === "all" || order.status === selectedStatus;

    return matchesSearch && matchesStatus;
  });

  tableBody.replaceChildren();

  if (filteredOrders.length === 0) {
    const row = document.createElement("tr");
    const cell = createCell("No matching orders found.");

    cell.colSpan = 6;
    cell.className = "empty-orders";

    row.appendChild(cell);
    tableBody.appendChild(row);
    return;
  }

  filteredOrders.forEach((order) => {
    const row = document.createElement("tr");

    const orderId = order.order_number || "Unknown";
    const status = order.status || "Placed";
    const items = order.items || [];

    // Order ID
    const idCell = createCell(orderId, "order-id");

    // Customer details
    const customerCell = document.createElement("td");

    const name = document.createElement("strong");
    name.className = "customer-name";
    name.textContent = order.customer_name || "Unknown customer";

    const phone = document.createElement("small");
    phone.className = "customer-phone";
    phone.textContent = order.customer_phone || "No phone number";

    const address = document.createElement("small");
    address.className = "customer-phone";
    address.textContent = [order.delivery_address, order.city, order.pincode]
      .filter(Boolean)
      .join(", ");

    customerCell.append(name, phone, address);

    // Ordered items
    const itemNames = items
      .map((item) => `${item.item_name} × ${item.quantity}`)
      .join(", ");

    const itemsCell = createCell(itemNames || "No items");

    // Amount
    const amountCell = createCell(formatCurrency(order.total));

    // Status badge
    const statusCell = document.createElement("td");
    const badge = document.createElement("span");

    badge.className = "order-status status-" + status.toLowerCase();

    badge.textContent = status;
    statusCell.appendChild(badge);

    // Status selector
    const actionCell = document.createElement("td");
    const select = document.createElement("select");

    select.className = "status-select";

    STATUSES.forEach((statusOption) => {
      const option = document.createElement("option");

      option.value = statusOption;
      option.textContent = statusOption;
      option.selected = statusOption === status;

      select.appendChild(option);
    });

    select.addEventListener("change", async () => {
      await updateOrderStatus(order.id, select);
    });

    actionCell.appendChild(select);

    row.append(
      idCell,
      customerCell,
      itemsCell,
      amountCell,
      statusCell,
      actionCell,
    );

    tableBody.appendChild(row);
  });
}

// 8. UPDATE ORDER STATUS IN SUPABASE

async function updateOrderStatus(orderId, select) {
  const newStatus = select.value;

  select.disabled = true;

  try {
    const { data, error } = await supabase
      .from("orders")
      .update({ status: newStatus })
      .eq("id", orderId)
      .select("id, status")
      .single();

    if (error) throw error;

    const order = allOrders.find((item) => item.id === orderId);

    if (order) {
      order.status = data.status;
    }

    updateStatistics();
    displayOrders();

    showMessage(`Order status successfully updated to ${newStatus}.`);
  } catch (error) {
    console.error("Status update failed:", error);

    showMessage("Unable to update order: " + error.message, true);

    await fetchOrders();
  } finally {
    select.disabled = false;
  }
}

// 9. SEARCH AND FILTER EVENTS

searchInput?.addEventListener("input", displayOrders);

statusFilter?.addEventListener("change", displayOrders);

refreshButton?.addEventListener("click", fetchOrders);

// 10. INITIALIZE DASHBOARD

async function initializeDashboard() {
  if (!tableBody) return;

  try {
    const isAdmin = await verifyAdmin();

    if (!isAdmin) return;

    await fetchOrders();
  } catch (error) {
    console.error("Dashboard initialization failed:", error);
    showMessage(error.message, true);
  }
}

initializeDashboard();
