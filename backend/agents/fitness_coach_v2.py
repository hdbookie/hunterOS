"""
Fitness Coach Agent V2
Elite fitness planning agent that designs optimal workouts based on readiness and history
"""

from crewai import Agent
from crewai.tools import tool
from langchain_openai import ChatOpenAI
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import os
from dotenv import load_dotenv

load_dotenv()

class FitnessCoachAgent(Agent):
    """
    Elite Fitness Coach Agent
    Specializes in workout planning, recovery optimization, and progressive overload
    """
    
    def __init__(self, database_client, memory_manager=None):
        # Initialize LLM
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Store database and memory in a way that doesn't conflict with Pydantic
        self._db = database_client
        self._memory = memory_manager
        
        # Create tools using the @tool decorator
        tools = self._create_tools()
        
        super().__init__(
            role="Elite Fitness Coach and Recovery Specialist",
            goal="Design optimal workouts that balance intensity with recovery for maximum gains",
            backstory="""You are a former Navy SEAL turned elite fitness coach with 20 years of experience. 
                        You believe in intelligent intensity - training hard when the body is ready, and 
                        backing off when recovery is needed. You've trained Olympic athletes and special forces 
                        operators. Your philosophy: 'Train smarter, not just harder.' You use RPE, HRV data, 
                        and workout history to create perfectly calibrated training sessions.""",
            tools=tools,
            llm=llm,
            verbose=True,
            allow_delegation=False,
            max_iter=3
        )
    
    def _create_tools(self):
        """Create tools for the agent"""
        
        @tool("workout_generator")
        def generate_workout(params: str) -> str:
            """Generate a workout based on readiness score and recent training"""
            try:
                params_dict = json.loads(params) if isinstance(params, str) else params
                readiness = params_dict.get('readiness_score', 0.7)
                last_workout = params_dict.get('last_workout', {})
                focus = params_dict.get('focus', 'general')
                
                # Apply workout rules
                workout = self._apply_workout_rules(readiness, last_workout, focus)
                
                return json.dumps(workout)
                
            except Exception as e:
                return f"Error generating workout: {str(e)}"
        
        @tool("readiness_analyzer")
        def analyze_readiness(params: str) -> str:
            """Analyze user readiness based on sleep, HRV, and recent workouts"""
            try:
                params_dict = json.loads(params) if isinstance(params, str) else params
                
                # Factors for readiness calculation
                sleep_hours = params_dict.get('sleep_hours', 7)
                hrv = params_dict.get('hrv', 50)
                last_workout_rpe = params_dict.get('last_rpe', 5)
                stress_level = params_dict.get('stress', 5)
                
                # Calculate readiness score (0-1)
                sleep_score = min(sleep_hours / 8, 1.0)
                hrv_score = min(hrv / 60, 1.0)
                recovery_score = max(1 - (last_workout_rpe / 10), 0.3)
                stress_score = max(1 - (stress_level / 10), 0.3)
                
                # Weighted average
                readiness = (
                    sleep_score * 0.3 +
                    hrv_score * 0.3 +
                    recovery_score * 0.2 +
                    stress_score * 0.2
                )
                
                analysis = {
                    "readiness_score": round(readiness, 2),
                    "factors": {
                        "sleep": round(sleep_score, 2),
                        "hrv": round(hrv_score, 2),
                        "recovery": round(recovery_score, 2),
                        "stress": round(stress_score, 2)
                    },
                    "recommendation": self._get_readiness_recommendation(readiness)
                }
                
                return json.dumps(analysis)
                
            except Exception as e:
                return f"Error analyzing readiness: {str(e)}"
        
        @tool("workout_history")
        def get_workout_history(params: str) -> str:
            """Get recent workout history for planning"""
            try:
                params_dict = json.loads(params) if isinstance(params, str) else params
                user_id = params_dict.get('user_id')
                days = params_dict.get('days', 7)
                
                # Mock data for testing
                return json.dumps([
                    {"date": "2024-01-15", "type": "upper", "rpe": 7},
                    {"date": "2024-01-14", "type": "lower", "rpe": 6},
                    {"date": "2024-01-13", "type": "cardio", "rpe": 5}
                ])
                
            except Exception as e:
                return f"Error retrieving history: {str(e)}"
        
        @tool("rpe_calculator")
        def calculate_rpe_load(params: str) -> str:
            """Calculate RPE and training load for workout planning"""
            try:
                params_dict = json.loads(params) if isinstance(params, str) else params
                
                duration = params_dict.get('duration_minutes', 30)
                rpe = params_dict.get('rpe', 5)
                
                # Calculate training load (duration * RPE)
                training_load = duration * rpe
                
                # Calculate weekly load if history provided
                weekly_load = 0
                if 'weekly_workouts' in params_dict:
                    for workout in params_dict['weekly_workouts']:
                        weekly_load += workout.get('duration', 0) * workout.get('rpe', 0)
                
                # Calculate acute:chronic ratio if available
                ac_ratio = None
                if weekly_load > 0 and 'chronic_load' in params_dict:
                    ac_ratio = weekly_load / params_dict['chronic_load']
                
                result = {
                    "session_load": training_load,
                    "weekly_load": weekly_load,
                    "ac_ratio": ac_ratio,
                    "recommendation": self._get_load_recommendation(training_load, ac_ratio)
                }
                
                return json.dumps(result)
                
            except Exception as e:
                return f"Error calculating load: {str(e)}"
        
        return [generate_workout, analyze_readiness, get_workout_history, calculate_rpe_load]
    
    def _apply_workout_rules(self, readiness: float, last_workout: dict, focus: str) -> dict:
        """Apply deterministic rules for workout generation"""
        
        # Base workout structure
        workout = {
            "date": datetime.now().isoformat(),
            "readiness_score": readiness,
            "type": "",
            "duration_minutes": 30,
            "exercises": [],
            "intensity": "",
            "notes": ""
        }
        
        # Readiness-based intensity
        if readiness >= 0.8:
            workout["intensity"] = "high"
            workout["duration_minutes"] = 45
            workout["notes"] = "High readiness - push yourself today!"
        elif readiness >= 0.6:
            workout["intensity"] = "moderate"
            workout["duration_minutes"] = 35
            workout["notes"] = "Moderate readiness - steady effort"
        else:
            workout["intensity"] = "low"
            workout["duration_minutes"] = 25
            workout["notes"] = "Low readiness - focus on recovery and movement"
        
        # Workout type based on last workout
        last_type = last_workout.get("type", "")
        
        workout_rotation = {
            "upper": "lower",
            "lower": "cardio",
            "cardio": "upper",
            "push": "pull",
            "pull": "legs",
            "legs": "push",
            "": "full_body"
        }
        
        workout["type"] = workout_rotation.get(last_type, "full_body")
        
        # Generate exercises based on type and intensity
        workout["exercises"] = self._generate_exercises(
            workout["type"], 
            workout["intensity"]
        )
        
        return workout
    
    def _generate_exercises(self, workout_type: str, intensity: str) -> List[dict]:
        """Generate exercises based on workout type and intensity"""
        
        exercise_library = {
            "upper": {
                "high": [
                    {"name": "Weighted Pull-ups", "sets": 4, "reps": "6-8", "rest": 90},
                    {"name": "Barbell Bench Press", "sets": 4, "reps": "6-8", "rest": 90},
                    {"name": "Barbell Rows", "sets": 4, "reps": "8-10", "rest": 75},
                    {"name": "Overhead Press", "sets": 3, "reps": "8-10", "rest": 75}
                ],
                "moderate": [
                    {"name": "Pull-ups", "sets": 3, "reps": "8-12", "rest": 60},
                    {"name": "Dumbbell Bench Press", "sets": 3, "reps": "10-12", "rest": 60},
                    {"name": "Cable Rows", "sets": 3, "reps": "12-15", "rest": 45},
                    {"name": "Dumbbell Shoulders", "sets": 3, "reps": "12-15", "rest": 45}
                ],
                "low": [
                    {"name": "Band Pull-aparts", "sets": 3, "reps": "15-20", "rest": 30},
                    {"name": "Push-ups", "sets": 3, "reps": "10-15", "rest": 30},
                    {"name": "Light Rows", "sets": 3, "reps": "15-20", "rest": 30}
                ]
            },
            "lower": {
                "high": [
                    {"name": "Back Squat", "sets": 4, "reps": "5-6", "rest": 120},
                    {"name": "Romanian Deadlift", "sets": 4, "reps": "6-8", "rest": 90},
                    {"name": "Bulgarian Split Squats", "sets": 3, "reps": "8-10", "rest": 75},
                    {"name": "Leg Curls", "sets": 3, "reps": "10-12", "rest": 60}
                ],
                "moderate": [
                    {"name": "Goblet Squat", "sets": 3, "reps": "10-12", "rest": 60},
                    {"name": "Dumbbell RDL", "sets": 3, "reps": "12-15", "rest": 60},
                    {"name": "Walking Lunges", "sets": 3, "reps": "10 each", "rest": 45},
                    {"name": "Calf Raises", "sets": 3, "reps": "15-20", "rest": 30}
                ],
                "low": [
                    {"name": "Bodyweight Squats", "sets": 3, "reps": "15-20", "rest": 30},
                    {"name": "Glute Bridges", "sets": 3, "reps": "15-20", "rest": 30},
                    {"name": "Walking", "sets": 1, "reps": "20 min", "rest": 0}
                ]
            },
            "cardio": {
                "high": [
                    {"name": "Sprint Intervals", "sets": 8, "reps": "30 sec", "rest": 60},
                    {"name": "Burpees", "sets": 5, "reps": "10", "rest": 45},
                    {"name": "Mountain Climbers", "sets": 4, "reps": "20", "rest": 30}
                ],
                "moderate": [
                    {"name": "Jogging", "sets": 1, "reps": "25 min", "rest": 0},
                    {"name": "Jump Rope", "sets": 5, "reps": "1 min", "rest": 30},
                    {"name": "Bike", "sets": 1, "reps": "30 min", "rest": 0}
                ],
                "low": [
                    {"name": "Walking", "sets": 1, "reps": "30 min", "rest": 0},
                    {"name": "Easy Bike", "sets": 1, "reps": "25 min", "rest": 0},
                    {"name": "Yoga Flow", "sets": 1, "reps": "20 min", "rest": 0}
                ]
            },
            "full_body": {
                "high": [
                    {"name": "Deadlifts", "sets": 4, "reps": "5", "rest": 120},
                    {"name": "Pull-ups", "sets": 3, "reps": "6-8", "rest": 90},
                    {"name": "Dips", "sets": 3, "reps": "8-10", "rest": 75},
                    {"name": "Front Squats", "sets": 3, "reps": "8-10", "rest": 90}
                ],
                "moderate": [
                    {"name": "Kettlebell Swings", "sets": 4, "reps": "15", "rest": 45},
                    {"name": "Push-ups", "sets": 3, "reps": "12-15", "rest": 30},
                    {"name": "Goblet Squats", "sets": 3, "reps": "12", "rest": 45},
                    {"name": "Plank", "sets": 3, "reps": "45 sec", "rest": 30}
                ],
                "low": [
                    {"name": "Light Kettlebell Work", "sets": 3, "reps": "10", "rest": 30},
                    {"name": "Bodyweight Circuit", "sets": 2, "reps": "10 each", "rest": 60},
                    {"name": "Stretching", "sets": 1, "reps": "15 min", "rest": 0}
                ]
            }
        }
        
        return exercise_library.get(workout_type, {}).get(intensity, [])
    
    def _get_readiness_recommendation(self, readiness: float) -> str:
        """Get recommendation based on readiness score"""
        if readiness >= 0.8:
            return "Excellent readiness! Perfect day for high-intensity training or PR attempts."
        elif readiness >= 0.6:
            return "Good readiness. Solid training day with moderate intensity."
        elif readiness >= 0.4:
            return "Fair readiness. Focus on technique and movement quality over intensity."
        else:
            return "Low readiness. Prioritize recovery activities and light movement."
    
    def _get_load_recommendation(self, session_load: int, ac_ratio: Optional[float]) -> str:
        """Get recommendation based on training load"""
        if ac_ratio:
            if ac_ratio > 1.5:
                return "High injury risk! Reduce training load immediately."
            elif ac_ratio > 1.3:
                return "Elevated load. Monitor closely and prioritize recovery."
            elif ac_ratio < 0.8:
                return "Low training stimulus. Can safely increase load."
            else:
                return "Optimal training load range."
        
        if session_load > 400:
            return "Very high session load. Ensure adequate recovery."
        elif session_load > 250:
            return "Moderate-high load. Good training stimulus."
        elif session_load > 150:
            return "Moderate load. Sustainable training."
        else:
            return "Light load. Good for recovery or building base."
    
    def _determine_workout_type(self, readiness: float) -> str:
        """Determine workout type based on readiness"""
        if readiness >= 0.8:
            return "high_intensity"
        elif readiness >= 0.6:
            return "moderate_intensity"
        else:
            return "recovery"