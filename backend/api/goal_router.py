"""
Goal Management Router
API endpoints for managing user goal profiles and life coordination
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional
from datetime import datetime
import json

from schemas.goal_profile import (
    UserGoalProfileSchema, 
    UserGoalProfileUpdate, 
    GoalContextSummary
)
from database.connection import DatabaseConnection
from database.models import UserGoalProfile
from security.auth import get_current_user
from memory.memory_manager import MemoryManagerV2, MemoryType, MemoryPriority
from agents.agent_registry import AgentRegistry
from supabase import create_client, Client
import os

router = APIRouter(prefix="/api/goals", tags=["Goal Management"])

class GoalManager:
    """Manages user goals and life coordination preferences"""
    
    def __init__(self):
        self.db_client = None
        self.memory_manager = None
        self.supabase_client = None
        self.agent_registry = None
    
    async def initialize(self):
        """Initialize database and memory manager"""
        try:
            # Initialize Supabase client as primary connection with service role key for backend operations
            supabase_url = os.getenv("SUPABASE_URL")
            supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")  # Use service role key to bypass RLS
            self.supabase_client = create_client(supabase_url, supabase_key)
            
            # Try to initialize traditional database connection as fallback
            try:
                self.db_client = DatabaseConnection()
                await self.db_client.connect()
                self.memory_manager = MemoryManagerV2(
                    database_client=self.db_client,
                    cache_client=None  # TODO: Add Redis client
                )
                # Initialize agent registry for goal-to-agent binding
                self.agent_registry = AgentRegistry(self.db_client)
            except Exception as db_error:
                print(f"Warning: Traditional DB connection failed: {db_error}")
                self.db_client = None
                self.memory_manager = None
            
            print("✅ Goal manager initialized successfully")
        except Exception as e:
            print(f"❌ Goal manager initialization error: {e}")
            # Initialize a minimal manager for basic operations
            self.db_client = None
            self.memory_manager = None
            self.supabase_client = None
    
    async def get_user_goals(self, user_id: str) -> Optional[UserGoalProfileSchema]:
        """Get user's goal profile from goals table"""
        if not self.supabase_client:
            await self.initialize()
            if not self.supabase_client:
                return None
        
        try:
            # Get all goals for the user from the goals table using Supabase
            response = self.supabase_client.table('goals').select('*').eq('user_id', user_id).order('created_at', desc=True).execute()
            results = response.data
            
            if not results:
                return None
            
            # Convert goals to profile structure
            from schemas.goal_profile import FitnessGoals, WellnessGoals, ProductivityGoals, LearningGoals, NutritionGoals, LifestyleGoals
            
            # Initialize empty goal categories
            fitness_goals = FitnessGoals()
            wellness_goals = WellnessGoals()
            productivity_goals = ProductivityGoals()
            learning_goals = LearningGoals()
            nutrition_goals = NutritionGoals()
            lifestyle_goals = LifestyleGoals()
            
            # Extract profile data from metadata
            primary_focus = None
            core_values = []
            life_vision = None
            preferences = {}
            constraints = {}
            current_challenges = []
            recent_wins = []
            goal_status = {}
            personality_type = None
            motivational_style = None
            communication_preference = None
            active_hours = {}
            workout_schedule = {}
            availability_patterns = {}
            
            # Process each goal record
            for record in results:
                category = record.get('category', '').lower()
                metadata = record.get('metadata') or {}
                
                # Extract profile-level metadata from the first record
                if not primary_focus and 'primary_focus' in metadata:
                    primary_focus = metadata['primary_focus']
                if not core_values and 'core_values' in metadata:
                    core_values = metadata['core_values']
                if not life_vision and 'life_vision' in metadata:
                    life_vision = metadata['life_vision']
                if not preferences and 'preferences' in metadata:
                    preferences = metadata['preferences']
                if not constraints and 'constraints' in metadata:
                    constraints = metadata['constraints']
                if not current_challenges and 'current_challenges' in metadata:
                    current_challenges = metadata['current_challenges']
                if not recent_wins and 'recent_wins' in metadata:
                    recent_wins = metadata['recent_wins']
                if not goal_status and 'goal_status' in metadata:
                    goal_status = metadata['goal_status']
                if not personality_type and 'personality_type' in metadata:
                    personality_type = metadata['personality_type']
                if not motivational_style and 'motivational_style' in metadata:
                    motivational_style = metadata['motivational_style']
                if not communication_preference and 'communication_preference' in metadata:
                    communication_preference = metadata['communication_preference']
                if not active_hours and 'active_hours' in metadata:
                    active_hours = metadata['active_hours']
                if not workout_schedule and 'workout_schedule' in metadata:
                    workout_schedule = metadata['workout_schedule']
                if not availability_patterns and 'availability_patterns' in metadata:
                    availability_patterns = metadata['availability_patterns']
                
                # Map goals to categories based on their category field
                title = record.get('title', '')
                description = record.get('description', '')
                
                if category in ['fitness', 'health', 'exercise']:
                    # Extract fitness-specific data from metadata
                    if 'workout_frequency' in metadata:
                        fitness_goals.workout_frequency = metadata['workout_frequency']
                    if 'workout_types' in metadata:
                        fitness_goals.workout_types = metadata['workout_types']
                    if 'strength_goals' in metadata:
                        fitness_goals.strength_goals = metadata['strength_goals']
                elif category in ['wellness', 'mental_health', 'mindfulness']:
                    if 'sleep_goals' in metadata:
                        wellness_goals.sleep_goals = metadata['sleep_goals']
                    if 'stress_management' in metadata:
                        wellness_goals.stress_management = metadata['stress_management']
                elif category in ['productivity', 'work', 'career']:
                    if 'work_schedule_preference' in metadata:
                        productivity_goals.work_schedule_preference = metadata['work_schedule_preference']
                    if 'productivity_tools' in metadata:
                        productivity_goals.productivity_tools = metadata['productivity_tools']
            
            goal_profile = UserGoalProfileSchema(
                fitness_goals=fitness_goals,
                wellness_goals=wellness_goals,
                productivity_goals=productivity_goals,
                learning_goals=learning_goals,
                nutrition_goals=nutrition_goals,
                lifestyle_goals=lifestyle_goals,
                primary_focus=primary_focus,
                core_values=core_values,
                life_vision=life_vision,
                preferences=preferences,
                constraints=constraints,
                current_challenges=current_challenges,
                recent_wins=recent_wins,
                goal_status=goal_status,
                personality_type=personality_type,
                motivational_style=motivational_style,
                communication_preference=communication_preference,
                active_hours=active_hours,
                workout_schedule=workout_schedule,
                availability_patterns=availability_patterns
            )
            
            return goal_profile
            
        except Exception as e:
            print(f"Error getting user goals: {e}")
            return None
    
    async def save_user_goals(self, user_id: str, goals: UserGoalProfileSchema) -> bool:
        """Save user's goal profile to goals table"""
        if not self.supabase_client:
            await self.initialize()
            if not self.supabase_client:
                return False
        
        try:
            # Ensure user exists in users table first
            try:
                # Try to insert user if not exists
                user_result = self.supabase_client.table('users').upsert({
                    'id': user_id,
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }, on_conflict='id').execute()
                print(f"User ensured in database: {user_id}")
            except Exception as user_error:
                print(f"Warning: Could not ensure user exists: {user_error}")
            
            # Clear existing goals for user using Supabase
            self.supabase_client.table('goals').delete().eq('user_id', user_id).execute()
            
            # Prepare metadata with profile-level information
            profile_metadata = {
                'primary_focus': goals.primary_focus,
                'core_values': goals.core_values,
                'life_vision': goals.life_vision,
                'preferences': goals.preferences,
                'constraints': goals.constraints,
                'current_challenges': goals.current_challenges,
                'recent_wins': goals.recent_wins,
                'goal_status': goals.goal_status,
                'personality_type': goals.personality_type,
                'motivational_style': goals.motivational_style,
                'communication_preference': goals.communication_preference,
                'active_hours': goals.active_hours,
                'workout_schedule': goals.workout_schedule,
                'availability_patterns': goals.availability_patterns
            }
            
            goals_to_insert = []
            
            # Convert fitness goals to records
            if goals.fitness_goals and any(goals.fitness_goals.dict().values()):
                fitness_metadata = profile_metadata.copy()
                fitness_metadata.update(goals.fitness_goals.dict())
                goals_to_insert.append({
                    'title': 'Fitness Goals',
                    'description': f'Workout frequency: {goals.fitness_goals.workout_frequency}, Types: {", ".join(goals.fitness_goals.workout_types) if goals.fitness_goals.workout_types else "Not specified"}',
                    'category': 'fitness',
                    'metadata': fitness_metadata
                })
            
            # Convert wellness goals to records
            if goals.wellness_goals and any(goals.wellness_goals.dict().values()):
                wellness_metadata = profile_metadata.copy()
                wellness_metadata.update(goals.wellness_goals.dict())
                goals_to_insert.append({
                    'title': 'Wellness Goals',
                    'description': f'Sleep and mental health goals',
                    'category': 'wellness',
                    'metadata': wellness_metadata
                })
            
            # Convert productivity goals to records
            if goals.productivity_goals and any(goals.productivity_goals.dict().values()):
                productivity_metadata = profile_metadata.copy()
                productivity_metadata.update(goals.productivity_goals.dict())
                goals_to_insert.append({
                    'title': 'Productivity Goals',
                    'description': f'Work schedule and productivity improvements',
                    'category': 'productivity',
                    'metadata': productivity_metadata
                })
            
            # Convert learning goals to records
            if goals.learning_goals and any(goals.learning_goals.dict().values()):
                learning_metadata = profile_metadata.copy()
                learning_metadata.update(goals.learning_goals.dict())
                goals_to_insert.append({
                    'title': 'Learning Goals',
                    'description': f'Skills to develop and learning objectives',
                    'category': 'learning',
                    'metadata': learning_metadata
                })
            
            # Convert nutrition goals to records
            if goals.nutrition_goals and any(goals.nutrition_goals.dict().values()):
                nutrition_metadata = profile_metadata.copy()
                nutrition_metadata.update(goals.nutrition_goals.dict())
                goals_to_insert.append({
                    'title': 'Nutrition Goals',
                    'description': f'Diet and nutrition objectives',
                    'category': 'nutrition',
                    'metadata': nutrition_metadata
                })
            
            # Convert lifestyle goals to records
            if goals.lifestyle_goals and any(goals.lifestyle_goals.dict().values()):
                lifestyle_metadata = profile_metadata.copy()
                lifestyle_metadata.update(goals.lifestyle_goals.dict())
                goals_to_insert.append({
                    'title': 'Lifestyle Goals',
                    'description': f'General life improvements and habits',
                    'category': 'lifestyle',
                    'metadata': lifestyle_metadata
                })
            
            # If no specific category goals, create a general profile record
            if not goals_to_insert:
                goals_to_insert.append({
                    'title': 'Personal Profile',
                    'description': f'Primary focus: {goals.primary_focus or "Not specified"}',
                    'category': 'general',
                    'metadata': profile_metadata
                })
            
            # Insert all goals using Supabase
            for goal_data in goals_to_insert:
                self.supabase_client.table('goals').insert({
                    'user_id': user_id,
                    'title': goal_data['title'],
                    'description': goal_data['description'],
                    'category': goal_data['category'],
                    'status': 'active',
                    'metadata': goal_data['metadata']
                }).execute()
            
            # Store goals as high-priority memories
            if self.memory_manager:
                try:
                    await self._store_goals_as_memories(user_id, goals)
                except Exception as mem_error:
                    print(f"Warning: Memory storage failed: {mem_error}")
            
            # Activate appropriate agents based on goals
            if self.agent_registry:
                try:
                    # Convert goals schema to dict for agent activation
                    goals_data = {}
                    if goals.primary_focus:
                        goals_data['primary_focus'] = goals.primary_focus
                    if goals.fitness_goals:
                        goals_data.update({
                            'workout_frequency': goals.fitness_goals.workout_frequency,
                            'workout_types': goals.fitness_goals.workout_types,
                            'current_fitness_level': goals.fitness_goals.current_fitness_level
                        })
                    if goals.wellness_goals:
                        goals_data.update({
                            'sleep_target': goals.wellness_goals.sleep_target
                        })
                    if goals.current_challenges:
                        goals_data['current_challenges'] = goals.current_challenges
                    if goals.core_values:
                        goals_data['core_values'] = goals.core_values
                    
                    activated_agents = await self.agent_registry.activate_agents_for_goals(user_id, goals_data)
                    print(f"✅ Activated agents for user {user_id}: {activated_agents}")
                except Exception as agent_error:
                    print(f"Warning: Agent activation failed: {agent_error}")
            
            print(f"✅ Saved {len(goals_to_insert)} goal records for user {user_id}")
            return True
            
        except Exception as e:
            print(f"Error saving user goals: {e}")
            return False
    
    async def _store_goals_as_memories(self, user_id: str, goals: UserGoalProfileSchema):
        """Store user goals as high-importance memories"""
        try:
            # Primary focus memory
            if goals.primary_focus:
                await self.memory_manager.add_memory(
                    agent="orchestrator",
                    content=f"User's primary focus: {goals.primary_focus}",
                    importance=MemoryPriority.CRITICAL.value,
                    memory_type=MemoryType.SEMANTIC,
                    metadata={"user_id": user_id, "type": "primary_focus"}
                )
            
            # Core values memory
            if goals.core_values:
                values_text = ", ".join(goals.core_values)
                await self.memory_manager.add_memory(
                    agent="orchestrator",
                    content=f"User's core values: {values_text}",
                    importance=MemoryPriority.HIGH.value,
                    memory_type=MemoryType.SEMANTIC,
                    metadata={"user_id": user_id, "type": "core_values"}
                )
            
            # Life vision memory
            if goals.life_vision:
                await self.memory_manager.add_memory(
                    agent="orchestrator",
                    content=f"User's life vision: {goals.life_vision}",
                    importance=MemoryPriority.HIGH.value,
                    memory_type=MemoryType.SEMANTIC,
                    metadata={"user_id": user_id, "type": "life_vision"}
                )
            
            # Category-specific goal memories
            goal_categories = {
                "fitness": goals.fitness_goals,
                "wellness": goals.wellness_goals,
                "productivity": goals.productivity_goals,
                "learning": goals.learning_goals,
                "nutrition": goals.nutrition_goals,
                "lifestyle": goals.lifestyle_goals
            }
            
            for category, goal_data in goal_categories.items():
                if goal_data and any(goal_data.dict().values()):
                    # Create summary of goals in this category
                    goal_summary = self._summarize_category_goals(category, goal_data)
                    if goal_summary:
                        await self.memory_manager.add_memory(
                            agent="orchestrator",
                            content=f"User's {category} goals: {goal_summary}",
                            importance=MemoryPriority.HIGH.value,
                            memory_type=MemoryType.SEMANTIC,
                            metadata={"user_id": user_id, "type": f"{category}_goals"}
                        )
        
        except Exception as e:
            print(f"Error storing goals as memories: {e}")
    
    def _summarize_category_goals(self, category: str, goal_data) -> str:
        """Create a text summary of goals in a category"""
        try:
            goal_dict = goal_data.dict()
            summary_parts = []
            
            for key, value in goal_dict.items():
                if value:
                    if isinstance(value, list) and value:
                        summary_parts.append(f"{key}: {', '.join(value)}")
                    elif isinstance(value, dict) and value:
                        # For dict values, create a brief summary
                        dict_summary = ", ".join([f"{k}: {v}" for k, v in value.items() if v])
                        if dict_summary:
                            summary_parts.append(f"{key}: {dict_summary}")
                    elif isinstance(value, str):
                        summary_parts.append(f"{key}: {value}")
            
            return "; ".join(summary_parts)
        
        except Exception:
            return ""
    
    async def get_goal_context_summary(self, user_id: str) -> GoalContextSummary:
        """Get a concise summary of user goals for chat context"""
        goals = await self.get_user_goals(user_id)
        
        if not goals:
            return GoalContextSummary()
        
        # Extract key goals from all categories
        key_goals = []
        if goals.primary_focus:
            key_goals.append(f"Primary focus: {goals.primary_focus}")
        
        # Add specific goals from each category
        if goals.fitness_goals.workout_frequency:
            key_goals.append(f"Fitness: {goals.fitness_goals.workout_frequency}")
        
        if goals.productivity_goals.work_schedule_preference:
            key_goals.append(f"Work: {goals.productivity_goals.work_schedule_preference}")
        
        if goals.learning_goals.skills_to_develop:
            key_goals.append(f"Learning: {', '.join(goals.learning_goals.skills_to_develop[:2])}")
        
        return GoalContextSummary(
            primary_focus=goals.primary_focus,
            key_goals=key_goals[:5],  # Limit to top 5 for context
            current_challenges=goals.current_challenges[:3],
            recent_wins=goals.recent_wins[-3:],  # Last 3 wins
            communication_style=goals.communication_preference,
            motivational_approach=goals.motivational_style
        )
    
    async def update_calendar_context(self, user_id: str, calendar_insights: Dict[str, Any]):
        """Update goal context with calendar insights for better habit understanding"""
        try:
            if not self.memory_manager:
                return
            
            # Store calendar insights as memories
            meeting_patterns = calendar_insights.get('meeting_patterns', {})
            if meeting_patterns:
                await self.memory_manager.add_memory(
                    agent="orchestrator",
                    content=f"User calendar patterns: {meeting_patterns.get('total_meetings', 0)} meetings/month, busiest day: {meeting_patterns.get('busiest_day', 'unknown')}, avg meeting duration: {meeting_patterns.get('average_duration_minutes', 0)} min",
                    importance=MemoryPriority.MEDIUM.value,
                    memory_type=MemoryType.BEHAVIORAL,
                    metadata={"user_id": user_id, "type": "calendar_patterns", "source": "google_calendar"}
                )
            
            time_preferences = calendar_insights.get('time_preferences', {})
            if time_preferences:
                preferred_slot = time_preferences.get('preferred_time_slot')
                if preferred_slot:
                    await self.memory_manager.add_memory(
                        agent="orchestrator",
                        content=f"User prefers {preferred_slot} for activities and meetings. Energy optimization should consider this pattern.",
                        importance=MemoryPriority.HIGH.value,
                        memory_type=MemoryType.BEHAVIORAL,
                        metadata={"user_id": user_id, "type": "time_preferences", "source": "google_calendar"}
                    )
            
            productivity_windows = calendar_insights.get('productivity_windows', {})
            if productivity_windows.get('productivity_windows'):
                windows_text = []
                for window in productivity_windows['productivity_windows'][:3]:  # Top 3 windows
                    windows_text.append(f"{window['start_hour']:02d}:00-{window['end_hour']:02d}:00 ({window['duration_hours']}h)")
                
                if windows_text:
                    await self.memory_manager.add_memory(
                        agent="orchestrator",
                        content=f"User has potential productivity windows: {', '.join(windows_text)}. Schedule important work during these times.",
                        importance=MemoryPriority.HIGH.value,
                        memory_type=MemoryType.BEHAVIORAL,
                        metadata={"user_id": user_id, "type": "productivity_windows", "source": "google_calendar"}
                    )
            
            habit_insights = calendar_insights.get('habit_insights', {})
            insights = habit_insights.get('insights', [])
            if insights:
                for insight in insights[:3]:  # Top 3 insights
                    await self.memory_manager.add_memory(
                        agent="orchestrator",
                        content=f"Calendar habit insight: {insight.get('insight', '')} - Suggestion: {insight.get('suggestion', '')}",
                        importance=MemoryPriority.MEDIUM.value,
                        memory_type=MemoryType.BEHAVIORAL,
                        metadata={"user_id": user_id, "type": "habit_insight", "category": insight.get('category', 'general'), "source": "google_calendar"}
                    )
            
            print(f"✅ Updated calendar context for user {user_id}")
            
        except Exception as e:
            print(f"Error updating calendar context: {e}")
    
    async def get_enhanced_context_with_calendar(self, user_id: str) -> Dict[str, Any]:
        """Get goal context enhanced with calendar insights"""
        try:
            # Get regular goal context
            goal_context = await self.get_goal_context_summary(user_id)
            
            # Get calendar insights if available
            if self.db_client:
                calendar_result = await self.db_client.fetchrow(
                    "SELECT * FROM user_calendar_insights WHERE user_id = $1 ORDER BY updated_at DESC LIMIT 1",
                    user_id
                )
                
                calendar_context = {}
                if calendar_result:
                    calendar_context = {
                        "meeting_patterns": json.loads(calendar_result.get('meeting_patterns', '{}')),
                        "time_preferences": json.loads(calendar_result.get('time_preferences', '{}')),
                        "productivity_windows": json.loads(calendar_result.get('productivity_windows', '{}')),
                        "habit_insights": json.loads(calendar_result.get('habit_insights', '{}'))
                    }
                
                return {
                    "goals": goal_context.dict(),
                    "calendar_insights": calendar_context,
                    "integration_status": "calendar_connected" if calendar_result else "calendar_not_connected"
                }
            
            return {"goals": goal_context.dict(), "calendar_insights": {}, "integration_status": "calendar_not_connected"}
            
        except Exception as e:
            print(f"Error getting enhanced context: {e}")
            return {"goals": {}, "calendar_insights": {}, "integration_status": "error"}

