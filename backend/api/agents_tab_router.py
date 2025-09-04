"""
Agents Tab Frontend API Router
Frontend-optimized endpoints specifically for the Agents tab interface
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncpg
import os

from security.auth import get_current_user

router = APIRouter(prefix="/api/agents-tab", tags=["Agents Tab"])

DATABASE_URL = os.getenv('DATABASE_URL')

async def get_db_connection():
    """Get database connection"""
    return await asyncpg.connect(DATABASE_URL)

@router.get("/dashboard")
async def get_agents_dashboard(user_id: str = Depends(get_current_user)):
    """Get comprehensive dashboard data for Agents tab"""
    try:
        # Development mode fallback
        if os.getenv("ENVIRONMENT") == "development":
            # Import in-memory storage from unified_agents_router
            from api.unified_agents_router import dev_agents_storage, dev_activations_storage
            
            # Mock active agents data (from activations)
            active_agents_data = []
            for activation in dev_activations_storage:
                if activation.get('user_id') == user_id and activation.get('is_active', True):
                    # Find the corresponding agent
                    agent_id = activation.get('agent_id')
                    
                    # Check system agents
                    if agent_id in ['career-coach', 'fitness-coach', 'crossfit-coach']:
                        agent_info = {
                            'career-coach': {'name': 'Career Coach', 'description': 'Professional development and career guidance', 'category': 'career', 'icon': '💼'},
                            'fitness-coach': {'name': 'Fitness Coach', 'description': 'Personalized fitness training and workout plans', 'category': 'fitness', 'icon': '💪'},
                            'crossfit-coach': {'name': 'CrossFit Coach', 'description': 'High-intensity CrossFit training and coaching', 'category': 'fitness', 'icon': '🏋️'}
                        }.get(agent_id, {'name': 'Unknown Agent', 'description': '', 'category': 'general', 'icon': '🤖'})
                        
                        active_agents_data.append({
                            "activation_id": activation.get('activation_id', f'dev-{agent_id}'),
                            "agent_id": agent_id,
                            "name": agent_info['name'],
                            "description": agent_info['description'],
                            "category": agent_info['category'],
                            "icon": agent_info['icon'],
                            "is_custom": False,
                            "priority": activation.get('priority', 5),
                            "activated_at": activation.get('created_at', datetime.now().isoformat()),
                            "stats": {
                                "execution_count": 0,
                                "last_executed_at": None,
                                "success_rate": 1.0,
                                "executions_today": 0,
                                "status": "active"
                            }
                        })
                    else:
                        # Check custom agents
                        custom_agent = None
                        for agent in dev_agents_storage:
                            if agent.get('id') == agent_id:
                                custom_agent = agent
                                break
                        
                        if custom_agent:
                            active_agents_data.append({
                                "activation_id": activation.get('activation_id', f'dev-{agent_id}'),
                                "agent_id": agent_id,
                                "name": custom_agent.get('name', 'Custom Agent'),
                                "description": custom_agent.get('description', ''),
                                "category": custom_agent.get('category', 'general'),
                                "icon": custom_agent.get('icon', '🤖'),
                                "is_custom": True,
                                "priority": activation.get('priority', 5),
                                "activated_at": activation.get('created_at', datetime.now().isoformat()),
                                "stats": {
                                    "execution_count": 0,
                                    "last_executed_at": None,
                                    "success_rate": 1.0,
                                    "executions_today": 0,
                                    "status": "active"
                                }
                            })
            
            # Mock available agents (not yet activated)
            available_agents_data = []
            
            # Add system agents not yet activated
            system_agents = {
                'career-coach': {'name': 'Career Coach', 'description': 'Professional development and career guidance', 'category': 'career', 'icon': '💼', 'goal_categories': ['career', 'professional']},
                'fitness-coach': {'name': 'Fitness Coach', 'description': 'Personalized fitness training and workout plans', 'category': 'fitness', 'icon': '💪', 'goal_categories': ['fitness', 'health']},
                'crossfit-coach': {'name': 'CrossFit Coach', 'description': 'High-intensity CrossFit training and coaching', 'category': 'fitness', 'icon': '🏋️', 'goal_categories': ['fitness', 'crossfit']}
            }
            
            activated_agent_ids = {act.get('agent_id') for act in dev_activations_storage if act.get('user_id') == user_id and act.get('is_active', True)}
            
            for agent_id, info in system_agents.items():
                if agent_id not in activated_agent_ids:
                    available_agents_data.append({
                        "agent_id": agent_id,
                        "name": info['name'],
                        "description": info['description'],
                        "category": info['category'],
                        "icon": info['icon'],
                        "is_custom": False,
                        "goal_categories": info['goal_categories'],
                        "active_users": 0
                    })
            
            # Add custom agents not yet activated
            for agent in dev_agents_storage:
                if agent.get('id') not in activated_agent_ids and agent.get('created_by') == user_id:
                    available_agents_data.append({
                        "agent_id": agent.get('id'),
                        "name": agent.get('name', 'Custom Agent'),
                        "description": agent.get('description', ''),
                        "category": agent.get('category', 'general'),
                        "icon": agent.get('icon', '🤖'),
                        "is_custom": True,
                        "goal_categories": [],
                        "active_users": 0
                    })
            
            # Mock categories
            categories_data = [
                {"name": "fitness", "display_name": "Fitness", "total_agents": 2, "user_active_agents": len([a for a in active_agents_data if a['category'] == 'fitness'])},
                {"name": "career", "display_name": "Career", "total_agents": 1, "user_active_agents": len([a for a in active_agents_data if a['category'] == 'career'])},
                {"name": "general", "display_name": "General", "total_agents": len([a for a in available_agents_data if a['category'] == 'general']), "user_active_agents": len([a for a in active_agents_data if a['category'] == 'general'])}
            ]
            
            # Calculate summary stats
            total_active = len(active_agents_data)
            total_executions_today = 0
            avg_success_rate = 1.0
            
            return {
                "success": True,
                "total_active_agents": total_active,
                "executions_today": total_executions_today,
                "avg_success_rate": avg_success_rate,
                "available_agents_count": len(available_agents_data),
                "active_agents": active_agents_data,
                "available_agents": available_agents_data,
                "categories": categories_data,
                "execution_stats": [],
                "last_updated": datetime.now().isoformat()
            }
        
        conn = await get_db_connection()
        
        # Get user's active agents with stats
        active_agents_query = """
            SELECT 
                aa.id as activation_id,
                ai.id as agent_id,
                ai.name,
                ai.description,
                ai.category,
                ai.icon,
                ai.is_custom,
                aa.priority,
                aa.activated_at,
                aa.execution_count,
                aa.last_executed_at,
                aa.success_rate,
                aa.status,
                (SELECT COUNT(*) FROM agent_executions ae 
                 WHERE ae.agent_instance_id = ai.id AND ae.user_id = aa.user_id 
                 AND ae.created_at >= CURRENT_DATE) as executions_today
            FROM agent_activations aa
            JOIN agent_instances ai ON aa.agent_instance_id = ai.id
            WHERE aa.user_id = $1 AND aa.is_active = true
            ORDER BY aa.priority DESC, aa.activated_at DESC
        """
        
        active_agents = await conn.fetch(active_agents_query, user_id)
        
        # Get available agents (not yet activated)
        available_agents_query = """
            SELECT 
                id, name, description, category, icon, is_custom, goal_categories,
                (SELECT COUNT(*) FROM agent_activations aa 
                 WHERE aa.agent_instance_id = ai.id AND aa.is_active = true) as active_users
            FROM agent_instances ai
            WHERE ai.is_active = true 
            AND ai.id NOT IN (
                SELECT agent_instance_id FROM agent_activations 
                WHERE user_id = $1 AND is_active = true
            )
            ORDER BY active_users DESC, ai.name
            LIMIT 10
        """
        
        available_agents = await conn.fetch(available_agents_query, user_id)
        
        # Get execution stats for the last 7 days
        stats_query = """
            SELECT 
                DATE_TRUNC('day', created_at) as date,
                COUNT(*) as total_executions,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as successful_executions,
                AVG(execution_time_ms) as avg_execution_time
            FROM agent_executions 
            WHERE user_id = $1 AND created_at >= CURRENT_DATE - INTERVAL '7 days'
            GROUP BY DATE_TRUNC('day', created_at)
            ORDER BY date DESC
        """
        
        execution_stats = await conn.fetch(stats_query, user_id)
        
        # Get categories with agent counts
        categories_query = """
            SELECT 
                category,
                COUNT(*) as total_agents,
                COUNT(CASE WHEN aa.user_id = $1 AND aa.is_active = true THEN 1 END) as user_active_agents
            FROM agent_instances ai
            LEFT JOIN agent_activations aa ON ai.id = aa.agent_instance_id
            WHERE ai.is_active = true
            GROUP BY category
            ORDER BY user_active_agents DESC, total_agents DESC
        """
        
        categories = await conn.fetch(categories_query, user_id)
        
        await conn.close()
        
        # Format response
        active_agents_data = []
        for agent in active_agents:
            active_agents_data.append({
                "activation_id": str(agent['activation_id']),
                "agent_id": str(agent['agent_id']),
                "name": agent['name'],
                "description": agent['description'],
                "category": agent['category'],
                "icon": agent['icon'],
                "is_custom": agent['is_custom'],
                "priority": agent['priority'],
                "activated_at": agent['activated_at'].isoformat(),
                "stats": {
                    "execution_count": agent['execution_count'] or 0,
                    "last_executed_at": agent['last_executed_at'].isoformat() if agent['last_executed_at'] else None,
                    "success_rate": float(agent['success_rate']) if agent['success_rate'] else 1.0,
                    "executions_today": agent['executions_today'],
                    "status": agent['status']
                }
            })
        
        available_agents_data = []
        for agent in available_agents:
            available_agents_data.append({
                "agent_id": str(agent['id']),
                "name": agent['name'],
                "description": agent['description'],
                "category": agent['category'],
                "icon": agent['icon'],
                "is_custom": agent['is_custom'],
                "goal_categories": agent['goal_categories'] or [],
                "active_users": agent['active_users']
            })
        
        categories_data = []
        for cat in categories:
            categories_data.append({
                "name": cat['category'],
                "display_name": cat['category'].title().replace('_', ' '),
                "total_agents": cat['total_agents'],
                "user_active_agents": cat['user_active_agents'] or 0
            })
        
        execution_stats_data = []
        for stat in execution_stats:
            execution_stats_data.append({
                "date": stat['date'].isoformat(),
                "total_executions": stat['total_executions'],
                "successful_executions": stat['successful_executions'],
                "success_rate": (stat['successful_executions'] / stat['total_executions']) if stat['total_executions'] > 0 else 0,
                "avg_execution_time": int(stat['avg_execution_time']) if stat['avg_execution_time'] else 0
            })
        
        # Calculate summary stats
        total_active = len(active_agents_data)
        total_executions_today = sum(agent['stats']['executions_today'] for agent in active_agents_data)
        avg_success_rate = sum(agent['stats']['success_rate'] for agent in active_agents_data) / total_active if total_active > 0 else 0
        
        return {
            "success": True,
            "dashboard": {
                "summary": {
                    "total_active_agents": total_active,
                    "executions_today": total_executions_today,
                    "avg_success_rate": round(avg_success_rate, 3),
                    "available_agents_count": len(available_agents_data)
                },
                "active_agents": active_agents_data,
                "available_agents": available_agents_data,
                "categories": categories_data,
                "execution_stats": execution_stats_data,
                "last_updated": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard data: {str(e)}")

@router.get("/quick-actions")
async def get_quick_actions(user_id: str = Depends(get_current_user)):
    """Get quick action recommendations for user"""
    try:
        conn = await get_db_connection()
        
        # Get underperforming agents that might need attention
        underperforming_query = """
            SELECT 
                ai.id, ai.name, ai.icon,
                aa.success_rate, aa.execution_count, aa.last_executed_at
            FROM agent_activations aa
            JOIN agent_instances ai ON aa.agent_instance_id = ai.id
            WHERE aa.user_id = $1 AND aa.is_active = true
            AND (aa.success_rate < 0.8 OR aa.last_executed_at < CURRENT_DATE - INTERVAL '3 days')
            ORDER BY aa.success_rate ASC, aa.last_executed_at ASC
            LIMIT 3
        """
        
        underperforming = await conn.fetch(underperforming_query, user_id)
        
        # Get recommended agents based on category popularity
        recommended_query = """
            SELECT 
                ai.id, ai.name, ai.description, ai.icon, ai.category,
                COUNT(aa.id) as popularity_score
            FROM agent_instances ai
            LEFT JOIN agent_activations aa ON ai.id = aa.agent_instance_id
            WHERE ai.is_active = true 
            AND ai.id NOT IN (
                SELECT agent_instance_id FROM agent_activations 
                WHERE user_id = $1 AND is_active = true
            )
            AND ai.category IN (
                SELECT DISTINCT ai2.category 
                FROM agent_instances ai2
                JOIN agent_activations aa2 ON ai2.id = aa2.agent_instance_id
                WHERE aa2.user_id = $1 AND aa2.is_active = true
            )
            GROUP BY ai.id, ai.name, ai.description, ai.icon, ai.category
            ORDER BY popularity_score DESC, ai.name
            LIMIT 5
        """
        
        recommended = await conn.fetch(recommended_query, user_id)
        
        await conn.close()
        
        actions = []
        
        # Add quick actions for underperforming agents
        for agent in underperforming:
            if agent['success_rate'] and agent['success_rate'] < 0.8:
                actions.append({
                    "type": "optimize",
                    "title": f"Optimize {agent['name']}",
                    "description": f"Success rate: {agent['success_rate']:.1%}",
                    "icon": agent['icon'],
                    "agent_id": str(agent['id']),
                    "priority": "high"
                })
            elif agent['last_executed_at'] and agent['last_executed_at'] < datetime.now() - timedelta(days=3):
                actions.append({
                    "type": "activate",
                    "title": f"Re-engage {agent['name']}",
                    "description": f"Last used: {agent['last_executed_at'].strftime('%b %d')}",
                    "icon": agent['icon'],
                    "agent_id": str(agent['id']),
                    "priority": "medium"
                })
        
        # Add recommendations for new agents
        for agent in recommended[:3]:
            actions.append({
                "type": "discover",
                "title": f"Try {agent['name']}",
                "description": agent['description'],
                "icon": agent['icon'],
                "agent_id": str(agent['id']),
                "priority": "low"
            })
        
        return {
            "success": True,
            "quick_actions": actions
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get quick actions: {str(e)}")

@router.get("/recent-activity")
async def get_recent_activity(
    limit: int = Query(default=10, ge=1, le=50),
    user_id: str = Depends(get_current_user)
):
    """Get recent agent activity for user"""
    try:
        conn = await get_db_connection()
        
        activity_query = """
            SELECT 
                ae.id,
                ae.task_description,
                ae.status,
                ae.execution_time_ms,
                ae.started_at,
                ae.completed_at,
                ai.name as agent_name,
                ai.icon as agent_icon,
                ai.category
            FROM agent_executions ae
            JOIN agent_instances ai ON ae.agent_instance_id = ai.id
            WHERE ae.user_id = $1
            ORDER BY ae.started_at DESC
            LIMIT $2
        """
        
        activities = await conn.fetch(activity_query, user_id, limit)
        
        await conn.close()
        
        activity_data = []
        for activity in activities:
            activity_data.append({
                "id": str(activity['id']),
                "agent_name": activity['agent_name'],
                "agent_icon": activity['agent_icon'],
                "category": activity['category'],
                "task_description": activity['task_description'],
                "status": activity['status'],
                "execution_time_ms": activity['execution_time_ms'],
                "started_at": activity['started_at'].isoformat(),
                "completed_at": activity['completed_at'].isoformat() if activity['completed_at'] else None,
                "duration": activity['execution_time_ms'] if activity['execution_time_ms'] else None
            })
        
        return {
            "success": True,
            "recent_activity": activity_data
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recent activity: {str(e)}")

@router.post("/bulk-activate")
async def bulk_activate_agents(
    agent_ids: List[str],
    priority: int = 5,
    reason: str = "Bulk activation",
    user_id: str = Depends(get_current_user)
):
    """Activate multiple agents at once"""
    try:
        conn = await get_db_connection()
        
        activated = []
        errors = []
        
        for agent_id in agent_ids:
            try:
                # Check if agent exists and is not already activated
                check_query = """
                    SELECT ai.name FROM agent_instances ai
                    WHERE ai.id = $1 AND ai.is_active = true
                    AND NOT EXISTS (
                        SELECT 1 FROM agent_activations aa 
                        WHERE aa.agent_instance_id = $1 AND aa.user_id = $2 AND aa.is_active = true
                    )
                """
                
                agent_check = await conn.fetchrow(check_query, agent_id, user_id)
                
                if agent_check:
                    # Activate the agent
                    await conn.execute("""
                        INSERT INTO agent_activations (user_id, agent_instance_id, priority, activation_reason, status)
                        VALUES ($1, $2, $3, $4, 'active')
                    """, user_id, agent_id, priority, reason)
                    
                    activated.append({
                        "agent_id": agent_id,
                        "name": agent_check['name']
                    })
                else:
                    errors.append({
                        "agent_id": agent_id,
                        "error": "Agent not found or already activated"
                    })
                    
            except Exception as e:
                errors.append({
                    "agent_id": agent_id,
                    "error": str(e)
                })
        
        await conn.close()
        
        return {
            "success": True,
            "activated": activated,
            "errors": errors,
            "summary": {
                "total_requested": len(agent_ids),
                "successfully_activated": len(activated),
                "errors": len(errors)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to bulk activate agents: {str(e)}")

@router.get("/performance-insights")
async def get_performance_insights(
    days: int = Query(default=7, ge=1, le=30),
    user_id: str = Depends(get_current_user)
):
    """Get performance insights and recommendations"""
    try:
        conn = await get_db_connection()
        
        # Get performance data by agent
        performance_query = """
            SELECT 
                ai.name,
                ai.icon,
                ai.category,
                COUNT(ae.id) as total_executions,
                COUNT(CASE WHEN ae.status = 'completed' THEN 1 END) as successful_executions,
                AVG(ae.execution_time_ms) as avg_execution_time,
                MIN(ae.started_at) as first_execution,
                MAX(ae.completed_at) as last_execution
            FROM agent_instances ai
            JOIN agent_activations aa ON ai.id = aa.agent_instance_id
            LEFT JOIN agent_executions ae ON ai.id = ae.agent_instance_id 
                AND ae.user_id = aa.user_id 
                AND ae.created_at >= CURRENT_DATE - INTERVAL '%s days'
            WHERE aa.user_id = $1 AND aa.is_active = true
            GROUP BY ai.id, ai.name, ai.icon, ai.category
            ORDER BY total_executions DESC
        """ % days
        
        performance_data = await conn.fetch(performance_query, user_id)
        
        await conn.close()
        
        insights = []
        top_performers = []
        needs_attention = []
        
        for agent in performance_data:
            success_rate = (agent['successful_executions'] / agent['total_executions']) if agent['total_executions'] > 0 else 0
            avg_time = int(agent['avg_execution_time']) if agent['avg_execution_time'] else 0
            
            agent_data = {
                "name": agent['name'],
                "icon": agent['icon'],
                "category": agent['category'],
                "total_executions": agent['total_executions'],
                "success_rate": success_rate,
                "avg_execution_time": avg_time,
                "last_execution": agent['last_execution'].isoformat() if agent['last_execution'] else None
            }
            
            # Categorize agents
            if success_rate >= 0.9 and agent['total_executions'] >= 5:
                top_performers.append(agent_data)
            elif success_rate < 0.8 or avg_time > 5000:
                needs_attention.append(agent_data)
        
        # Generate insights
        if len(top_performers) > 0:
            insights.append({
                "type": "success",
                "title": f"{len(top_performers)} high-performing agents",
                "description": f"These agents have excellent success rates and consistent execution",
                "agents": [p['name'] for p in top_performers[:3]]
            })
        
        if len(needs_attention) > 0:
            insights.append({
                "type": "warning",
                "title": f"{len(needs_attention)} agents need attention",
                "description": "Consider optimizing or reviewing configuration for these agents",
                "agents": [p['name'] for p in needs_attention[:3]]
            })
        
        # Usage patterns
        total_executions = sum(agent['total_executions'] for agent in performance_data)
        if total_executions > 0:
            avg_daily = total_executions / days
            insights.append({
                "type": "info",
                "title": f"Daily agent usage: {avg_daily:.1f} executions",
                "description": f"Total of {total_executions} executions in the last {days} days"
            })
        
        return {
            "success": True,
            "insights": {
                "period_days": days,
                "summary_insights": insights,
                "top_performers": top_performers,
                "needs_attention": needs_attention,
                "total_agents_analyzed": len(performance_data)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get performance insights: {str(e)}")