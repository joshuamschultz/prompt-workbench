-- =====================================================
-- Database Trigger for User Signup
-- =====================================================
-- This script creates a trigger that automatically creates a profile and
-- default workspace when a new user signs up via Supabase Auth.
--
-- IMPORTANT: Execute this script in the Supabase SQL Editor AFTER:
-- 1. Running the Alembic migrations that create the tables
-- 2. Enabling RLS with 01_enable_rls.sql
--
-- How it works:
-- - When a new row is inserted into auth.users (user signs up)
-- - The trigger automatically creates:
--   1. A profile record in public.profiles
--   2. A default workspace in public.workspaces
-- =====================================================

-- =====================================================
-- Function: handle_new_user()
-- =====================================================
-- This function is called automatically by the trigger when a new user signs up.
-- It creates the necessary records in profiles and workspaces tables.
--
-- Security: SECURITY DEFINER allows this function to bypass RLS policies
-- and insert records on behalf of the new user.
-- =====================================================
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
  -- Insert a new profile for the user
  -- Uses the new user's ID and email from the auth.users table
  INSERT INTO public.profiles (id, email, created_at, updated_at)
  VALUES (
    new.id,
    new.email,
    NOW(),
    NOW()
  );

  -- Create a default workspace for the user
  -- The workspace name is set to "{email}'s Workspace"
  INSERT INTO public.workspaces (id, name, user_id, created_at, updated_at)
  VALUES (
    gen_random_uuid(),
    COALESCE(new.email, 'User') || '''s Workspace',
    new.id,
    NOW(),
    NOW()
  );

  -- Return the new record (required for AFTER INSERT triggers)
  RETURN new;
END;
$$;

-- =====================================================
-- Trigger: on_auth_user_created
-- =====================================================
-- This trigger fires AFTER a new user is inserted into auth.users.
-- It calls the handle_new_user() function to create profile and workspace.
-- =====================================================
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW
  EXECUTE FUNCTION public.handle_new_user();

-- =====================================================
-- Grant necessary permissions
-- =====================================================
-- Grant EXECUTE permission on the function to authenticated users
-- This ensures the trigger can execute properly
GRANT EXECUTE ON FUNCTION public.handle_new_user() TO authenticated;
GRANT EXECUTE ON FUNCTION public.handle_new_user() TO service_role;

-- =====================================================
-- Test the trigger (Optional)
-- =====================================================
-- To test this trigger, you can:
-- 1. Sign up a new user through your application
-- 2. Check that a profile and workspace were created:
--
-- SELECT * FROM public.profiles WHERE id = '<new_user_id>';
-- SELECT * FROM public.workspaces WHERE user_id = '<new_user_id>';
--
-- You should see one profile and one workspace for the new user.
-- =====================================================

-- =====================================================
-- Cleanup / Rollback (if needed)
-- =====================================================
-- To remove the trigger and function:
-- DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
-- DROP FUNCTION IF EXISTS public.handle_new_user();
-- =====================================================
