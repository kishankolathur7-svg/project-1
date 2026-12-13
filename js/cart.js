const CART_KEY = "foodiesCart";
export const MAX_QUANTITY = 20;
export const DELIVERY_FEE = 40;

export function readCart() {
    try {
        const saved = JSON.parse(
            localStorage.getItem(CART_KEY) || "[]"
        );

        if (!Array.isArray(saved)) return [];

        return saved.filter((item) => {
            return (
                item &&
                typeof item.menuItemId === "string" &&
                item.menuItemId.trim() &&
                Number.isInteger(Number(item.quantity)) &&
                Number(item.quantity) > 0 &&
                Number.isFinite(Number(item.price)) &&
                Number(item.price) >= 0
            );
        }).map((item) => ({
            menuItemId: item.menuItemId,
            name: String(item.name || "Food item"),
            price: Number(item.price),
            quantity: Number(item.quantity)
        }));

    } catch (error) {
        console.error("Could not read cart:", error);
        return [];
    }
}

export function saveCart(items) {
    localStorage.setItem(CART_KEY, JSON.stringify(items));
}

export function clearCart() {
    localStorage.removeItem(CART_KEY);
}

export function getOrderItems() {
    const cart = readCart();

    if (!cart.length) {
        throw new Error("Your cart is empty.");
    }

    const seen = new Set();

    return cart.map((item) => {
        if (
            !Number.isInteger(item.quantity) ||
            item.quantity < 1 ||
            item.quantity > MAX_QUANTITY
        ) {
            throw new Error(
                "Each dish must have a quantity between 1 and 20."
            );
        }

        if (seen.has(item.menuItemId)) {
            throw new Error("Remove duplicate items from your cart.");
        }

        seen.add(item.menuItemId);

        return {
            food_id: item.menuItemId,
            quantity: item.quantity
        };
    });
}