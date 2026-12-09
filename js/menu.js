import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - CUSTOMER MENU (SUPABASE)
// ==========================================

// 1. GET PAGE ELEMENTS

const customerMenuGrid = document.getElementById("customerMenuGrid");
const customerMenuSearch = document.getElementById("customerMenuSearch");
const customerCategoryFilter = document.getElementById(
  "customerCategoryFilter",
);
const customerMenuEmpty = document.getElementById("customerMenuEmpty");
const menuResultCount = document.getElementById("menuResultCount");

let customerMenuItems = [];

// 2. CREATE FOOD CARD

function createCustomerFoodCard(item) {
  const card = document.createElement("article");
  card.className = "customer-food-card";

  // Food image
  if (item.image_url) {
    const image = document.createElement("img");

    image.className = "customer-food-image";
    image.alt = item.name;
    image.loading = "lazy";
    image.src = item.image_url;

    image.addEventListener("error", () => {
      const placeholder = document.createElement("div");
      placeholder.className = "customer-food-placeholder";
      placeholder.textContent = "🍽️";
      image.replaceWith(placeholder);
    });

    card.appendChild(image);
  } else {
    const placeholder = document.createElement("div");
    placeholder.className = "customer-food-placeholder";
    placeholder.textContent = "🍽️";
    card.appendChild(placeholder);
  }

  // Food details
  const info = document.createElement("div");
  info.className = "customer-food-info";

  const category = document.createElement("span");
  category.className = "customer-food-category";
  category.textContent = item.category || "Special";

  const name = document.createElement("h3");
  name.textContent = item.name;

  const description = document.createElement("p");
  description.className = "customer-food-description";
  description.textContent = item.description || "Freshly prepared with love.";

  const bottom = document.createElement("div");
  bottom.className = "customer-food-bottom";

  const price = document.createElement("strong");
  price.className = "customer-food-price";
  price.textContent = "₹" + Number(item.price).toFixed(2);

  // Add to cart button
  const addButton = document.createElement("button");

  addButton.type = "button";
  addButton.className = "customer-add-btn add-btn";
  addButton.textContent = "+ Add";

  // IMPORTANT: Store the real Supabase database ID
  addButton.dataset.menuItemId = item.id;
  addButton.dataset.name = item.name;
  addButton.dataset.price = item.price;

  bottom.append(price, addButton);
  info.append(category, name, description, bottom);
  card.appendChild(info);

  return card;
}

// 3. DISPLAY MENU

function displayCustomerMenu() {
  if (!customerMenuGrid) return;

  const searchText = customerMenuSearch?.value.trim().toLowerCase() || "";

  const selectedCategory = customerCategoryFilter?.value || "all";

  const filteredItems = customerMenuItems.filter((item) => {
    const matchesSearch =
      item.name.toLowerCase().includes(searchText) ||
      (item.description || "").toLowerCase().includes(searchText);

    const matchesCategory =
      selectedCategory.toLowerCase() === "all" ||
      (item.category || "").toLowerCase() === selectedCategory.toLowerCase();

    return matchesSearch && matchesCategory;
  });

  customerMenuGrid.replaceChildren();

  if (menuResultCount) {
    menuResultCount.textContent =
      filteredItems.length +
      (filteredItems.length === 1 ? " dish available" : " dishes available");
  }

  if (filteredItems.length === 0) {
    if (customerMenuEmpty) {
      customerMenuEmpty.hidden = false;
    }
    return;
  }

  if (customerMenuEmpty) {
    customerMenuEmpty.hidden = true;
  }

  filteredItems.forEach((item) => {
    customerMenuGrid.appendChild(createCustomerFoodCard(item));
  });
}

// 4. LOAD MENU FROM SUPABASE

async function loadCustomerMenu() {
  if (!customerMenuGrid) {
    console.error("Customer menu grid was not found.");
    return;
  }

  customerMenuGrid.innerHTML = "<p>Loading delicious dishes...</p>";

  const { data, error } = await supabase
    .from("menu_items")
    .select("id, name, description, price, category, image_url, available")
    .eq("available", true)
    .order("created_at", { ascending: false });

  if (error) {
    console.error("Supabase menu error:", error);

    customerMenuGrid.innerHTML =
      "<p>Unable to load the menu. Please refresh the page.</p>";

    return;
  }

  customerMenuItems = data || [];

  displayCustomerMenu();
}

// 5. SEARCH FOOD

customerMenuSearch?.addEventListener("input", displayCustomerMenu);

// 6. FILTER FOOD CATEGORY

customerCategoryFilter?.addEventListener("change", displayCustomerMenu);

// 7. READ CATEGORY FROM HOMEPAGE LINK

const categoryAliases = {
  starters: "Starters",
  "main-course": "Main Course",
  biryani: "Biryani",
  desserts: "Desserts",
};

const requestedCategory = new URLSearchParams(window.location.search).get(
  "category",
);

if (
  requestedCategory &&
  categoryAliases[requestedCategory] &&
  customerCategoryFilter
) {
  customerCategoryFilter.value = categoryAliases[requestedCategory];
}

// 8. INITIALIZE MENU

loadCustomerMenu();
