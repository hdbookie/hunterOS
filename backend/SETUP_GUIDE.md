# HunterOS Setup Guide

## Current Status
- ✅ OpenAI API Key configured and working
- ✅ Project structure set up
- ✅ Agents implemented
- ⚠️ Database connection needs configuration
- ⚠️ Supabase API key needs update

## Required Configuration

### 1. Get the Correct SUPABASE_ANON_KEY

Go to: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api

1. Look for the **API Keys** section
2. Copy the **anon public** key (it should start with `eyJ...`)
3. Update the `.env` file with this key

### 2. Fix Database Connection

#### Option A: Get Connection String from Supabase
1. Go to: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/database
2. Click on the **URI** tab
3. Copy the complete connection string (it includes the password)
4. Run: `python test_simple_connection.py`
5. Paste the connection string when prompted

#### Option B: Reset Password and Use Known Connection
1. Go to: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/database
2. Reset the database password to: `BifeBluEBa1$`
3. Save the password
4. The connection string should be one of:
   - Direct: `postgresql://postgres:BifeBluEBa1$@db.cgsmfhgzddnkpaeyvhyq.supabase.co:5432/postgres`
   - Pooler: `postgresql://postgres.cgsmfhgzddnkpaeyvhyq:BifeBluEBa1$@aws-0-sa-east-1.pooler.supabase.com:6543/postgres`

## Testing the Setup

### 1. Test Individual Components
```bash
# Test Supabase client
python test_supabase_client.py

# Test database connection
python test_final.py

# Or use the interactive test
python test_simple_connection.py
```

### 2. Run Full System Test
```bash
python test_full_system.py
```

## Environment Variables Needed

Your `.env` file should have:

```env
# Correct Supabase URL
SUPABASE_URL=https://cgsmfhgzddnkpaeyvhyq.supabase.co

# Get this from the API settings page
SUPABASE_ANON_KEY=[Copy from https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api]

# Database connection (one of these formats)
DATABASE_URL=postgresql://postgres:BifeBluEBa1$@db.cgsmfhgzddnkpaeyvhyq.supabase.co:5432/postgres
# OR
DATABASE_URL=postgresql://postgres.cgsmfhgzddnkpaeyvhyq:BifeBluEBa1$@aws-0-sa-east-1.pooler.supabase.com:6543/postgres

# OpenAI key (replace with your actual key)
OPENAI_API_KEY=sk-proj-your-openai-api-key-here
```

## Project Details

- **Project ID**: cgsmfhgzddnkpaeyvhyq
- **Region**: São Paulo (sa-east-1)
- **Dashboard**: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq

## Quick Links

- [API Settings](https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api) - Get anon key
- [Database Settings](https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/database) - Get connection string
- [SQL Editor](https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/sql) - Run queries

## Next Steps

1. **Get the anon key** from the API settings
2. **Get the database connection string** from the database settings
3. **Update .env** with both values
4. **Run tests** to verify everything works
5. **Start the API** with `python -m uvicorn app:app --reload`