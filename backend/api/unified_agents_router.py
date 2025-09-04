"""
Unified Agent Management API Router
Merges goal-based agent activation with custom agent management
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
import json
import asyncpg
from datetime import timedelta
import os
from pathlib import Path
import fcntl

from schemas.agent_config import AgentConfig, CrewConfig, EXAMPLE_CONFIGS
from database.models import CustomAgent, CustomCrew, AgentExecution
from security.auth import get_current_user
from agents.agent_registry import AgentRegistry

router = APIRouter(prefix="/api/unified-agents", tags=["Unified Agent Management"])

# Database connection
DATABASE_URL = os.getenv('DATABASE_URL')

async def get_db_connection():
    """Get database connection"""
    return await asyncpg.connect(DATABASE_URL)

# Agent Discovery & Management

# Import dev agents storage from agents_router
from api.agents_router import dev_agents_storage

# Persistent storage for activations
ACTIVATIONS_FILE = Path(__file__).parent.parent / "data" / "dev_activations.json"

class PersistentActivationsStorage:
    """Thread-safe persistent storage for agent activations"""
    
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Ensure the storage file exists with valid JSON"""
        if not self.file_path.exists():
            self._write_data([])
    
    def _read_data(self) -> List[Dict[str, Any]]:
        """Read data from file with file locking"""
        try:
            with open(self.file_path, 'r') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_SH)  # Shared lock for reading
                content = f.read().strip()
                if not content:
                    return []
                return json.loads(content)
        except (json.JSONDecodeError, FileNotFoundError):
            print(f"⚠️ Activations file corrupted or missing, reinitializing")
            self._write_data([])
            return []
        except Exception as e:
            print(f"⚠️ Error reading activations: {e}")
            return []
    
    def _write_data(self, data: List[Dict[str, Any]]):
        """Write data to file with file locking"""
        try:
            with open(self.file_path, 'w') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # Exclusive lock for writing
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"⚠️ Error writing activations: {e}")
    
    def get_all(self) -> List[Dict[str, Any]]:
        """Get all activations"""
        return self._read_data()
    
    def add(self, activation: Dict[str, Any]):
        """Add or update an activation"""
        data = self._read_data()
        # Remove existing activation for same user/agent
        user_id = activation.get('user_id')
        agent_id = activation.get('agent_id')
        data = [a for a in data if not (a.get('user_id') == user_id and a.get('agent_id') == agent_id)]
        # Add new activation
        data.append(activation)
        self._write_data(data)
    
    def remove(self, user_id: str, agent_id: str):
        """Remove an activation"""
        data = self._read_data()
        data = [a for a in data if not (a.get('user_id') == user_id and a.get('agent_id') == agent_id)]
        self._write_data(data)
    
    def get_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Get activations for a specific user"""
        data = self._read_data()
        return [a for a in data if a.get('user_id') == user_id and a.get('is_active', True)]

# Initialize persistent storage
persistent_activations = PersistentActivationsStorage(ACTIVATIONS_FILE)

# Legacy compatibility - provide access as list-like interface
class ActivationsProxy:
    """Proxy to make persistent storage behave like the old list"""
    
    def __iter__(self):
        return iter(persistent_activations.get_all())
    
    def append(self, item):
        persistent_activations.add(item)
    
    def __setitem__(self, key, value):
        # Handle slice assignment like: storage[:] = filtered_list
        if isinstance(key, slice) and key == slice(None):
            # This pattern is used to filter out specific entries
            # The original code does: storage[:] = [a for a in storage if condition]
            # We need to replace all data with the filtered list
            persistent_activations._write_data(value)
        else:
            raise NotImplementedError("Only slice assignment supported")
    
    def __len__(self):
        return len(persistent_activations.get_all())

# Create proxy instance for backward compatibility
dev_activations_storage = ActivationsProxy()

@router.get("/discover")
async def discover_available_agents(
    category: Optional[str] = None,
    include_custom: bool = True,
    include_system: bool = True,
    user_id: str = Depends(get_current_user)
):
    """Discover all available agents (system + custom)"""
    try:
        # Development mode fallback
        if os.getenv("ENVIRONMENT") == "development":
            agents = []
            
            # Add system agents if requested
            if include_system:
                system_agents = [
                    {
                        "id": "fitness-coach",
                        "name": "Fitness Coach",
                        "description": "Your personal fitness and workout advisor",
                        "category": "health",
                        "icon": "💪",
                        "is_custom": False,
                        "is_active": True,
                        "created_by": "system"
                    },
                    {
                        "id": "career-coach", 
                        "name": "Career Coach",
                        "description": "Professional development and career guidance",
                        "category": "career",
                        "icon": "📈",
                        "is_custom": False,
                        "is_active": True,
                        "created_by": "system"
                    }
                ]
                agents.extend(system_agents)
            
            # Add custom agents if requested
            if include_custom:
                user_custom_agents = [agent for agent in dev_agents_storage if agent.get('created_by') == user_id]
                agents.extend(user_custom_agents)
            
            # Apply category filter if specified
            if category:
                agents = [agent for agent in agents if agent.get('category') == category]
                
            return {
                "agents": agents,
                "total_count": len(agents),
                "custom_count": len([a for a in agents if a.get('is_custom', False)]),
                "system_count": len([a for a in agents if not a.get('is_custom', False)]),
                "mode": "development"
            }
        
        conn = await get_db_connection()
        
        # Build query conditions
        conditions = ["is_active = true"]
        params = []
        param_count = 0
        
        if category:
            param_count += 1
            conditions.append(f"category = ${param_count}")
            params.append(category)
        
        if not include_custom:
            conditions.append("is_custom = false")
        
        if not include_system:
            conditions.append("is_custom = true")
        
        # If only custom agents requested, filter by user
        if include_custom and not include_system:
            param_count += 1
            conditions.append(f"created_by = ${param_count}")
            params.append(user_id)
        
        query = f"""
            SELECT 
                id, agent_type, name, description, category, icon, 
                is_custom, created_by, goal_categories, system_prompt,
                personality, tools, data_sources, triggers, 
                priority, tags, status, created_at
            FROM agent_instances 
            WHERE {' AND '.join(conditions)}
            ORDER BY priority DESC, created_at DESC
        """
        
        rows = await conn.fetch(query, *params)
        
        agents = []
        for row in rows:
            agent_data = {
                "id": str(row['id']),
                "type": row['agent_type'],
                "name": row['name'],
                "description": row['description'],
                "category": row['category'],
                "icon": row['icon'],
                "is_custom": row['is_custom'],
                "created_by": str(row['created_by']) if row['created_by'] else None,
                "goal_categories": row['goal_categories'] or [],
                "system_prompt": row['system_prompt'],
                "personality": row['personality'] or {},
                "tools": row['tools'] or [],
                "data_sources": row['data_sources'] or [],
                "triggers": row['triggers'] or [],
                "priority": row['priority'],
                "tags": row['tags'] or [],
                "status": row['status'],
                "created_at": row['created_at'].isoformat()
            }
            agents.append(agent_data)
        
        await conn.close()
        
        return {
            "success": True,
            "agents": agents,
            "total": len(agents),
            "filters": {
                "category": category,
                "include_custom": include_custom,
                "include_system": include_system
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to discover agents: {str(e)}")

@router.get("/my-agents")
async def get_my_agents(
    status: Optional[str] = None,
    category: Optional[str] = None,
    user_id: str = Depends(get_current_user)
):
    """Get user's activated agents with their status"""
    try:
        # Development mode fallback
        if os.getenv("ENVIRONMENT") == "development":
            # Filter activations by user_id and active status
            user_activations = [
                activation for activation in dev_activations_storage
                if activation.get('user_id') == user_id and activation.get('is_active', False)
            ]
            
            # Apply status filter if provided
            if status:
                user_activations = [a for a in user_activations if a.get('status') == status]
            
            # Convert to expected format
            agents = []
            for activation in user_activations:
                agent_data = {
                    "activation_id": activation['id'],
                    "agent_id": activation['agent_id'],
                    "type": activation['agent_type'],
                    "name": activation['agent_name'],
                    "description": f"{activation['agent_name']} - AI-powered assistant",
                    "category": "productivity",
                    "icon": "🤖",
                    "is_custom": False,
                    "goal_categories": [],
                    "personality": {},
                    "activation": {
                        "priority": activation['priority'],
                        "reason": activation['reason'],
                        "activated_at": activation['activated_at'],
                        "execution_count": 0,
                        "last_executed_at": None,
                        "success_rate": 1.0,
                        "avg_execution_time_ms": 0,
                        "status": "active"
                    }
                }
                agents.append(agent_data)
            
            return {
                "success": True,
                "agents": agents,
                "total": len(agents)
            }
        
        conn = await get_db_connection()
        
        # Get user's active agent activations with instance details
        conditions = ["aa.user_id = $1", "aa.is_active = true"]
        params = [user_id]
        param_count = 1
        
        if status:
            param_count += 1
            conditions.append(f"aa.status = ${param_count}")
            params.append(status)
        
        if category:
            param_count += 1
            conditions.append(f"ai.category = ${param_count}")
            params.append(category)
        
        query = f"""
            SELECT 
                aa.id as activation_id,
                aa.priority,
                aa.activation_reason,
                aa.activated_at,
                aa.execution_count,
                aa.last_executed_at,
                aa.success_rate,
                aa.avg_execution_time_ms,
                aa.status,
                ai.id as agent_id,
                ai.agent_type,
                ai.name,
                ai.description,
                ai.category,
                ai.icon,
                ai.is_custom,
                ai.goal_categories,
                ai.personality
            FROM agent_activations aa
            JOIN agent_instances ai ON aa.agent_instance_id = ai.id
            WHERE {' AND '.join(conditions)}
            ORDER BY aa.priority DESC, aa.activated_at DESC
        """
        
        rows = await conn.fetch(query, *params)
        
        agents = []
        for row in rows:
            agent_data = {
                "activation_id": str(row['activation_id']),
                "agent_id": str(row['agent_id']),
                "type": row['agent_type'],
                "name": row['name'],
                "description": row['description'],
                "category": row['category'],
                "icon": row['icon'],
                "is_custom": row['is_custom'],
                "goal_categories": row['goal_categories'] or [],
                "personality": row['personality'] or {},
                "activation": {
                    "priority": row['priority'],
                    "reason": row['activation_reason'],
                    "activated_at": row['activated_at'].isoformat(),
                    "execution_count": row['execution_count'] or 0,
                    "last_executed_at": row['last_executed_at'].isoformat() if row['last_executed_at'] else None,
                    "success_rate": float(row['success_rate']) if row['success_rate'] else 1.0,
                    "avg_execution_time_ms": row['avg_execution_time_ms'] or 0,
                    "status": row['status']
                }
            }
            agents.append(agent_data)
        
        await conn.close()
        
        return {
            "success": True,
            "agents": agents,
            "total": len(agents)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get user agents: {str(e)}")

@router.post("/activate/{agent_id}")
async def activate_agent(
    agent_id: str,
    priority: int = 5,
    reason: str = "Manual activation",
    user_id: str = Depends(get_current_user)
):
    """Manually activate an agent for user"""
    try:
        # Development mode fallback
        if os.getenv("ENVIRONMENT") == "development":
            # For system agents like career-coach, fitness-coach
            system_agents = {
                "career-coach": {"name": "Career Coach", "agent_type": "system"},
                "fitness-coach": {"name": "Fitness Coach", "agent_type": "system"},
                "crossfit-coach": {"name": "CrossFit Coach", "agent_type": "system"}
            }
            
            # Check if it's a system agent
            if agent_id in system_agents:
                activation_id = f"dev-activation-{agent_id}-{user_id}"
                
                # Store activation in dev_activations_storage
                activation_entry = {
                    "id": activation_id,
                    "user_id": user_id,
                    "agent_id": agent_id,
                    "agent_name": system_agents[agent_id]['name'],
                    "agent_type": system_agents[agent_id]['agent_type'],
                    "is_active": True,
                    "activated_at": datetime.now().isoformat(),
                    "priority": priority,
                    "reason": reason
                }
                
                # Remove any existing activation for this agent by this user
                dev_activations_storage[:] = [a for a in dev_activations_storage if not (a.get('user_id') == user_id and a.get('agent_id') == agent_id)]
                
                # Add new activation
                dev_activations_storage.append(activation_entry)
                
                return {
                    "success": True,
                    "activation_id": activation_id,
                    "message": f"Agent '{system_agents[agent_id]['name']}' activated successfully (development mode)"
                }
            
            # Check if it's a custom agent in memory
            custom_agent = None
            for agent in dev_agents_storage:
                if agent.get('id') == agent_id and agent.get('created_by') == user_id:
                    custom_agent = agent
                    break
            
            if custom_agent:
                activation_id = f"dev-activation-{agent_id}-{user_id}"
                
                # Store activation in dev_activations_storage
                activation_entry = {
                    "id": activation_id,
                    "user_id": user_id,
                    "agent_id": agent_id,
                    "agent_name": custom_agent['name'],
                    "agent_type": "custom",
                    "is_active": True,
                    "activated_at": datetime.now().isoformat(),
                    "priority": priority,
                    "reason": reason
                }
                
                # Remove any existing activation for this agent by this user
                dev_activations_storage[:] = [a for a in dev_activations_storage if not (a.get('user_id') == user_id and a.get('agent_id') == agent_id)]
                
                # Add new activation
                dev_activations_storage.append(activation_entry)
                
                return {
                    "success": True,
                    "activation_id": activation_id,
                    "message": f"Agent '{custom_agent['name']}' activated successfully (development mode)"
                }
            
            raise HTTPException(status_code=404, detail="Agent not found")
        
        conn = await get_db_connection()
        
        # Check if agent exists and is active
        agent_row = await conn.fetchrow("""
            SELECT id, name, agent_type FROM agent_instances 
            WHERE id = $1 AND is_active = true
        """, agent_id)
        
        if not agent_row:
            raise HTTPException(status_code=404, detail="Agent not found or inactive")
        
        # Check if already activated
        existing = await conn.fetchrow("""
            SELECT id FROM agent_activations 
            WHERE user_id = $1 AND agent_instance_id = $2 AND is_active = true
        """, user_id, agent_id)
        
        if existing:
            raise HTTPException(status_code=400, detail="Agent already activated for this user")
        
        # Activate the agent
        activation_id = await conn.fetchval("""
            INSERT INTO agent_activations (
                user_id, agent_instance_id, priority, activation_reason, status
            ) VALUES ($1, $2, $3, $4, 'active')
            RETURNING id
        """, user_id, agent_id, priority, reason)
        
        await conn.close()
        
        return {
            "success": True,
            "activation_id": str(activation_id),
            "message": f"Agent '{agent_row['name']}' activated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to activate agent: {str(e)}")

@router.post("/deactivate/{activation_id}")
async def deactivate_agent(
    activation_id: str,
    reason: str = "Manual deactivation",
    user_id: str = Depends(get_current_user)
):
    """Deactivate an agent for user"""
    try:
        conn = await get_db_connection()
        
        # Verify activation belongs to user and deactivate
        result = await conn.execute("""
            UPDATE agent_activations 
            SET is_active = false, deactivated_at = CURRENT_TIMESTAMP, status = 'inactive'
            WHERE id = $1 AND user_id = $2 AND is_active = true
        """, activation_id, user_id)
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Agent activation not found or already inactive")
        
        await conn.close()
        
        return {
            "success": True,
            "message": "Agent deactivated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to deactivate agent: {str(e)}")

# Custom Agent Creation & Management

@router.post("/create-custom")
async def create_custom_agent(
    config: AgentConfig,
    user_id: str = Depends(get_current_user)
):
    """Create a new custom agent"""
    try:
        conn = await get_db_connection()
        
        # Insert custom agent into agent_instances
        agent_id = await conn.fetchval("""
            INSERT INTO agent_instances (
                agent_type, name, description, category, icon,
                goal_categories, system_prompt, is_custom, created_by,
                personality, tools, data_sources, triggers, memory_config,
                constraints_config, priority, tags, version, is_public,
                agent_config, status
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, true, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, 'active'
            ) RETURNING id
        """, 
        config.id, config.name, config.description, config.category, config.icon,
        [], f"You are {config.name}, a {config.role}. {config.backstory}. Your goal: {config.goal}",
        user_id, config.personality.dict(), config.tools, config.data_sources,
        config.triggers, config.memory_config.dict(), 
        {
            "max_iterations": config.max_iterations,
            "timeout_seconds": config.timeout_seconds,
            "rate_limit": config.rate_limit
        },
        config.priority, config.tags, config.version, config.is_public,
        config.dict())
        
        await conn.close()
        
        return {
            "success": True,
            "agent_id": str(agent_id),
            "message": f"Custom agent '{config.name}' created successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create custom agent: {str(e)}")

@router.put("/update-custom/{agent_id}")
async def update_custom_agent(
    agent_id: str,
    config: AgentConfig,
    user_id: str = Depends(get_current_user)
):
    """Update a custom agent (only owner can update)"""
    try:
        conn = await get_db_connection()
        
        # Verify ownership
        owner_check = await conn.fetchval("""
            SELECT created_by FROM agent_instances 
            WHERE id = $1 AND is_custom = true
        """, agent_id)
        
        if not owner_check:
            raise HTTPException(status_code=404, detail="Custom agent not found")
        
        if str(owner_check) != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to update this agent")
        
        # Update agent
        await conn.execute("""
            UPDATE agent_instances SET
                name = $2, description = $3, category = $4, icon = $5,
                personality = $6, tools = $7, data_sources = $8, triggers = $9,
                memory_config = $10, constraints_config = $11, priority = $12,
                tags = $13, version = $14, is_public = $15, agent_config = $16,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = $1
        """,
        agent_id, config.name, config.description, config.category, config.icon,
        config.personality.dict(), config.tools, config.data_sources, config.triggers,
        config.memory_config.dict(),
        {
            "max_iterations": config.max_iterations,
            "timeout_seconds": config.timeout_seconds,
            "rate_limit": config.rate_limit
        },
        config.priority, config.tags, config.version, config.is_public, config.dict())
        
        await conn.close()
        
        return {
            "success": True,
            "message": f"Custom agent '{config.name}' updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update custom agent: {str(e)}")

# Agent Execution & Analytics

@router.get("/{agent_id}/analytics")
async def get_agent_analytics(
    agent_id: str,
    days: int = Query(default=30, ge=1, le=365),
    user_id: str = Depends(get_current_user)
):
    """Get analytics for an agent"""
    try:
        conn = await get_db_connection()
        
        # Get agent execution stats
        since_date = datetime.now() - timedelta(days=days)
        
        analytics_query = """
            SELECT 
                COUNT(*) as total_executions,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as successful_executions,
                AVG(execution_time_ms) as avg_execution_time,
                SUM(tokens_used) as total_tokens,
                DATE_TRUNC('day', created_at) as execution_date,
                COUNT(*) as daily_count
            FROM agent_executions 
            WHERE agent_instance_id = $1 AND user_id = $2 AND created_at >= $3
            GROUP BY DATE_TRUNC('day', created_at)
            ORDER BY execution_date DESC
        """
        
        execution_stats = await conn.fetch(analytics_query, agent_id, user_id, since_date)
        
        # Calculate totals
        total_executions = sum(row['daily_count'] for row in execution_stats)
        successful_executions = sum(row['successful_executions'] for row in execution_stats)
        success_rate = (successful_executions / total_executions) if total_executions > 0 else 0
        avg_time = sum(row['avg_execution_time'] or 0 for row in execution_stats) / len(execution_stats) if execution_stats else 0
        total_tokens = sum(row['total_tokens'] or 0 for row in execution_stats)
        
        # Get activation info
        activation_info = await conn.fetchrow("""
            SELECT priority, activation_reason, activated_at, status
            FROM agent_activations 
            WHERE agent_instance_id = $1 AND user_id = $2 AND is_active = true
        """, agent_id, user_id)
        
        await conn.close()
        
        return {
            "success": True,
            "analytics": {
                "agent_id": agent_id,
                "period_days": days,
                "total_executions": total_executions,
                "success_rate": round(success_rate, 3),
                "avg_execution_time_ms": int(avg_time),
                "total_tokens_used": int(total_tokens),
                "activation_info": {
                    "priority": activation_info['priority'] if activation_info else None,
                    "reason": activation_info['activation_reason'] if activation_info else None,
                    "activated_at": activation_info['activated_at'].isoformat() if activation_info else None,
                    "status": activation_info['status'] if activation_info else "inactive"
                },
                "execution_trend": [
                    {
                        "date": row['execution_date'].isoformat(),
                        "count": row['daily_count']
                    } for row in execution_stats
                ]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get agent analytics: {str(e)}")

# Agent Templates & Community

@router.get("/templates/featured")
async def get_featured_templates():
    """Get featured agent templates from community"""
    try:
        conn = await get_db_connection()
        
        templates = await conn.fetch("""
            SELECT 
                id, name, description, category, icon, template_config,
                fork_count, rating, rating_count, downloads, tags, created_at
            FROM agent_templates 
            WHERE is_featured = true AND is_active = true
            ORDER BY rating DESC, fork_count DESC
            LIMIT 20
        """)
        
        await conn.close()
        
        template_list = []
        for row in templates:
            template_list.append({
                "id": str(row['id']),
                "name": row['name'],
                "description": row['description'],
                "category": row['category'],
                "icon": row['icon'],
                "rating": float(row['rating']) if row['rating'] else 0.0,
                "rating_count": row['rating_count'],
                "fork_count": row['fork_count'],
                "downloads": row['downloads'],
                "tags": row['tags'] or [],
                "created_at": row['created_at'].isoformat()
            })
        
        return {
            "success": True,
            "templates": template_list
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get featured templates: {str(e)}")

@router.get("/categories")
async def get_agent_categories():
    """Get all available agent categories"""
    try:
        conn = await get_db_connection()
        
        # Get categories from both system and custom agents
        categories = await conn.fetch("""
            SELECT DISTINCT category, COUNT(*) as agent_count
            FROM agent_instances 
            WHERE is_active = true
            GROUP BY category
            ORDER BY agent_count DESC
        """)
        
        await conn.close()
        
        category_list = []
        for row in categories:
            category_list.append({
                "name": row['category'],
                "agent_count": row['agent_count'],
                "display_name": row['category'].title().replace('_', ' ')
            })
        
        return {
            "success": True,
            "categories": category_list
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get categories: {str(e)}")