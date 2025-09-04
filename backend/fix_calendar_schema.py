#!/usr/bin/env python3
"""
Fix calendar_events table schema by adding missing description column
"""

import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()

async def fix_calendar_schema():
    """Add missing description column to calendar_events table"""
    
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL not found")
        return
        
    try:
        # Connect to database directly
        conn = await asyncpg.connect(database_url)
        print("✅ Connected to database")
        
        # Check if table exists and get current structure
        print("🔍 Checking current table structure...")
        
        result = await conn.fetch("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'calendar_events' 
            AND table_schema = 'public'
            ORDER BY ordinal_position;
        """)
        
        print("📋 Current columns:")
        current_columns = []
        for row in result:
            current_columns.append(row['column_name'])
            nullable = "NULL" if row['is_nullable'] == 'YES' else "NOT NULL"
            print(f"  - {row['column_name']}: {row['data_type']} ({nullable})")
        
        # Check if description column exists
        if 'description' in current_columns:
            print("✅ Description column already exists!")
            await conn.close()
            return
            
        print("\n🔧 Adding missing 'description' column...")
        
        # Add the description column
        await conn.execute("""
            ALTER TABLE calendar_events 
            ADD COLUMN IF NOT EXISTS description TEXT;
        """)
        
        print("✅ Added 'description' column successfully!")
        
        # Verify the change
        result = await conn.fetch("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'calendar_events' 
            AND table_schema = 'public'
            AND column_name = 'description';
        """)
        
        if result:
            print("✅ Verified: 'description' column now exists")
        else:
            print("❌ Failed to verify column creation")
            
        await conn.close()
        print("✅ Database connection closed")
        
    except Exception as e:
        print(f"❌ Error fixing schema: {e}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(fix_calendar_schema())