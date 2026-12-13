function resolveApiBaseUrl() {
    if (window.FOODIES_API_BASE) {
        return String(window.FOODIES_API_BASE).replace(/\/+$/, "");
    }

    if (["5500", "5501"].includes(window.location.port)) {
        return "http://127.0.0.1:5000";
    }

    return "";
}

export const API_BASE_URL = resolveApiBaseUrl();

export async function getAccessToken() {
    const { supabase } = await import("./supabase.js");

    const { data, error } = await supabase.auth.getSession();

    if (error) {
        throw new Error(error.message || "Unable to read login session.");
    }

    return data.session?.access_token || null;
}

export async function apiRequest(endpoint, options = {}) {
    const {
        auth = true,
        headers,
        ...fetchOptions
    } = options;

    const requestHeaders = new Headers(headers);

    requestHeaders.set("Accept", "application/json");

    if (
        typeof fetchOptions.body === "string" &&
        !requestHeaders.has("Content-Type")
    ) {
        requestHeaders.set("Content-Type", "application/json");
    }

    if (auth !== false && !requestHeaders.has("Authorization")) {
        const token = await getAccessToken();

        if (!token && auth !== "optional") {
            const error = new Error("Please log in to continue.");
            error.status = 401;
            throw error;
        }

        if (token) {
            requestHeaders.set("Authorization", `Bearer ${token}`);
        }
    }

    let response;

    try {
        response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...fetchOptions,
            headers: requestHeaders,
            cache: "no-store"
        });
    } catch (error) {
        if (error.name === "AbortError") throw error;

        throw new Error(
            "Cannot connect to Foodie's backend. Check that Flask is running."
        );
    }

    if (response.status === 204) {
        return null;
    }

    let result;

    try {
        result = await response.json();
    } catch {
        const error = new Error(
            `Unexpected server response (HTTP ${response.status}).`
        );
        error.status = response.status;
        throw error;
    }

    if (!response.ok || result?.success === false) {
        const error = new Error(
            result?.message || `Request failed (HTTP ${response.status}).`
        );

        error.status = response.status;
        error.payload = result;

        throw error;
    }

    return result;
}