"""
API Router for Custom Agent Management
Handles CRUD operations for user-created agents
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
import json
import asyncpg
import os
import uuid

from schemas.agent_config import AgentConfig, CrewConfig, AgentTrigger
from database.models import CustomAgent, CustomCrew, AgentExecution
from security.auth import get_current_user
from agents.dynamic_agent_loader import DynamicAgentLoader

router = APIRouter(prefix="/api/agents", tags=["Custom Agents"])

DATABASE_URL = os.getenv('DATABASE_URL')

async def get_db_connection():
    """Get database connection"""
    return await asyncpg.connect(DATABASE_URL)

# Agent CRUD Operations

# In-memory storage for development mode
dev_agents_storage = []

@router.post("/create")
async def create_agent(
    config: Dict[str, Any],  # Changed from AgentConfig to Dict for flexibility
    user_id: str = Depends(get_current_user)
):
    """Create a new custom agent"""
    try:
        # Development mode fallback - store in memory
        if os.getenv("ENVIRONMENT") == "development":
            agent_id = str(uuid.uuid4())
            agent = {
                "id": agent_id,
                "agent_type": config.get("agent_type", "custom"),
                "name": config.get("name", "Unnamed Agent"),
                "description": config.get("description", ""),
                "category": config.get("category", "general"),
                "icon": config.get("icon", "🤖"),
                "is_custom": True,
                "agent_config": config.get("agent_config", {}),
                "personality": config.get("personality", ""),
                "tools": config.get("tools", []),
                "memory_config": config.get("memory_config", {}),
                "is_active": True,
                "priority": config.get("priority", 1),
                "created_by": user_id,
                "created_at": datetime.utcnow().isoformat(),
                "status": "active"
            }
            
            dev_agents_storage.append(agent)
            
            return {
                "success": True,
                "agent": {
                    "id": agent_id,
                    "name": agent["name"],
                    "description": agent["description"],
                    "status": "created"
                },
                "message": "Agent created successfully (development mode)"
            }
        
        conn = await get_db_connection()
        
        # Generate unique agent ID
        agent_id = str(uuid.uuid4())
        
        # Insert into agent_instances table
        insert_query = """
            INSERT INTO agent_instances (
                id, agent_type, name, description, category, icon, is_custom,
                agent_config, personality, tools, memory_config,
                is_active, priority, created_by, created_at, status
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
            RETURNING id, name, description
        """
        
        # Extract data from config
        personality = config.get('personality', {})
        tools = config.get('tools', [])
        memory_config = config.get('memory_config', {})
        
        # Create full agent config for storage
        agent_config = {
            'role': config.get('role', ''),
            'goal': config.get('goal', ''),
            'backstory': config.get('backstory', ''),
        }
        
        result = await conn.fetchrow(
            insert_query,
            agent_id,                                    # id
            'custom_agent',                             # agent_type
            config.get('name', 'Untitled Agent'),       # name
            config.get('description', ''),               # description  
            config.get('category', 'general'),           # category
            config.get('icon', '🤖'),                   # icon
            True,                                        # is_custom
            json.dumps(agent_config),                   # agent_config (JSON)
            json.dumps(personality),                     # personality (JSON)
            tools,                                       # tools (TEXT[])
            json.dumps(memory_config),                  # memory_config (JSON)
            config.get('enabled', True),                # is_active
            config.get('priority', 5),                  # priority
            user_id,                                    # created_by
            datetime.now(),                             # created_at
            'active'                                    # status
        )
        
        await conn.close()
        
        agent_data = {
            "id": agent_id,
            "user_id": user_id,
            "name": config.get('name'),
            "description": config.get('description'),
            "category": config.get('category'),
            "created_at": datetime.now().isoformat(),
            "status": "created"
        }
        
        return {
            "success": True,
            "agent": agent_data,
            "message": "Agent created successfully"
        }
    except Exception as e:
        print(f"Error creating agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/list")
async def list_agents(
    category: Optional[str] = None,
    is_public: bool = False,
    user_id: str = Depends(get_current_user)
):
    """List user's agents or public templates"""
    try:
        # TODO: Query from database
        # For now, return example agents
        from schemas.agent_config import EXAMPLE_CONFIGS
        
        agents = []
        for key, config in EXAMPLE_CONFIGS.items():
            config["user_id"] = user_id
            config["created_at"] = datetime.now().isoformat()
            agents.append(config)
        
        if category:
            agents = [a for a in agents if a.get("category") == category]
        
        return {
            "success": True,
            "agents": agents,
            "total": len(agents)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{agent_id}")
async def get_agent(
    agent_id: str,
    user_id: str = Depends(get_current_user)
):
    """Get a specific agent configuration"""
    try:
        # TODO: Query from database
        # For now, return example if ID matches
        from schemas.agent_config import EXAMPLE_CONFIGS
        
        for key, config in EXAMPLE_CONFIGS.items():
            if config["id"] == agent_id:
                config["user_id"] = user_id
                return {
                    "success": True,
                    "agent": config
                }
        
        raise HTTPException(status_code=404, detail="Agent not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{agent_id}")
async def update_agent(
    agent_id: str,
    config: Dict[str, Any],
    user_id: str = Depends(get_current_user)
):
    """Update an existing agent"""
    try:
        conn = await get_db_connection()
        
        # First check if agent exists and user owns it
        agent = await conn.fetchrow("""
            SELECT id, is_custom, created_by FROM agent_instances 
            WHERE id = $1
        """, agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Only allow editing of custom agents created by the user
        if not agent['is_custom'] or str(agent['created_by']) != str(user_id):
            raise HTTPException(status_code=403, detail="You can only edit custom agents you created")
        
        # Create updated agent config
        agent_config = {
            'role': config.get('role', ''),
            'goal': config.get('goal', ''),
            'backstory': config.get('backstory', ''),
        }
        
        # Update the agent in database
        updated_agent = await conn.fetchrow("""
            UPDATE agent_instances 
            SET 
                name = $2,
                description = $3,
                category = $4,
                icon = $5,
                agent_config = $6,
                personality = $7,
                tools = $8,
                memory_config = $9,
                priority = $10,
                updated_at = $11
            WHERE id = $1
            RETURNING *
        """, 
        agent_id,
        config.get('name', 'Untitled Agent'),
        config.get('description', ''),
        config.get('category', 'general'),
        config.get('icon', '🤖'),
        json.dumps(agent_config),
        json.dumps(config.get('personality', {})),
        config.get('tools', []),
        json.dumps(config.get('memory_config', {})),
        config.get('priority', 5),
        datetime.now()
        )
        
        await conn.close()
        
        return {
            "success": True,
            "agent": dict(updated_agent),
            "message": "Agent updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{agent_id}")
async def delete_agent(
    agent_id: str,
    user_id: str = Depends(get_current_user)
):
    """Delete an agent"""
    try:
        conn = await get_db_connection()
        
        # First check if agent exists and user owns it (for custom agents) or it's a system agent
        agent = await conn.fetchrow("""
            SELECT id, is_custom, created_by FROM agent_instances 
            WHERE id = $1
        """, agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Only allow deletion of custom agents created by the user, or system agents (for deactivation)
        if agent['is_custom'] and str(agent['created_by']) != str(user_id):
            raise HTTPException(status_code=403, detail="You can only delete agents you created")
        
        # Delete agent activations first (cascade)
        await conn.execute("""
            DELETE FROM agent_activations WHERE agent_instance_id = $1 AND user_id = $2
        """, agent_id, user_id)
        
        # For custom agents, delete the agent instance itself
        if agent['is_custom']:
            await conn.execute("""
                DELETE FROM agent_instances WHERE id = $1
            """, agent_id)
            message = f"Custom agent {agent_id} deleted successfully"
        else:
            # For system agents, just remove user's activation (don't delete the agent itself)
            message = f"System agent {agent_id} deactivated successfully"
        
        await conn.close()
        
        return {
            "success": True,
            "message": message
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Agent Execution

@router.post("/{agent_id}/execute")
async def execute_agent(
    agent_id: str,
    task: Dict[str, Any],
    user_id: str = Depends(get_current_user)
):
    """Execute a custom agent with a specific task"""
    try:
        # Load agent configuration
        # TODO: Get from database
        from schemas.agent_config import EXAMPLE_CONFIGS
        
        agent_config = None
        for key, config in EXAMPLE_CONFIGS.items():
            if config["id"] == agent_id:
                agent_config = config
                break
        
        if not agent_config:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        # Create dynamic agent instance
        loader = DynamicAgentLoader()
        agent = await loader.load_agent(agent_config)
        
        # Execute task
        result = await agent.execute(task)
        
        # Log execution
        execution_record = {
            "id": f"exec_{datetime.now().timestamp()}",
            "user_id": user_id,
            "agent_id": agent_id,
            "task": task,
            "result": result,
            "status": "success",
            "executed_at": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "execution": execution_record
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "status": "failed"
        }

# Agent Templates

@router.get("/templates/featured")
async def get_featured_templates():
    """Get featured agent templates from the community"""
    try:
        # TODO: Query from database
        templates = [
            {
                "id": "tmpl_001",
                "name": "Stock Market Analyst",
                "description": "Analyzes market trends and provides investment insights",
                "category": "finance",
                "rating": 4.8,
                "fork_count": 234,
                "created_by": "expert_trader"
            },
            {
                "id": "tmpl_002",
                "name": "Meal Planner Pro",
                "description": "Creates weekly meal plans based on dietary needs",
                "category": "health",
                "rating": 4.6,
                "fork_count": 189,
                "created_by": "nutritionist_ai"
            },
            {
                "id": "tmpl_003",
                "name": "Code Reviewer",
                "description": "Reviews code for best practices and security issues",
                "category": "development",
                "rating": 4.9,
                "fork_count": 567,
                "created_by": "dev_tools"
            }
        ]
        
        return {
            "success": True,
            "templates": templates
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/templates/{template_id}/fork")
async def fork_template(
    template_id: str,
    customizations: Optional[Dict[str, Any]] = None,
    user_id: str = Depends(get_current_user)
):
    """Fork a template to create your own agent"""
    try:
        # TODO: Copy template and apply customizations
        forked_agent = {
            "id": f"agent_{datetime.now().timestamp()}",
            "user_id": user_id,
            "parent_template": template_id,
            "customizations": customizations or {},
            "created_at": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "agent": forked_agent,
            "message": "Template forked successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Agent Sharing

@router.post("/{agent_id}/share")
async def share_agent(
    agent_id: str,
    make_public: bool = True,
    as_template: bool = False,
    user_id: str = Depends(get_current_user)
):
    """Share an agent publicly or as a template"""
    try:
        # TODO: Update agent visibility in database
        return {
            "success": True,
            "agent_id": agent_id,
            "is_public": make_public,
            "is_template": as_template,
            "share_url": f"https://hunteros.ai/agents/{agent_id}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Agent Analytics

@router.get("/{agent_id}/analytics")
async def get_agent_analytics(
    agent_id: str,
    days: int = Query(default=30, ge=1, le=365),
    user_id: str = Depends(get_current_user)
):
    """Get analytics for an agent"""
    try:
        # TODO: Query execution history from database
        analytics = {
            "agent_id": agent_id,
            "period_days": days,
            "total_executions": 147,
            "success_rate": 0.92,
            "avg_execution_time_ms": 2340,
            "total_tokens_used": 45678,
            "user_satisfaction": 4.3,
            "common_tasks": [
                {"task": "portfolio_analysis", "count": 45},
                {"task": "market_research", "count": 38},
                {"task": "risk_assessment", "count": 29}
            ],
            "execution_trend": [
                {"date": "2024-01-01", "count": 5},
                {"date": "2024-01-02", "count": 8},
                {"date": "2024-01-03", "count": 3}
            ]
        }
        
        return {
            "success": True,
            "analytics": analytics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Agent Testing

@router.post("/{agent_id}/test")
async def test_agent(
    agent_id: str,
    test_task: Dict[str, Any],
    user_id: str = Depends(get_current_user)
):
    """Test an agent without recording execution"""
    try:
        # Similar to execute but doesn't save to history
        from schemas.agent_config import EXAMPLE_CONFIGS
        
        # Simulate execution
        import random
        import time
        
        start = time.time()
        # Simulate processing
        time.sleep(random.uniform(0.5, 2.0))
        
        test_result = {
            "success": True,
            "result": {
                "message": f"Test execution completed for task: {test_task.get('description', 'test')}",
                "recommendations": ["Action 1", "Action 2", "Action 3"],
                "confidence": random.uniform(0.7, 0.95)
            },
            "execution_time_ms": int((time.time() - start) * 1000),
            "tokens_used": random.randint(100, 500)
        }
        
        return test_result
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }