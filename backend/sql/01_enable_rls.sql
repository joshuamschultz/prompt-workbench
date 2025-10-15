-- =====================================================
-- Row Level Security (RLS) Policies
-- =====================================================
-- This script enables Row Level Security on profiles and workspaces tables
-- and creates policies to ensure users can only access their own data.
--
-- IMPORTANT: Execute this script in the Supabase SQL Editor after running
-- the Alembic migrations that create the tables.
--
-- What is RLS?
-- Row Level Security (RLS) is a PostgreSQL feature that restricts which rows
-- a user can see or modify based on policies. This is crucial for multi-tenant
-- applications where users should only access their own data.
-- =====================================================

-- Enable Row Level Security on profiles table
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Enable Row Level Security on workspaces table
ALTER TABLE public.workspaces ENABLE ROW LEVEL SECURITY;

-- =====================================================
-- RLS Policy: Users can view own profile
-- =====================================================
-- This policy allows authenticated users to SELECT their own profile record.
-- The auth.uid() function returns the current authenticated user's ID.
CREATE POLICY "Users can view own profile"
ON public.profiles
FOR SELECT
USING (auth.uid() = id);

-- =====================================================
-- RLS Policy: Users can update own profile
-- =====================================================
-- This policy allows authenticated users to UPDATE their own profile record.
CREATE POLICY "Users can update own profile"
ON public.profiles
FOR UPDATE
USING (auth.uid() = id)
WITH CHECK (auth.uid() = id);

-- =====================================================
-- RLS Policy: Users can view own workspaces
-- =====================================================
-- This policy allows authenticated users to SELECT their own workspace records.
CREATE POLICY "Users can view own workspaces"
ON public.workspaces
FOR SELECT
USING (auth.uid() = user_id);

-- =====================================================
-- RLS Policy: Users can insert own workspaces
-- =====================================================
-- This policy allows authenticated users to INSERT workspace records
-- where they are the owner.
CREATE POLICY "Users can insert own workspaces"
ON public.workspaces
FOR INSERT
WITH CHECK (auth.uid() = user_id);

-- =====================================================
-- RLS Policy: Users can update own workspaces
-- =====================================================
-- This policy allows authenticated users to UPDATE their own workspace records.
CREATE POLICY "Users can update own workspaces"
ON public.workspaces
FOR UPDATE
USING (auth.uid() = user_id)
WITH CHECK (auth.uid() = user_id);

-- =====================================================
-- RLS Policy: Users can delete own workspaces
-- =====================================================
-- This policy allows authenticated users to DELETE their own workspace records.
CREATE POLICY "Users can delete own workspaces"
ON public.workspaces
FOR DELETE
USING (auth.uid() = user_id);

-- =====================================================
-- Verify RLS is enabled
-- =====================================================
-- Run this query to verify RLS is enabled on both tables:
-- SELECT tablename, rowsecurity
-- FROM pg_tables
-- WHERE schemaname = 'public'
-- AND tablename IN ('profiles', 'workspaces');
--
-- Expected result:
--   tablename  | rowsecurity
-- -------------+-------------
--   profiles   | t
--   workspaces | t
-- =====================================================
