import { apiRequest } from "./api.js";
import { getOrderItems } from "./cart.js";

export function getCustomerDetails(form) {
    const fields = new FormData(form);

    const read = (key) =>
        String(fields.get(key) || "").trim();

    const customer = {
        name: read("customerName"),
        phone: read("customerPhone"),
        email: read("customerEmail"),
        address: read("customerAddress"),
        city: read("customerCity"),
        pincode: read("customerPincode"),
        delivery_instructions: read("deliveryInstructions")
    };

    if (!customer.name || !customer.phone || !customer.address) {
        throw new Error("Name, phone and delivery address are required.");
    }

    return customer;
}

export async function placeOrder(form) {
    const data = new FormData(form);

    if (data.get("paymentMethod") !== "Cash on Delivery") {
        throw new Error("Only Cash on Delivery is currently available.");
    }

    return apiRequest("/api/orders/", {
        method: "POST",
        auth: "optional",
        body: JSON.stringify({
            customer: getCustomerDetails(form),
            items: getOrderItems(),
            payment_method: "Cash on Delivery"
        })
    });
}