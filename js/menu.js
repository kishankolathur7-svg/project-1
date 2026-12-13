import { apiRequest } from "./api.js";

const grid = document.getElementById("customerMenuGrid");
const search = document.getElementById("customerMenuSearch");
const filter = document.getElementById("customerCategoryFilter");
const empty = document.getElementById("customerMenuEmpty");
const count = document.getElementById("menuResultCount");

let foods = [];

function createElement(tag, className, text) {
    const element = document.createElement(tag);

    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;

    return element;
}

function createFoodCard(food) {
    const card = createElement("article", "customer-food-card");

    const placeholder = () =>
        createElement("div", "customer-food-placeholder", "🍽️");

    if (food.image_url) {
        const image = createElement("img", "customer-food-image");

        image.src = food.image_url;
        image.alt = food.name;
        image.loading = "lazy";

        image.addEventListener("error", () => {
            image.replaceWith(placeholder());
        }, { once: true });

        card.appendChild(image);
    } else {
        card.appendChild(placeholder());
    }

    const info = createElement("div", "customer-food-info");

    const details = createElement("a", "", food.name);

    details.href =
        `food-details.html?id=${encodeURIComponent(food.id)}`;

    const heading = document.createElement("h3");
    heading.appendChild(details);

    const bottom = createElement("div", "customer-food-bottom");

    const price = createElement(
        "strong",
        "customer-food-price",
        "₹" + Number(food.price).toFixed(2)
    );

    const button = createElement(
        "button",
        "customer-add-btn add-btn",
        "+ Add"
    );

    button.type = "button";
    button.dataset.menuItemId = food.id;
    button.dataset.name = food.name;
    button.dataset.price = food.price;

    bottom.append(price, button);

    info.append(
        createElement(
            "span",
            "customer-food-category",
            food.category || "Special"
        ),
        heading,
        createElement(
            "p",
            "customer-food-description",
            food.description || "Freshly prepared."
        ),
        bottom
    );

    card.appendChild(info);

    return card;
}

function populateCategories() {
    if (!filter) return;

    const categories = [...new Set(
        foods.map((food) => food.category).filter(Boolean)
    )].sort((a, b) => a.localeCompare(b));

    filter.replaceChildren(
        new Option("All categories", "all"),
        ...categories.map((category) => new Option(category, category))
    );

    const requested =
        new URLSearchParams(location.search).get("category");

    if (requested) {
        const normalized = requested
            .replaceAll("-", " ")
            .toLowerCase();

        const match = categories.find(
            (category) => category.toLowerCase() === normalized
        );

        if (match) filter.value = match;
    }
}

function renderMenu() {
    const keyword = search?.value.trim().toLowerCase() || "";
    const category = filter?.value || "all";

    const results = foods.filter((food) => {
        const searchable = [
            food.name,
            food.description,
            food.category
        ].join(" ").toLowerCase();

        return searchable.includes(keyword) && (
            category === "all" ||
            food.category === category
        );
    });

    grid.replaceChildren(
        ...results.map(createFoodCard)
    );

    if (count) {
        count.textContent =
            `${results.length} dish${results.length === 1 ? "" : "es"}`;
    }

    if (empty) {
        empty.hidden = results.length !== 0;
    }
}
