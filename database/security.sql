-- ==========================================
-- FOODIE'S DATABASE SECURITY
-- ==========================================

BEGIN;

-- Enable Row Level Security

ALTER TABLE "public"."profiles"
ENABLE ROW LEVEL SECURITY;

ALTER TABLE "public"."customers"
ENABLE ROW LEVEL SECURITY;

ALTER TABLE "public"."menu_items"
ENABLE ROW LEVEL SECURITY;

ALTER TABLE "public"."orders"
ENABLE ROW LEVEL SECURITY;

ALTER TABLE "public"."order_items"
ENABLE ROW LEVEL SECURITY;

ALTER TABLE "public"."reservations"
ENABLE ROW LEVEL SECURITY;

ALTER TABLE "public"."payments"
ENABLE ROW LEVEL SECURITY;


-- Restrict direct browser access to application tables.
-- Application operations should go through Flask.

REVOKE ALL PRIVILEGES ON TABLE
    public.customers,
    public.menu_items,
    public.orders,
    public.order_items,
    public.reservations,
    public.payments
FROM PUBLIC, anon, authenticated;


-- Prevent customers from modifying their own roles.

REVOKE ALL PRIVILEGES ON TABLE public.profiles
FROM PUBLIC, anon, authenticated;


-- Allow authenticated users to read their own profile.

GRANT SELECT ON public.profiles TO authenticated;


DROP POLICY IF EXISTS foodies_read_own_profile
ON public.profiles;

CREATE POLICY foodies_read_own_profile
ON public.profiles
FOR SELECT
TO authenticated
USING (id = auth.uid());


-- Prevent broader existing SELECT policies from
-- exposing other users' profiles.

DROP POLICY IF EXISTS foodies_restrict_profile_read
ON public.profiles;

CREATE POLICY foodies_restrict_profile_read
ON public.profiles
AS RESTRICTIVE
FOR SELECT
TO authenticated
USING (id = auth.uid());


COMMIT;