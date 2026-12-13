const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");

menuToggle?.addEventListener("click", () => {
    navLinks?.classList.toggle("active");
});

const CART_STORAGE_KEY = "foodiesCart";
const MAX_CART_QUANTITY = 20;
const CART_DELIVERY_FEE = 40;

let cart = [];

try {
    const saved = JSON.parse(
        localStorage.getItem(CART_STORAGE_KEY) || "[]"
    );

    if (Array.isArray(saved)) {
        cart = saved.filter((item) =>
            item &&
            typeof item.menuItemId === "string" &&
            Number.isInteger(Number(item.quantity)) &&
            Number(item.quantity) > 0 &&
            Number.isFinite(Number(item.price)) &&
            Number(item.price) >= 0
        ).map((item) => ({
            menuItemId: item.menuItemId,
            name: String(item.name || "Food item"),
            price: Number(item.price),
            quantity: Number(item.quantity)
        }));
    }
} catch {
    cart = [];
}

function money(value) {
    return "₹" + Number(value).toFixed(2);
}

function setText(id, value) {
    const element = document.getElementById(id);

    if (element) element.textContent = value;
}

function makeElement(tag, className, text) {
    const element = document.createElement(tag);

    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;

    return element;
}

function saveCart() {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
}

function updateCartCount() {
    const quantity = cart.reduce(
        (sum, item) => sum + item.quantity, 0
    );

    document.querySelectorAll(".cart-count").forEach((element) => {
        element.textContent = quantity;
    });
}

function addToCart(name, price, menuItemId) {
    price = Number(price);

    if (!menuItemId || !name || !Number.isFinite(price) || price < 0) {
        alert("Dish information is unavailable. Refresh the menu.");
        return;
    }

    const item = cart.find(
        (entry) => entry.menuItemId === menuItemId
    );

    if (item) {
        if (item.quantity >= MAX_CART_QUANTITY) {
            alert("Maximum quantity per dish is 20.");
            return;
        }

        item.quantity += 1;
        item.price = price;
        item.name = name;

    } else {
        cart.push({
            menuItemId,
            name,
            price,
            quantity: 1
        });
    }

    saveCart();
    updateCartCount();
    renderCart();

    alert(`${name} added to your cart.`);
}

window.addToCart = addToCart;

function changeQuantity(index, amount) {
    const item = cart[index];

    if (!item) return;

    const next = item.quantity + amount;

    if (next > MAX_CART_QUANTITY) {
        alert("Maximum quantity per dish is 20.");
        return;
    }

    if (next <= 0) {
        cart.splice(index, 1);
    } else {
        item.quantity = next;
    }

    saveCart();
    updateCartCount();
    renderCart();
    renderCheckout();
}

function createCartRow(item, index) {
    const row = makeElement("div", "cart-item");
    const info = makeElement("div", "cart-item-info");

    const name = makeElement("h3", "", item.name);
    const price = makeElement("p", "", `${money(item.price)} each`);

    const remove = makeElement("button", "remove-btn", "Remove");
    remove.type = "button";

    remove.addEventListener("click", () => {
        cart.splice(index, 1);
        saveCart();
        updateCartCount();
        renderCart();
        renderCheckout();
    });

    info.append(name, price, remove);

    const controls = makeElement("div", "cart-item-controls");

    const minus = makeElement("button", "quantity-btn", "−");
    const plus = makeElement("button", "quantity-btn", "+");

    minus.type = "button";
    plus.type = "button";
    minus.setAttribute("aria-label", `Remove one ${item.name}`);
    plus.setAttribute("aria-label", `Add one ${item.name}`);

    plus.disabled = item.quantity >= MAX_CART_QUANTITY;

    minus.addEventListener("click", () => changeQuantity(index, -1));
    plus.addEventListener("click", () => changeQuantity(index, 1));

    controls.append(
        minus,
        makeElement("span", "quantity-number", item.quantity),
        plus
    );

    const total = makeElement(
        "div",
        "cart-item-total",
        money(item.price * item.quantity)
    );

    row.append(info, controls, total);

    return row;
}

function cartSubtotal() {
    return cart.reduce(
        (sum, item) => sum + item.price * item.quantity, 0
    );
}

