# 🔍 How to Find Your Supabase DATABASE_URL

## Method 1: Quick Construction (Based on your project)

Your DATABASE_URL should be:
```
postgresql://postgres.dizuhwkanbofrhrjbssd:[YOUR-PASSWORD]@aws-0-us-west-1.pooler.supabase.com:6543/postgres
```

You just need to get `[YOUR-PASSWORD]` from Supabase.

## Method 2: From Supabase Dashboard

1. **Go to your Supabase project**: https://supabase.com/dashboard/project/dizuhwkanbofrhrjbssd

2. **Navigate to Settings** (gear icon in left sidebar)

3. **Click on "Database"** in the settings menu

4. **Scroll down to "Connection string"** section

5. **Look for "URI"** under the Connection Pooling section (recommended) or Direct Connection

6. **Click "Reveal" to show the password**

7. **Copy the entire connection string**

It will look like:
```
postgresql://postgres.dizuhwkanbofrhrjbssd:[YOUR-DATABASE-PASSWORD]@aws-0-us-west-1.pooler.supabase.com:6543/postgres
```

## Method 3: Use Connection Pooling (Recommended)

For production, use the **Connection Pooling** URL:
- Mode: `Session`
- Port: `6543`

This provides better performance and connection management.

## Method 4: Direct Connection (Development)

For development/testing, you can use **Direct Connection**:
- Port: `5432`

## 🔐 Important Notes

- The password in the DATABASE_URL is different from your Supabase dashboard password
- It's a long, auto-generated string
- Keep this URL secure - it gives full database access
- Never commit it to version control

## Test Your Connection

Once you have the DATABASE_URL, update `/backend/.env` and run:

```bash
cd backend
python test_connection.py
```

This will verify the connection is working properly.