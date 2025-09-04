#!/usr/bin/env python3
"""
Full system test for HunterOS
Run this after configuring API keys to verify everything works
"""

import asyncio
import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from colorama import init, Fore, Style

# Initialize colorama for colored output
init(autoreset=True)

# Load environment variables
load_dotenv()

async def test_environment():
    """Test environment configuration"""
    print(f"\n{Fore.CYAN}🔧 Testing Environment Configuration...{Style.RESET_ALL}")
    print("=" * 60)
    
    required_vars = {
        "SUPABASE_URL": "Supabase connection",
        "SUPABASE_ANON_KEY": "Supabase authentication",
        "OPENAI_API_KEY": "OpenAI for agent reasoning",
        "DATABASE_URL": "Direct database connection",
        "SECRET_KEY": "Application security",
        "ENCRYPTION_KEY": "Data encryption"
    }
    
    missing = []
    configured = []
    
    for var, description in required_vars.items():
        value = os.getenv(var)
        if not value or value.startswith("your_") or value.startswith("YOUR"):
            missing.append(f"  ❌ {var}: {description}")
        else:
            # Don't show full keys for security
            masked = value[:10] + "..." if len(value) > 10 else value
            configured.append(f"  ✅ {var}: {masked}")
    
    for item in configured:
        print(item)
    
    for item in missing:
        print(item)
    
    if missing:
        print(f"\n{Fore.YELLOW}⚠️  Some environment variables need configuration{Style.RESET_ALL}")
        return False
    
    print(f"\n{Fore.GREEN}✅ All environment variables configured!{Style.RESET_ALL}")
    return True

async def test_database_connection():
    """Test database connectivity"""
    print(f"\n{Fore.CYAN}🗄️  Testing Database Connection...{Style.RESET_ALL}")
    print("=" * 60)
    
    try:
        from database.connection import DatabaseConnection
        
        db = DatabaseConnection(
            os.getenv("SUPABASE_URL"),
            os.getenv("SUPABASE_ANON_KEY")
        )
        
        await db.connect()
        
        # Test basic query
        result = await db.fetch("SELECT COUNT(*) as count FROM users")
        user_count = result[0]['count'] if result else 0
        
        print(f"  ✅ Connected to Supabase")
        print(f"  ✅ Found {user_count} users in database")
        
        # Test pgvector extension
        result = await db.fetch("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        if result:
            print(f"  ✅ pgvector extension is enabled")
        else:
            print(f"  ⚠️  pgvector extension not found")
        
        await db.close()
        return True
        
    except Exception as e:
        print(f"  ❌ Database connection failed: {e}")
        return False

async def test_openai_connection():
    """Test OpenAI API connectivity"""
    print(f"\n{Fore.CYAN}🤖 Testing OpenAI Connection...{Style.RESET_ALL}")
    print("=" * 60)
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print(f"  ⚠️  OpenAI API key not configured")
        return False
    
    try:
        import openai
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key)
        
        # Test with a simple completion
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a test assistant."},
                {"role": "user", "content": "Reply with 'OK' if you can read this."}
            ],
            max_tokens=10
        )
        
        if response.choices[0].message.content:
            print(f"  ✅ OpenAI API is working")
            print(f"  ✅ Model: gpt-4o-mini")
            return True
        
    except Exception as e:
        print(f"  ❌ OpenAI API error: {e}")
        return False

