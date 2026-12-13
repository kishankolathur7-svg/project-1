(() => {
    "use strict";

    const CART_STORAGE_KEY = "foodiesCart";
    const MAX_CART_QUANTITY = 20;
    const CART_DELIVERY_FEE = 40;

    let cart = readCart();
    let toastTimer;

    // ======================================
    // GENERAL UTILITIES
    // ======================================

    function createElement(tag, className, text) {
        const element = document.createElement(tag);

        if (className) {
            element.className = className;
        }

        if (text !== undefined) {
            element.textContent = text;
        }

        return element;
    }

    function money(value) {
        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR"
        }).format(Number(value));
    }

    function setText(id, value) {
        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    }

    // ======================================
    // TOAST NOTIFICATIONS
    // ======================================

    function showToast(message, type = "success") {
        let toast = document.getElementById(
            "foodiesToast"
        );

        if (!toast) {
            toast = document.createElement("div");

            toast.id = "foodiesToast";
            toast.setAttribute("role", "status");
            toast.setAttribute("aria-live", "polite");

            document.body.appendChild(toast);
        }

        window.clearTimeout(toastTimer);

        toast.className =
            `foodies-toast ${type}`;

        toast.textContent = message;

        window.requestAnimationFrame(() => {
            toast.classList.add("visible");
        });

        toastTimer = window.setTimeout(() => {
            toast.classList.remove("visible");
        }, 3000);
    }

    window.showToast = showToast;

    // ======================================
    // MOBILE NAVIGATION
    // ======================================

    function initializeNavigation() {
        const navbar = document.querySelector(".navbar");

        const links = document.querySelector(
            ".navbar .nav-links"
        );

        if (!navbar || !links) return;

        let toggle = document.getElementById(
            "menuToggle"
        );

        // Adds a mobile button on older cart
        // and checkout templates if missing.
        if (!toggle) {
            toggle = createElement(
                "button",
                "menu-toggle",
                "☰"
            );

            toggle.id = "menuToggle";
            toggle.type = "button";

            navbar.appendChild(toggle);
        }

        if (!links.id) {
            links.id = "navLinks";
        }

        toggle.setAttribute(
            "aria-controls",
            links.id
        );

        function setMenu(open) {
            links.classList.toggle("show", open);

            toggle.setAttribute(
                "aria-expanded",
                String(open)
            );

            toggle.setAttribute(
                "aria-label",
                open
                    ? "Close navigation menu"
                    : "Open navigation menu"
            );

            toggle.textContent = open ? "×" : "☰";
        }

        setMenu(false);

        toggle.addEventListener("click", () => {
            setMenu(!links.classList.contains("show"));
        });

        links.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                setMenu(false);
            });
        });

        document.addEventListener("click", (event) => {
            if (!navbar.contains(event.target)) {
                setMenu(false);
            }
        });

        document.addEventListener("keydown", (event) => {
            if (
                event.key === "Escape" &&
                links.classList.contains("show")
            ) {
                setMenu(false);
                toggle.focus();
            }
        });

        window.addEventListener("resize", () => {
            if (window.innerWidth > 900) {
                setMenu(false);
            }
        });
    }

    // ======================================
    // CART STORAGE
    // ======================================

    function readCart() {
        try {
            const stored = JSON.parse(
                localStorage.getItem(
                    CART_STORAGE_KEY
                ) || "[]"
            );

            if (!Array.isArray(stored)) {
                return [];
            }

            const items = new Map();

            for (const item of stored) {
                if (!item) continue;

                const id = String(
                    item.menuItemId ?? ""
                ).trim();

                const quantity = Number(item.quantity);
                const price = Number(item.price);

                if (
                    !id ||
                    !Number.isInteger(quantity) ||
                    quantity < 1 ||
                    !Number.isFinite(price) ||
                    price < 0
                ) {
                    continue;
                }

                const previous = items.get(id);

                items.set(id, {
                    menuItemId: id,
                    name: String(
                        item.name || "Food item"
                    ),
                    price,
                    quantity: Math.min(
                        MAX_CART_QUANTITY,
                        quantity +
                        (previous?.quantity || 0)
                    )
                });
            }

            return [...items.values()];

        } catch (error) {
            console.error("Cart storage error:", error);
            return [];
        }
    }

    function commitCart(nextCart) {
        try {
            localStorage.setItem(
                CART_STORAGE_KEY,
                JSON.stringify(nextCart)
            );

            cart = nextCart;

            refreshCartUI();

            return true;

        } catch (error) {
            console.error("Unable to save cart:", error);

            showToast(
                "Could not save your cart. Check browser storage.",
                "error"
            );

            return false;
        }
    }

    function cartQuantity() {
        return cart.reduce(
            (sum, item) => sum + item.quantity,
            0
        );
    }

    function cartSubtotal() {
        const paise = cart.reduce(
            (sum, item) =>
                sum +
                Math.round(item.price * 100) *
                item.quantity,
            0
        );

        return paise / 100;
    }

    function updateCartCount() {
        const total = cartQuantity();

        document.querySelectorAll(
            ".cart-count"
        ).forEach((element) => {
            element.textContent = String(total);
        });
    }

    // ======================================
    // ADD TO CART
    // ======================================

    function addToCart(name, price, menuItemId) {
        const id = String(
            menuItemId ?? ""
        ).trim();

        const numericPrice = Number(price);

        if (
            !id ||
            !name ||
            price === null ||
            price === undefined ||
            String(price).trim() === "" ||
            !Number.isFinite(numericPrice) ||
            numericPrice < 0
        ) {
            showToast(
                "Dish information is unavailable.",
                "error"
            );

            return;
        }

        const nextCart = cart.map(
            (item) => ({ ...item })
        );

        const item = nextCart.find(
            (entry) => entry.menuItemId === id
        );

        if (item) {
            if (item.quantity >= MAX_CART_QUANTITY) {
                showToast(
                    "Maximum quantity per dish is 20.",
                    "error"
                );

                return;
            }

            item.quantity += 1;
            item.price = numericPrice;
            item.name = String(name);

        } else {
            nextCart.push({
                menuItemId: id,
                name: String(name),
                price: numericPrice,
                quantity: 1
            });
        }

        if (commitCart(nextCart)) {
            showToast(
                `${name} added to your cart.`
            );
        }
    }

    window.addToCart = addToCart;

    // ======================================
    // QUANTITY MANAGEMENT
    // ======================================

    function changeQuantity(index, amount) {
        const nextCart = cart.map(
            (item) => ({ ...item })
        );

        const item = nextCart[index];

        if (!item) return;

        const quantity = item.quantity + amount;

        if (quantity > MAX_CART_QUANTITY) {
            showToast(
                "Maximum quantity per dish is 20.",
                "error"
            );

            return;
        }

        if (quantity <= 0) {
            nextCart.splice(index, 1);
        } else {
            item.quantity = quantity;
        }

        commitCart(nextCart);
    }

    function removeItem(index) {
        const item = cart[index];

        if (!item) return;

        const nextCart = cart.filter(
            (_, position) => position !== index
        );

        if (commitCart(nextCart)) {
            showToast(
                `${item.name} removed from cart.`
            );
        }
    }

    // ======================================
    // CART ROW
    // ======================================

    function createCartRow(item, index) {
        const row = createElement(
            "div",
            "cart-item"
        );

        const info = createElement(
            "div",
            "cart-item-info"
        );

        const name = createElement(
            "h3",
            "",
            item.name
        );

        const price = createElement(
            "p",
            "",
            `${money(item.price)} each`
        );

        const remove = createElement(
            "button",
            "remove-btn",
            "Remove"
        );

        remove.type = "button";

        remove.addEventListener("click", () => {
            removeItem(index);
        });

        info.append(name, price, remove);

        const controls = createElement(
            "div",
            "cart-item-controls"
        );

        const minus = createElement(
            "button",
            "quantity-btn",
            "−"
        );

        const plus = createElement(
            "button",
            "quantity-btn",
            "+"
        );

        minus.type = "button";
        plus.type = "button";

        minus.setAttribute(
            "aria-label",
            `Remove one ${item.name}`
        );

        plus.setAttribute(
            "aria-label",
            `Add one ${item.name}`
        );

        plus.disabled =
            item.quantity >= MAX_CART_QUANTITY;

        minus.addEventListener("click", () => {
            changeQuantity(index, -1);
        });

        plus.addEventListener("click", () => {
            changeQuantity(index, 1);
        });

        const quantity = createElement(
            "span",
            "quantity-number",
            item.quantity
        );

        controls.append(
            minus,
            quantity,
            plus
        );

        const total = createElement(
            "div",
            "cart-item-total",
            money(item.price * item.quantity)
        );

        row.append(info, controls, total);

        return row;
    }

    // ======================================
    // CART PAGE
    // ======================================

    function renderCart() {
        const container = document.getElementById(
            "cartItems"
        );

        if (!container) return;

        const checkoutButton =
            document.getElementById("checkoutBtn");

        container.replaceChildren();

        if (!cart.length) {
            const empty = createElement(
                "div",
                "empty-cart"
            );

            const link = createElement(
                "a",
                "primary-btn",
                "Explore Menu"
            );

            link.href = "menu.html";

            empty.append(
                createElement(
                    "h3",
                    "",
                    "Your cart is empty"
                ),

                createElement(
                    "p",
                    "",
                    "Find your next favourite dish."
                ),

                link
            );

            container.appendChild(empty);

        } else {
            cart.forEach((item, index) => {
                container.appendChild(
                    createCartRow(item, index)
                );
            });
        }

        const quantity = cartQuantity();
        const subtotal = cartSubtotal();

        const deliveryFee =
            cart.length ? CART_DELIVERY_FEE : 0;

        setText(
            "itemCount",
            `${quantity} ${
                quantity === 1 ? "item" : "items"
            }`
        );

        setText("subtotal", money(subtotal));

        setText(
            "deliveryFee",
            money(deliveryFee)
        );

        setText(
            "grandTotal",
            money(subtotal + deliveryFee)
        );

        if (checkoutButton) {
            checkoutButton.disabled = !cart.length;
        }
    }

    // ======================================
    // CHECKOUT SUMMARY
    // ======================================

    function renderCheckout() {
        const container = document.getElementById(
            "checkoutItems"
        );

        if (!container) return;

        const layout = document.getElementById(
            "checkoutLayout"
        );

        const empty = document.getElementById(
            "checkoutEmpty"
        );

        const confirmation = document.getElementById(
            "orderConfirmation"
        );

        if (confirmation && !confirmation.hidden) {
            return;
        }

        if (layout) {
            layout.hidden = cart.length === 0;
        }

        if (empty) {
            empty.hidden = cart.length !== 0;
        }

        container.replaceChildren();

        if (!cart.length) return;

        for (const item of cart) {
            const row = createElement(
                "div",
                "checkout-product"
            );

            const description =
                document.createElement("div");

            description.append(
                createElement(
                    "div",
                    "checkout-product-name",
                    item.name
                ),

                createElement(
                    "div",
                    "checkout-product-quantity",
                    `Quantity: ${item.quantity}`
                )
            );

            const total = createElement(
                "div",
                "checkout-product-price",
                money(item.price * item.quantity)
            );

            row.append(description, total);

            container.appendChild(row);
        }

        const subtotal = cartSubtotal();

        setText(
            "checkoutSubtotal",
            money(subtotal)
        );

        setText(
            "checkoutDelivery",
            money(CART_DELIVERY_FEE)
        );

        setText(
            "checkoutTotal",
            money(subtotal + CART_DELIVERY_FEE)
        );
    }

    function refreshCartUI() {
        updateCartCount();
        renderCart();
        renderCheckout();
    }

    // ======================================
    // AUTHENTICATION NAVIGATION
    // ======================================

    async function initializeAuthenticationNavigation() {
        const login = document.querySelector(
            ".nav-actions .login-btn"
        );

        if (!login) return;

        try {
            const [
                { supabase },
                { apiRequest }
            ] = await Promise.all([
                import("./supabase.js"),
                import("./api.js")
            ]);

            const { data, error } =
                await supabase.auth.getSession();

            if (error) throw error;

            if (!data.session) {
                login.textContent = "Login";
                login.href = "/templates/login.html";
                return;
            }

            const { user } = await apiRequest(
                "/api/auth/profile"
            );

            if (user?.role === "admin") {
                login.textContent = "Admin panel";
                login.href = "/admin/dashboard.html";

            } else {
                login.textContent = "My account";

                login.href =
                    "/templates/customer-dashboard.html";
            }

            if (
                document.getElementById("navLogoutBtn")
            ) {
                return;
            }

            const logout = createElement(
                "button",
                "cart-link",
                "Logout"
            );

            logout.id = "navLogoutBtn";
            logout.type = "button";

            logout.addEventListener("click", async () => {
                logout.disabled = true;

                try {
                    const { error } =
                        await supabase.auth.signOut();

                    if (error) throw error;

                    window.location.assign(
                        "/templates/index.html"
                    );

                } catch (error) {
                    showToast(
                        "Unable to log out. Please try again.",
                        "error"
                    );

                    logout.disabled = false;
                }
            });

            login.parentElement.appendChild(logout);

        } catch (error) {
            console.warn(
                "Authentication navigation:",
                error.message
            );
        }
    }

    // ======================================
    // EVENT LISTENERS
    // ======================================

    function initializeApplication() {
        initializeNavigation();

        document.addEventListener("click", (event) => {
            const button =
                event.target.closest(".add-btn");

            if (!button || button.disabled) return;

            addToCart(
                button.dataset.name,
                button.dataset.price,
                button.dataset.menuItemId
            );
        });

        document.getElementById(
            "checkoutBtn"
        )?.addEventListener("click", () => {
            if (cart.length) {
                window.location.href = "checkout.html";
            }
        });

        window.addEventListener("storage", (event) => {
            if (
                event.key === CART_STORAGE_KEY ||
                event.key === null
            ) {
                cart = readCart();
                refreshCartUI();
            }
        });

        window.addEventListener("pageshow", (event) => {
            if (event.persisted) {
                cart = readCart();
                refreshCartUI();
            }
        });

        refreshCartUI();

        initializeAuthenticationNavigation();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeApplication,
            { once: true }
        );
    } else {
        initializeApplication();
    }

})();