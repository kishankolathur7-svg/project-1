import { apiRequest, getAccessToken } from "./api.js";

const form = document.getElementById("reservationForm");
const message = document.getElementById("bookingMessage");
const dateInput = document.getElementById("reservationDate");

const submitButton = form?.querySelector(
    'button[type="submit"]'
);

function getLocalDate() {

    const today = new Date();

    return [
        today.getFullYear(),
        String(today.getMonth() + 1).padStart(2, "0"),
        String(today.getDate()).padStart(2, "0")
    ].join("-");
}

function showMessage(text, type = "error") {

    if (!message) return;

    message.textContent = text;

    const colors = {
        error: "#b91c1c",
        success: "#15803d",
        loading: "#d95d32"
    };

    message.style.color = colors[type];
}

async function loadCustomerDetails() {

    try {

        const token = await getAccessToken();

        if (!token) return;

        const result = await apiRequest("/api/auth/profile");

        const user = result?.user;

        if (!user) return;

        const fields = {
            customerName: user.full_name || user.name || "",
            phone: user.phone || "",
            email: user.email || ""
        };

        Object.entries(fields).forEach(([id, value]) => {

            const input = document.getElementById(id);

            if (input && !input.value) {
                input.value = value;
            }
        });

    } catch (error) {

        console.warn(
            "Could not prefill customer details:",
            error.message
        );
    }
}

if (form && message && dateInput && submitButton) {

    dateInput.min = getLocalDate();

    loadCustomerDetails();

    form.addEventListener("submit", async (event) => {

        event.preventDefault();

        if (!form.reportValidity()) return;

        const data = new FormData(form);

        const reservation = {
            customer_name: String(
                data.get("customerName") || ""
            ).trim(),

            phone: String(
                data.get("phone") || ""
            ).trim(),

            email: String(
                data.get("email") || ""
            ).trim(),

            reservation_date: String(
                data.get("reservationDate") || ""
            ),

            reservation_time: String(
                data.get("reservationTime") || ""
            ),

            guests: Number(data.get("guests")),

            special_request: String(
                data.get("specialRequest") || ""
            ).trim()
        };

        if (!reservation.customer_name || !reservation.phone) {

            showMessage("Please enter your name and phone number.");
            return;
        }

        if (!/^[+\d\s()-]{7,20}$/.test(reservation.phone)) {

            showMessage("Please enter a valid phone number.");
            return;
        }

        if (
            !reservation.reservation_date ||
            reservation.reservation_date < getLocalDate()
        ) {

            showMessage("Please select a valid future or current date.");
            return;
        }

        if (!reservation.reservation_time) {

            showMessage("Please select a reservation time.");
            return;
        }

        if (
            !Number.isInteger(reservation.guests) ||
            reservation.guests < 1
        ) {

            showMessage("Please select the number of guests.");
            return;
        }

        const originalText = submitButton.textContent;

        submitButton.disabled = true;
        submitButton.textContent = "Booking...";

        showMessage("Submitting your reservation...", "loading");

        try {

            const result = await apiRequest("/api/reservations/", {
                method: "POST",
                auth: "optional",
                body: JSON.stringify(reservation)
            });

            if (!result?.success) {
                throw new Error("Unable to submit reservation.");
            }

            showMessage(
                "Reservation submitted successfully! Please await confirmation.",
                "success"
            );

            form.reset();

            dateInput.min = getLocalDate();

            await loadCustomerDetails();

        } catch (error) {

            showMessage(
                error.message || "Unable to complete your reservation."
            );

        } finally {

            submitButton.disabled = false;
            submitButton.textContent = originalText;
        }
    });
}