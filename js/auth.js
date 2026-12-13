import { apiRequest } from "./api.js";

async function getClient() {
    try {
        const { supabase } = await import("./supabase.js");

        if (!supabase?.auth) {
            throw new Error("Missing Supabase client export.");
        }

        return supabase;
    } catch (error) {
        console.error("Authentication initialization:", error);

        throw new Error(
            "Unable to load the login service. Check your internet connection and supabase.js."
        );
    }
}

export async function signIn(email, password, requiredRole) {
    const supabase = await getClient();

    const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password
    });

    if (error) throw error;

    const token = data.session?.access_token;

    if (!token) {
        throw new Error("No login session was returned.");
    }

    try {
        const headers = {
            Authorization: `Bearer ${token}`
        };

        if (requiredRole === "admin") {
            const admin = await apiRequest("/api/admin/verify", {
                auth: false,
                headers
            });

            if (!admin.success || admin.admin?.role !== "admin") {
                throw new Error("Administrator access required.");
            }

            return admin.admin;
        }

        const result = await apiRequest("/api/auth/profile", {
            auth: false,
            headers
        });

        if (result.user?.role !== "customer") {
            throw new Error(
                "Please use the administrator login page for an admin account."
            );
        }

        return result.user;

    } catch (error) {
        try {
            await supabase.auth.signOut({ scope: "local" });
        } catch (logoutError) {
            console.error("Session cleanup failed:", logoutError);
        }

        throw error;
    }
}

export async function registerCustomer({
    fullName,
    email,
    phone,
    password
}) {
    const supabase = await getClient();

    const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
            data: {
                full_name: fullName,
                phone
            },
            emailRedirectTo:
                `${window.location.origin}/templates/login.html`
        }
    });

    if (error) throw error;

    return data;
}

export async function logout() {
    const supabase = await getClient();
    const { error } = await supabase.auth.signOut();

    if (error) throw error;
}