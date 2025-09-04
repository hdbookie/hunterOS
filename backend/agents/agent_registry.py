"""
Agent Registry for Goal-to-Agent Binding System
Manages agent instances and their activation based on user goals
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import asyncpg
from datetime import datetime
import os

@dataclass
class AgentInstance:
    id: str
    agent_type: str
    name: str
    description: str
    goal_categories: List[str]
    system_prompt: str
    configuration: Dict[str, Any]
    is_active: bool

@dataclass
class AgentActivation:
    id: str
    user_id: str
    agent_instance_id: str
    goal_id: Optional[str]
    priority: int
    is_active: bool
    activation_reason: str
    activated_at: datetime
    deactivated_at: Optional[datetime] = None

class AgentRegistry:
    """Manages agent instances and user-specific agent activations"""
    
    def __init__(self, database_client):
        self.db_client = database_client
        self._agent_class_mapping = {
            'fitness_coach': 'agents.fitness_coach.FitnessCoachAgent',
            'wellness_coach': 'agents.wellness_coach.WellnessCoachAgent', 
            'schedule_manager': 'agents.schedule_manager.ScheduleManagerAgent',
            'career_coach': 'agents.career_coach.CareerCoachAgent'
        }
    
    async def get_available_agents(self) -> List[AgentInstance]:
        """Get all available agent instances from database"""
        query = """
            SELECT id, agent_type, name, description, goal_categories, 
                   system_prompt, configuration, is_active
            FROM agent_instances 
            WHERE is_active = true
            ORDER BY agent_type
        """
        
        rows = await self.db_client.fetch(query)
        agents = []
        
        for row in rows:
            agents.append(AgentInstance(
                id=str(row['id']),
                agent_type=row['agent_type'],
                name=row['name'],
                description=row['description'],
                goal_categories=row['goal_categories'] or [],
                system_prompt=row['system_prompt'],
                configuration=row['configuration'] or {},
                is_active=row['is_active']
            ))
        
        return agents
    
    async def get_user_active_agents(self, user_id: str) -> List[AgentActivation]:
        """Get all active agents for a specific user"""
        query = """
            SELECT aa.id, aa.user_id, aa.agent_instance_id, aa.goal_id,
                   aa.priority, aa.is_active, aa.activation_reason,
                   aa.activated_at, aa.deactivated_at,
                   ai.agent_type, ai.name as agent_name
            FROM agent_activations aa
            JOIN agent_instances ai ON aa.agent_instance_id = ai.id
            WHERE aa.user_id = $1 AND aa.is_active = true
            ORDER BY aa.priority DESC, aa.activated_at DESC
        """
        
        rows = await self.db_client.fetch(query, user_id)
        activations = []
        
        for row in rows:
            activations.append(AgentActivation(
                id=str(row['id']),
                user_id=str(row['user_id']),
                agent_instance_id=str(row['agent_instance_id']),
                goal_id=str(row['goal_id']) if row['goal_id'] else None,
                priority=row['priority'],
                is_active=row['is_active'],
                activation_reason=row['activation_reason'],
                activated_at=row['activated_at'],
                deactivated_at=row['deactivated_at']
            ))
        
        return activations
    
    async def activate_agents_for_goals(self, user_id: str, goals_data: Dict[str, Any]) -> List[str]:
        """Activate appropriate agents based on user's goals"""
        activated_agents = []
        
        # Get available agents
        available_agents = await self.get_available_agents()
        
        # Define goal category mappings
        goal_category_mapping = {
            'primary_focus': self._extract_categories_from_text,
            'workout_frequency': ['fitness', 'health'],
            'workout_types': ['fitness', 'health'],
            'current_fitness_level': ['fitness', 'health'],
            'sleep_target': ['wellness', 'health', 'sleep'],
            'nutrition_goals': ['wellness', 'health', 'nutrition'],
            'core_values': ['personal_development'],
            'current_challenges': self._extract_categories_from_challenges,
            'career_goals': ['career', 'professional'],
            'time_management': ['productivity', 'organization']
        }
        
        # Find matching agents for each goal category
        for goal_key, goal_value in goals_data.items():
            if not goal_value:  # Skip empty goals
                continue
                
            # Get categories for this goal
            if goal_key in goal_category_mapping:
                if callable(goal_category_mapping[goal_key]):
                    categories = goal_category_mapping[goal_key](goal_value)
                else:
                    categories = goal_category_mapping[goal_key]
                
                # Find agents that match these categories
                for agent in available_agents:
                    if any(cat in agent.goal_categories for cat in categories):
                        # Check if agent is already activated for this user
                        existing = await self._get_existing_activation(user_id, agent.id)
                        
                        if not existing:
                            # Activate the agent
                            await self._activate_agent(user_id, agent.id, goal_key, categories)
                            activated_agents.append(agent.agent_type)
        
        return activated_agents
    
    async def deactivate_agent(self, user_id: str, agent_instance_id: str, reason: str = "Manual deactivation"):
        """Deactivate an agent for a user"""
        query = """
            UPDATE agent_activations 
            SET is_active = false, deactivated_at = CURRENT_TIMESTAMP
            WHERE user_id = $1 AND agent_instance_id = $2 AND is_active = true
        """
        await self.db_client.execute(query, user_id, agent_instance_id)
    
    def _extract_categories_from_text(self, text: str) -> List[str]:
        """Extract goal categories from text using keyword matching"""
        text_lower = text.lower()
        categories = []
        
        keyword_mapping = {
            'fitness': ['fitness', 'workout', 'exercise', 'gym', 'muscle', 'strength'],
            'health': ['health', 'wellness', 'nutrition', 'diet'],
            'career': ['career', 'work', 'job', 'professional', 'business'],
            'productivity': ['productivity', 'time', 'organization', 'efficiency'],
            'personal_development': ['growth', 'learning', 'skills', 'development']
        }
        
        for category, keywords in keyword_mapping.items():
            if any(keyword in text_lower for keyword in keywords):
                categories.append(category)
        
        return categories or ['general']
    
    def _extract_categories_from_challenges(self, challenges: List[str]) -> List[str]:
        """Extract categories from a list of challenges"""
        categories = set()
        for challenge in challenges:
            challenge_categories = self._extract_categories_from_text(challenge)
            categories.update(challenge_categories)
        return list(categories)
    
    async def _get_existing_activation(self, user_id: str, agent_instance_id: str) -> Optional[AgentActivation]:
        """Check if agent is already activated for user"""
        query = """
            SELECT id FROM agent_activations 
            WHERE user_id = $1 AND agent_instance_id = $2 AND is_active = true
        """
        row = await self.db_client.fetchrow(query, user_id, agent_instance_id)
        return row is not None
    
    async def _activate_agent(self, user_id: str, agent_instance_id: str, goal_key: str, categories: List[str]):
        """Activate an agent for a user"""
        activation_reason = f"Activated for goal: {goal_key} (categories: {', '.join(categories)})"
        
        query = """
            INSERT INTO agent_activations (user_id, agent_instance_id, priority, activation_reason)
            VALUES ($1, $2, $3, $4)
        """
        
        # Set priority based on goal importance (can be customized)
        priority = self._calculate_priority(goal_key)
        
        await self.db_client.execute(query, user_id, agent_instance_id, priority, activation_reason)
    
    def _calculate_priority(self, goal_key: str) -> int:
        """Calculate agent priority based on goal type"""
        priority_mapping = {
            'primary_focus': 5,
            'current_challenges': 4,
            'workout_frequency': 3,
            'sleep_target': 3,
            'career_goals': 2,
            'core_values': 1
        }
        return priority_mapping.get(goal_key, 1)
    
    def get_agent_class_path(self, agent_type: str) -> Optional[str]:
        """Get the class path for an agent type"""
        return self._agent_class_mapping.get(agent_type)