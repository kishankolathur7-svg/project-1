// ==========================================
// FOODIE'S - SUPABASE CONNECTION
// ==========================================

import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

// Paste your actual Supabase Project URL here
const SUPABASE_URL = "https://suvonweblftmeiafjtok.supabase.co";

// Paste your actual Supabase Publishable Key here
const SUPABASE_PUBLISHABLE_KEY =
  "sb_publishable_giKPPXBSDs6wMy7OfKQUFg_xrsQTWNG";

// Create Supabase client
export const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY);

console.log("Foodie's Supabase client initialized!");
