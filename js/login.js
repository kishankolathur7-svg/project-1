import { supabase } from "./supabase.js";

const loginForm = document.getElementById("loginForm");
const loginMessage = document.getElementById("loginMessage");
const loginButton = document.getElementById("loginButton");

loginForm?.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;

  loginMessage.textContent = "";
  loginButton.disabled = true;
  loginButton.textContent = "Signing in...";

  try {
    // Authenticate administrator or customer
    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (error) throw error;

    // Retrieve the user's role
    const { data: profile, error: profileError } = await supabase
      .from("profiles")
      .select("role, full_name")
      .eq("id", data.user.id)
      .single();

    if (profileError) {
      await supabase.auth.signOut();
      throw new Error("Unable to retrieve your account details.");
    }

    // Redirect according to account role
    if (profile.role === "admin") {
      loginMessage.textContent =
        "Administrator login successful. Opening dashboard...";

      window.location.href = "../admin/dashboard.html";
    } else if (profile.role === "customer") {
      loginMessage.textContent =
        "Customer login successful. Opening Foodie's...";

      window.location.href = "index.html";
    } else {
      await supabase.auth.signOut();
      throw new Error(
        "Your account role is not recognized. Please contact support.",
      );
    }
  } catch (error) {
    console.error("Login error:", error);
    loginMessage.textContent = error.message || "Unable to sign in.";
  } finally {
    loginButton.disabled = false;
    loginButton.textContent = "Login";
  }
});
