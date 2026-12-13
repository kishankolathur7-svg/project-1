import { apiRequest } from "./api.js";
import { supabase } from "./supabase.js";
import { getOrderItems, clearCart } from "./cart.js";

const checkoutForm = document.getElementById("checkoutForm");

let submitting = false;
let orderCompleted = false;
let resultUncertain = false;

// ==========================================
// UTILITIES
// ==========================================

function setText(id, value) {
    const element = document.getElementById(id);

    if (element) {
        element.textContent = value;
    }
}

function setHidden(id, value) {
    const element = document.getElementById(id);

    if (element) {
        element.hidden = value;
    }
}

function notify(message, type = "success") {
    if (typeof window.showToast === "function") {
        window.showToast(message, type);
    } else {
        alert(message);
    }
}

function formatMoney(amount) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    }).format(Number(amount));
}

function showCheckoutMessage(message) {
    let panel = document.getElementById("checkoutMessage");

    if (!panel && checkoutForm) {
        panel = document.createElement("p");

        panel.id = "checkoutMessage";
        panel.className = "form-message";

        panel.setAttribute("role", "alert");

        panel.style.padding = "15px";
        panel.style.marginBottom = "15px";
        panel.style.background = "#fff0e8";
        panel.style.color = "#a93410";
        panel.style.borderRadius = "12px";

        checkoutForm.prepend(panel);
    }

    if (panel) {
        panel.hidden = !message;
        panel.textContent = message;
    }
}

// ==========================================
// PREFILL CUSTOMER INFORMATION
// ==========================================

async function prefillCheckout() {
    if (!checkoutForm) return;

    try {
        const { data, error } =
            await supabase.auth.getSession();

        if (error || !data.session) return;

        const result = await apiRequest(
            "/api/auth/profile"
        );

        const user = result?.user || {};
        const customer = result?.customer || {};

        const values = {
            customerName:
                customer.full_name ||
                customer.name ||
                user.full_name ||
                user.name,

            customerPhone:
                customer.phone || user.phone,

            customerEmail:
                customer.email || user.email,

            customerAddress:
                customer.address || user.address,

            customerCity:
                customer.city || user.city,

            customerPincode:
                customer.pincode || user.pincode
        };

        for (const [id, value] of Object.entries(values)) {
            const input = document.getElementById(id);

            if (input && !input.value && value) {
                input.value = value;
            }
        }

    } catch (error) {
        console.warn("Checkout prefill:", error.message);
    }
}

// ==========================================
// CUSTOMER DETAILS
// ==========================================

function readCustomerDetails() {
    const data = new FormData(checkoutForm);

    const read = (name) =>
        String(data.get(name) || "").trim();

    return {
        name: read("customerName"),
        phone: read("customerPhone"),
        email: read("customerEmail"),
        address: read("customerAddress"),
        city: read("customerCity"),
        pincode: read("customerPincode"),
        delivery_instructions: read(
            "deliveryInstructions"
        )
    };
}

function validateCustomer(customer) {
    if (!customer.name) {
        throw new Error("Enter your full name.");
    }

    const phone = customer.phone.replace(
        /[\s()-]/g, ""
    );

    if (!/^(?:\+91)?[6-9]\d{9}$/.test(phone)) {
        throw new Error(
            "Enter a valid Indian mobile number."
        );
    }

    if (
        customer.email &&
        !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(
            customer.email
        )
    ) {
        throw new Error("Enter a valid email address.");
    }

    if (!customer.address) {
        throw new Error("Enter your delivery address.");
    }

    if (!customer.city) {
        throw new Error("Enter your city.");
    }

    if (!/^\d{6}$/.test(customer.pincode)) {
        throw new Error(
            "Enter a valid six-digit PIN code."
        );
    }
}

// ==========================================
// ORDER CONFIRMATION
// ==========================================

function confirmOrder(order) {
    orderCompleted = true;

    setText(
        "confirmationOrderId",
        order.order_number || order.id
    );

    const total = order.total ?? order.total_amount;

    setText(
        "confirmationTotal",
        formatMoney(total)
    );

    setHidden("checkoutLayout", true);
    setHidden("checkoutEmpty", true);
    setHidden("orderConfirmation", false);

    try {
        clearCart();

        document.querySelectorAll(".cart-count")
            .forEach((element) => {
                element.textContent = "0";
            });

    } catch (error) {
        console.warn("Cart cleanup failed:", error);
        notify(
            "Order placed. Your local cart could not be cleared.",
            "error"
        );
    }

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });

    notify("Your order has been placed successfully.");
}

// ==========================================
// CHECKOUT SUBMISSION
// ==========================================

async function submitOrder(event) {
    event.preventDefault();

    if (
        submitting ||
        orderCompleted ||
        resultUncertain
    ) {
        return;
    }

    if (!checkoutForm.reportValidity()) return;

    showCheckoutMessage("");

    let items;
    let customer;

    try {
        items = getOrderItems();

        customer = readCustomerDetails();

        validateCustomer(customer);

        const data = new FormData(checkoutForm);

        const method = String(
            data.get("paymentMethod") || ""
        ).trim().toLowerCase();

        if (
            method !== "cash on delivery" &&
            method !== "cod"
        ) {
            throw new Error(
                "Please select Cash on Delivery."
            );
        }

    } catch (error) {
        showCheckoutMessage(error.message);
        notify(error.message, "error");

        return;
    }

    const submitButton = checkoutForm.querySelector(
        'button[type="submit"]'
    );

    const originalText = submitButton?.textContent;

    submitting = true;

    if (submitButton) {
        submitButton.disabled = true;
        submitButton.textContent = "Placing your order...";
    }

    try {
        const response = await apiRequest(
            "/api/orders/",
            {
                method: "POST",
                body: JSON.stringify({
                    customer,
                    items,
                    payment_method: "Cash on Delivery"
                })
            }
        );

        if (
            response?.success !== true ||
            !response?.order
        ) {
            resultUncertain = true;

            throw new Error(
                "Order confirmation was not received."
            );
        }

        confirmOrder(response.order);

    } catch (error) {
        console.error("Checkout error:", error);

        // A network failure or server error may occur
        // after the server has already saved an order.
        if (!error.status || error.status >= 500) {
            resultUncertain = true;
        }

        if (resultUncertain && !orderCompleted) {
            showCheckoutMessage(
                "We could not confirm the result of your order. " +
                "Check your order history before placing another " +
                "order to avoid duplicate orders."
            );

            notify(
                "Check your order history before retrying.",
                "error"
            );

        } else if (!orderCompleted) {
            showCheckoutMessage(
                error.message ||
                "Unable to place your order."
            );

            notify(
                error.message ||
                "Unable to place your order.",
                "error"
            );
        }

    } finally {
        submitting = false;

        if (submitButton) {
            submitButton.disabled =
                orderCompleted || resultUncertain;

            submitButton.textContent = orderCompleted
                ? "Order placed"
                : resultUncertain
                    ? "Check order history"
                    : originalText || "Place Order";
        }
    }
}

// ==========================================
// INITIALIZATION
// ==========================================

if (checkoutForm) {
    checkoutForm.addEventListener(
        "submit",
        submitOrder
    );

    prefillCheckout();
}