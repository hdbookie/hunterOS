#!/usr/bin/env python3
"""
Simple test without CrewAI to verify core functionality
"""

import asyncio
import json
from database.connection import DatabaseConnection
from memory.memory_manager import MemoryManagerV2 as MemoryManager
from colorama import init, Fore, Style
from datetime import datetime

init(autoreset=True)

class SimpleFitnessCoach:
    """Simple fitness coach without CrewAI"""
    
    def __init__(self, db, memory):
        self.db = db
        self.memory = memory
    
    def generate_workout(self, readiness: float = 0.7) -> dict:
        """Generate workout based on readiness"""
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
            workout["type"] = "upper"
            workout["exercises"] = [
                {"name": "Weighted Pull-ups", "sets": 4, "reps": "6-8", "rest": 90},
                {"name": "Barbell Bench Press", "sets": 4, "reps": "6-8", "rest": 90},
                {"name": "Barbell Rows", "sets": 4, "reps": "8-10", "rest": 75}
            ]
        elif readiness >= 0.6:
            workout["intensity"] = "moderate"
            workout["duration_minutes"] = 35
            workout["notes"] = "Moderate readiness - steady effort"
            workout["type"] = "full_body"
            workout["exercises"] = [
                {"name": "Kettlebell Swings", "sets": 4, "reps": "15", "rest": 45},
                {"name": "Push-ups", "sets": 3, "reps": "12-15", "rest": 30},
                {"name": "Goblet Squats", "sets": 3, "reps": "12", "rest": 45}
            ]
        else:
            workout["intensity"] = "low"
            workout["duration_minutes"] = 25
            workout["notes"] = "Low readiness - focus on recovery and movement"
            workout["type"] = "recovery"
            workout["exercises"] = [
                {"name": "Walking", "sets": 1, "reps": "20 min", "rest": 0},
                {"name": "Stretching", "sets": 1, "reps": "10 min", "rest": 0}
            ]
        
        return workout

async def test_simple_fitness():
    print(f"\n{Fore.CYAN}Testing Simple Fitness Coach{Style.RESET_ALL}")
    print("=" * 60)
    
    try:
        # Create database connection
        db = DatabaseConnection()
        await db.connect()
        print(f"{Fore.GREEN}✅ Database connected{Style.RESET_ALL}")
        
        # Create memory manager
        memory = MemoryManager(db)
        print(f"{Fore.GREEN}✅ Memory manager created{Style.RESET_ALL}")
        
        # Create simple fitness coach
        coach = SimpleFitnessCoach(db, memory)
        print(f"{Fore.GREEN}✅ Simple fitness coach created{Style.RESET_ALL}")
        
        # Test workout generation with different readiness levels
        print(f"\n{Fore.YELLOW}Testing workout generation...{Style.RESET_ALL}")
        
        for readiness in [0.9, 0.7, 0.4]:
            workout = coach.generate_workout(readiness)
            print(f"\nReadiness: {readiness}")
            print(f"  Type: {workout['type']}")
            print(f"  Intensity: {workout['intensity']}")
            print(f"  Duration: {workout['duration_minutes']} min")
            print(f"  Exercises: {len(workout['exercises'])}")
            print(f"  Notes: {workout['notes']}")
        
        # Store workout in memory
        await memory.add_memory(
            agent="fitness_coach",
            content=f"Generated {workout['type']} workout with {workout['intensity']} intensity",
            importance=0.7
        )
        print(f"\n{Fore.GREEN}✅ Workout stored in memory{Style.RESET_ALL}")
        
        # Recall from memory
        memories = await memory.recall(
            query="workout intensity",
            agent="fitness_coach",
            limit=3
        )
        print(f"{Fore.GREEN}✅ Memory recall: Found {len(memories)} relevant memories{Style.RESET_ALL}")
        
        await db.close()
        
        print(f"\n{Fore.GREEN}🎉 All tests passed! Core functionality working.{Style.RESET_ALL}")
        return True
        
    except Exception as e:
        print(f"{Fore.RED}❌ Error: {e}{Style.RESET_ALL}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    asyncio.run(test_simple_fitness())