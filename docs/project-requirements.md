# Foodie's project requirements

## Customer workflows

1. Visitors can browse available dishes without logging in.
2. Visitors can inspect a dish and add available dishes to their cart.
3. Customers can register, log in, and view their profile.
4. Customers can review their cart before placing an order.
5. Signed-in customers can view their own order history and order status.
6. Customers can submit a table reservation.

## Admin workflows

1. Authorized admins can manage menu items and availability.
2. Authorized admins can review orders and update their status.
3. Authorized admins can review customer and reservation information.

## Acceptance checks

- A public menu request works in a fresh browser session.
- A menu with no available dishes shows an empty state.
- A failed menu request displays an error.
- The item selected from the menu is the item added to the cart.
- A customer can open an order from their history and read its status.
- A customer cannot access another customer's private order details.
- The backend checks permissions before accepting admin changes.
- Admin menu changes appear on the customer menu after refresh.

These are acceptance criteria for testing the project.