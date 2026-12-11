import { apiRequest } from "./api.js";
import { supabase } from "./supabase.js";

const reservationForm = document.getElementById("reservationForm");
const bookingMessage = document.getElementById("bookingMessage");
const dateInput = document.getElementById("reservationDate");
const bookingButton = reservationForm?.querySelector('button[type="submit"]');

if (!reservationForm || !bookingMessage || !dateInput || !bookingButton) {
  console.error("Reservation form elements not found.");
} else {
  const today = new Date();

  const localToday = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  dateInput.min = localToday;

  async function loadCustomerDetails() {
    try {
      const {
        data: { user },
        error,
      } = await supabase.auth.getUser();
      if (error || !user) return;

      let fullName =
        user.user_metadata?.full_name || user.user_metadata?.name || "";
      let phone = user.user_metadata?.phone || "";
      let email = user.email || "";

      try {
        const profileResult = await apiRequest("/api/auth/profile");
        if (profileResult?.user) {
          fullName = profileResult.user.full_name || fullName;
          phone = profileResult.user.phone || phone;
          email = profileResult.user.email || email;
        }
      } catch {
        // Fallback to auth metadata when backend profile fetch isn't needed
      }

      const nameInput = document.getElementById("customerName");
      const phoneInput = document.getElementById("phone");
      const emailInput = document.getElementById("email");

      if (nameInput && !nameInput.value) nameInput.value = fullName;
      if (phoneInput && !phoneInput.value) phoneInput.value = phone;
      if (emailInput && !emailInput.value) emailInput.value = email;
    } catch (error) {
      console.error("Unable to load customer details:", error);
    }
  }

  loadCustomerDetails();

  reservationForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    bookingMessage.textContent = "Submitting your booking...";
    bookingMessage.style.color = "#D95D32";
    bookingButton.disabled = true;

    try {
      const formData = new FormData(reservationForm);

      const reservation = {
        customer_name: String(formData.get("customerName") || "").trim(),
        phone: String(formData.get("phone") || "").trim(),
        email: String(formData.get("email") || "").trim(),
        reservation_date: String(formData.get("reservationDate") || "").trim(),
        reservation_time: String(formData.get("reservationTime") || "").trim(),
        guests: Number(formData.get("guests")),
        special_request: String(formData.get("specialRequest") || "").trim(),
      };

      if (
        !reservation.reservation_date ||
        reservation.reservation_date < localToday
      ) {
        throw new Error("Please select a valid reservation date.");
      }

      if (!reservation.reservation_time) {
        throw new Error("Please select a reservation time.");
      }

      if (!reservation.customer_name || !reservation.phone) {
        throw new Error("Please enter your name and phone number.");
      }

      const result = await apiRequest("/api/reservations/", {
        method: "POST",
        body: JSON.stringify(reservation),
      });

      if (!result || result.success !== true) {
        throw new Error("Unable to submit reservation.");
      }

      bookingMessage.textContent =
        "Your reservation request was submitted successfully! Await confirmation.";

      bookingMessage.style.color = "green";

      reservationForm.reset();
      dateInput.min = localToday;

      await loadCustomerDetails();
    } catch (error) {
      console.error("Reservation submission error:", error);

      bookingMessage.textContent = "Booking failed: " + error.message;

      bookingMessage.style.color = "red";
    } finally {
      bookingButton.disabled = false;
    }
  });
}
