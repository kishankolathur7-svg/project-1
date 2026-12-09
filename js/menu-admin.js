// ==========================================
// FOODIE'S - MENU ADMIN MANAGEMENT
// ==========================================

const MENU_STORAGE_KEY = "foodiesMenu";

// 1. DEFAULT MENU ITEMS

const defaultMenu = [
  {
    id: "food-1",
    name: "Chicken Biryani",
    price: 249,
    category: "Biryani",
    image:
      "https://images.unsplash.com/photo-1563379091339-03246963d51a?w=700&auto=format&fit=crop&q=85",
    description: "Fragrant basmati rice with aromatic spices.",
    available: true,
  },
  {
    id: "food-2",
    name: "Paneer Butter Masala",
    price: 219,
    category: "Main Course",
    image:
      "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=700&auto=format&fit=crop&q=85",
    description: "Soft paneer in a rich creamy tomato gravy.",
    available: true,
  },
  {
    id: "food-3",
    name: "Tandoori Chicken",
    price: 279,
    category: "Starters",
    image:
      "https://images.unsplash.com/photo-1626777552726-4a6b54c97e46?w=700&auto=format&fit=crop&q=85",
    description: "Traditional Indian-style grilled chicken.",
    available: true,
  },
];

// 2. LOAD MENU

function loadMenu() {
  try {
    const savedMenu = JSON.parse(localStorage.getItem(MENU_STORAGE_KEY));

    if (Array.isArray(savedMenu)) {
      return savedMenu;
    }
  } catch (error) {
    console.error("Could not load menu:", error);
  }

  localStorage.setItem(MENU_STORAGE_KEY, JSON.stringify(defaultMenu));

  return [...defaultMenu];
}

let menuItems = loadMenu();

// 3. SAVE MENU

function saveMenu() {
  localStorage.setItem(MENU_STORAGE_KEY, JSON.stringify(menuItems));
}

// 4. GET HTML ELEMENTS

const menuGrid = document.getElementById("menuGrid");
const foodForm = document.getElementById("foodForm");
const menuModal = document.getElementById("menuModal");

const menuSearch = document.getElementById("menuSearch");
const categoryFilter = document.getElementById("categoryFilter");
const availabilityFilter = document.getElementById("availabilityFilter");

// 5. UPDATE MENU STATISTICS

function updateMenuStatistics() {
  const total = menuItems.length;

  const available = menuItems.filter((item) => item.available).length;

  const unavailable = total - available;

  document.getElementById("totalDishes").textContent = total;

  document.getElementById("availableDishes").textContent = available;

  document.getElementById("unavailableDishes").textContent = unavailable;
}

// 6. CREATE FOOD CARD

function createFoodCard(item) {
  const card = document.createElement("article");

  card.className = "admin-food-card";

  // Image
  if (item.image) {
    const image = document.createElement("img");

    image.className = "admin-food-image";
    image.alt = item.name;
    image.loading = "lazy";

    image.addEventListener("error", () => {
      const placeholder = document.createElement("div");
      placeholder.className = "admin-food-placeholder";
      placeholder.textContent = "🍽️";
      image.replaceWith(placeholder);
    });

    image.src = item.image;

    card.appendChild(image);
  } else {
    const placeholder = document.createElement("div");

    placeholder.className = "admin-food-placeholder";
    placeholder.textContent = "🍽️";

    card.appendChild(placeholder);
  }

  const details = document.createElement("div");

  details.className = "admin-food-details";

  const category = document.createElement("span");

  category.className = "admin-food-category";
  category.textContent = item.category;

  const name = document.createElement("h3");

  name.textContent = item.name;

  const description = document.createElement("p");

  description.className = "admin-food-description";
  description.textContent = item.description || "No description added.";

  const price = document.createElement("div");

  price.className = "admin-food-price";
  price.textContent = "₹" + Number(item.price).toFixed(2);

  const status = document.createElement("span");

  status.className =
    "admin-food-status " +
    (item.available ? "food-available" : "food-unavailable");

  status.textContent = item.available ? "Available" : "Unavailable";

  const actions = document.createElement("div");

  actions.className = "admin-food-actions";

  const editButton = document.createElement("button");

  editButton.type = "button";
  editButton.className = "edit-food-btn";
  editButton.textContent = "Edit";

  editButton.addEventListener("click", () => {
    openEditModal(item.id);
  });

  const deleteButton = document.createElement("button");

  deleteButton.type = "button";
  deleteButton.className = "delete-food-btn";
  deleteButton.textContent = "Delete";

  deleteButton.addEventListener("click", () => {
    deleteFood(item.id);
  });

  actions.append(editButton, deleteButton);

  details.append(category, name, description, price, status, actions);

  card.appendChild(details);

  return card;
}

// 7. DISPLAY MENU