# Global goal manager instance
goal_manager = GoalManager()

@router.on_event("startup")
async def startup_event():
    """Initialize goal manager on startup"""
    await goal_manager.initialize()

@router.get("/profile")
async def get_goal_profile(user_id: str = Depends(get_current_user)) -> UserGoalProfileSchema:
    """Get user's complete goal profile"""
    try:
        goals = await goal_manager.get_user_goals(user_id)
        if not goals:
            # Return empty profile if none exists
            return UserGoalProfileSchema()
        return goals
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/profile")
async def update_goal_profile(
    goals: UserGoalProfileSchema,
    user_id: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update user's complete goal profile"""
    try:
        success = await goal_manager.save_user_goals(user_id, goals)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to save goal profile")
        
        return {
            "success": True,
            "message": "Goal profile updated successfully",
            "updated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/profile")
async def partial_update_goal_profile(
    updates: UserGoalProfileUpdate,
    user_id: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """Partially update user's goal profile"""
    try:
        # Get existing profile
        existing_goals = await goal_manager.get_user_goals(user_id)
        if not existing_goals:
            existing_goals = UserGoalProfileSchema()
        
        # Apply updates
        update_data = updates.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(existing_goals, field):
                setattr(existing_goals, field, value)
        
        # Save updated profile
        success = await goal_manager.save_user_goals(user_id, existing_goals)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update goal profile")
        
        return {
            "success": True,
            "message": "Goal profile updated successfully",
            "updated_fields": list(update_data.keys()),
            "updated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/context")
async def get_goal_context(user_id: str = Depends(get_current_user)) -> GoalContextSummary:
    """Get condensed goal context for chat interface"""
    try:
        return await goal_manager.get_goal_context_summary(user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/quick-setup")
async def quick_goal_setup(
    setup_data: Dict[str, Any],
    user_id: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """Quick goal setup for new users"""
    try:
        # Parse quick setup data into goal structure
        goals = UserGoalProfileSchema()
        
        # Map common quick setup fields
        if "primary_focus" in setup_data:
            goals.primary_focus = setup_data["primary_focus"]
        
        if "fitness_goals" in setup_data:
            fitness_data = setup_data["fitness_goals"]
            if isinstance(fitness_data, dict):
                from schemas.goal_profile import FitnessGoals
                goals.fitness_goals = FitnessGoals(
                    workout_frequency=fitness_data.get("frequency"),
                    workout_types=fitness_data.get("types", [])
                )
        
        if "communication_style" in setup_data:
            goals.communication_preference = setup_data["communication_style"]
        
        if "core_values" in setup_data:
            goals.core_values = setup_data["core_values"]
        
        # Save the goals
        success = await goal_manager.save_user_goals(user_id, goals)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to save initial goals")
        
        return {
            "success": True,
            "message": "Goals set up successfully",
            "profile_created": True
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))