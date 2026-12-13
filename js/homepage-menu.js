import { apiRequest } from "./api.js";
import { createFoodCard } from "./menu.js";

const featuredGrid = document.getElementById("featuredFoodGrid");

let loading = false;

function showSkeletons() {
    featuredGrid.replaceChildren();
    featuredGrid.setAttribute("aria-busy", "true");

    for (let i = 0; i < 3; i++) {
        const skeleton = document.createElement("div");

        skeleton.className = "food-skeleton";
        skeleton.setAttribute("aria-hidden", "true");

        featuredGrid.appendChild(skeleton);
    }
}

function showMessage(message, retry = false) {
    const wrapper = document.createElement("div");
    wrapper.className = "menu-state";

    const text = document.createElement("p");
    text.textContent = message;

    wrapper.appendChild(text);

    if (retry) {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "primary-btn";
        button.textContent = "Try Again";

        button.addEventListener("click", loadFeaturedMenu);

        wrapper.appendChild(button);
    }

    featuredGrid.replaceChildren(wrapper);
}

function isValidDish(dish) {
    return (
        dish &&
        dish.id !== null &&
        dish.id !== undefined &&
        String(dish.id).trim() !== "" &&
        typeof dish.name === "string" &&
        dish.name.trim() !== "" &&
        dish.price !== null &&
        dish.price !== undefined &&
        String(dish.price).trim() !== "" &&
        Number.isFinite(Number(dish.price)) &&
        Number(dish.price) >= 0 &&
        dish.available !== false &&
        dish.is_available !== false
    );
}

async function loadFeaturedMenu() {
    if (!featuredGrid || loading) return;

    loading = true;

    showSkeletons();

    try {
        const response = await apiRequest("/api/menu/", {
            auth: false
        });

        if (!Array.isArray(response?.foods)) {
            throw new Error("Invalid menu response.");
        }

        const dishes = response.foods
            .filter(isValidDish)
            .slice(0, 6);

        if (!dishes.length) {
            showMessage(
                "No dishes are available right now."
            );

            return;
        }

        featuredGrid.replaceChildren(
            ...dishes.map(createFoodCard)
        );

    } catch (error) {
        console.error("Featured menu error:", error);

        showMessage(
            "Unable to load dishes. Please try again.",
            true
        );

    } finally {
        loading = false;

        featuredGrid.setAttribute("aria-busy", "false");
    }
}

loadFeaturedMenu(); 