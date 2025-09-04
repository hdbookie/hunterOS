#!/usr/bin/env python3
"""
Test script to verify HunterOS database connection
"""

import asyncio
import os
from dotenv import load_dotenv
from supabase import create_client, Client
from datetime import datetime

# Load environment variables
load_dotenv()

async def test_supabase_connection():
    """Test Supabase connection and basic operations"""
    
    print("🚀 Testing HunterOS Database Connection...")
    print("=" * 60)
    
    # Initialize Supabase client
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY")
    
    if not url or not key:
        print("❌ Missing SUPABASE_URL or SUPABASE_ANON_KEY in .env")
        return
    
    supabase: Client = create_client(url, key)
    
    print(f"✅ Connected to Supabase: {url}")
    print()
    
    # Test 1: Fetch user
    print("📊 Test 1: Fetching test user...")
    try:
        response = supabase.table('users').select("*").eq('email', 'hunter@hunteros.ai').execute()
        if response.data:
            user = response.data[0]
            print(f"  ✅ Found user: {user['name']} ({user['email']})")
            print(f"     ID: {user['id']}")
            print(f"     Timezone: {user['timezone']}")
            user_id = user['id']
        else:
            print("  ❌ User not found")
            return
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return
    
    print()
    
    # Test 2: Fetch workouts
    print("💪 Test 2: Fetching recent workouts...")
    try:
        response = supabase.table('workouts').select("*").eq('user_id', user_id).order('date', desc=True).limit(3).execute()
        if response.data:
            print(f"  ✅ Found {len(response.data)} workouts:")
            for workout in response.data:
                print(f"     - {workout['date']}: {workout['type']} ({workout['intensity']}) - RPE: {workout['rpe']}")
        else:
            print("  ℹ️  No workouts found")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    print()
    
    # Test 3: Fetch tasks
    print("📝 Test 3: Fetching pending tasks...")
    try:
        response = supabase.table('tasks').select("*").eq('user_id', user_id).eq('status', 'pending').execute()
        if response.data:
            print(f"  ✅ Found {len(response.data)} pending tasks:")
            for task in response.data:
                print(f"     - [{task['priority']}] {task['title']}")
        else:
            print("  ℹ️  No pending tasks")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    print()
    
    # Test 4: Today's calendar
    print("📅 Test 4: Fetching today's calendar events...")
    try:
        today = datetime.now().date().isoformat()
        response = supabase.table('calendar_events').select("*").eq('user_id', user_id).gte('start_time', f"{today}T00:00:00").lte('start_time', f"{today}T23:59:59").order('start_time').execute()
        if response.data:
            print(f"  ✅ Found {len(response.data)} events today:")
            for event in response.data:
                start = event['start_time'].split('T')[1][:5]
                end = event['end_time'].split('T')[1][:5]
                print(f"     - {start}-{end}: {event['title']} ({event['type']})")
        else:
            print("  ℹ️  No events today")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    print()
    
    # Test 5: Goals progress
    print("🎯 Test 5: Checking goals...")
    try:
        response = supabase.table('goals').select("*").eq('user_id', user_id).eq('status', 'active').execute()
        if response.data:
            print(f"  ✅ Found {len(response.data)} active goals:")
            for goal in response.data:
                print(f"     - {goal['title']}: {goal['progress']}% complete")
        else:
            print("  ℹ️  No active goals")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    print()
    
    # Test 6: Create a test daily plan
    print("🗓️ Test 6: Creating a test daily plan...")
    try:
        daily_plan = {
            'user_id': user_id,
            'date': datetime.now().date().isoformat(),
            'priorities': [
                {"area": "fitness", "priority": "high", "reasoning": "Readiness score is good"},
                {"area": "work", "priority": "high", "reasoning": "Important project deadline"},
                {"area": "learning", "priority": "medium", "reasoning": "Daily improvement"}
            ],
            'workout': {
                "type": "upper",
                "intensity": "moderate",
                "duration_minutes": 45,
                "notes": "Focus on form today"
            },
            'focus_areas': ["Complete HunterOS testing", "Upper body workout", "Team meeting prep"],
            'recommendations': [
                "💪 Moderate intensity day - perfect for technique work",
                "📅 3 meetings scheduled - batch email responses",
                "💧 Stay hydrated throughout the day"
            ]
        }
        
        # Use upsert to avoid conflicts
        response = supabase.table('daily_plans').upsert(daily_plan, on_conflict='user_id,date').execute()
        if response.data:
            print(f"  ✅ Daily plan created/updated for {daily_plan['date']}")
        else:
            print("  ❌ Failed to create daily plan")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    print()
    print("=" * 60)
    print("🎉 HunterOS Database Test Complete!")
    print()
    print("📌 Next Steps:")
    print("1. Add your OpenAI API key to .env")
    print("2. Get the DATABASE_URL from Supabase Settings > Database")
    print("3. Run: pip install -r requirements.txt")
    print("4. Start the API: python -m backend.api.main")
    print()
    print(f"Test User ID: {user_id}")
    print("Use this ID for testing the API endpoints")

if __name__ == "__main__":
    asyncio.run(test_supabase_connection())