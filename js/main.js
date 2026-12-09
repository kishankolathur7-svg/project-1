// ==========================================
// FOODIE'S - MAIN JAVASCRIPT
// ==========================================

// 1. MOBILE NAVIGATION

const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");

if (menuToggle && navLinks) {
  menuToggle.addEventListener("click", () => {
    navLinks.classList.toggle("active");
  });
}

// 2. LOAD CART DATA

let cart = [];

try {
  cart = JSON.parse(localStorage.getItem("foodiesCart")) || [];

  if (!Array.isArray(cart)) {
    cart = [];
  }
} catch (error) {
  cart = [];
}

// 3. SAVE CART

function saveCart() {
  localStorage.setItem("foodiesCart", JSON.stringify(cart));
}

// 4. UPDATE NAVIGATION CART COUNT

function updateCartCount() {
  const cartCount = document.querySelector(".cart-count");

  if (cartCount) {
    const totalItems = cart.reduce(
      (total, item) => total + Number(item.quantity || 0),
      0,
    );

    cartCount.textContent = totalItems;
  }
}

// ADD FOOD TO CART
function addToCart(name, price, menuItemId) {
  if (!menuItemId) {
    alert("This dish is missing its database ID. Please refresh the page.");
    return;
  }

  const existingItem = cart.find((item) => item.menuItemId === menuItemId);

  if (existingItem) {
    existingItem.quantity += 1;
  } else {
    cart.push({
      menuItemId: menuItemId,
      name: name,
      price: Number(price),
      quantity: 1,
    });
  }

  saveCart();
  updateCartCount();

  alert(name + " added to your cart!");
}

// Make this function accessible to menu.js
window.addToCart = addToCart;

/// CONNECT ADD BUTTONS — supports dynamically loaded Supabase items
document.addEventListener("click", function (event) {
  const button = event.target.closest(".add-btn");

  if (!button) return;

  const name = button.dataset.name;
  const price = button.dataset.price;
  const menuItemId = button.dataset.menuItemId;

  if (
    !name ||
    price === undefined ||
    price === "" ||
    !Number.isFinite(Number(price)) ||
    !menuItemId
  ) {
    alert("Food item details are missing. Please refresh the page.");
    return;
  }

  addToCart(name, price, menuItemId);
});

// 7. DISPLAY CART ITEMS

function renderCart() {
  const cartContainer = document.getElementById("cartItems");

  // Only run on the cart page
  if (!cartContainer) return;

  const itemCount = document.getElementById("itemCount");
  const subtotalElement = document.getElementById("subtotal");
  const deliveryElement = document.getElementById("deliveryFee");
  const totalElement = document.getElementById("grandTotal");
  const checkoutButton = document.getElementById("checkoutBtn");

  if (cart.length === 0) {
    cartContainer.innerHTML = `
            <div class="empty-cart">
                <h3>Your cart is empty!</h3>
                <p>Looks like you haven't added any delicious food yet.</p>
                <a href="menu.html">Explore Menu</a>
            </div>
        `;

    itemCount.textContent = "0 items";
    subtotalElement.textContent = "₹0";
    deliveryElement.textContent = "₹0";
    totalElement.textContent = "₹0";
    checkoutButton.disabled = true;

    return;
  }

  checkoutButton.disabled = false;

  let subtotal = 0;
  let totalQuantity = 0;

  cartContainer.innerHTML = "";

  cart.forEach((item, index) => {
    const price = Number(item.price);
    const quantity = Number(item.quantity);

    subtotal += price * quantity;
    totalQuantity += quantity;

    const itemElement = document.createElement("div");

    itemElement.className = "cart-item";

    itemElement.innerHTML = `
            <div class="cart-item-info">
                <h3>${item.name}</h3>
                <p>₹${price.toFixed(2)} each</p>

                <button class="remove-btn" data-index="${index}">
                    Remove
                </button>
            </div>

            <div class="cart-item-controls">

                <button class="quantity-btn"
                    data-action="decrease"
                    data-index="${index}">
                    −
                </button>

                <span class="quantity-number">
                    ${quantity}
                </span>

                <button class="quantity-btn"
                    data-action="increase"
                    data-index="${index}">
                    +
                </button>

            </div>

            <div class="cart-item-total">
                ₹${(price * quantity).toFixed(2)}
            </div>
        `;

    cartContainer.appendChild(itemElement);
  });

  // Delivery charge: sample fixed amount
  const deliveryFee = 40;

  const grandTotal = subtotal + deliveryFee;

  itemCount.textContent =
    totalQuantity + (totalQuantity === 1 ? " item" : " items");

  subtotalElement.textContent = "₹" + subtotal.toFixed(2);
  deliveryElement.textContent = "₹" + deliveryFee.toFixed(2);
  totalElement.textContent = "₹" + grandTotal.toFixed(2);
}

