"""
Habit Tracker Agent for HunterOS
Tracks habits, streaks, and provides intelligent habit recommendations
"""

import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta, date
from enum import Enum
from dataclasses import dataclass
from services.llm_service import LLMService

class HabitFrequency(Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"

class HabitCategory(Enum):
    HEALTH = "health"
    FITNESS = "fitness" 
    PRODUCTIVITY = "productivity"
    PERSONAL = "personal"
    LEARNING = "learning"
    SOCIAL = "social"
    MINDFULNESS = "mindfulness"

@dataclass
class Habit:
    id: str
    user_id: str
    name: str
    description: str
    category: HabitCategory
    frequency: HabitFrequency
    target_count: int = 1  # How many times per frequency period
    current_streak: int = 0
    best_streak: int = 0
    total_completions: int = 0
    created_at: datetime = None
    last_completed: Optional[datetime] = None
    is_active: bool = True
    reminder_time: Optional[str] = None
    difficulty: int = 1  # 1-5 scale
    reward_points: int = 10

class HabitTrackerAgent:
    """
    AI-powered habit tracker that helps users build consistent habits
    """
    
    def __init__(self, user_id: str, database_client=None, memory_manager=None):
        self.user_id = user_id
        self.db = database_client
        self.memory = memory_manager
        self.llm_service = LLMService()
        
    async def create_habit(self, habit_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new habit for tracking"""
        try:
            # Validate and process habit data
            habit = Habit(
                id=f"habit_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                user_id=self.user_id,
                name=habit_data["name"],
                description=habit_data.get("description", ""),
                category=HabitCategory(habit_data.get("category", "personal")),
                frequency=HabitFrequency(habit_data.get("frequency", "daily")),
                target_count=habit_data.get("target_count", 1),
                created_at=datetime.now(),
                reminder_time=habit_data.get("reminder_time"),
                difficulty=habit_data.get("difficulty", 1),
                reward_points=habit_data.get("difficulty", 1) * 10
            )
            
            # Store in database
            if self.db:
                await self._store_habit(habit)
                
            # Generate AI-powered habit insights
            insights = await self._generate_habit_insights(habit)
            
            return {
                "habit_id": habit.id,
                "status": "created",
                "habit": self._habit_to_dict(habit),
                "insights": insights,
                "message": f"Great choice! '{habit.name}' is now being tracked. {insights.get('motivation', '')}"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to create habit: {str(e)}"
            }
    
    async def log_habit_completion(self, habit_id: str, completion_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Log completion of a habit"""
        try:
            habit = await self._get_habit(habit_id)
            if not habit:
                return {"status": "error", "message": "Habit not found"}
                
            # Record completion
            completion_time = datetime.now()
            habit.last_completed = completion_time
            habit.total_completions += 1
            
            # Update streak
            await self._update_streak(habit)
            
            # Store completion in database
            if self.db:
                await self._store_habit_completion(habit, completion_time, completion_data)
                await self._update_habit(habit)
            
            # Generate celebration message
            celebration = await self._generate_celebration_message(habit)
            
            # Check for milestone achievements
            milestones = await self._check_milestones(habit)
            
            return {
                "status": "completed",
                "habit": self._habit_to_dict(habit),
                "celebration": celebration,
                "milestones": milestones,
                "streak": habit.current_streak,
                "points_earned": habit.reward_points
            }
            
        except Exception as e:
            return {
                "status": "error", 
                "message": f"Failed to log completion: {str(e)}"
            }
    
    async def get_habits_summary(self) -> Dict[str, Any]:
        """Get comprehensive habits summary"""
        try:
            habits = await self._get_user_habits()
            
            # Calculate statistics
            stats = await self._calculate_habit_stats(habits)
            
            # Get today's pending habits
            pending_today = await self._get_pending_habits_today(habits)
            
            # Generate AI insights
            insights = await self._generate_daily_habit_insights(habits, stats)
            
            # Get habit streaks
            streaks = [{
                "habit_name": h.name,
                "current_streak": h.current_streak,
                "best_streak": h.best_streak
            } for h in habits]
            
            return {
                "status": "success",
                "stats": stats,
                "pending_today": [self._habit_to_dict(h) for h in pending_today],
                "streaks": streaks,
                "total_habits": len(habits),
                "insights": insights,
                "recommendations": await self._get_habit_recommendations(habits)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to get habits summary: {str(e)}"
            }
    
    async def analyze_habit_patterns(self, habit_id: str = None) -> Dict[str, Any]:
        """Analyze habit patterns and provide insights"""
        try:
            if habit_id:
                habits = [await self._get_habit(habit_id)]
            else:
                habits = await self._get_user_habits()
                
            # Get completion history
            completion_history = await self._get_completion_history(habits)
            
            # Analyze patterns using AI
            patterns = await self._analyze_patterns_with_ai(completion_history)
            
            # Generate actionable recommendations
            recommendations = await self._generate_pattern_recommendations(patterns)
            
            return {
                "status": "success",
                "patterns": patterns,
                "recommendations": recommendations,
                "completion_history": completion_history
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to analyze patterns: {str(e)}"
            }
    
    async def suggest_new_habits(self, preferences: Dict[str, Any] = None) -> Dict[str, Any]:
        """AI-powered habit suggestions based on user profile"""
        try:
            # Get user context
            user_context = await self._get_user_context()
            existing_habits = await self._get_user_habits()
            
            # Generate AI suggestions
            suggestions = await self._generate_habit_suggestions(user_context, existing_habits, preferences)
            
            return {
                "status": "success",
                "suggestions": suggestions,
                "existing_habits_count": len(existing_habits)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to generate suggestions: {str(e)}"
            }
    
    # Private helper methods
    
    async def _store_habit(self, habit: Habit):
        """Store habit in database"""
        if not self.db:
            return
            
        await self.db.execute("""
            INSERT INTO habits (id, user_id, name, description, category, frequency, 
                              target_count, current_streak, best_streak, total_completions, 
                              created_at, is_active, reminder_time, difficulty, reward_points)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
        """, habit.id, habit.user_id, habit.name, habit.description, habit.category.value,
             habit.frequency.value, habit.target_count, habit.current_streak, 
             habit.best_streak, habit.total_completions, habit.created_at, 
             habit.is_active, habit.reminder_time, habit.difficulty, habit.reward_points)
    
    async def _update_habit(self, habit: Habit):
        """Update habit in database"""
        if not self.db:
            return
            
        await self.db.execute("""
            UPDATE habits SET current_streak = $1, best_streak = $2, 
                            total_completions = $3, last_completed = $4
            WHERE id = $5 AND user_id = $6
        """, habit.current_streak, habit.best_streak, habit.total_completions,
             habit.last_completed, habit.id, habit.user_id)
    
    async def _store_habit_completion(self, habit: Habit, completion_time: datetime, data: Dict[str, Any]):
        """Store habit completion record"""
        if not self.db:
            return
            
        await self.db.execute("""
            INSERT INTO habit_completions (habit_id, user_id, completed_at, notes, metadata)
            VALUES ($1, $2, $3, $4, $5)
        """, habit.id, habit.user_id, completion_time, 
             data.get("notes") if data else None,
             json.dumps(data) if data else None)
    
    async def _get_habit(self, habit_id: str) -> Optional[Habit]:
        """Get habit by ID"""
        if not self.db:
            return None
            
        row = await self.db.fetchrow("""
            SELECT * FROM habits WHERE id = $1 AND user_id = $2
        """, habit_id, self.user_id)
        
        if row:
            return self._row_to_habit(row)
        return None
    
    async def _get_user_habits(self) -> List[Habit]:
        """Get all active habits for user"""
        if not self.db:
            return []
            
        rows = await self.db.fetch("""
            SELECT * FROM habits WHERE user_id = $1 AND is_active = true
            ORDER BY created_at DESC
        """, self.user_id)
        
        return [self._row_to_habit(row) for row in rows]
    
    def _row_to_habit(self, row) -> Habit:
        """Convert database row to Habit object"""
        return Habit(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            description=row["description"],
            category=HabitCategory(row["category"]),
            frequency=HabitFrequency(row["frequency"]),
            target_count=row["target_count"],
            current_streak=row["current_streak"],
            best_streak=row["best_streak"],
            total_completions=row["total_completions"],
            created_at=row["created_at"],
            last_completed=row["last_completed"],
            is_active=row["is_active"],
            reminder_time=row["reminder_time"],
            difficulty=row["difficulty"],
            reward_points=row["reward_points"]
        )
    
    def _habit_to_dict(self, habit: Habit) -> Dict[str, Any]:
        """Convert Habit object to dictionary"""
        return {
            "id": habit.id,
            "name": habit.name,
            "description": habit.description,
            "category": habit.category.value,
            "frequency": habit.frequency.value,
            "target_count": habit.target_count,
            "current_streak": habit.current_streak,
            "best_streak": habit.best_streak,
            "total_completions": habit.total_completions,
            "last_completed": habit.last_completed.isoformat() if habit.last_completed else None,
            "is_active": habit.is_active,
            "reminder_time": habit.reminder_time,
            "difficulty": habit.difficulty,
            "reward_points": habit.reward_points
        }
    
    async def _update_streak(self, habit: Habit):
        """Update habit streak based on completion"""
        # Simple streak logic - can be enhanced with more sophisticated rules
        if habit.last_completed:
            days_since = (datetime.now() - habit.last_completed).days
            
            if days_since == 0:  # Completed today
                habit.current_streak += 1
            elif days_since == 1:  # Completed yesterday, continue streak
                habit.current_streak += 1
            else:  # Streak broken
                habit.current_streak = 1
                
        else:
            habit.current_streak = 1
            
        # Update best streak
        if habit.current_streak > habit.best_streak:
            habit.best_streak = habit.current_streak
    
    async def _generate_habit_insights(self, habit: Habit) -> Dict[str, Any]:
        """Generate AI insights for a new habit"""
        try:
            prompt = f"""
            Generate insights for a new habit:
            - Name: {habit.name}
            - Category: {habit.category.value}
            - Frequency: {habit.frequency.value}
            - Difficulty: {habit.difficulty}/5
            
            Provide:
            1. A motivational message
            2. Success tips
            3. Common challenges and how to overcome them
            
            Return JSON with: motivation, tips, challenges
            """
            
            response = await self.llm_service.generate_completion(
                prompt,
                system_prompt="You are a habit coach helping users build lasting habits.",
                temperature=0.8
            )
            
            return json.loads(response)
            
        except Exception as e:
            return {
                "motivation": "You've got this! Every expert was once a beginner.",
                "tips": ["Start small", "Be consistent", "Track your progress"],
                "challenges": ["Motivation dips are normal - focus on systems, not motivation"]
            }
    
    async def _generate_celebration_message(self, habit: Habit) -> str:
        """Generate AI celebration message for habit completion"""
        try:
            streak_milestone = ""
            if habit.current_streak in [7, 30, 60, 100, 365]:
                streak_milestone = f" You've reached a {habit.current_streak}-day streak milestone!"
            
            prompt = f"""
            Generate a brief, encouraging celebration message for completing the habit "{habit.name}".
            Current streak: {habit.current_streak} days
            Total completions: {habit.total_completions}
            {streak_milestone}
            
            Make it personal, positive, and motivating. Keep it under 50 words.
            """
            
            return await self.llm_service.generate_completion(
                prompt,
                system_prompt="You are an enthusiastic habit coach celebrating user achievements.",
                temperature=0.9
            )
            
        except Exception as e:
            return f"Great job completing '{habit.name}'! Keep up the momentum! 🎉"
    
    async def _check_milestones(self, habit: Habit) -> List[Dict[str, Any]]:
        """Check for milestone achievements"""
        milestones = []
        
        # Streak milestones
        streak_milestones = [3, 7, 14, 30, 60, 100, 365]
        if habit.current_streak in streak_milestones:
            milestones.append({
                "type": "streak",
                "value": habit.current_streak,
                "message": f"🔥 {habit.current_streak}-day streak achieved!",
                "points": habit.current_streak * 5
            })
        
        # Completion milestones
        completion_milestones = [10, 25, 50, 100, 250, 500, 1000]
        if habit.total_completions in completion_milestones:
            milestones.append({
                "type": "completion",
                "value": habit.total_completions,
                "message": f"🏆 {habit.total_completions} completions milestone!",
                "points": 100
            })
        
        return milestones
    
    async def _calculate_habit_stats(self, habits: List[Habit]) -> Dict[str, Any]:
        """Calculate habit statistics"""
        if not habits:
            return {
                "total_habits": 0,
                "active_streaks": 0,
                "total_completions": 0,
                "average_streak": 0,
                "completion_rate_week": 0
            }
        
        total_completions = sum(h.total_completions for h in habits)
        active_streaks = sum(1 for h in habits if h.current_streak > 0)
        average_streak = sum(h.current_streak for h in habits) / len(habits)
        
        return {
            "total_habits": len(habits),
            "active_streaks": active_streaks,
            "total_completions": total_completions,
            "average_streak": round(average_streak, 1),
            "completion_rate_week": await self._calculate_weekly_completion_rate(habits)
        }
    
    async def _calculate_weekly_completion_rate(self, habits: List[Habit]) -> float:
        """Calculate completion rate for the past week"""
        if not self.db:
            return 0.0
        
        week_ago = datetime.now() - timedelta(days=7)
        
        total_expected = len(habits) * 7  # Assuming daily habits for simplicity
        
        completed_count = await self.db.fetchrow("""
            SELECT COUNT(*) as count FROM habit_completions 
            WHERE user_id = $1 AND completed_at >= $2
        """, self.user_id, week_ago)
        
        if total_expected == 0:
            return 0.0
            
        return min(100.0, (completed_count["count"] / total_expected) * 100)
    
    async def _get_pending_habits_today(self, habits: List[Habit]) -> List[Habit]:
        """Get habits that haven't been completed today"""
        if not self.db:
            return habits
        
        today = datetime.now().date()
        
        completed_today = await self.db.fetch("""
            SELECT DISTINCT habit_id FROM habit_completions 
            WHERE user_id = $1 AND DATE(completed_at) = $2
        """, self.user_id, today)
        
        completed_habit_ids = {row["habit_id"] for row in completed_today}
        
        return [h for h in habits if h.id not in completed_habit_ids]
    
    async def _generate_daily_habit_insights(self, habits: List[Habit], stats: Dict[str, Any]) -> Dict[str, Any]:
        """Generate daily insights using AI"""
        try:
            prompt = f"""
            Generate daily habit insights based on:
            - Total habits: {stats['total_habits']}
            - Active streaks: {stats['active_streaks']}
            - Weekly completion rate: {stats['completion_rate_week']:.1f}%
            - Habits: {[h.name for h in habits[:5]]}
            
            Provide a brief, actionable daily insight and motivation.
            Return JSON with: insight, motivation, focus_tip
            """
            
            response = await self.llm_service.generate_completion(
                prompt,
                system_prompt="You are a habit coach providing daily insights.",
                temperature=0.7
            )
            
            return json.loads(response)
            
        except Exception as e:
            return {
                "insight": "Focus on consistency over perfection.",
                "motivation": "Every small action builds toward your bigger goals.",
                "focus_tip": "Start with your easiest habit to build momentum."
            }
    
    async def _get_habit_recommendations(self, habits: List[Habit]) -> List[Dict[str, Any]]:
        """Get AI-powered habit recommendations"""
        try:
            categories = [h.category.value for h in habits]
            
            prompt = f"""
            Based on existing habits in categories: {categories}
            Suggest 3 complementary habits that would create a well-rounded routine.
            
            Return JSON array with: name, category, reason, difficulty (1-5)
            """
            
            response = await self.llm_service.generate_completion(
                prompt,
                system_prompt="You are a habit expert recommending complementary habits.",
                temperature=0.8
            )
            
            return json.loads(response)
            
        except Exception as e:
            return [
                {
                    "name": "Morning gratitude",
                    "category": "mindfulness",
                    "reason": "Complements existing routine with mental wellness",
                    "difficulty": 2
                }
            ]
    
    async def _get_user_context(self) -> Dict[str, Any]:
        """Get user context for personalized suggestions"""
        if self.db:
            return await self.db.get_user_context(self.user_id)
        return {}
    
    async def _generate_habit_suggestions(self, user_context: Dict, existing_habits: List[Habit], preferences: Dict = None) -> List[Dict[str, Any]]:
        """Generate personalized habit suggestions"""
        try:
            existing_categories = [h.category.value for h in existing_habits]
            
            prompt = f"""
            Generate 5 personalized habit suggestions for a user with:
            - Existing habits: {[h.name for h in existing_habits[:10]]}
            - Categories covered: {existing_categories}
            - Preferences: {preferences or 'None specified'}
            
            Suggest habits that:
            1. Fill gaps in their routine
            2. Match their lifestyle
            3. Have high success potential
            
            Return JSON array with: name, description, category, frequency, difficulty, expected_benefits
            """
            
            response = await self.llm_service.generate_completion(
                prompt,
                system_prompt="You are a habit expert creating personalized recommendations.",
                temperature=0.8
            )
            
            return json.loads(response)
            
        except Exception as e:
            return [
                {
                    "name": "Daily water intake",
                    "description": "Drink 8 glasses of water throughout the day",
                    "category": "health",
                    "frequency": "daily",
                    "difficulty": 2,
                    "expected_benefits": "Better hydration and energy levels"
                }
            ]
    
    async def _get_completion_history(self, habits: List[Habit]) -> List[Dict[str, Any]]:
        """Get completion history for analysis"""
        if not self.db:
            return []
            
        habit_ids = [h.id for h in habits]
        if not habit_ids:
            return []
        
        # Get last 30 days of completions
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        rows = await self.db.fetch("""
            SELECT h.name, hc.completed_at, hc.notes 
            FROM habit_completions hc
            JOIN habits h ON h.id = hc.habit_id
            WHERE hc.user_id = $1 AND hc.completed_at >= $2
            ORDER BY hc.completed_at DESC
        """, self.user_id, thirty_days_ago)
        
        return [dict(row) for row in rows]
    
    async def _analyze_patterns_with_ai(self, completion_history: List[Dict]) -> Dict[str, Any]:
        """Analyze completion patterns using AI"""
        try:
            if not completion_history:
                return {"patterns": [], "insights": "Not enough data for pattern analysis yet."}
            
            prompt = f"""
            Analyze habit completion patterns from the last 30 days:
            Data points: {len(completion_history)}
            Recent completions: {completion_history[:10]}
            
            Identify:
            1. Weekly patterns (which days are strongest/weakest)
            2. Time-based trends
            3. Consistency insights
            4. Areas for improvement
            
            Return JSON with: patterns, insights, recommendations
            """
            
            response = await self.llm_service.generate_completion(
                prompt,
                system_prompt="You are a data analyst specializing in habit patterns.",
                temperature=0.6
            )
            
            return json.loads(response)
            
        except Exception as e:
            return {
                "patterns": ["Weekly consistency varies"],
                "insights": "Continue tracking to reveal more patterns",
                "recommendations": ["Focus on consistency over perfect completion"]
            }
    
    async def _generate_pattern_recommendations(self, patterns: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations from patterns"""
        recommendations = patterns.get("recommendations", [])
        
        # Add standard recommendations
        if not recommendations:
            recommendations = [
                "Set consistent reminder times",
                "Start with easier habits to build momentum",
                "Focus on one habit change at a time"
            ]
        
        return recommendations