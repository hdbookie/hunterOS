# How to Find Your Supabase DATABASE_URL

## Quick Steps:

1. **Go to your Supabase Dashboard**
   - Visit: https://app.supabase.com/projects
   - Select your project (should be the one you created for HunterOS)

2. **Navigate to Settings → Database**
   - Click on "Settings" in the left sidebar
   - Click on "Database" in the settings menu

3. **Find the Connection String**
   - Scroll down to "Connection string"
   - Look for the "URI" tab
   - You'll see something like:
   ```
   postgresql://postgres.[your-project-ref]:[your-password]@aws-0-us-west-1.pooler.supabase.com:6543/postgres
   ```

4. **Copy the Direct Connection String**
   - Make sure you're copying the "Direct connection" URL (not the pooler URL)
   - It should look like:
   ```
   postgresql://postgres:[your-password]@db.[your-project-ref].supabase.co:5432/postgres
   ```
   
   OR if using pooler (recommended for serverless):
   ```
   postgresql://postgres.[your-project-ref]:[your-password]@aws-0-us-west-1.pooler.supabase.com:6543/postgres
   ```

5. **Update Your .env File**
   Replace the placeholder DATABASE_URL in `/Users/hunter/hunterOS/backend/.env` with your actual URL.

## Alternative: Using Supabase CLI

If you have the Supabase CLI installed:
```bash
supabase db remote set postgresql://postgres:[your-password]@db.[your-project-ref].supabase.co:5432/postgres
```

## Important Notes:
- The password is the one you set when creating your Supabase project
- If you forgot your password, you can reset it in Settings → Database → Database Password
- Make sure to enable the pgvector extension in your Supabase dashboard (Database → Extensions → search for "vector" and enable it)

## Your Current Configuration:
✅ SUPABASE_URL is configured correctly
✅ SUPABASE_ANON_KEY is configured correctly
✅ OpenAI API key is working
❌ DATABASE_URL needs to be updated with your actual Supabase connection string

Once you update the DATABASE_URL, run the test again:
```bash
cd /Users/hunter/hunterOS/backend
python test_full_system.py
```