
function resolveApiBaseUrl() {
    if (window.FOODIES_API_BASE) {
        return String(window.FOODIES_API_BASE)
            .replace(/\/+$/, "");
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
        throw new Error("Unable to verify your login.");
    }

    return data.session?.access_token || null;
}

export async function apiRequest(endpoint, options = {}) {
    const {
        auth = true,
        headers = {},
        ...fetchOptions
    } = options;

    const requestHeaders = {
        Accept: "application/json",
        ...headers
    };

    if (
        fetchOptions.body &&
        !(fetchOptions.body instanceof FormData)
    ) {
        requestHeaders["Content-Type"] = "application/json";
    }

    if (auth) {
        const token = await getAccessToken();

        if (!token) {
            throw new Error("Please log in to continue.");
        }

        requestHeaders.Authorization = `Bearer ${token}`;
    }

    let response;

    try {
        response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                ...fetchOptions,
                headers: requestHeaders
            }
        );
    } catch {
        throw new Error(
            "Unable to connect to Foodie's backend. " +
            "Please check whether the Flask server is running."
        );
    }

    let payload;

    try {
        payload = await response.json();
    } catch {
        throw new Error(
            `Invalid server response (${response.status}).`
        );
    }

    if (!response.ok || payload?.success === false) {
        const error = new Error(
            payload?.message ||
            `Request failed (${response.status}).`
        );

        error.status = response.status;
        error.payload = payload;

        throw error;
    }

    return payload;
}