function displayMenu() {
  menuGrid.replaceChildren();

  const searchText = menuSearch.value.trim().toLowerCase();

  const selectedCategory = categoryFilter.value;

  const selectedAvailability = availabilityFilter.value;

  const filteredItems = menuItems.filter((item) => {
    const matchesSearch = item.name.toLowerCase().includes(searchText);

    const matchesCategory =
      selectedCategory === "all" || item.category === selectedCategory;

    const matchesAvailability =
      selectedAvailability === "all" ||
      (selectedAvailability === "available" && item.available) ||
      (selectedAvailability === "unavailable" && !item.available);

    return matchesSearch && matchesCategory && matchesAvailability;
  });

  if (filteredItems.length === 0) {
    const empty = document.createElement("div");

    empty.className = "menu-empty";

    const heading = document.createElement("h3");
    heading.textContent = "No dishes found";

    const message = document.createElement("p");
    message.textContent = "Try another search or add a new dish.";

    empty.append(heading, message);

    menuGrid.appendChild(empty);

    updateMenuStatistics();

    return;
  }

  filteredItems.forEach((item) => {
    menuGrid.appendChild(createFoodCard(item));
  });

  updateMenuStatistics();
}

// 8. OPEN ADD MODAL

function openAddModal() {
  foodForm.reset();

  document.getElementById("foodId").value = "";

  document.getElementById("foodAvailable").checked = true;

  document.getElementById("modalTitle").textContent = "Add New Dish";

  document.getElementById("saveFoodBtn").textContent = "Save Dish";

  menuModal.hidden = false;

  document.getElementById("foodName").focus();
}

// 9. OPEN EDIT MODAL

function openEditModal(id) {
  const item = menuItems.find((food) => food.id === id);

  if (!item) return;

  document.getElementById("foodId").value = item.id;

  document.getElementById("foodName").value = item.name;

  document.getElementById("foodPrice").value = item.price;

  document.getElementById("foodCategory").value = item.category;

  document.getElementById("foodImage").value = item.image || "";

  document.getElementById("foodDescription").value = item.description || "";

  document.getElementById("foodAvailable").checked = Boolean(item.available);

  document.getElementById("modalTitle").textContent = "Edit Dish";

  document.getElementById("saveFoodBtn").textContent = "Update Dish";

  menuModal.hidden = false;
}

// 10. CLOSE MODAL

function closeMenuModal() {
  menuModal.hidden = true;
}

// 11. SAVE NEW OR EDITED DISH

foodForm.addEventListener("submit", (event) => {
  event.preventDefault();

  const id = document.getElementById("foodId").value;

  const name = document.getElementById("foodName").value.trim();

  const price = Number(document.getElementById("foodPrice").value);

  const category = document.getElementById("foodCategory").value;

  const image = document.getElementById("foodImage").value.trim();

  const description = document.getElementById("foodDescription").value.trim();

  const available = document.getElementById("foodAvailable").checked;

  if (!name || !category || !Number.isFinite(price) || price <= 0) {
    alert("Please enter valid food details.");
    return;
  }

  if (image) {
    try {
      const imageURL = new URL(image);

      if (!["http:", "https:"].includes(imageURL.protocol)) {
        alert("Please enter a valid HTTP or HTTPS image URL.");
        return;
      }
    } catch (error) {
      alert("Please enter a valid image URL.");
      return;
    }
  }

  const food = {
    id:
      id || "food-" + Date.now() + "-" + Math.random().toString(36).slice(2, 7),
    name,
    price,
    category,
    image,
    description,
    available,
  };

  if (id) {
    const index = menuItems.findIndex((item) => item.id === id);

    if (index !== -1) {
      menuItems[index] = food;
    }
  } else {
    menuItems.push(food);
  }

  saveMenu();

  displayMenu();

  closeMenuModal();

  alert(id ? "Dish updated successfully!" : "New dish added successfully!");
});

// 12. DELETE FOOD

function deleteFood(id) {
  const item = menuItems.find((food) => food.id === id);

  if (!item) return;

  const confirmed = confirm(
    "Are you sure you want to delete " + item.name + "?",
  );

  if (!confirmed) return;

  menuItems = menuItems.filter((food) => food.id !== id);

  saveMenu();

  displayMenu();
}

// 13. SEARCH AND FILTER

menuSearch.addEventListener("input", displayMenu);

categoryFilter.addEventListener("change", displayMenu);

availabilityFilter.addEventListener("change", displayMenu);

// 14. BUTTON EVENTS

document.getElementById("openAddModal").addEventListener("click", openAddModal);

document.getElementById("closeModal").addEventListener("click", closeMenuModal);

document
  .getElementById("cancelModal")
  .addEventListener("click", closeMenuModal);

menuModal.addEventListener("click", (event) => {
  if (event.target === menuModal) {
    closeMenuModal();
  }
});

// 15. INITIALIZE

displayMenu();
