import { apiRequest } from "./api.js";
import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - BACKEND ORDER CHECKOUT
// ==========================================

const checkoutForm = document.getElementById("checkoutForm");

async function prefillCustomerCheckoutDetails() {
  if (!checkoutForm) return;
  try {
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (!session?.access_token) return;

    const result = await apiRequest("/api/auth/profile");
    const user = result?.user;
    if (!user) return;

    const setIfEmpty = (id, val) => {
      const el = document.getElementById(id);
      if (el && !el.value && val) el.value = val;
    };

    setIfEmpty("customerName", user.full_name || user.name);
    setIfEmpty("customerPhone", user.phone);
    setIfEmpty("customerEmail", user.email);
    setIfEmpty("customerAddress", user.address);
    setIfEmpty("customerCity", user.city);
    setIfEmpty("customerPincode", user.pincode);
  } catch (error) {
    console.warn("Unable to prefill checkout details:", error);
  }
}

prefillCustomerCheckoutDetails();

if (checkoutForm) {
  checkoutForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    if (!checkoutForm.reportValidity()) return;

    // Read cart
    let cart = [];

    try {
      cart = JSON.parse(localStorage.getItem("foodiesCart")) || [];

      if (!Array.isArray(cart)) {
        cart = [];
      }
    } catch (error) {
      alert("Unable to read your cart. Please refresh.");
      return;
    }

    if (cart.length === 0) {
      alert("Your cart is empty.");
      return;
    }

    // Validate cart items
    const invalidItem = cart.find(
      (item) =>
        !item.menuItemId ||
        !Number.isInteger(Number(item.quantity)) ||
        Number(item.quantity) < 1 ||
        Number(item.quantity) > 20,
    );

    if (invalidItem) {
      alert("A cart item is invalid. Please remove it and add it again.");
      return;
    }

    // Collect customer details
    const formData = new FormData(checkoutForm);

    const customer = {
      name: String(formData.get("customerName") || "").trim(),
      phone: String(formData.get("customerPhone") || "").trim(),
      email: String(formData.get("customerEmail") || "").trim(),
      address: String(formData.get("customerAddress") || "").trim(),
      city: String(formData.get("customerCity") || "").trim(),
      pincode: String(formData.get("customerPincode") || "").trim(),
      delivery_instructions: String(
        formData.get("deliveryInstructions") || "",
      ).trim(),
    };

    // Validate payment method
    const payment = String(formData.get("paymentMethod") || "").trim();

    if (payment !== "Cash on Delivery") {
      alert("Currently, only Cash on Delivery is supported.");
      return;
    }

    // Prepare order items
    const orderItems = cart.map((item) => ({
      food_id: item.menuItemId,
      quantity: Number(item.quantity),
    }));

    // Submit button
    const submitButton = checkoutForm.querySelector(
      'button[type="submit"], input[type="submit"]',
    );

    const originalButtonText = submitButton
      ? submitButton.textContent || submitButton.value
      : "";

    if (submitButton) {
      submitButton.disabled = true;

      if (submitButton.tagName === "INPUT") {
        submitButton.value = "Placing order...";
      } else {
        submitButton.textContent = "Placing order...";
      }
    }

    try {
      const data = await apiRequest("/api/orders/", {
        method: "POST",
        body: JSON.stringify({
          customer,
          items: orderItems,
          payment_method: "Cash on Delivery",
          delivery_fee: 40,
        }),
      });

      if (!data || data.success !== true || !data.order) {
        throw new Error("The order could not be confirmed.");
      }

      // Clear cart only after successful order creation
      localStorage.removeItem("foodiesCart");

      // Update navigation cart count
      const cartCount = document.querySelector(".cart-count");

      if (cartCount) {
        cartCount.textContent = "0";
      }

      // Show confirmation
      const checkoutLayout = document.getElementById("checkoutLayout");

      const orderConfirmation = document.getElementById("orderConfirmation");

      if (checkoutLayout) {
        checkoutLayout.hidden = true;
      }

      if (orderConfirmation) {
        orderConfirmation.hidden = false;
      }

      // Display order number
      const confirmationOrderId = document.getElementById(
        "confirmationOrderId",
      );

      if (confirmationOrderId) {
        confirmationOrderId.textContent =
          data.order.order_number || data.order.id;
      }

      // Display total amount
      const confirmationTotal = document.getElementById("confirmationTotal");

      if (confirmationTotal) {
        confirmationTotal.textContent =
          "₹" + Number(data.order.total ?? data.order.total_amount).toFixed(2);
      }

      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    } catch (error) {
      console.error("Checkout failed:", error);

      alert(
        "Order could not be placed.\n\n" +
          error.message +
          "\n\nYour cart has been preserved. Please try again.",
      );
    } finally {
      if (submitButton) {
        submitButton.disabled = false;

        if (submitButton.tagName === "INPUT") {
          submitButton.value = originalButtonText;
        } else {
          submitButton.textContent = originalButtonText;
        }
      }
    }
  });
}
