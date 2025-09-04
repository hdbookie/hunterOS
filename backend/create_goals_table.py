#!/usr/bin/env python3
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

async def create_goals_table():
    database_url = os.getenv("DATABASE_URL")
    conn = await asyncpg.connect(database_url)
    
    # Create goals table that the API expects
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT NOT NULL,
            metadata JSONB DEFAULT '{}'::jsonb,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    print("✅ goals table created")
    
    # Also update users table to make email nullable for backend operations
    await conn.execute("""
        ALTER TABLE users ALTER COLUMN email DROP NOT NULL;
    """)
    print("✅ users table updated - email now nullable")
    
    await conn.close()

if __name__ == "__main__":
    asyncio.run(create_goals_table())
