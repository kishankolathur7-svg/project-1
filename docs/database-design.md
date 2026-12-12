# Database design

Foodie's uses PostgreSQL. The SQL reference is `database/schema.sql`.
The Python mappings are in `backend/models/`.

| Table | Purpose |
| --- | --- |
| `profiles` | Stores profile names and application roles. |
| `customers` | Stores customer contact and delivery details. |
| `menu_items` | Stores dish names, descriptions, prices, categories, images, and availability. |
| `orders` | Stores order numbers, customer and delivery information, totals, and order status. |
| `order_items` | Records each ordered dish, quantity, purchase price, and line total. |
| `reservations` | Stores restaurant table bookings. |
| `payments` | Stores payment records associated with orders. |

## Relationships

- A customer can have multiple orders.
- An order can contain multiple order items.
- An order item can reference its original menu item.
- Order items store the purchased name and price so that a later menu
  edit does not change the original order line.
- The menu item's `available` field represents whether it can be ordered.

## Checking a development database

From the project root, run `python -m database.restaurent` using the
project virtual environment. The command checks connectivity, lists
missing tables, and reports menu counts.

A successful connectivity check alone does not verify that the tables
exist or that any menu items are available.