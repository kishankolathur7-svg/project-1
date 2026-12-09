import { supabase } from "./supabase.js";

// ==========================================
// FOODIE'S - ADMIN MENU MANAGEMENT
// ==========================================

// HTML ELEMENTS

const tableBody = document.getElementById("menuTableBody");
const searchInput = document.getElementById("menuSearch");
const categoryFilter = document.getElementById("menuCategoryFilter");
const availabilityFilter = document.getElementById("menuAvailabilityFilter");
const refreshButton = document.getElementById("refreshMenuButton");
const message = document.getElementById("menuMessage");

const modal = document.getElementById("menuModal");
const menuForm = document.getElementById("menuForm");
const modalTitle = document.getElementById("menuModalTitle");
const saveButton = document.getElementById("saveMenuButton");

const addButton = document.getElementById("addMenuItemButton");
const closeButton = document.getElementById("closeMenuModal");
const cancelButton = document.getElementById("cancelMenuButton");

const itemIdInput = document.getElementById("menuItemId");
const nameInput = document.getElementById("foodName");
const descriptionInput = document.getElementById("foodDescription");
const priceInput = document.getElementById("foodPrice");
const categoryInput = document.getElementById("foodCategory");

const imageFileInput = document.getElementById("foodImageFile");
const imagePreview = document.getElementById("foodImagePreview");

const availabilityInput = document.getElementById("foodAvailability");

// SUPABASE STORAGE SETTINGS

const STORAGE_BUCKET = "food-images";
const MAX_IMAGE_SIZE = 5 * 1024 * 1024; // 5 MB

let menuItems = [];
let currentImageUrl = null;
let previewObjectUrl = null;

// ==========================================
// 1. VERIFY ADMIN
// ==========================================

async function verifyAdmin() {
  const { data: authData, error: authError } = await supabase.auth.getUser();

  if (authError || !authData.user) {
    window.location.replace("../templates/login.html");

    return false;
  }

  const { data: profile, error } = await supabase
    .from("profiles")
    .select("role")
    .eq("id", authData.user.id)
    .single();

  if (error || profile?.role !== "admin") {
    await supabase.auth.signOut();

    window.location.replace("../templates/login.html");

    return false;
  }

  return true;
}

// ==========================================
// 2. LOAD MENU ITEMS
// ==========================================

async function loadMenuItems() {
  message.textContent = "Loading menu items...";

  refreshButton.disabled = true;

  try {
    const { data, error } = await supabase
      .from("menu_items")
      .select(
        `
        id,
        name,
        description,
        price,
        category,
        image_url,
        available,
        created_at,
        updated_at
      `,
      )
      .order("created_at", { ascending: false });

    if (error) throw error;

    menuItems = data || [];

    updateStatistics();

    updateCategoryFilters();

    displayMenuItems();

    message.textContent = `Successfully loaded ${menuItems.length} menu items.`;
  } catch (error) {
    console.error("Menu loading error:", error);

    message.textContent = "Unable to load menu: " + error.message;

    tableBody.replaceChildren();

    const row = document.createElement("tr");

    const cell = document.createElement("td");

    cell.colSpan = 6;

    cell.textContent = "Unable to load menu items.";

    row.appendChild(cell);

    tableBody.appendChild(row);
  } finally {
    refreshButton.disabled = false;
  }
}

// ==========================================
// 3. UPDATE STATISTICS
// ==========================================

function updateStatistics() {
  const total = menuItems.length;

  const available = menuItems.filter((item) => item.available === true).length;

  const unavailable = total - available;

  document.getElementById("totalMenuItems").textContent = total;

  document.getElementById("availableMenuItems").textContent = available;

  document.getElementById("unavailableMenuItems").textContent = unavailable;
}

// ==========================================
// 4. CATEGORY FILTERS
// ==========================================

function updateCategoryFilters() {
  const categories = [
    ...new Set(menuItems.map((item) => item.category?.trim()).filter(Boolean)),
  ].sort((a, b) => a.localeCompare(b));

  const previousValue = categoryFilter.value;

  categoryFilter.replaceChildren();

  const allOption = document.createElement("option");

  allOption.value = "all";

  allOption.textContent = "All Categories";

  categoryFilter.appendChild(allOption);

  categories.forEach((category) => {
    const option = document.createElement("option");

    option.value = category;

    option.textContent = category;

    categoryFilter.appendChild(option);
  });

  categoryFilter.value = categories.includes(previousValue)
    ? previousValue
    : "all";

  const suggestions = document.getElementById("menuCategorySuggestions");

  suggestions.replaceChildren();

  categories.forEach((category) => {
    const option = document.createElement("option");

    option.value = category;

    suggestions.appendChild(option);
  });
}