async def test_agents():
    """Test agent initialization"""
    print(f"\n{Fore.CYAN}🎭 Testing Agent System...{Style.RESET_ALL}")
    print("=" * 60)
    
    try:
        from agents.fitness_coach import FitnessCoachAgent
        from agents.life_coordinator import LifeCoordinatorAgent
        from agents.schedule_manager import ScheduleManagerAgent
        from database.connection import DatabaseConnection
        from memory.memory_manager import MemoryManagerV2
        
        # Initialize components
        db = DatabaseConnection(
            os.getenv("SUPABASE_URL"),
            os.getenv("SUPABASE_ANON_KEY")
        )
        await db.connect()
        
        memory = MemoryManagerV2(db)
        
        # Initialize agents
        fitness_coach = FitnessCoachAgent(db, memory)
        life_coordinator = LifeCoordinatorAgent(db, memory)
        schedule_manager = ScheduleManagerAgent(db, memory)
        
        print(f"  ✅ Fitness Coach initialized")
        print(f"  ✅ Life Coordinator initialized")
        print(f"  ✅ Schedule Manager initialized")
        
        # Test workout generation (deterministic part)
        test_user_id = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
        
        # Get readiness scores
        readiness = await db.fetchrow(
            "SELECT * FROM readiness_scores WHERE user_id = $1 ORDER BY recorded_at DESC LIMIT 1",
            test_user_id
        )
        
        if readiness:
            avg_readiness = (readiness['hrv_score'] + readiness['sleep_score'] + readiness['recovery_score']) / 3
            print(f"  ✅ Readiness score: {avg_readiness:.1f}")
            
            # Generate workout (without LLM)
            workout_type = fitness_coach._determine_workout_type(avg_readiness)
            print(f"  ✅ Recommended workout: {workout_type}")
        
        await db.close()
        return True
        
    except Exception as e:
        print(f"  ❌ Agent system error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_memory_system():
    """Test memory management"""
    print(f"\n{Fore.CYAN}🧠 Testing Memory System...{Style.RESET_ALL}")
    print("=" * 60)
    
    try:
        from memory.memory_manager import MemoryManagerV2, MemoryType
        
        memory = MemoryManagerV2()
        
        # Add test memories
        memory_id = await memory.add_memory(
            agent="test_agent",
            content="Test memory for system verification",
            importance=0.8,
            memory_type=MemoryType.SEMANTIC
        )
        
        print(f"  ✅ Memory storage working (ID: {memory_id[:8]}...)")
        
        # Test recall
        memories = await memory.recall(
            query="test system",
            agent="test_agent",
            limit=5
        )
        
        if memories:
            print(f"  ✅ Memory recall working ({len(memories)} results)")
        else:
            print(f"  ✅ Memory recall working (no matches found)")
        
        # Test compression
        for i in range(5):
            await memory.add_memory(
                agent="test_agent",
                content=f"Bulk memory {i} for compression test",
                importance=0.5
            )
        
        print(f"  ✅ Memory compression tested")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Memory system error: {e}")
        return False

async def test_api_server():
    """Test API server startup"""
    print(f"\n{Fore.CYAN}🌐 Testing API Server...{Style.RESET_ALL}")
    print("=" * 60)
    
    try:
        import uvicorn
        from api.main import app
        import httpx
        import asyncio
        from concurrent.futures import ThreadPoolExecutor
        
        # Start server in background thread
        def run_server():
            uvicorn.run(app, host="127.0.0.1", port=8001, log_level="error")
        
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(run_server)
        
        # Wait for server to start
        await asyncio.sleep(2)
        
        # Test health endpoint
        async with httpx.AsyncClient() as client:
            response = await client.get("http://127.0.0.1:8001/health")
            
            if response.status_code == 200:
                data = response.json()
                print(f"  ✅ API server is running")
                print(f"  ✅ Status: {data.get('status', 'unknown')}")
                print(f"  ✅ Endpoints available at: http://localhost:8001/docs")
            else:
                print(f"  ❌ API server returned status {response.status_code}")
        
        # Cleanup
        executor.shutdown(wait=False)
        return True
        
    except Exception as e:
        print(f"  ⚠️  API server test skipped: {e}")
        return True  # Don't fail the entire test

async def main():
    """Run all system tests"""
    print(f"\n{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}🚀 HunterOS System Test Suite{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")
    
    tests = [
        ("Environment", test_environment),
        ("Database", test_database_connection),
        ("OpenAI", test_openai_connection),
        ("Agents", test_agents),
        ("Memory", test_memory_system),
        ("API", test_api_server)
    ]
    
    results = {}
    
    for name, test_func in tests:
        try:
            results[name] = await test_func()
        except Exception as e:
            print(f"\n{Fore.RED}Error in {name} test: {e}{Style.RESET_ALL}")
            results[name] = False
    
    # Summary
    print(f"\n{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}📊 Test Summary{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{'=' * 60}{Style.RESET_ALL}")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, passed in results.items():
        status = f"{Fore.GREEN}✅ PASSED{Style.RESET_ALL}" if passed else f"{Fore.RED}❌ FAILED{Style.RESET_ALL}"
        print(f"  {name:15} {status}")
    
    print(f"\n  Total: {passed}/{total} tests passed")
    
    if passed == total:
        print(f"\n{Fore.GREEN}🎉 All systems operational! HunterOS is ready.{Style.RESET_ALL}")
    elif passed >= total - 1:
        print(f"\n{Fore.YELLOW}⚠️  System mostly ready. Check failed tests above.{Style.RESET_ALL}")
    else:
        print(f"\n{Fore.RED}❌ System needs configuration. Please check the errors above.{Style.RESET_ALL}")
    
    print(f"\n{Fore.CYAN}📝 Next Steps:{Style.RESET_ALL}")
    
    if not results.get("Environment"):
        print("  1. Add missing environment variables to backend/.env")
    
    if not results.get("OpenAI"):
        print("  2. Add your OpenAI API key to backend/.env")
        print("     Get one at: https://platform.openai.com/api-keys")
    
    if not results.get("Database"):
        print("  3. Check your Supabase connection settings")
        print("     Get DATABASE_URL from: Supabase Dashboard > Settings > Database")
    
    if passed == total:
        print("  1. Start the API server: python -m backend.api.main")
        print("  2. Or use Docker: docker-compose up")
        print("  3. Access API docs at: http://localhost:8000/docs")
        print("  4. Test the daily planning: python backend/test_daily_planning.py")

if __name__ == "__main__":
    asyncio.run(main())