// 8. HANDLE QUANTITY AND REMOVE BUTTONS

document.addEventListener("click", (event) => {
  const quantityButton = event.target.closest(".quantity-btn");
  const removeButton = event.target.closest(".remove-btn");

  if (quantityButton) {
    const index = Number(quantityButton.dataset.index);
    const action = quantityButton.dataset.action;

    if (!Number.isInteger(index) || !cart[index]) return;

    if (action === "increase") {
      cart[index].quantity += 1;
    }

    if (action === "decrease") {
      cart[index].quantity -= 1;
    }

    if (cart[index].quantity <= 0) {
      cart.splice(index, 1);
    }

    saveCart();
    updateCartCount();
    renderCart();
  }

  if (removeButton) {
    const index = Number(removeButton.dataset.index);

    if (!Number.isInteger(index) || !cart[index]) return;

    cart.splice(index, 1);

    saveCart();
    updateCartCount();
    renderCart();
  }
});

// 9. CHECKOUT BUTTON

const checkoutButton = document.getElementById("checkoutBtn");

if (checkoutButton) {
  checkoutButton.addEventListener("click", () => {
    if (cart.length > 0) {
      window.location.href = "checkout.html";
    }
  });
}

// 10. INITIALIZE PAGE

updateCartCount();
renderCart();

// ==========================================
// FOODIE'S - CHECKOUT FUNCTIONALITY
// ==========================================

function renderCheckout() {
  const checkoutItems = document.getElementById("checkoutItems");

  // Only execute on checkout page
  if (!checkoutItems) return;

  const checkoutLayout = document.getElementById("checkoutLayout");
  const checkoutEmpty = document.getElementById("checkoutEmpty");

  if (cart.length === 0) {
    checkoutLayout.hidden = true;
    checkoutEmpty.hidden = false;
    return;
  }

  checkoutLayout.hidden = false;
  checkoutEmpty.hidden = true;

  let subtotal = 0;

  checkoutItems.innerHTML = "";

  cart.forEach((item) => {
    const price = Number(item.price);
    const quantity = Number(item.quantity);

    subtotal += price * quantity;

    const product = document.createElement("div");
    product.className = "checkout-product";

    const info = document.createElement("div");

    const name = document.createElement("div");
    name.className = "checkout-product-name";
    name.textContent = item.name;

    const quantityText = document.createElement("div");
    quantityText.className = "checkout-product-quantity";
    quantityText.textContent = "Quantity: " + quantity;

    info.append(name, quantityText);

    const amount = document.createElement("div");
    amount.className = "checkout-product-price";
    amount.textContent = "₹" + (price * quantity).toFixed(2);

    product.append(info, amount);
    checkoutItems.appendChild(product);
  });

  const deliveryFee = 40;
  const grandTotal = subtotal + deliveryFee;

  document.getElementById("checkoutSubtotal").textContent =
    "₹" + subtotal.toFixed(2);

  document.getElementById("checkoutDelivery").textContent =
    "₹" + deliveryFee.toFixed(2);

  document.getElementById("checkoutTotal").textContent =
    "₹" + grandTotal.toFixed(2);
}

// Initialize checkout page
renderCheckout();
