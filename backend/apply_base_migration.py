"""
Apply Base Tables Migration Script
Creates the missing base tables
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
        migration_file = "database/migrations/000_create_base_tables.sql"
        with open(migration_file, 'r') as f:
            migration_sql = f.read()
        
        # Execute migration
        try:
            await conn.execute(migration_sql)
        except Exception as migration_error:
            print(f"Migration error details: {migration_error}")
            raise
        
        print("✅ Base tables migration applied successfully!")
        
        await conn.close()
        
    except Exception as e:
        print(f"❌ Failed to apply base tables migration: {e}")

if __name__ == "__main__":
    asyncio.run(apply_migration())