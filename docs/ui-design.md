# Foodie's UI design

## Customer navigation

The homepage links to the menu, cart, login, and reservations.
The customer dashboard groups profile, orders, and reservations.

| Page | User action |
| --- | --- |
| `templates/menu.html` | Search dishes, filter by category, and add food to the cart. |
| `templates/food-details.html` | Choose a dish or open a specific dish by its ID. |
| `templates/cart.html` | Review cart contents before checkout. |
| `templates/checkout.html` | Enter order details and submit an order. |
| `templates/order-history.html` | Find a previous order. |
| `templates/order-tracking.html` | Read and refresh the selected order's status. |
| `templates/profile.html` | View the signed-in customer's details. |

## Admin navigation

Use `admin/menu.html` for the backend-connected menu editor and
`admin/orders.html` for order management.

## Page states

Data-driven pages should distinguish loading, successful results, empty
results, and request failures. An unavailable dish should not offer an
active Add to cart button.

## Maintaining the interface

Edit customer pages in the root `templates/` folder and admin pages in
the root `admin/` folder. Keep the existing stylesheet and script paths
relative to those folders.