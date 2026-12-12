function resolveApiBaseUrl() {
    if (window.FOODIES_API_BASE) {
        return String(window.FOODIES_API_BASE).replace(/\/+$/, "");
    }

    if (["5500", "5501"].includes(window.location.port)) {
        return "http://127.0.0.1:5000";
    }

    // Pages served by Flask use the same origin as the API.
    return "";
}

export const API_BASE_URL = resolveApiBaseUrl();

export async function getAccessToken() {
    const { supabase } = await import("./supabase.js");
    const { data, error } = await supabase.auth.getSession();

    if (error) {
        throw new Error("Unable to read your login session.");
    }

    return data.session?.access_token || null;
}

export async function apiRequest(endpoint, options = {}) {
    const { auth = true, headers, ...fetchOptions } = options;
    const requestHeaders = new Headers(headers);

    if (!requestHeaders.has("Accept")) {
        requestHeaders.set("Accept", "application/json");
    }

    if (
        typeof fetchOptions.body === "string" &&
        !requestHeaders.has("Content-Type")
    ) {
        requestHeaders.set("Content-Type", "application/json");
    }

    if (auth && !requestHeaders.has("Authorization")) {
        const token = await getAccessToken();

        if (!token) {
            const error = new Error("Please log in to continue.");
            error.status = 401;
            throw error;
        }

        requestHeaders.set("Authorization", `Bearer ${token}`);
    }

    let response;

    try {
        response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...fetchOptions,
            headers: requestHeaders
        });
    } catch {
        throw new Error("Unable to reach Foodie's backend. Check that Flask is running.");
    }

    if (response.status === 204) {
        return null;
    }

    let payload;

    try {
        payload = await response.json();
    } catch {
        const error = new Error(`Expected JSON from the server (HTTP ${response.status}).`);
        error.status = response.status;
        throw error;
    }

    if (!response.ok || payload?.success === false) {
        const error = new Error(
            payload?.message || `Request failed (HTTP ${response.status}).`
        );
        error.status = response.status;
        error.payload = payload;
        throw error;
    }

    return payload;
}