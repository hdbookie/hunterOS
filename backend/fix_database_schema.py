#!/usr/bin/env python3
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

async def fix_schema():
    database_url = os.getenv("DATABASE_URL")
    conn = await asyncpg.connect(database_url)
    
    # Fix users table - make name nullable 
    await conn.execute("""
        ALTER TABLE users ALTER COLUMN name DROP NOT NULL;
    """)
    print("✅ users table fixed - name now nullable")
    
    # Add missing status column to goals table
    await conn.execute("""
        ALTER TABLE goals ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active';
    """)
    print("✅ goals table updated - status column added")
    
    # Add priority column for goals
    await conn.execute("""
        ALTER TABLE goals ADD COLUMN IF NOT EXISTS priority INTEGER DEFAULT 1;
    """)
    print("✅ goals table updated - priority column added")
    
    await conn.close()

if __name__ == "__main__":
    asyncio.run(fix_schema())
