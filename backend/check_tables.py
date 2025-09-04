"""
Check existing database tables
"""
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

async def check_tables():
    try:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise Exception("DATABASE_URL not found in environment variables")
        
        conn = await asyncpg.connect(database_url)
        
        # Check what tables exist
        tables = await conn.fetch("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """)
        
        print("Existing tables:")
        for table in tables:
            print(f"  - {table['table_name']}")
        
        # Check daily_plans table specifically
        if any(t['table_name'] == 'daily_plans' for t in tables):
            columns = await conn.fetch("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'daily_plans'
                ORDER BY ordinal_position;
            """)
            print("\ndaily_plans columns:")
            for col in columns:
                print(f"  - {col['column_name']}: {col['data_type']}")
        else:
            print("\ndaily_plans table does not exist")
        
        await conn.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(check_tables())