// ==========================================
// 5. DISPLAY MENU ITEMS
// ==========================================

function displayMenuItems() {
  const search = searchInput.value.trim().toLowerCase();

  const selectedCategory = categoryFilter.value;

  const selectedAvailability = availabilityFilter.value;

  const filteredItems = menuItems.filter((item) => {
    const matchesSearch =
      (item.name || "").toLowerCase().includes(search) ||
      (item.description || "").toLowerCase().includes(search);

    const matchesCategory =
      selectedCategory === "all" || item.category === selectedCategory;

    const matchesAvailability =
      selectedAvailability === "all" ||
      (selectedAvailability === "available" && item.available) ||
      (selectedAvailability === "unavailable" && !item.available);

    return matchesSearch && matchesCategory && matchesAvailability;
  });

  tableBody.replaceChildren();

  if (filteredItems.length === 0) {
    const row = document.createElement("tr");

    const cell = document.createElement("td");

    cell.colSpan = 6;

    cell.textContent = "No menu items found.";

    cell.style.textAlign = "center";

    cell.style.padding = "30px";

    row.appendChild(cell);

    tableBody.appendChild(row);

    return;
  }

  filteredItems.forEach((item) => {
    const row = document.createElement("tr");

    // FOOD IMAGE

    const imageCell = document.createElement("td");

    const image = document.createElement("img");

    image.className = "menu-food-image";

    image.alt = item.name || "Food item";

    image.loading = "lazy";

    image.src =
      safeImageUrl(item.image_url) ||
      "https://placehold.co/100x100/F8F5EF/817970?text=Food";

    image.onerror = () => {
      image.src = "https://placehold.co/100x100/F8F5EF/817970?text=Food";
    };

    imageCell.appendChild(image);

    // FOOD NAME

    const nameCell = document.createElement("td");

    const nameStrong = document.createElement("strong");

    nameStrong.textContent = item.name;

    nameCell.appendChild(nameStrong);

    // CATEGORY

    const categoryCell = document.createElement("td");

    categoryCell.textContent = item.category;

    // PRICE

    const priceCell = document.createElement("td");

    priceCell.textContent = "₹" + Number(item.price).toFixed(2);

    // AVAILABILITY

    const availabilityCell = document.createElement("td");

    const status = document.createElement("span");

    status.className = item.available
      ? "menu-status available"
      : "menu-status unavailable";

    status.textContent = item.available ? "Available" : "Unavailable";

    availabilityCell.appendChild(status);

    // ACTIONS

    const actionsCell = document.createElement("td");

    const actions = document.createElement("div");

    actions.className = "menu-actions";

    // EDIT BUTTON

    const editButton = document.createElement("button");

    editButton.type = "button";

    editButton.className = "menu-edit-btn";

    editButton.textContent = "Edit";

    editButton.addEventListener("click", () => {
      openEditModal(item);
    });

    // AVAILABILITY BUTTON

    const toggleButton = document.createElement("button");

    toggleButton.type = "button";

    toggleButton.className = "menu-toggle-btn";

    toggleButton.textContent = item.available ? "Disable" : "Enable";

    toggleButton.addEventListener("click", () => {
      toggleAvailability(item, toggleButton);
    });

    // DELETE BUTTON

    const deleteButton = document.createElement("button");

    deleteButton.type = "button";

    deleteButton.className = "menu-delete-btn";

    deleteButton.textContent = "Delete";

    deleteButton.addEventListener("click", () => {
      deleteMenuItem(item, deleteButton);
    });

    actions.append(editButton, toggleButton, deleteButton);

    actionsCell.appendChild(actions);

    row.append(
      imageCell,
      nameCell,
      categoryCell,
      priceCell,
      availabilityCell,
      actionsCell,
    );

    tableBody.appendChild(row);
  });
}

// ==========================================
// 6. IMAGE URL VALIDATION
// ==========================================

function safeImageUrl(value) {
  if (!value) return "";

  try {
    const url = new URL(value);

    if (url.protocol === "https:" || url.protocol === "http:") {
      return url.href;
    }

    return "";
  } catch {
    return "";
  }
}

// ==========================================
// 7. FOOD IMAGE PREVIEW
// ==========================================

