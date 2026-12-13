import { registerCustomer } from "./auth.js";

const form = document.getElementById("registerForm");
const button = document.getElementById("registerButton");
const message = document.getElementById("registerMessage");

function showMessage(text, type) {
    message.textContent = text;
    message.className = `form-message ${type}`;
}

if (form && button && message) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (button.disabled) return;

        const fullName =
            document.getElementById("fullName").value.trim();

        const email =
            document.getElementById("email").value.trim();

        const phone =
            document.getElementById("phone").value.trim();

        const password =
            document.getElementById("password").value;

        const confirmPassword =
            document.getElementById("confirmPassword").value;

        if (!fullName || !email) {
            showMessage("Enter your name and email.", "error");
            return;
        }

        if (!/^[6-9]\d{9}$/.test(phone)) {
            showMessage("Enter a valid 10-digit mobile number.", "error");
            return;
        }

        if (password.length < 8) {
            showMessage("Use at least eight password characters.", "error");
            return;
        }

        if (password !== confirmPassword) {
            showMessage("Passwords do not match.", "error");
            return;
        }

        button.disabled = true;
        button.textContent = "Creating account…";

        let redirecting = false;

        showMessage("Registering your customer account…", "success");

        try {
            const data = await registerCustomer({
                fullName,
                email,
                phone,
                password
            });

            if (data.session && data.user) {
                showMessage("Registration successful.", "success");

                form.reset();

                window.location.assign("customer-dashboard.html");
                redirecting = true;

            } else if (data.user) {
                showMessage(
                    "Check your email for a confirmation link before signing in.",
                    "success"
                );

                form.reset();

            } else {
                throw new Error("Registration could not be completed.");
            }

        } catch (error) {
            showMessage(
                error.message || "Unable to create your account.",
                "error"
            );

        } finally {
            if (!redirecting) {
                button.disabled = false;
                button.textContent = "Create customer account";
            }
        }
    });
}