import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - SUPABASE CHECKOUT
// ==========================================

const checkoutForm = document.getElementById("checkoutForm");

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

      // Newly added field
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
      menu_item_id: item.menuItemId,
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
      // Save order through Supabase
      const { data, error } = await supabase.rpc("place_foodies_order", {
        p_customer: customer,
        p_items: orderItems,
        p_payment_method: "Cash on Delivery",
      });

      if (error) {
        console.error("Supabase order error:", error);
        throw new Error(error.message);
      }

      if (!data || data.success !== true) {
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
        confirmationOrderId.textContent = data.order_number;
      }

      // Display total amount
      const confirmationTotal = document.getElementById("confirmationTotal");

      if (confirmationTotal) {
        confirmationTotal.textContent = "₹" + Number(data.total).toFixed(2);
      }

      console.log("Order saved successfully:", data);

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
