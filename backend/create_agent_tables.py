"""
Create Agent Tables for Goal-to-Agent Binding System
Creates agent_instances, agent_activations tables and updates goals table
"""

import asyncio
import asyncpg
from dotenv import load_dotenv
import os

load_dotenv()

async def create_agent_tables():
    """Create agent tables and update goals table for agent binding"""
    
    try:
        # Connect to database using DATABASE_URL from env
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError("DATABASE_URL environment variable not set")
        
        conn = await asyncpg.connect(database_url)
        
        print("Connected to database successfully")
        
        # Create agent_instances table - stores available agent types and their configurations
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_instances (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                agent_type TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                system_prompt TEXT,
                goal_categories TEXT[] DEFAULT '{}',
                configuration JSONB DEFAULT '{}'::jsonb,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✅ Created agent_instances table")
        
        # Create agent_activations table - tracks which agents are active for each user
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_activations (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL,
                agent_instance_id UUID NOT NULL,
                goal_id UUID,
                priority INTEGER DEFAULT 1,
                is_active BOOLEAN DEFAULT true,
                activation_reason TEXT,
                activated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                deactivated_at TIMESTAMP WITH TIME ZONE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (agent_instance_id) REFERENCES agent_instances(id) ON DELETE CASCADE,
                FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE SET NULL,
                UNIQUE(user_id, agent_instance_id, goal_id)
            )
        """)
        print("✅ Created agent_activations table")
        
        # Add agent-related columns to goals table
        await conn.execute("""
            ALTER TABLE goals 
            ADD COLUMN IF NOT EXISTS assigned_agent_id UUID,
            ADD COLUMN IF NOT EXISTS agent_priority INTEGER DEFAULT 1,
            ADD COLUMN IF NOT EXISTS requires_agent BOOLEAN DEFAULT false
        """)
        print("✅ Updated goals table with agent columns")
        
        # Add foreign key constraint for assigned_agent_id
        await conn.execute("""
            DO $$ BEGIN
                ALTER TABLE goals 
                ADD CONSTRAINT fk_goals_agent_instance 
                FOREIGN KEY (assigned_agent_id) REFERENCES agent_instances(id) ON DELETE SET NULL;
            EXCEPTION
                WHEN duplicate_object THEN NULL;
            END $$;
        """)
        print("✅ Added foreign key constraint for assigned_agent_id")
        
        # Create indexes for performance
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_activations_user_id ON agent_activations(user_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_activations_active ON agent_activations(user_id, is_active)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_goals_assigned_agent ON goals(assigned_agent_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_instances_type ON agent_instances(agent_type)")
        print("✅ Created performance indexes")
        
        # Insert default agent instances
        default_agents = [
            {
                'agent_type': 'fitness_coach',
                'name': 'Fitness Coach',
                'description': 'Personal fitness and workout guidance agent',
                'goal_categories': ['fitness', 'health', 'wellness'],
                'system_prompt': 'You are a knowledgeable fitness coach focused on helping users achieve their fitness goals through personalized workout plans and motivation.'
            },
            {
                'agent_type': 'wellness_coach', 
                'name': 'Wellness Coach',
                'description': 'Sleep, nutrition, and overall wellness optimization agent',
                'goal_categories': ['wellness', 'health', 'nutrition', 'sleep'],
                'system_prompt': 'You are a wellness coach specializing in sleep optimization, nutrition guidance, and overall health improvement strategies.'
            },
            {
                'agent_type': 'schedule_manager',
                'name': 'Schedule Manager', 
                'description': 'Time management and productivity optimization agent',
                'goal_categories': ['productivity', 'time_management', 'organization'],
                'system_prompt': 'You are a schedule management expert who helps users optimize their time, manage priorities, and achieve better work-life balance.'
            },
            {
                'agent_type': 'career_coach',
                'name': 'Career Coach',
                'description': 'Professional development and career advancement agent', 
                'goal_categories': ['career', 'professional', 'skills', 'growth'],
                'system_prompt': 'You are a career development coach focused on helping users advance professionally through skill building, networking, and strategic career planning.'
            }
        ]
        
        for agent in default_agents:
            await conn.execute("""
                INSERT INTO agent_instances (agent_type, name, description, goal_categories, system_prompt)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT DO NOTHING
            """, agent['agent_type'], agent['name'], agent['description'], 
                agent['goal_categories'], agent['system_prompt'])
        
        print("✅ Inserted default agent instances")
        
        await conn.close()
        print("\n🎉 Successfully created agent tables and updated schema!")
        print("\nTables created:")
        print("- agent_instances: Available agent types and configurations")
        print("- agent_activations: User-specific agent activations tied to goals")
        print("- Updated goals table with agent assignment columns")
        
    except Exception as e:
        print(f"❌ Error creating agent tables: {e}")
        raise e

if __name__ == "__main__":
    asyncio.run(create_agent_tables())