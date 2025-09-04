"""
Simplified Daily Planning Crew
A working implementation without CrewAI complexities
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta
import json
import random
from services.llm_service import LLMService

class SimpleDailyCrew:
    """
    Simplified Daily Planning Crew that provides mock data
    This allows the Flutter app to work while we fix the CrewAI integration
    """
    
    def __init__(self, user_id: str, database_client=None, memory_manager=None):
        self.user_id = user_id
        self.db = database_client
        self.memory = memory_manager
        self.llm_service = LLMService()
    
    async def kickoff(self, inputs: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate a daily plan with real LLM-powered intelligence"""
        
        # Get real context from database
        user_context = await self._gather_user_context()
        
        # Use LLM to generate intelligent daily plan
        try:
            ai_plan = await self.llm_service.generate_daily_plan(user_context)
            workout_plan = await self.llm_service.generate_workout_plan(user_context)
            
            # Merge AI-generated content with structured format
            return await self._merge_ai_with_structure(ai_plan, workout_plan, user_context)
            
        except Exception as e:
            print(f"LLM generation failed, using fallback: {e}")
            # Fallback to original logic
            return await self._generate_fallback_plan(user_context)
    
    async def _gather_user_context(self) -> Dict[str, Any]:
        """Gather comprehensive user context"""
        context = {
            "user_id": self.user_id,
            "date": datetime.now().date().isoformat(),
            "time": datetime.now().time().isoformat()
        }
        
        if self.db:
            try:
                # Get user data
                user_data = await self.db.get_user_context(self.user_id)
                context.update(user_data)
                
                # Get readiness data
                readiness_data = await self.db.get_readiness_data(self.user_id)
                context["readiness"] = readiness_data if readiness_data else {"score": 0.75}
                
                # Get recent workouts
                workout_history = await self.db.get_workout_history(self.user_id, days=7)
                context["recent_workouts"] = workout_history
                
                # Get pending tasks
                pending_tasks = await self.db.get_pending_tasks(self.user_id)
                context["pending_tasks"] = pending_tasks
                
                # Get calendar events for today
                calendar_events = await self.db.get_calendar_events(self.user_id)
                context["calendar_events"] = calendar_events
                
                # Get recent memories if available
                if self.memory:
                    recent_memories = await self.memory.get_recent_memories(limit=5)
                    context["recent_memories"] = recent_memories
                    
            except Exception as e:
                print(f"Error gathering user context: {e}")
                context["readiness"] = {"score": 0.75}
                
        return context
    
    async def _merge_ai_with_structure(self, ai_plan: Dict[str, Any], workout_plan: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Merge AI-generated content with our structured format"""
        readiness_score = context.get("readiness", {}).get("score", 0.75)
        
        return {
            "date": datetime.now().date().isoformat(),
            "created_at": datetime.now().isoformat(),
            "user_id": self.user_id,
            "status": "active",
            "readiness_score": readiness_score,
            
            # Use AI-generated priorities or fallback
            "priorities": ai_plan.get("priorities", self._get_fallback_priorities()),
            
            # Use AI-generated workout or fallback
            "workout": {
                "id": f"workout_{datetime.now().strftime('%Y%m%d')}",
                **workout_plan
            },
            
            # Use AI-generated schedule or fallback
            "schedule": ai_plan.get("schedule", self._get_fallback_schedule()),
            
            # Use AI-generated focus areas
            "focus_areas": ai_plan.get("focus_areas", self._get_fallback_focus_areas()),
            
            # Use AI-generated time blocks or fallback
            "time_blocks": ai_plan.get("time_blocks", self._generate_time_blocks()),
            
            # Use AI-generated recommendations
            "recommendations": ai_plan.get("recommendations", self._get_fallback_recommendations()),
            
            "stats": await self._get_real_stats()
        }
    
    async def _generate_fallback_plan(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fallback plan when LLM is unavailable"""
        readiness_score = context.get("readiness", {}).get("score", 0.75)
        
        # Determine workout intensity based on readiness
        if readiness_score >= 0.8:
            workout_intensity = "high"
            workout_type = "HIIT Training"
        elif readiness_score >= 0.7:
            workout_intensity = "moderate"
            workout_type = "Strength Training"
        else:
            workout_intensity = "low"
            workout_type = "Recovery Yoga"
        
        # Create a structured daily plan
        daily_plan = {
            "date": datetime.now().date().isoformat(),
            "created_at": datetime.now().isoformat(),
            "user_id": self.user_id,
            "status": "active",
            "readiness_score": readiness_score,
            
            "priorities": [
                {
                    "area": "Complete morning workout",
                    "priority": "high",
                    "time_allocation": "60 minutes",
                    "reasoning": f"Based on {readiness_score:.0%} readiness, {workout_intensity} intensity recommended"
                },
                {
                    "area": "Deep work session",
                    "priority": "high",
                    "time_allocation": "3 hours",
                    "reasoning": "Peak cognitive hours in the morning"
                },
                {
                    "area": "Team meeting preparation",
                    "priority": "medium",
                    "time_allocation": "30 minutes",
                    "reasoning": "Weekly sync scheduled for today"
                }
            ],
            
            "workout": {
                "id": f"workout_{datetime.now().strftime('%Y%m%d')}",
                "name": workout_type,
                "intensity": workout_intensity,
                "duration": 45 if workout_intensity == "low" else 60,
                "description": f"Today's {workout_type} session designed for {readiness_score:.0%} readiness",
                "estimated_calories": 300 if workout_intensity == "low" else 450,
                "exercises": self._generate_workout_exercises(workout_intensity)
            },
            
            "schedule": {
                "06:00": "Morning routine",
                "06:30": f"{workout_type} session",
                "07:30": "Shower & breakfast",
                "08:30": "Deep work block 1",
                "10:30": "Break & hydration",
                "10:45": "Deep work block 2",
                "12:30": "Lunch break",
                "13:30": "Team meeting prep",
                "14:00": "Team meeting",
                "15:00": "Email & admin tasks",
                "16:00": "Project work",
                "18:00": "Wind down"
            },
            
            "focus_areas": [
                {
                    "area": "Physical Performance",
                    "priority": "high",
                    "time_allocation": "morning",
                    "reasoning": "Optimize workout based on readiness"
                },
                {
                    "area": "Deep Work",
                    "priority": "high",
                    "time_allocation": "2-4 hours",
                    "reasoning": "Leverage peak cognitive hours"
                },
                {
                    "area": "Recovery",
                    "priority": "medium",
                    "time_allocation": "evening",
                    "reasoning": "Ensure proper rest for tomorrow"
                }
            ],
            
            "time_blocks": self._generate_time_blocks(),
            
            "recommendations": [
                f"💪 {workout_intensity.capitalize()} intensity day - {self._get_workout_tip(workout_intensity)}",
                "💧 Stay hydrated throughout the day",
                "📝 Log your workout RPE after completion",
                "🎯 Focus on top 3 priorities first",
                "😴 Aim for 8 hours of sleep tonight"
            ],
            
            "stats": await self._get_real_stats()
        }
        
        # Store in memory if available
        if self.memory:
            try:
                await self.memory.add_memory(
                    agent="daily_crew",
                    content=f"Daily plan created: {json.dumps(daily_plan)}",
                    importance=0.9
                )
            except:
                pass  # Ignore memory errors for now
        
        return daily_plan
    
    def _get_fallback_priorities(self) -> List[Dict[str, Any]]:
        """Get fallback priorities when AI is unavailable"""
        return [
            {
                "area": "Complete morning workout",
                "priority": "high",
                "time_allocation": "60 minutes",
                "reasoning": "Based on readiness score, maintain fitness routine"
            },
            {
                "area": "Deep work session",
                "priority": "high", 
                "time_allocation": "3 hours",
                "reasoning": "Peak cognitive hours in the morning"
            },
            {
                "area": "Administrative tasks",
                "priority": "medium",
                "time_allocation": "1 hour",
                "reasoning": "Stay on top of daily management"
            }
        ]
    
    def _get_fallback_schedule(self) -> Dict[str, str]:
        """Get fallback schedule when AI is unavailable"""
        return {
            "06:00": "Morning routine",
            "06:30": "Workout session",
            "07:30": "Shower & breakfast",
            "08:30": "Deep work block 1",
            "10:30": "Break & hydration",
            "10:45": "Deep work block 2",
            "12:30": "Lunch break",
            "13:30": "Administrative tasks",
            "14:30": "Meetings & collaboration",
            "16:00": "Project work",
            "18:00": "Wind down"
        }
    
    def _get_fallback_focus_areas(self) -> List[Dict[str, Any]]:
        """Get fallback focus areas when AI is unavailable"""
        return [
            {
                "area": "Physical Performance",
                "priority": "high",
                "time_allocation": "morning",
                "reasoning": "Optimize workout based on readiness"
            },
            {
                "area": "Deep Work",
                "priority": "high", 
                "time_allocation": "2-4 hours",
                "reasoning": "Leverage peak cognitive hours"
            },
            {
                "area": "Recovery",
                "priority": "medium",
                "time_allocation": "evening",
                "reasoning": "Ensure proper rest for tomorrow"
            }
        ]
    
    def _get_fallback_recommendations(self) -> List[str]:
        """Get fallback recommendations when AI is unavailable"""
        return [
            "💪 Listen to your body and adjust intensity accordingly",
            "💧 Stay hydrated throughout the day",
            "📝 Log your progress for continuous improvement",
            "🎯 Focus on top 3 priorities first",
            "😴 Aim for 8 hours of sleep tonight"
        ]
    
    def _generate_workout_exercises(self, intensity: str) -> List[Dict[str, Any]]:
        """Generate workout exercises based on intensity"""
        
        if intensity == "high":
            return [
                {
                    "name": "Burpees",
                    "sets": 4,
                    "reps": 15,
                    "rest": "30 seconds",
                    "notes": "Full range of motion, explosive jumps"
                },
                {
                    "name": "Mountain Climbers",
                    "sets": 4,
                    "duration": "45 seconds",
                    "rest": "15 seconds",
                    "notes": "Keep core tight, drive knees"
                },
                {
                    "name": "Jump Squats",
                    "sets": 4,
                    "reps": 20,
                    "rest": "30 seconds",
                    "notes": "Land softly, full depth"
                },
                {
                    "name": "Push-up to T",
                    "sets": 3,
                    "reps": 12,
                    "rest": "30 seconds",
                    "notes": "Rotate fully, engage core"
                },
                {
                    "name": "Plank Jacks",
                    "sets": 3,
                    "duration": "30 seconds",
                    "rest": "30 seconds",
                    "notes": "Maintain plank position"
                }
            ]
        elif intensity == "moderate":
            return [
                {
                    "name": "Squats",
                    "sets": 4,
                    "reps": 12,
                    "weight": "135 lbs",
                    "rest": "60 seconds",
                    "notes": "Control the descent"
                },
                {
                    "name": "Bench Press",
                    "sets": 4,
                    "reps": 10,
                    "weight": "155 lbs",
                    "rest": "90 seconds",
                    "notes": "Full range of motion"
                },
                {
                    "name": "Bent-Over Row",
                    "sets": 4,
                    "reps": 12,
                    "weight": "95 lbs",
                    "rest": "60 seconds",
                    "notes": "Squeeze shoulder blades"
                },
                {
                    "name": "Overhead Press",
                    "sets": 3,
                    "reps": 10,
                    "weight": "75 lbs",
                    "rest": "60 seconds",
                    "notes": "Engage core throughout"
                },
                {
                    "name": "Romanian Deadlift",
                    "sets": 3,
                    "reps": 12,
                    "weight": "115 lbs",
                    "rest": "60 seconds",
                    "notes": "Feel the hamstring stretch"
                }
            ]
        else:  # low intensity
            return [
                {
                    "name": "Sun Salutations",
                    "sets": 3,
                    "reps": 5,
                    "notes": "Flow with breath"
                },
                {
                    "name": "Warrior II Hold",
                    "sets": 2,
                    "duration": "60 seconds each side",
                    "notes": "Focus on alignment"
                },
                {
                    "name": "Cat-Cow Stretches",
                    "sets": 3,
                    "reps": 10,
                    "notes": "Mobilize spine gently"
                },
                {
                    "name": "Child's Pose",
                    "sets": 3,
                    "duration": "90 seconds",
                    "notes": "Deep breathing, relax"
                },
                {
                    "name": "Legs Up Wall",
                    "sets": 1,
                    "duration": "5 minutes",
                    "notes": "Recovery position"
                }
            ]
    
    def _generate_time_blocks(self) -> List[Dict[str, Any]]:
        """Generate daily time blocks"""
        return [
            {
                "start_time": "06:00",
                "activity": "Morning Routine",
                "duration_minutes": 30,
                "type": "routine",
                "flexible": False
            },
            {
                "start_time": "06:30",
                "activity": "Workout",
                "duration_minutes": 60,
                "type": "fitness",
                "flexible": True
            },
            {
                "start_time": "08:00",
                "activity": "Deep Work Block 1",
                "duration_minutes": 120,
                "type": "work",
                "flexible": False
            },
            {
                "start_time": "10:00",
                "activity": "Break",
                "duration_minutes": 15,
                "type": "break",
                "flexible": True
            },
            {
                "start_time": "10:15",
                "activity": "Deep Work Block 2",
                "duration_minutes": 135,
                "type": "work",
                "flexible": False
            },
            {
                "start_time": "12:30",
                "activity": "Lunch",
                "duration_minutes": 60,
                "type": "meal",
                "flexible": True
            },
            {
                "start_time": "14:00",
                "activity": "Meetings",
                "duration_minutes": 120,
                "type": "work",
                "flexible": False
            },
            {
                "start_time": "16:00",
                "activity": "Admin Tasks",
                "duration_minutes": 120,
                "type": "work",
                "flexible": True
            },
            {
                "start_time": "18:00",
                "activity": "Evening Routine",
                "duration_minutes": 30,
                "type": "routine",
                "flexible": True
            }
        ]
    
    def _get_workout_tip(self, intensity: str) -> str:
        """Get workout tip based on intensity"""
        tips = {
            "high": "ensure proper warm-up and hydration",
            "moderate": "focus on form and progressive overload",
            "low": "perfect day for mobility and recovery work"
        }
        return tips.get(intensity, "listen to your body")
    
    async def _get_real_stats(self) -> Dict[str, Any]:
        """Get real stats from database"""
        if not self.db:
            return {
                "workouts_this_week": 0,
                "tasks_completed": 0,
                "average_readiness": 0.75,
                "streak_days": 1
            }
        
        try:
            # Get real workout and task counts
            workouts_count = await self.db.get_workouts_count(self.user_id, days=7)
            tasks_completed = await self.db.get_completed_tasks_count(self.user_id, days=7)
            
            return {
                "workouts_this_week": workouts_count,
                "tasks_completed": tasks_completed,
                "average_readiness": 0.75,  # TODO: Calculate actual average
                "streak_days": 1  # TODO: Calculate actual streak
            }
        except Exception as e:
            print(f"Error getting real stats: {e}")
            # Fallback to defaults if database error
            return {
                "workouts_this_week": 0,
                "tasks_completed": 0,
                "average_readiness": 0.75,
                "streak_days": 1
            }