function showImagePreview(source) {
  if (!source) {
    imagePreview.removeAttribute("src");

    imagePreview.classList.remove("visible");

    return;
  }

  imagePreview.src = source;

  imagePreview.classList.add("visible");
}

function clearImagePreviewObjectUrl() {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl);

    previewObjectUrl = null;
  }
}

// WHEN USER SELECTS A PHOTO

imageFileInput.addEventListener("change", () => {
  clearImagePreviewObjectUrl();

  const file = imageFileInput.files?.[0];

  if (!file) {
    showImagePreview(currentImageUrl);

    return;
  }

  const allowedTypes = ["image/jpeg", "image/png", "image/webp"];

  if (!allowedTypes.includes(file.type)) {
    imageFileInput.value = "";

    showImagePreview(currentImageUrl);

    message.textContent = "Please choose a JPG, PNG or WebP image.";

    return;
  }

  if (file.size > MAX_IMAGE_SIZE) {
    imageFileInput.value = "";

    showImagePreview(currentImageUrl);

    message.textContent =
      "Image is too large. Please choose an image under 5 MB.";

    return;
  }

  previewObjectUrl = URL.createObjectURL(file);

  showImagePreview(previewObjectUrl);

  message.textContent =
    "Photo selected. It will upload when you save the food item.";
});

// ==========================================
// 8. UPLOAD PHOTO TO SUPABASE STORAGE
// ==========================================

async function uploadFoodImage(file) {
  if (!file) return currentImageUrl;

  const allowedTypes = {
    "image/jpeg": "jpg",

    "image/png": "png",

    "image/webp": "webp",
  };

  const extension = allowedTypes[file.type];

  if (!extension) {
    throw new Error("Please upload a JPG, PNG or WebP image.");
  }

  if (file.size > MAX_IMAGE_SIZE) {
    throw new Error("Image is too large. Maximum allowed size is 5 MB.");
  }

  // CREATE A UNIQUE FILE NAME

  const filePath = `${crypto.randomUUID()}.${extension}`;

  // UPLOAD IMAGE

  const { error: uploadError } = await supabase.storage
    .from(STORAGE_BUCKET)
    .upload(filePath, file, {
      cacheControl: "3600",

      upsert: false,

      contentType: file.type,
    });

  if (uploadError) throw uploadError;

  // GET PUBLIC IMAGE URL

  const { data } = supabase.storage.from(STORAGE_BUCKET).getPublicUrl(filePath);

  if (!data?.publicUrl) {
    throw new Error(
      "The photo uploaded, but its public URL could not be created.",
    );
  }

  return data.publicUrl;
}

// ==========================================
// 9. OPEN ADD MODAL
// ==========================================

function openAddModal() {
  menuForm.reset();

  clearImagePreviewObjectUrl();

  itemIdInput.value = "";

  currentImageUrl = null;

  showImagePreview(null);

  availabilityInput.value = "true";

  modalTitle.textContent = "Add New Food Item";

  saveButton.textContent = "Save Food Item";

  modal.classList.add("active");
}

// ==========================================
// 10. OPEN EDIT MODAL
// ==========================================

function openEditModal(item) {
  menuForm.reset();

  clearImagePreviewObjectUrl();

  itemIdInput.value = item.id;

  nameInput.value = item.name || "";

  descriptionInput.value = item.description || "";

  priceInput.value = item.price;

  categoryInput.value = item.category || "";

  currentImageUrl = safeImageUrl(item.image_url) || null;

  showImagePreview(currentImageUrl);

  availabilityInput.value = String(item.available);

  modalTitle.textContent = "Edit Food Item";

  saveButton.textContent = "Update Food Item";

  modal.classList.add("active");
}

// ==========================================
// 11. CLOSE MODAL
// ==========================================

function closeModal() {
  modal.classList.remove("active");

  menuForm.reset();

  clearImagePreviewObjectUrl();

  itemIdInput.value = "";

  currentImageUrl = null;

  showImagePreview(null);

  saveButton.disabled = false;
}

addButton.addEventListener("click", openAddModal);

closeButton.addEventListener("click", closeModal);

cancelButton.addEventListener("click", closeModal);

modal.addEventListener("click", (event) => {
  if (event.target === modal) {
    closeModal();
  }
});

// ==========================================
// 12. ADD / UPDATE MENU ITEM
// ==========================================

menuForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const name = nameInput.value.trim();

  const description = descriptionInput.value.trim();

  const price = Number(priceInput.value);

  const category = categoryInput.value.trim();

  const selectedImage = imageFileInput.files?.[0] || null;

  const available = availabilityInput.value === "true";

  // VALIDATE FOOD DETAILS

  if (!name || !category || !Number.isFinite(price) || price <= 0) {
    message.textContent = "Please enter a valid name, category and price.";

    return;
  }

  // VALIDATE PHOTO

  if (selectedImage) {
    const allowedTypes = ["image/jpeg", "image/png", "image/webp"];

    if (!allowedTypes.includes(selectedImage.type)) {
      message.textContent = "Please choose a JPG, PNG or WebP image.";

      return;
    }

    if (selectedImage.size > MAX_IMAGE_SIZE) {
      message.textContent =
        "Image is too large. Please choose an image under 5 MB.";

      return;
    }
  }

  const existingId = itemIdInput.value;

  saveButton.disabled = true;

  saveButton.textContent = selectedImage ? "Uploading photo..." : "Saving...";

  try {
    // KEEP OLD PHOTO IF NO NEW PHOTO IS SELECTED

    let imageUrl = currentImageUrl;

    // UPLOAD NEW PHOTO IF SELECTED

    if (selectedImage) {
      imageUrl = await uploadFoodImage(selectedImage);

      saveButton.textContent = "Saving food item...";
    }

    // PREPARE DATABASE DATA

    const itemData = {
      name,

      description: description || null,

      price,

      category,

      image_url: imageUrl,

      available,

      updated_at: new Date().toISOString(),
    };

    let error;

    // UPDATE EXISTING FOOD ITEM

    if (existingId) {
      ({ error } = await supabase
        .from("menu_items")
        .update(itemData)
        .eq("id", existingId));
    }

    // INSERT NEW FOOD ITEM
    else {
      ({ error } = await supabase.from("menu_items").insert([itemData]));
    }

    if (error) throw error;

    closeModal();

    message.textContent = existingId
      ? "Food item updated successfully!"
      : "New food item added successfully!";

    await loadMenuItems();
  } catch (error) {
    console.error("Menu save error:", error);

    message.textContent = "Unable to save food item: " + error.message;
  } finally {
    saveButton.disabled = false;

    saveButton.textContent = itemIdInput.value
      ? "Update Food Item"
      : "Save Food Item";
  }
});

// ==========================================
// 13. TOGGLE AVAILABILITY
// ==========================================

async function toggleAvailability(item, button) {
  const newAvailability = !item.available;

  button.disabled = true;

  try {
    const { error } = await supabase
      .from("menu_items")
      .update({
        available: newAvailability,

        updated_at: new Date().toISOString(),
      })
      .eq("id", item.id);

    if (error) throw error;

    message.textContent = newAvailability
      ? "Food item is now available."
      : "Food item is now unavailable.";

    await loadMenuItems();
  } catch (error) {
    console.error("Availability update error:", error);

    message.textContent = "Unable to update availability: " + error.message;

    button.disabled = false;
  }
}

// ==========================================
// 14. DELETE MENU ITEM
// ==========================================

async function deleteMenuItem(item, button) {
  const confirmed = window.confirm(
    `Are you sure you want to delete "${item.name}"?`,
  );

  if (!confirmed) return;

  button.disabled = true;

  button.textContent = "Deleting...";

  try {
    const { error } = await supabase
      .from("menu_items")
      .delete()
      .eq("id", item.id);

    if (error) throw error;

    message.textContent = `"${item.name}" deleted successfully.`;

    await loadMenuItems();
  } catch (error) {
    console.error("Menu deletion error:", error);

    message.textContent = "Unable to delete food item: " + error.message;

    button.disabled = false;

    button.textContent = "Delete";
  }
}

// ==========================================
// 15. SEARCH / FILTER / REFRESH
// ==========================================

searchInput.addEventListener("input", displayMenuItems);

categoryFilter.addEventListener("change", displayMenuItems);

availabilityFilter.addEventListener("change", displayMenuItems);

refreshButton.addEventListener("click", loadMenuItems);

// ==========================================
// 16. INITIALIZE MENU MANAGEMENT
// ==========================================

async function initializeMenuManagement() {
  try {
    const allowed = await verifyAdmin();

    if (allowed) {
      await loadMenuItems();
    }
  } catch (error) {
    console.error("Menu initialization error:", error);

    message.textContent =
      "Unable to initialize menu management: " + error.message;
  }
}

initializeMenuManagement();