function renderCart() {
    const container = document.getElementById("cartItems");

    if (!container) return;

    const checkoutButton = document.getElementById("checkoutBtn");

    container.replaceChildren();

    if (!cart.length) {
        const empty = makeElement("div", "empty-cart");

        const link = makeElement("a", "", "Explore menu");
        link.href = "menu.html";

        empty.append(
            makeElement("h3", "", "Your cart is empty"),
            makeElement("p", "", "Find your next favourite dish."),
            link
        );

        container.appendChild(empty);

        setText("itemCount", "0 items");
        setText("subtotal", "₹0.00");
        setText("deliveryFee", "₹0.00");
        setText("grandTotal", "₹0.00");

        if (checkoutButton) checkoutButton.disabled = true;

        return;
    }

    cart.forEach((item, index) => {
        container.appendChild(createCartRow(item, index));
    });

    const quantity = cart.reduce(
        (sum, item) => sum + item.quantity, 0
    );

    const subtotal = cartSubtotal();

    setText("itemCount", `${quantity} item${quantity === 1 ? "" : "s"}`);
    setText("subtotal", money(subtotal));
    setText("deliveryFee", money(CART_DELIVERY_FEE));
    setText("grandTotal", money(subtotal + CART_DELIVERY_FEE));

    if (checkoutButton) checkoutButton.disabled = false;
}

function renderCheckout() {
    const container = document.getElementById("checkoutItems");

    if (!container) return;

    const layout = document.getElementById("checkoutLayout");
    const empty = document.getElementById("checkoutEmpty");

    if (!cart.length) {
        layout.hidden = true;
        empty.hidden = false;
        return;
    }

    layout.hidden = false;
    empty.hidden = true;

    container.replaceChildren();

    for (const item of cart) {
        const row = makeElement("div", "checkout-product");
        const description = makeElement("div");

        description.append(
            makeElement("div", "checkout-product-name", item.name),
            makeElement(
                "div",
                "checkout-product-quantity",
                `Quantity: ${item.quantity}`
            )
        );

        row.append(
            description,
            makeElement(
                "div",
                "checkout-product-price",
                money(item.price * item.quantity)
            )
        );

        container.appendChild(row);
    }

    const subtotal = cartSubtotal();

    setText("checkoutSubtotal", money(subtotal));
    setText("checkoutDelivery", money(CART_DELIVERY_FEE));
    setText("checkoutTotal", money(subtotal + CART_DELIVERY_FEE));
}

document.addEventListener("click", (event) => {
    const button = event.target.closest(".add-btn");

    if (!button) return;

    addToCart(
        button.dataset.name,
        button.dataset.price,
        button.dataset.menuItemId
    );
});

document.getElementById("checkoutBtn")?.addEventListener("click", () => {
    if (cart.length) {
        window.location.href = "checkout.html";
    }
});

updateCartCount();
renderCart();
renderCheckout();

async function initializeAuthenticationNavigation() {
    const login = document.querySelector(".nav-actions .login-btn");

    if (!login) return;

    try {
        const [{ supabase }, { apiRequest }] = await Promise.all([
            import("./supabase.js"),
            import("./api.js")
        ]);

        const { data, error } = await supabase.auth.getSession();

        if (error) throw error;

        if (!data.session) {
            login.textContent = "Login";
            login.href = "/templates/login.html";
            return;
        }

        const { user } = await apiRequest("/api/auth/profile");

        if (user?.role === "admin") {
            login.textContent = "Admin panel";
            login.href = "/admin/dashboard.html";
        } else {
            login.textContent = "My account";
            login.href = "/templates/customer-dashboard.html";
        }

        if (document.getElementById("navLogoutBtn")) return;

        const logout = makeElement("button", "cart-link", "Logout");

        logout.id = "navLogoutBtn";
        logout.type = "button";
        logout.style.cursor = "pointer";

        logout.addEventListener("click", async () => {
            logout.disabled = true;

            try {
                const { error } = await supabase.auth.signOut();

                if (error) throw error;

                window.location.assign("/templates/index.html");

            } catch (error) {
                alert(error.message || "Unable to log out.");
                logout.disabled = false;
            }
        });

        login.parentElement.appendChild(logout);

    } catch (error) {
        console.warn("Navbar authentication:", error.message);
    }
}

initializeAuthenticationNavigation();