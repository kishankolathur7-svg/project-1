import { supabase } from "./supabase.js";

const loginForm = document.getElementById("loginForm");
const loginMessage = document.getElementById("loginMessage");
const loginButton = document.getElementById("loginButton");

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;

  loginMessage.textContent = "";
  loginButton.disabled = true;
  loginButton.textContent = "Signing in...";

  try {
    // Authenticate with Supabase
    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (error) throw error;

    // Verify administrator role
    const { data: profile, error: profileError } = await supabase
      .from("profiles")
      .select("role, full_name")
      .eq("id", data.user.id)
      .single();

    if (profileError) throw profileError;

    if (profile.role !== "admin") {
      await supabase.auth.signOut();
      throw new Error("Access denied. This account is not an administrator.");
    }

    loginMessage.textContent = "Login successful. Opening dashboard...";

    window.location.href = "../admin/dashboard.html";
  } catch (error) {
    console.error("Login error:", error);
    loginMessage.textContent = error.message || "Unable to sign in.";
  } finally {
    loginButton.disabled = false;
    loginButton.textContent = "Login";
  }
});
