"""
Apply Calendar Migration Script
Runs the calendar tables migration
"""
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

async def apply_migration():
    try:
        # Connect to database using Supabase URL
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise Exception("DATABASE_URL not found in environment variables")
        
        conn = await asyncpg.connect(database_url)
        
        # Read migration file
        migration_file = "database/migrations/003_calendar_tables.sql"
        with open(migration_file, 'r') as f:
            migration_sql = f.read()
        
        # Execute migration
        await conn.execute(migration_sql)
        
        print("✅ Calendar migration applied successfully!")
        
        await conn.close()
        
    except Exception as e:
        print(f"❌ Failed to apply calendar migration: {e}")

if __name__ == "__main__":
    asyncio.run(apply_migration())