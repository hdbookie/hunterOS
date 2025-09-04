"""
Database Setup Script
Run this to initialize the Supabase database with the required schema
"""

import os
import asyncio
import asyncpg
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

async def setup_database():
    """Set up the database schema"""
    
    # Get database URL from environment
    database_url = os.getenv("DATABASE_URL")
    
    if not database_url:
        print("❌ DATABASE_URL not found in environment variables")
        print("Please add it to your .env file")
        return
    
    print("🚀 Setting up HunterOS database schema...")
    
    try:
        # Connect to database
        conn = await asyncpg.connect(database_url)
        
        # Read schema file
        with open("schema.sql", "r") as f:
            schema_sql = f.read()
        
        # Execute schema
        await conn.execute(schema_sql)
        
        print("✅ Database schema created successfully!")
        
        # Create sample data
        create_sample = input("\nCreate sample data? (y/n): ")
        if create_sample.lower() == 'y':
            await create_sample_data(conn)
        
        # Close connection
        await conn.close()
        
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure DATABASE_URL is correct in .env")
        print("2. Ensure Supabase project is running")
        print("3. Check that pgvector extension is enabled in Supabase")

async def create_sample_data(conn):
    """Create sample data for testing"""
    
    print("\n📝 Creating sample data...")
    
    try:
        # Create a test user
        user_id = await conn.fetchval(
            """
            INSERT INTO users (email, name, preferences, timezone)
            VALUES ($1, $2, $3, $4)
            RETURNING id
            """,
            "test@example.com",
            "Test User",
            {
                "workout_time": "morning",
                "fitness_level": "intermediate",
                "goals": ["strength", "endurance"]
            },
            "America/New_York"
        )
        
        print(f"✅ Created test user: {user_id}")
        
        # Create sample workouts
        await conn.execute(
            """
            INSERT INTO workouts (user_id, date, type, duration_minutes, intensity, rpe)
            VALUES 
                ($1, CURRENT_DATE - INTERVAL '1 day', 'upper', 45, 'moderate', 6),
                ($1, CURRENT_DATE - INTERVAL '2 days', 'lower', 40, 'high', 7),
                ($1, CURRENT_DATE - INTERVAL '3 days', 'cardio', 30, 'moderate', 5)
            """,
            user_id
        )
        
        print("✅ Created sample workouts")
        
        # Create sample readiness score
        await conn.execute(
            """
            INSERT INTO readiness_scores (user_id, date, score, hrv, sleep_hours, stress_level)
            VALUES ($1, CURRENT_DATE, 0.75, 55, 7.5, 4)
            """,
            user_id
        )
        
        print("✅ Created sample readiness score")
        
        # Create sample tasks
        await conn.execute(
            """
            INSERT INTO tasks (user_id, title, priority, status)
            VALUES 
                ($1, 'Complete project proposal', 'high', 'pending'),
                ($1, 'Review code changes', 'medium', 'pending'),
                ($1, 'Team meeting preparation', 'medium', 'in_progress')
            """,
            user_id
        )
        
        print("✅ Created sample tasks")
        
        # Create sample calendar events
        await conn.execute(
            """
            INSERT INTO calendar_events (user_id, title, start_time, end_time, type)
            VALUES 
                ($1, 'Team Standup', CURRENT_DATE + TIME '09:00', CURRENT_DATE + TIME '09:30', 'meeting'),
                ($1, 'Lunch Break', CURRENT_DATE + TIME '12:00', CURRENT_DATE + TIME '13:00', 'break'),
                ($1, 'Project Review', CURRENT_DATE + TIME '14:00', CURRENT_DATE + TIME '15:00', 'meeting')
            """,
            user_id
        )
        
        print("✅ Created sample calendar events")
        
        # Create sample habits
        await conn.execute(
            """
            INSERT INTO habits (user_id, name, frequency, target_count)
            VALUES 
                ($1, 'Morning Meditation', 'daily', 1),
                ($1, 'Read for 30 minutes', 'daily', 1),
                ($1, 'Weekly Review', 'weekly', 1)
            """,
            user_id
        )
        
        print("✅ Created sample habits")
        
        # Create sample goals
        await conn.execute(
            """
            INSERT INTO goals (user_id, title, category, progress)
            VALUES 
                ($1, 'Complete Marathon', 'fitness', 45),
                ($1, 'Learn Spanish', 'personal', 30),
                ($1, 'Launch Side Project', 'career', 60)
            """,
            user_id
        )
        
        print("✅ Created sample goals")
        
        print("\n🎉 Sample data created successfully!")
        print(f"Test user ID: {user_id}")
        print("You can use this ID for testing the API endpoints")
        
    except Exception as e:
        print(f"❌ Error creating sample data: {e}")

def verify_environment():
    """Verify that all required environment variables are set"""
    
    required_vars = [
        "DATABASE_URL",
        "SUPABASE_URL", 
        "SUPABASE_ANON_KEY",
        "OPENAI_API_KEY"
    ]
    
    missing = []
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    if missing:
        print("❌ Missing environment variables:")
        for var in missing:
            print(f"  - {var}")
        print("\nPlease add these to your .env file")
        return False
    
    print("✅ All required environment variables are set")
    return True

def print_setup_instructions():
    """Print setup instructions"""
    
    print("\n" + "="*60)
    print("🚀 HunterOS Database Setup")
    print("="*60)
    print("\nBefore running this script, make sure you have:")
    print("1. Created a Supabase project at https://supabase.com")
    print("2. Enabled pgvector extension in Supabase SQL Editor:")
    print("   CREATE EXTENSION IF NOT EXISTS vector;")
    print("3. Added the following to your .env file:")
    print("   - DATABASE_URL (from Supabase settings)")
    print("   - SUPABASE_URL (from Supabase settings)")
    print("   - SUPABASE_ANON_KEY (from Supabase settings)")
    print("   - OPENAI_API_KEY (for embeddings)")
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    print_setup_instructions()
    
    if verify_environment():
        proceed = input("\nProceed with database setup? (y/n): ")
        if proceed.lower() == 'y':
            asyncio.run(setup_database())
        else:
            print("Setup cancelled")
    else:
        print("\n⚠️  Please configure your environment variables first")