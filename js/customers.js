
import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - CUSTOMER MANAGEMENT
// ==========================================

const tableBody = document.getElementById("customersTableBody");
const searchInput = document.getElementById("customerSearch");
const message = document.getElementById("customerMessage");

let customers = [];

// 1. VERIFY ADMINISTRATOR

async function verifyAdmin() {
    const { data: authData, error: authError } =
        await supabase.auth.getUser();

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

// 2. FETCH CUSTOMERS

async function loadCustomers() {
    message.textContent = "Loading customer records...";

    const { data, error } = await supabase
        .from("customers")
        .select("id, full_name, phone, email, address, city, pincode, created_at")
        .order("created_at", { ascending: false });

    if (error) {
        console.error("Customer loading error:", error);
        message.textContent = "Unable to load customers: " + error.message;
        return;
    }

    customers = data || [];

    document.getElementById("totalCustomers").textContent =
        customers.length;

    document.getElementById("registeredEmails").textContent =
        customers.filter(customer => customer.email).length;

    document.getElementById("customerOrders").textContent =
        customers.length;

    displayCustomers();

    message.textContent =
        `Successfully loaded ${customers.length} customer records.`;
}

// 3. DISPLAY CUSTOMERS

function displayCustomers() {
    const search = searchInput.value.trim().toLowerCase();

    const filtered = customers.filter(customer => {
        return (
            (customer.full_name || "").toLowerCase().includes(search) ||
            (customer.phone || "").toLowerCase().includes(search) ||
            (customer.email || "").toLowerCase().includes(search)
        );
    });

    tableBody.replaceChildren();

    if (filtered.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 5;
        cell.className = "customer-empty";
        cell.textContent = "No customers found.";

        row.appendChild(cell);
        tableBody.appendChild(row);
        return;
    }

    filtered.forEach(customer => {
        const row = document.createElement("tr");

        const name = document.createElement("td");
        const nameStrong = document.createElement("strong");
        nameStrong.textContent = customer.full_name || "Unknown";
        name.appendChild(nameStrong);

        const phone = document.createElement("td");
        phone.textContent = customer.phone || "Not provided";

        const email = document.createElement("td");
        email.textContent = customer.email || "Not provided";

        const location = document.createElement("td");
        location.textContent = [
            customer.address,
            customer.city,
            customer.pincode
        ].filter(Boolean).join(", ") || "Not provided";

        const joined = document.createElement("td");
        joined.textContent = customer.created_at
            ? new Date(customer.created_at).toLocaleDateString("en-IN")
            : "Unknown";

        row.append(name, phone, email, location, joined);
        tableBody.appendChild(row);
    });
}

// 4. SEARCH

searchInput.addEventListener("input", displayCustomers);

// 5. INITIALIZE

async function initialize() {
    try {
        const allowed = await verifyAdmin();

        if (allowed) {
            await loadCustomers();
        }
    } catch (error) {
        console.error(error);
        message.textContent = "Unable to initialize customer management.";
    }
}

initialize();
