import { apiRequest } from "./api.js";
import { logout } from "./auth.js";

const elements = {
    table: document.getElementById("ordersTableBody"),
    search: document.getElementById("orderSearch"),
    filter: document.getElementById("statusFilter"),
    refresh: document.getElementById("refreshOrders"),
    message: document.getElementById("adminMessage")
};

let orders = [];
let loading = false;

const statuses = [
    "Placed",
    "Preparing",
    "Ready",
    "Out for Delivery",
    "Delivered",
    "Completed",
    "Cancelled"
];

const currency = new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR"
});

function showMessage(text, error = false) {
    elements.message.textContent = text;
    elements.message.style.color = error ? "#b42318" : "#27834b";
}

function setStat(id, value) {
    const element = document.getElementById(id);

    if (element) element.textContent = value;
}

function createCell(value) {
    const cell = document.createElement("td");
    cell.textContent = String(value ?? "—");

    return cell;
}

function renderOrders() {
    const query = elements.search.value.trim().toLowerCase();
    const selected = elements.filter.value.toLowerCase();

    const filtered = orders.filter((order) => {
        const searchable = [
            order.order_number,
            order.customer_name,
            order.customer_phone
        ].join(" ").toLowerCase();

        return searchable.includes(query) && (
            selected === "all" ||
            String(order.status).toLowerCase() === selected
        );
    });

    elements.table.replaceChildren();

    if (!filtered.length) {
        const row = document.createElement("tr");
        const empty = createCell("No matching orders.");

        empty.colSpan = 6;
        empty.className = "empty-orders";

        row.appendChild(empty);
        elements.table.appendChild(row);
        return;
    }

    for (const order of filtered) {
        const row = document.createElement("tr");

        const items = (order.items || [])
            .map((item) => `${item.item_name} × ${item.quantity}`)
            .join(", ");

        const action = document.createElement("td");

        const select = document.createElement("select");
        select.className = "status-select";

        select.setAttribute(
            "aria-label",
            `Status for ${order.order_number}`
        );

        for (const status of statuses) {
            const option = document.createElement("option");

            option.value = status;
            option.textContent = status;
            option.selected = order.status === status;

            select.appendChild(option);
        }

        select.addEventListener("change", async () => {
            select.disabled = true;

            try {
                await apiRequest(
                    `/api/orders/${encodeURIComponent(order.id)}/status`,
                    {
                        method: "PATCH",
                        body: JSON.stringify({
                            status: select.value
                        })
                    }
                );

                await loadDashboard();

            } catch (error) {
                showMessage(error.message, true);
                select.value = order.status;
                select.disabled = false;
            }
        });

        action.appendChild(select);

        row.append(
            createCell(order.order_number),
            createCell(order.customer_name),
            createCell(items),
            createCell(currency.format(Number(order.total))),
            createCell(order.status),
            action
        );

        elements.table.appendChild(row);
    }
}

async function loadDashboard() {
    if (loading) return;

    loading = true;
    elements.refresh.disabled = true;
    showMessage("Loading restaurant information…");

    try {
        const [statistics, results] = await Promise.all([
            apiRequest("/api/admin/dashboard"),
            apiRequest("/api/admin/orders")
        ]);

        const stats = statistics.dashboard;

        orders = results.orders || [];

        setStat("totalOrders", stats.total_orders);
        setStat("totalRevenue", currency.format(
            Number(stats.total_revenue)
        ));
        setStat("pendingOrders", stats.pending_orders);
        setStat("completedOrders", stats.delivered_orders);

        const revenueCaption =
            document.getElementById("totalRevenue")?.nextElementSibling;

        if (revenueCaption) {
            revenueCaption.textContent = "Collected payments";
        }

        renderOrders();

        showMessage(`${orders.length} orders loaded successfully.`);

    } catch (error) {
        showMessage(error.message, true);

    } finally {
        loading = false;
        elements.refresh.disabled = false;
    }
}

function addLogoutButton() {
    const container = document.querySelector(".sidebar-bottom");

    if (!container) return;

    const button = document.createElement("button");

    button.type = "button";
    button.className = "refresh-btn";
    button.textContent = "Admin logout";

    button.addEventListener("click", async () => {
        button.disabled = true;

        try {
            await logout();
            window.location.replace("/admin/login.html");

        } catch (error) {
            showMessage(error.message, true);
            button.disabled = false;
        }
    });

    container.appendChild(button);
}

async function initializeDashboard() {
    try {
        await apiRequest("/api/admin/verify");

        elements.filter.replaceChildren(
            new Option("All orders", "all"),
            ...statuses.map((status) => new Option(status, status))
        );

        elements.search.addEventListener("input", renderOrders);
        elements.filter.addEventListener("change", renderOrders);
        elements.refresh.addEventListener("click", loadDashboard);

        addLogoutButton();

        await loadDashboard();

    } catch (error) {
        if ([401, 403].includes(error.status)) {
            window.location.replace("/admin/login.html");
            return;
        }

        showMessage(error.message, true);
    }
}

initializeDashboard();