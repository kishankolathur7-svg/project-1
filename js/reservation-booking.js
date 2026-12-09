import { supabase } from "./supabase.js";

const reservationForm = document.getElementById("reservationForm");
const bookingMessage = document.getElementById("bookingMessage");
const dateInput = document.getElementById("reservationDate");
const bookingButton = reservationForm?.querySelector('button[type="submit"]');

if (!reservationForm || !bookingMessage || !dateInput || !bookingButton) {
  console.error("Reservation form elements not found.");
} else {
  // Set today's date as the minimum booking date.
  const today = new Date();

  const localToday = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  dateInput.min = localToday;

  // Prefill customer information if the customer is logged in.
  async function loadCustomerDetails() {
    try {
      const {
        data: { user },
        error,
      } = await supabase.auth.getUser();

      if (error) throw error;

      if (!user) return;

      const fullName = user.user_metadata?.full_name || "";
      const phone = user.user_metadata?.phone || "";
      const email = user.email || "";

      const nameInput = document.getElementById("customerName");
      const phoneInput = document.getElementById("phone");
      const emailInput = document.getElementById("email");

      if (nameInput && !nameInput.value) {
        nameInput.value = fullName;
      }

      if (phoneInput && !phoneInput.value) {
        phoneInput.value = phone;
      }

      if (emailInput && !emailInput.value) {
        emailInput.value = email;
      }
    } catch (error) {
      console.error("Unable to load customer details:", error);
    }
  }

  loadCustomerDetails();

  // Handle reservation submission.
  reservationForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    bookingMessage.textContent = "Submitting your booking...";
    bookingMessage.style.color = "#D95D32";
    bookingButton.disabled = true;

    const formData = new FormData(reservationForm);

    const reservation = {
      customer_name: formData.get("customerName").trim(),
      phone: formData.get("phone").trim(),
      email: formData.get("email").trim(),
      reservation_date: formData.get("reservationDate"),
      reservation_time: formData.get("reservationTime"),
      guests: Number(formData.get("guests")),
      special_request: formData.get("specialRequest").trim(),
      status: "Pending",
    };

    if (reservation.reservation_date < localToday) {
      bookingMessage.textContent = "Please select a valid date.";
      bookingMessage.style.color = "red";
      bookingButton.disabled = false;
      return;
    }

    try {
      const { error } = await supabase
        .from("reservations")
        .insert([reservation]);

      if (error) throw error;

      bookingMessage.textContent =
        "Your reservation request was submitted successfully! Await confirmation.";

      bookingMessage.style.color = "green";

      reservationForm.reset();

      dateInput.min = localToday;

      // Restore logged-in customer's details after resetting the form.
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
