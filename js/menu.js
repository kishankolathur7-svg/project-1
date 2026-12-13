import { apiRequest } from "./api.js";

const grid = document.getElementById("customerMenuGrid");
const search = document.getElementById("customerMenuSearch");
const filter = document.getElementById("customerCategoryFilter");
const sort = document.getElementById("menuSort");
const empty = document.getElementById("customerMenuEmpty");
const count = document.getElementById("menuResultCount");
const clearButton = document.getElementById("clearMenuFilters");

let foods = [];
let loaded = false;
let loading = false;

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

function formatPrice(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    }).format(Number(value));
}

function normalize(value) {
    return String(value || "")
        .trim()
        .toLowerCase()
        .replace(/[-_\s]+/g, " ");
}

function isValidFood(food) {
    return (
        food &&
        food.id !== null &&
        food.id !== undefined &&
        String(food.id).trim() !== "" &&
        typeof food.name === "string" &&
        food.name.trim() !== "" &&
        food.price !== null &&
        food.price !== undefined &&
        String(food.price).trim() !== "" &&
        Number.isFinite(Number(food.price)) &&
        Number(food.price) >= 0
    );
}

function createPlaceholder() {
    const placeholder = createElement(
        "div",
        "customer-food-placeholder",
        "🍽️"
    );

    placeholder.setAttribute("aria-hidden", "true");

    return placeholder;
}

export function createFoodCard(food) {
    const card = createElement(
        "article",
        "customer-food-card"
    );

    if (food.image_url) {
        const image = createElement(
            "img",
            "customer-food-image"
        );

        image.alt = food.name;
        image.loading = "lazy";

        image.addEventListener("error", () => {
            image.replaceWith(createPlaceholder());
        }, { once: true });

        image.src = food.image_url;

        card.appendChild(image);
    } else {
        card.appendChild(createPlaceholder());
    }

    const info = createElement(
        "div",
        "customer-food-info"
    );

    const category = createElement(
        "span",
        "customer-food-category",
        food.category || "Special"
    );

    const heading = document.createElement("h3");

    const details = createElement(
        "a",
        "",
        food.name
    );

    details.href =
        `food-details.html?id=${encodeURIComponent(food.id)}`;

    heading.appendChild(details);

    const description = createElement(
        "p",
        "customer-food-description",
        food.description || "Explore this dish from our menu."
    );

    const bottom = createElement(
        "div",
        "customer-food-bottom"
    );

    const price = createElement(
        "strong",
        "customer-food-price",
        formatPrice(food.price)
    );

    const available =
        food.available !== false &&
        food.is_available !== false;

    const button = createElement(
        "button",
        "customer-add-btn add-btn",
        available ? "+ Add" : "Unavailable"
    );

    button.type = "button";
    button.disabled = !available;

    button.dataset.menuItemId = String(food.id);
    button.dataset.name = food.name;
    button.dataset.price = String(food.price);

    button.setAttribute(
        "aria-label",
        available
            ? `Add ${food.name} to cart`
            : `${food.name} is unavailable`
    );

    bottom.append(price, button);

    info.append(
        category,
        heading,
        description,
        bottom
    );

    card.appendChild(info);

    return card;
}

function showLoading() {
    grid.replaceChildren();

    grid.setAttribute("aria-busy", "true");

    if (empty) {
        empty.hidden = true;
    }

    for (let i = 0; i < 6; i++) {
        const skeleton = createElement(
            "div",
            "food-skeleton"
        );

        skeleton.setAttribute("aria-hidden", "true");

        grid.appendChild(skeleton);
    }

    if (count) {
        count.textContent = "Loading menu...";
    }
}

function showError() {
    grid.replaceChildren();

    const wrapper = createElement("div", "menu-state");

    const heading = createElement(
        "h3",
        "",
        "Unable to load the menu"
    );

    const message = createElement(
        "p",
        "",
        "Please check your connection and try again."
    );

    const retry = createElement(
        "button",
        "primary-btn",
        "Try Again"
    );

    retry.type = "button";
    retry.addEventListener("click", loadMenu);

    wrapper.append(heading, message, retry);

    grid.appendChild(wrapper);

    if (count) {
        count.textContent = "Menu unavailable";
    }

    if (empty) {
        empty.hidden = true;
    }
}

function populateCategories() {
    if (!filter) return;

    const categories = [
        ...new Set(
            foods
                .map((food) =>
                    String(food.category || "").trim()
                )
                .filter(Boolean)
        )
    ].sort((a, b) => a.localeCompare(b));

    filter.replaceChildren(
        new Option("All categories", "all"),
        ...categories.map(
            (category) => new Option(category, category)
        )
    );

    const requested = new URLSearchParams(
        window.location.search
    ).get("category");

    if (!requested) return;

    const match = categories.find(
        (category) =>
            normalize(category) === normalize(requested)
    );

    if (match) {
        filter.value = match;
    }
}

function renderMenu() {
    if (!grid || !loaded) return;

    const keyword = normalize(search?.value);

    const selectedCategory = filter?.value || "all";

    const selectedSort = sort?.value || "default";

    const results = foods.filter((food) => {
        const searchable = normalize([
            food.name,
            food.description,
            food.category
        ].join(" "));

        const matchesSearch =
            searchable.includes(keyword);

        const matchesCategory =
            selectedCategory === "all" ||
            normalize(food.category) ===
            normalize(selectedCategory);

        return matchesSearch && matchesCategory;
    });

    switch (selectedSort) {
        case "price-low":
            results.sort(
                (a, b) => Number(a.price) - Number(b.price)
            );
            break;

        case "price-high":
            results.sort(
                (a, b) => Number(b.price) - Number(a.price)
            );
            break;

        case "name":
            results.sort(
                (a, b) => a.name.localeCompare(b.name)
            );
            break;
    }

    grid.replaceChildren(
        ...results.map(createFoodCard)
    );

    if (count) {
        count.textContent =
            `${results.length} ${
                results.length === 1 ? "dish" : "dishes"
            }`;
    }

    if (empty) {
        empty.hidden = results.length !== 0;
    }
}

async function loadMenu() {
    if (!grid || loading) return;

    loading = true;
    loaded = false;

    showLoading();

    try {
        const response = await apiRequest(
            "/api/menu/",
            {
                auth: false
            }
        );

        if (!Array.isArray(response?.foods)) {
            throw new Error("Invalid menu response.");
        }

        foods = response.foods.filter(isValidFood);

        loaded = true;

        populateCategories();
        renderMenu();

    } catch (error) {
        console.error("Menu loading error:", error);
        showError();

    } finally {
        loading = false;

        grid.setAttribute("aria-busy", "false");
    }
}

function clearFilters() {
    if (search) search.value = "";

    if (filter) filter.value = "all";

    if (sort) sort.value = "default";

    const url = new URL(window.location.href);

    url.searchParams.delete("category");

    window.history.replaceState(
        null,
        "",
        url.toString()
    );

    renderMenu();
}

if (grid) {
    search?.addEventListener("input", renderMenu);

    filter?.addEventListener("change", renderMenu);

    sort?.addEventListener("change", renderMenu);

    clearButton?.addEventListener(
        "click",
        clearFilters
    );

    loadMenu();
}