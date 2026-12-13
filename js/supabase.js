// ==========================================
// FOODIE'S - SUPABASE CLIENT CONFIGURATION
// ==========================================

import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const SUPABASE_URL =
    "https://suvonweblftmeiafjtok.supabase.co";

const SUPABASE_PUBLISHABLE_KEY =
    "sb_publishable_giKPPXBSDs6wMy7OfKQUFg_xrsQTWNG";

// Initialize Supabase client

export const supabase = createClient(
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY,
    {
        auth: {
            persistSession: true,
            autoRefreshToken: true,
            detectSessionInUrl: true
        }
    }
);

// Support default imports

export default supabase;

// Support function-based imports

export function getSupabaseClient() {
    return supabase;
}

console.log("Foodie's Supabase client initialized successfully.");