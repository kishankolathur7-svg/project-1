import { signIn } from "./auth.js";

const form = document.getElementById("loginForm");
const button = document.getElementById("loginButton");
const message = document.getElementById("loginMessage");

if (form && button && message) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (button.disabled) return;

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        const requiredRole = form.dataset.role === "admin"
            ? "admin"
            : "customer";

        const originalText = button.textContent;

        let redirecting = false;

        button.disabled = true;
        button.textContent = "Signing in…";

        message.textContent = "Connecting securely…";
        message.className = "message";

        try {
            await signIn(email, password, requiredRole);

            message.textContent = "Login successful.";
            message.className = "message success";

            const destination = requiredRole === "admin"
                ? "/admin/dashboard.html"
                : "/templates/customer-dashboard.html";

            window.location.assign(destination);
            redirecting = true;

        } catch (error) {
            message.textContent = error.message || "Unable to sign in.";
            message.className = "message error";
        } finally {
            if (!redirecting) {
                button.disabled = false;
                button.textContent = originalText;
            }
        }
    });
}