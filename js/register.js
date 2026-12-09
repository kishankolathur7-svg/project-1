import { supabase } from "./supabase.js";

const registerForm = document.getElementById("registerForm");
const registerButton = document.getElementById("registerButton");
const registerMessage = document.getElementById("registerMessage");

function showMessage(message, type = "error") {
  registerMessage.textContent = message;
  registerMessage.className = `form-message ${type}`;
}

registerForm?.addEventListener("submit", async (event) => {
  event.preventDefault();

  const fullName = document.getElementById("fullName").value.trim();
  const email = document.getElementById("email").value.trim();
  const phone = document.getElementById("phone").value.trim();
  const password = document.getElementById("password").value;
  const confirmPassword = document.getElementById("confirmPassword").value;

  // Validate required fields
  if (!fullName || !email || !phone || !password || !confirmPassword) {
    showMessage("Please fill in all required fields.");
    return;
  }

  // Validate Indian mobile number
  if (!/^[6-9]\d{9}$/.test(phone)) {
    showMessage("Please enter a valid 10-digit Indian mobile number.");
    return;
  }

  // Validate password length
  if (password.length < 8) {
    showMessage("Password must contain at least 8 characters.");
    return;
  }

  // Confirm password
  if (password !== confirmPassword) {
    showMessage("Passwords do not match.");
    return;
  }

  registerButton.disabled = true;
  registerButton.textContent = "Creating your account...";

  showMessage("Please wait while we create your account.", "success");

  try {
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          full_name: fullName,
          phone: phone,
        },
        emailRedirectTo: window.location.origin + "/templates/login.html",
      },
    });

    if (error) throw error;

    if (data.user && data.session) {
      showMessage(
        "Your account was created successfully! You can now continue to login.",
        "success",
      );

      registerForm.reset();

      setTimeout(() => {
        window.location.href = "login.html";
      }, 2000);
    } else if (data.user) {
      showMessage(
        "Registration successful! Please check your email and verify your account before logging in.",
        "success",
      );

      registerForm.reset();
    } else {
      throw new Error("Unable to create your account. Please try again.");
    }
  } catch (error) {
    console.error("Registration error:", error);

    let message = error.message || "Registration failed.";

    if (message.toLowerCase().includes("already registered")) {
      message = "This email is already registered. Please sign in instead.";
    }

    showMessage(message, "error");
  } finally {
    registerButton.disabled = false;
    registerButton.innerHTML = "Create Account <span>→</span>";
  }
});
