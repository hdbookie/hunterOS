#!/usr/bin/env python3
"""
Create all database tables for HunterOS
"""

import asyncio
import asyncpg
import os
from dotenv import load_dotenv
from colorama import init, Fore, Style

init(autoreset=True)
load_dotenv()

async def create_tables():
    """Create all required tables"""
    
    print(f"\n{Fore.CYAN}=== Creating HunterOS Database Tables ==={Style.RESET_ALL}")
    print("=" * 60)
    
    # Get database URL
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print(f"{Fore.RED}❌ DATABASE_URL not found in .env{Style.RESET_ALL}")
        return False
    
    try:
        # Connect to database
        print(f"\n{Fore.YELLOW}Connecting to database...{Style.RESET_ALL}")
        conn = await asyncpg.connect(database_url)
        
        # Enable pgvector extension
        print(f"{Fore.YELLOW}Enabling pgvector extension...{Style.RESET_ALL}")
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        print(f"{Fore.GREEN}✅ pgvector enabled{Style.RESET_ALL}")
        
        # Create users table
        print(f"\n{Fore.YELLOW}Creating users table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                preferences JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print(f"{Fore.GREEN}✅ users table created{Style.RESET_ALL}")
        
        # Create tasks table
        print(f"{Fore.YELLOW}Creating tasks table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                priority INTEGER DEFAULT 3,
                due_date TIMESTAMP WITH TIME ZONE,
                completed_at TIMESTAMP WITH TIME ZONE,
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print(f"{Fore.GREEN}✅ tasks table created{Style.RESET_ALL}")
        
        # Create schedules table
        print(f"{Fore.YELLOW}Creating schedules table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                start_time TIMESTAMP WITH TIME ZONE NOT NULL,
                end_time TIMESTAMP WITH TIME ZONE,
                location TEXT,
                metadata JSONB DEFAULT '{}'::jsonb,
                recurrence_rule TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print(f"{Fore.GREEN}✅ schedules table created{Style.RESET_ALL}")
        
        # Create workouts table
        print(f"{Fore.YELLOW}Creating workouts table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS workouts (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                workout_type TEXT NOT NULL,
                exercises JSONB NOT NULL,
                duration_minutes INTEGER,
                intensity TEXT,
                notes TEXT,
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print(f"{Fore.GREEN}✅ workouts table created{Style.RESET_ALL}")
        
        # Create agent_memories table with vector embeddings
        print(f"{Fore.YELLOW}Creating agent_memories table with vector support...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_memories (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                agent TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding vector(1536),
                importance FLOAT DEFAULT 0.5,
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                accessed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                last_accessed TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                access_count INTEGER DEFAULT 0
            )
        """)
        print(f"{Fore.GREEN}✅ memories table created with vector support{Style.RESET_ALL}")
        
        # Create memory_consolidation table
        print(f"{Fore.YELLOW}Creating memory_consolidation table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_consolidation (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                original_memories JSONB NOT NULL,
                consolidated_content TEXT NOT NULL,
                consolidation_type TEXT DEFAULT 'compression',
                metadata JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print(f"{Fore.GREEN}✅ memory_consolidation table created{Style.RESET_ALL}")
        
        # Create agent_sessions table
        print(f"{Fore.YELLOW}Creating agent_sessions table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_sessions (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                agent_type TEXT NOT NULL,
                session_data JSONB NOT NULL,
                status TEXT DEFAULT 'active',
                started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP WITH TIME ZONE
            )
        """)
        print(f"{Fore.GREEN}✅ agent_sessions table created{Style.RESET_ALL}")
        
        # Create readiness_scores table
        print(f"{Fore.YELLOW}Creating readiness_scores table...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS readiness_scores (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                hrv_score FLOAT,
                sleep_score FLOAT,
                recovery_score FLOAT,
                overall_readiness FLOAT,
                metadata JSONB DEFAULT '{}'::jsonb,
                recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print(f"{Fore.GREEN}✅ readiness_scores table created{Style.RESET_ALL}")
        
        # Create vector index for similarity search
        print(f"\n{Fore.YELLOW}Creating vector indexes...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS agent_memories_embedding_idx 
            ON agent_memories USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100)
        """)
        print(f"{Fore.GREEN}✅ Vector index created for memories{Style.RESET_ALL}")
        
        # Create other indexes
        print(f"{Fore.YELLOW}Creating performance indexes...{Style.RESET_ALL}")
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id);
            CREATE INDEX IF NOT EXISTS idx_schedules_user_id ON schedules(user_id);
            CREATE INDEX IF NOT EXISTS idx_schedules_start_time ON schedules(start_time);
            CREATE INDEX IF NOT EXISTS idx_workouts_user_id ON workouts(user_id);
            CREATE INDEX IF NOT EXISTS idx_agent_memories_user_id ON agent_memories(user_id);
            CREATE INDEX IF NOT EXISTS idx_agent_memories_agent ON agent_memories(agent);
        """)
        print(f"{Fore.GREEN}✅ Performance indexes created{Style.RESET_ALL}")
        
        # Create a test user
        print(f"\n{Fore.YELLOW}Creating test user...{Style.RESET_ALL}")
        test_user_id = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
        import json
        preferences = json.dumps({
            "fitness_level": "intermediate",
            "goals": ["strength", "endurance"],
            "timezone": "America/New_York"
        })
        await conn.execute("""
            INSERT INTO users (id, email, name, preferences)
            VALUES ($1, $2, $3, $4::jsonb)
            ON CONFLICT (id) DO UPDATE
            SET updated_at = CURRENT_TIMESTAMP
        """, test_user_id, "test@hunteros.ai", "Test User", preferences)
        print(f"{Fore.GREEN}✅ Test user created{Style.RESET_ALL}")
        
        # Get table count
        tables = await conn.fetch("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname = 'public'
        """)
        
        await conn.close()
        
        print(f"\n{Fore.GREEN}✅ Successfully created {len(tables)} tables!{Style.RESET_ALL}")
        print(f"\n{Fore.CYAN}Tables created:{Style.RESET_ALL}")
        for table in tables:
            print(f"  • {table['tablename']}")
        
        return True
        
    except Exception as e:
        print(f"\n{Fore.RED}❌ Error creating tables: {e}{Style.RESET_ALL}")
        return False

async def main():
    success = await create_tables()
    if success:
        print(f"\n{Fore.GREEN}🎉 Database setup complete!{Style.RESET_ALL}")
        print(f"\n{Fore.CYAN}Next steps:{Style.RESET_ALL}")
        print(f"1. Run: python test_full_system.py")
        print(f"2. Start API: python -m uvicorn app:app --reload")
    else:
        print(f"\n{Fore.RED}Database setup failed. Check your connection.{Style.RESET_ALL}")

if __name__ == "__main__":
    asyncio.run(main())