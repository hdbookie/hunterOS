"""
Daily Planning Crew
Orchestrates morning planning with multiple specialized agents
"""

from crewai import Crew, Task, Process
from typing import Dict, Any, List
import json
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

from agents.fitness_coach import FitnessCoachAgent
from agents.life_coordinator import LifeCoordinatorAgent
from agents.schedule_manager import ScheduleManagerAgent

load_dotenv()

class DailyCrew:
    """
    Daily Planning Crew
    Runs every morning to plan the optimal day for the user
    """
    
    def __init__(self, user_id: str, database_client=None, memory_manager=None):
        self.user_id = user_id
        self.db = database_client
        self.memory = memory_manager
        
        # Initialize agents (pass database and memory to agents)
        self.life_coordinator = LifeCoordinatorAgent(self.db, self.memory)
        self.fitness_coach = FitnessCoachAgent(self.db, self.memory)
        self.schedule_manager = ScheduleManagerAgent(self.db, self.memory)
        
        # Create crew
        self.crew = self._create_crew()
    
    def _create_crew(self) -> Crew:
        """Create the daily planning crew with tasks"""
        
        # Define tasks
        tasks = [
            Task(
                description="""Analyze the user's current state and priorities for today.
                              Consider their calendar, pending tasks, energy levels, and goals.
                              Output a prioritized list of focus areas for the day.""",
                agent=self.life_coordinator,
                expected_output="JSON object with prioritized daily focuses and reasoning"
            ),
            Task(
                description="""Based on the daily priorities and user's readiness score,
                              design an optimal workout for today. Consider recent training history,
                              recovery status, and available time windows.""",
                agent=self.fitness_coach,
                expected_output="JSON object with detailed workout plan including exercises, timing, and intensity"
            ),
            Task(
                description="""Find the optimal time slot for today's workout and other key activities.
                              Consider calendar events, energy patterns, and preferences.
                              Ensure no conflicts and adequate buffer time.""",
                agent=self.schedule_manager,
                expected_output="JSON object with scheduled time blocks for all activities"
            )
        ]
        
        # Create crew with sequential process
        return Crew(
            agents=[self.life_coordinator, self.fitness_coach, self.schedule_manager],
            tasks=tasks,
            process=Process.sequential,
            verbose=True
        )
    
    async def kickoff(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the daily planning crew"""
        try:
            # Prepare context
            context = await self._prepare_context(inputs)
            
            # Execute crew
            result = self.crew.kickoff(inputs=context)
            
            # Process and structure results
            structured_result = self._structure_results(result)
            
            # Store in memory
            if self.memory:
                await self.memory.add_memory(
                    agent="daily_crew",
                    content=f"Daily plan created: {json.dumps(structured_result)}",
                    importance=0.9
                )
            
            # Store plan in database
            if self.db:
                await self.db.store_daily_plan(self.user_id, structured_result)
            
            return structured_result
            
        except Exception as e:
            return {
                "error": str(e),
                "status": "failed",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _prepare_context(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare context for crew execution"""
        context = {
            "user_id": self.user_id,
            "date": inputs.get("date", datetime.now().date().isoformat()),
            "timestamp": datetime.now().isoformat()
        }
        
        # Add user context if available
        if "user_context" in inputs:
            context["user_context"] = inputs["user_context"]
        
        # Fetch additional context from database
        if self.db:
            # Get recent workouts
            context["recent_workouts"] = await self.db.get_workout_history(
                self.user_id, days=7
            )
            
            # Get calendar events
            context["calendar_events"] = await self.db.get_calendar_events(
                self.user_id, 
                date=inputs.get("date")
            )
            
            # Get pending tasks
            context["pending_tasks"] = await self.db.get_pending_tasks(self.user_id)
            
            # Get user preferences
            context["preferences"] = await self.db.get_user_preferences(self.user_id)
            
            # Get readiness data
            context["readiness_data"] = await self.db.get_readiness_data(self.user_id)
        
        return context
    
    def _structure_results(self, crew_output: Any) -> Dict[str, Any]:
        """Structure crew output into organized format"""
        
        # Parse crew output (CrewAI returns string by default)
        if isinstance(crew_output, str):
            try:
                # Try to parse as JSON
                parsed = json.loads(crew_output)
            except:
                # If not JSON, create structured format
                parsed = {"raw_output": crew_output}
        else:
            parsed = crew_output
        
        # Structure the daily plan
        daily_plan = {
            "date": datetime.now().date().isoformat(),
            "created_at": datetime.now().isoformat(),
            "user_id": self.user_id,
            "status": "active",
            "priorities": parsed.get("priorities", []),
            "workout": parsed.get("workout", {}),
            "schedule": parsed.get("schedule", {}),
            "focus_areas": [],
            "time_blocks": [],
            "recommendations": []
        }
        
        # Extract focus areas
        if "priorities" in parsed:
            daily_plan["focus_areas"] = self._extract_focus_areas(parsed["priorities"])
        
        # Extract time blocks
        if "schedule" in parsed:
            daily_plan["time_blocks"] = self._extract_time_blocks(parsed["schedule"])
        
        # Generate recommendations
        daily_plan["recommendations"] = self._generate_recommendations(parsed)
        
        return daily_plan
    
    def _extract_focus_areas(self, priorities: Any) -> List[Dict[str, Any]]:
        """Extract focus areas from priorities"""
        focus_areas = []
        
        if isinstance(priorities, list):
            for priority in priorities:
                if isinstance(priority, dict):
                    focus_areas.append({
                        "area": priority.get("area", ""),
                        "priority": priority.get("priority", "medium"),
                        "time_allocation": priority.get("time", "flexible"),
                        "reasoning": priority.get("reasoning", "")
                    })
                else:
                    focus_areas.append({
                        "area": str(priority),
                        "priority": "medium",
                        "time_allocation": "flexible",
                        "reasoning": ""
                    })
        
        return focus_areas
    
    def _extract_time_blocks(self, schedule: Any) -> List[Dict[str, Any]]:
        """Extract time blocks from schedule"""
        time_blocks = []
        
        if isinstance(schedule, dict):
            for time, activity in schedule.items():
                time_blocks.append({
                    "start_time": time,
                    "activity": activity,
                    "duration_minutes": 60,  # Default duration
                    "type": self._classify_activity(activity),
                    "flexible": False
                })
        elif isinstance(schedule, list):
            for block in schedule:
                if isinstance(block, dict):
                    time_blocks.append({
                        "start_time": block.get("start", ""),
                        "end_time": block.get("end", ""),
                        "activity": block.get("activity", ""),
                        "type": block.get("type", "other"),
                        "flexible": block.get("flexible", False)
                    })
        
        return time_blocks
    
    def _classify_activity(self, activity: str) -> str:
        """Classify activity type"""
        activity_lower = activity.lower()
        
        if any(word in activity_lower for word in ["workout", "exercise", "gym", "run"]):
            return "fitness"
        elif any(word in activity_lower for word in ["meeting", "call", "interview"]):
            return "work"
        elif any(word in activity_lower for word in ["meal", "lunch", "dinner", "breakfast"]):
            return "meal"
        elif any(word in activity_lower for word in ["read", "study", "learn"]):
            return "learning"
        else:
            return "other"
    
    def _generate_recommendations(self, parsed_output: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Workout recommendations
        if "workout" in parsed_output:
            workout = parsed_output["workout"]
            if workout.get("intensity") == "high":
                recommendations.append("💪 High intensity day - ensure proper warm-up and hydration")
            elif workout.get("intensity") == "low":
                recommendations.append("🧘 Recovery focus - perfect day for mobility work")
        
        # Schedule recommendations
        if "schedule" in parsed_output:
            recommendations.append("📅 Time blocks scheduled - check calendar for updates")
        
        # Priority recommendations
        if "priorities" in parsed_output and len(parsed_output["priorities"]) > 3:
            recommendations.append("🎯 Multiple priorities today - focus on top 3 first")
        
        # General recommendations
        recommendations.append("💧 Stay hydrated throughout the day")
        recommendations.append("📝 Log your workout RPE after completion")
        
        return recommendations