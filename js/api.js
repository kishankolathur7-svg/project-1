// ==========================================
// FOODIE'S - BACKEND API CLIENT
// ==========================================

import { supabase } from "./supabase.js";

function resolveApiBaseUrl() {
  if (typeof window !== "undefined") {
    if (window.FOODIES_API_BASE) {
      return String(window.FOODIES_API_BASE).replace(/\/+$/, "");
    }
    if (window.location.port === "5000") {
      return "";
    }
  }
  return "http://127.0.0.1:5000";
}

export const API_BASE_URL = resolveApiBaseUrl();

export async function getAccessToken() {
  try {
    const {
      data: { session },
    } = await supabase.auth.getSession();
    return session?.access_token || null;
  } catch (error) {
    console.warn("Unable to read auth session:", error);
    return null;
  }
}

export async function apiRequest(endpoint, options = {}) {
  const { auth = true, headers = {}, ...fetchOptions } = options;

  const requestHeaders = {
    "Content-Type": "application/json",
    ...headers,
  };

  if (auth) {
    const token = await getAccessToken();
    if (token && !requestHeaders.Authorization) {
      requestHeaders.Authorization = `Bearer ${token}`;
    }
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...fetchOptions,
      headers: requestHeaders,
    });
  } catch (networkError) {
    throw new Error(
      "Unable to connect to the Foodie's server. Please ensure the backend is running."
    );
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok || (payload && payload.success === false)) {
    const message =
      payload?.message ||
      `Request failed with status ${response.status}. Please try again.`;
    const error = new Error(message);
    error.status = response.status;
    error.payload = payload;
    throw error;
  }

  return payload;
}
