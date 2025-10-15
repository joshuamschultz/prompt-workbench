# Supabase SQL Scripts

This directory contains SQL scripts that should be executed in the Supabase SQL Editor to set up Row Level Security (RLS) policies and database triggers.

## Prerequisites

Before running these scripts, ensure you have:

1. Created a Supabase project
2. Configured the `DATABASE_URL` in your `.env` file
3. Run the Alembic migrations to create the database tables:
   ```bash
   cd backend
   source venv/bin/activate
   alembic upgrade head
   ```

## Execution Order

Execute the SQL scripts in the Supabase SQL Editor in this order:

### 1. Enable Row Level Security (RLS)

**File:** `01_enable_rls.sql`

**Purpose:**
- Enables Row Level Security on `profiles` and `workspaces` tables
- Creates RLS policies to ensure users can only access their own data

**Policies Created:**
- Users can view their own profile
- Users can update their own profile
- Users can view their own workspaces
- Users can insert, update, and delete their own workspaces

**How to Execute:**
1. Open Supabase Dashboard
2. Navigate to SQL Editor
3. Copy and paste the contents of `01_enable_rls.sql`
4. Click "Run" to execute

**Verification:**
Run this query to verify RLS is enabled:
```sql
SELECT tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
AND tablename IN ('profiles', 'workspaces');
```

Expected result shows `rowsecurity = t` for both tables.

### 2. Create User Signup Trigger

**File:** `02_user_signup_trigger.sql`

**Purpose:**
- Creates a database trigger that automatically creates a profile and default workspace when a new user signs up
- Ensures every new user has the necessary records created automatically

**What it Creates:**
- `handle_new_user()` function: Creates profile and workspace records
- `on_auth_user_created` trigger: Fires after new user insertion in auth.users

**How to Execute:**
1. Open Supabase Dashboard
2. Navigate to SQL Editor
3. Copy and paste the contents of `02_user_signup_trigger.sql`
4. Click "Run" to execute

**Verification:**
After executing this script, test by:
1. Signing up a new user through your application
2. Running these queries in SQL Editor:
```sql
SELECT * FROM public.profiles WHERE email = '<new_user_email>';
SELECT * FROM public.workspaces WHERE user_id = '<new_user_id>';
```

You should see one profile and one workspace for the new user.

## Security Notes

### Why RLS is Important

Row Level Security (RLS) ensures that users can only access their own data. Without RLS:
- Users could query any profile or workspace in the database
- This would be a critical security vulnerability

With RLS enabled:
- PostgreSQL automatically filters queries based on the current user
- Users can only see/modify data where `auth.uid() = user_id` or `auth.uid() = id`
- This happens at the database level, so it's enforced even if application code has bugs

### SECURITY DEFINER

The `handle_new_user()` function uses `SECURITY DEFINER` which allows it to bypass RLS policies. This is necessary because:
- The function needs to insert records on behalf of a newly created user
- At the time of trigger execution, the user's session may not be fully established
- Without `SECURITY DEFINER`, the inserts would fail due to RLS policies

This is safe because:
- The function only inserts records for the specific user being created
- It doesn't allow arbitrary data access
- It's a standard pattern for Supabase triggers

## Troubleshooting

### Script Execution Fails

If a script fails to execute:

1. **Check if tables exist:** Ensure you've run `alembic upgrade head` first
2. **Check for existing policies:** If re-running, you may need to drop existing policies first:
   ```sql
   DROP POLICY IF EXISTS "Users can view own profile" ON public.profiles;
   -- Repeat for other policies
   ```
3. **Check permissions:** Ensure you're logged in as the database owner in Supabase

### Trigger Not Firing

If the trigger doesn't create profiles/workspaces:

1. **Verify trigger exists:**
   ```sql
   SELECT * FROM pg_trigger WHERE tgname = 'on_auth_user_created';
   ```

2. **Check function exists:**
   ```sql
   SELECT proname FROM pg_proc WHERE proname = 'handle_new_user';
   ```

3. **View trigger logs:** Check Supabase logs for any errors

### RLS Blocking Access

If users can't access their own data:

1. **Verify RLS is enabled correctly:**
   ```sql
   SELECT * FROM pg_policies WHERE tablename IN ('profiles', 'workspaces');
   ```

2. **Check if user is authenticated:** RLS policies use `auth.uid()` which requires an authenticated user

3. **Test with service_role key:** The service role key bypasses RLS, useful for debugging

## Additional Resources

- [Supabase RLS Documentation](https://supabase.com/docs/guides/auth/row-level-security)
- [PostgreSQL RLS Documentation](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [Supabase Triggers Documentation](https://supabase.com/docs/guides/database/functions)
