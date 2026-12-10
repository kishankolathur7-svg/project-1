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
      console.log("Reservation login user ID:", user?.id);
      console.log(
        "Expected customer user ID:",
        "ef649cd9-912d-4a14-911d-98f66004b57d",
      );
      if (error) throw error;
      if (!user) return;

      const fullName = user.user_metadata?.full_name || "";
      const phone = user.user_metadata?.phone || "";
      const email = user.email || "";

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
        reservation_date: formData.get("reservationDate"),
        reservation_time: formData.get("reservationTime"),
        guests: Number(formData.get("guests")),
        special_request: String(formData.get("specialRequest") || "").trim(),
        status: "Pending",
        customer_id: null,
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

      // Identify the currently logged-in customer.
      const {
        data: { user },
        error: authError,
      } = await supabase.auth.getUser();

      if (authError) throw authError;

      // Find the customer's database record.
      if (user) {
        const { data: customer, error: customerError } = await supabase
          .from("customers")
          .select("id")
          .eq("user_id", user.id)
          .single();

        if (customerError) {
          throw new Error(
            "Customer profile not found. Please contact support.",
          );
        }

        reservation.customer_id = customer.id;
        reservation.email = user.email || reservation.email;
      }

      // Insert reservation with the matching customer ID.
      const { error: insertError } = await supabase
        .from("reservations")
        .insert([reservation]);

      if (insertError) throw insertError;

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
