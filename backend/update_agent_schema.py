"""
Update database schema to support unified agent system
Merges goal-based activation with custom agent management
"""

import asyncio
import asyncpg
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')

async def update_agent_schema():
    """Update agent tables to support unified system"""
    
    conn = await asyncpg.connect(DATABASE_URL)
    
    try:
        print("🔄 Updating agent schema for unified system...")
        
        # Add columns to agent_instances to support custom agents
        print("Adding custom agent support columns to agent_instances...")
        await conn.execute("""
            ALTER TABLE agent_instances 
            ADD COLUMN IF NOT EXISTS created_by UUID,
            ADD COLUMN IF NOT EXISTS is_custom BOOLEAN DEFAULT false,
            ADD COLUMN IF NOT EXISTS agent_config JSONB DEFAULT '{}'::jsonb,
            ADD COLUMN IF NOT EXISTS personality JSONB DEFAULT '{}'::jsonb,
            ADD COLUMN IF NOT EXISTS tools TEXT[] DEFAULT '{}',
            ADD COLUMN IF NOT EXISTS data_sources JSONB DEFAULT '[]'::jsonb,
            ADD COLUMN IF NOT EXISTS triggers JSONB DEFAULT '[]'::jsonb,
            ADD COLUMN IF NOT EXISTS memory_config JSONB DEFAULT '{}'::jsonb,
            ADD COLUMN IF NOT EXISTS constraints_config JSONB DEFAULT '{}'::jsonb,
            ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active',
            ADD COLUMN IF NOT EXISTS priority INTEGER DEFAULT 5,
            ADD COLUMN IF NOT EXISTS category TEXT DEFAULT 'general',
            ADD COLUMN IF NOT EXISTS icon TEXT DEFAULT '🤖',
            ADD COLUMN IF NOT EXISTS tags TEXT[] DEFAULT '{}',
            ADD COLUMN IF NOT EXISTS version TEXT DEFAULT '1.0.0',
            ADD COLUMN IF NOT EXISTS is_public BOOLEAN DEFAULT false
        """)
        
        # Update agent_activations to support custom agents and better status tracking
        print("Enhancing agent_activations table...")
        await conn.execute("""
            ALTER TABLE agent_activations
            ADD COLUMN IF NOT EXISTS execution_count INTEGER DEFAULT 0,
            ADD COLUMN IF NOT EXISTS last_executed_at TIMESTAMP WITH TIME ZONE,
            ADD COLUMN IF NOT EXISTS success_rate FLOAT DEFAULT 1.0,
            ADD COLUMN IF NOT EXISTS avg_execution_time_ms INTEGER DEFAULT 0,
            ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active',
            ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}'::jsonb
        """)
        
        # Create agent execution history table
        print("Creating agent_executions table...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_executions (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL,
                agent_instance_id UUID NOT NULL REFERENCES agent_instances(id) ON DELETE CASCADE,
                task_description TEXT,
                input_data JSONB DEFAULT '{}'::jsonb,
                output_data JSONB DEFAULT '{}'::jsonb,
                execution_time_ms INTEGER,
                tokens_used INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                error_message TEXT,
                started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP WITH TIME ZONE,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                
                CONSTRAINT valid_status CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled'))
            )
        """)
        
        # Create agent templates table for community sharing
        print("Creating agent_templates table...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_templates (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name TEXT NOT NULL,
                description TEXT,
                category TEXT DEFAULT 'general',
                icon TEXT DEFAULT '🤖',
                template_config JSONB NOT NULL,
                created_by UUID,
                fork_count INTEGER DEFAULT 0,
                rating FLOAT DEFAULT 0.0,
                rating_count INTEGER DEFAULT 0,
                downloads INTEGER DEFAULT 0,
                tags TEXT[] DEFAULT '{}',
                is_featured BOOLEAN DEFAULT false,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create agent template forks tracking
        print("Creating agent_template_forks table...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_template_forks (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                template_id UUID NOT NULL REFERENCES agent_templates(id) ON DELETE CASCADE,
                forked_agent_id UUID NOT NULL REFERENCES agent_instances(id) ON DELETE CASCADE,
                user_id UUID NOT NULL,
                customizations JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                
                UNIQUE(template_id, forked_agent_id)
            )
        """)
        
        # Create indexes for performance
        print("Creating performance indexes...")
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_instances_created_by ON agent_instances(created_by);
            CREATE INDEX IF NOT EXISTS idx_agent_instances_category ON agent_instances(category);
            CREATE INDEX IF NOT EXISTS idx_agent_instances_is_custom ON agent_instances(is_custom);
            CREATE INDEX IF NOT EXISTS idx_agent_instances_status ON agent_instances(status);
            
            CREATE INDEX IF NOT EXISTS idx_agent_activations_user_agent ON agent_activations(user_id, agent_instance_id);
            CREATE INDEX IF NOT EXISTS idx_agent_activations_status ON agent_activations(status);
            
            CREATE INDEX IF NOT EXISTS idx_agent_executions_user_id ON agent_executions(user_id);
            CREATE INDEX IF NOT EXISTS idx_agent_executions_agent_id ON agent_executions(agent_instance_id);
            CREATE INDEX IF NOT EXISTS idx_agent_executions_status ON agent_executions(status);
            CREATE INDEX IF NOT EXISTS idx_agent_executions_created_at ON agent_executions(created_at);
            
            CREATE INDEX IF NOT EXISTS idx_agent_templates_category ON agent_templates(category);
            CREATE INDEX IF NOT EXISTS idx_agent_templates_featured ON agent_templates(is_featured);
            CREATE INDEX IF NOT EXISTS idx_agent_templates_rating ON agent_templates(rating);
        """)
        
        # Insert default system agents if they don't exist
        print("Inserting default system agents...")
        
        # Check if system agents already exist
        existing_count = await conn.fetchval("SELECT COUNT(*) FROM agent_instances WHERE is_custom = false")
        
        if existing_count == 0:
            system_agents = [
                {
                    'agent_type': 'fitness_coach',
                    'name': 'Fitness Coach',
                    'description': 'Personal fitness trainer and workout planner',
                    'goal_categories': ['fitness', 'health', 'exercise'],
                    'system_prompt': 'You are a professional fitness coach focused on helping users achieve their health and fitness goals through personalized workout plans and motivation.',
                    'category': 'health',
                    'icon': '💪'
                },
                {
                    'agent_type': 'wellness_coach', 
                    'name': 'Wellness Coach',
                    'description': 'Holistic wellness advisor for mind and body health',
                    'goal_categories': ['wellness', 'health', 'nutrition', 'sleep'],
                    'system_prompt': 'You are a wellness coach specializing in holistic health, nutrition, sleep optimization, and mental well-being.',
                    'category': 'health',
                    'icon': '🌱'
                },
                {
                    'agent_type': 'career_coach',
                    'name': 'Career Coach', 
                    'description': 'Professional development and career guidance advisor',
                    'goal_categories': ['career', 'professional', 'development'],
                    'system_prompt': 'You are a career development coach helping users advance their professional goals and navigate career challenges.',
                    'category': 'career',
                    'icon': '🎯'
                },
                {
                    'agent_type': 'schedule_manager',
                    'name': 'Schedule Manager',
                    'description': 'Time management and productivity optimization assistant', 
                    'goal_categories': ['productivity', 'organization', 'time_management'],
                    'system_prompt': 'You are a productivity expert helping users optimize their time management and daily schedules for maximum efficiency.',
                    'category': 'productivity',
                    'icon': '📅'
                }
            ]
            
            for agent in system_agents:
                await conn.execute("""
                    INSERT INTO agent_instances (
                        agent_type, name, description, goal_categories, system_prompt,
                        is_custom, category, icon, status
                    ) VALUES ($1, $2, $3, $4, $5, false, $6, $7, 'active')
                """, agent['agent_type'], agent['name'], agent['description'], 
                     agent['goal_categories'], agent['system_prompt'],
                     agent['category'], agent['icon'])
            
            print(f"✅ Inserted {len(system_agents)} default system agents")
        else:
            print(f"ℹ️  Found {existing_count} existing system agents, skipping insertion")
        
        print("✅ Agent schema update completed successfully!")
        
    except Exception as e:
        print(f"❌ Error updating agent schema: {e}")
        raise
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(update_agent_schema())