import { supabase } from "./supabase.js";

const featuredGrid = document.getElementById("featuredFoodGrid");

function escapeHTML(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (character) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[character],
  );
}

async function loadFeaturedMenu() {
  if (!featuredGrid) return;

  featuredGrid.innerHTML = "<p>Loading delicious dishes...</p>";

  const { data, error } = await supabase
    .from("menu_items")
    .select("id, name, description, price, category, image_url")
    .eq("available", true)
    .order("created_at", { ascending: false })
    .limit(6);

  if (error) {
    console.error("Homepage menu error:", error);
    featuredGrid.innerHTML =
      "<p>Unable to load dishes. Please try again later.</p>";
    return;
  }

  if (!data || data.length === 0) {
    featuredGrid.innerHTML = "<p>No dishes available right now.</p>";
    return;
  }

  featuredGrid.innerHTML = data
    .map((dish) => {
      const image =
        dish.image_url || "https://placehold.co/600x400?text=Foodies";

      return `
            <article class="food-card">
                <img
                    src="${escapeHTML(image)}"
                    alt="${escapeHTML(dish.name)}"
                    loading="lazy"
                    onerror="this.src='https://placehold.co/600x400?text=Foodies'"
                >

                <div class="food-info">
                    <span class="food-label">
                        ${escapeHTML(dish.category || "SPECIAL")}
                    </span>

                    <h3>${escapeHTML(dish.name)}</h3>

                    <p>${escapeHTML(dish.description || "")}</p>

                    <div class="food-bottom">
                        <strong>₹${Number(dish.price).toFixed(2)}</strong>

                        <button
                            class="add-btn"
                            type="button"
                            data-menu-item-id="${escapeHTML(dish.id)}"
                            data-name="${escapeHTML(dish.name)}"
                            data-price="${Number(dish.price)}"
                        >
                            + Add
                        </button>
                    </div>
                </div>
            </article>
        `;
    })
    .join("");
}

loadFeaturedMenu();
