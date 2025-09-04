"""
Nutrition Logging Agent
AI-powered nutrition tracking and meal planning assistant
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta, date
from enum import Enum
import json
import asyncio
from database.connection import DatabaseConnection
from services.llm_service import LLMService

class MealType(str, Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"

class NutritionAgent:
    """
    AI-powered nutrition agent that helps users track meals, analyze nutrition,
    and get personalized meal recommendations.
    """
    
    def __init__(self, user_id: str, db: DatabaseConnection = None):
        self.user_id = user_id
        self.db = db or DatabaseConnection()
        self.llm_service = LLMService()
        self.agent_name = "NutritionAgent"
    
    async def log_meal(self, meal_data: Dict[str, Any]) -> Dict[str, Any]:
        """Log a meal with AI-powered food analysis"""
        try:
            # Extract meal data
            meal_type = meal_data.get("meal_type", MealType.SNACK)
            foods_description = meal_data.get("foods_description", "")
            foods_list = meal_data.get("foods", [])
            date_logged = meal_data.get("date", datetime.now().date())
            
            if not foods_description and not foods_list:
                return {
                    "success": False,
                    "error": "Either foods_description or foods list is required"
                }
            
            # AI analysis of meal
            if foods_description:
                nutrition_analysis = await self._analyze_meal_description(foods_description, meal_type)
            else:
                nutrition_analysis = await self._analyze_foods_list(foods_list, meal_type)
            
            # Prepare nutrition log entry
            nutrition_entry = {
                "date": date_logged,
                "meal_type": meal_type,
                "foods": json.dumps(nutrition_analysis.get("parsed_foods", foods_list)),
                "calories": nutrition_analysis.get("total_calories", 0),
                "protein_g": nutrition_analysis.get("protein_g", 0),
                "carbs_g": nutrition_analysis.get("carbs_g", 0),
                "fat_g": nutrition_analysis.get("fat_g", 0),
                "notes": meal_data.get("notes", nutrition_analysis.get("notes", ""))
            }
            
            # Store in database
            await self._store_nutrition_log(nutrition_entry)
            
            # Store memory for learning
            await self._store_nutrition_memory(
                f"Logged {meal_type}: {foods_description or str(foods_list)}",
                {
                    "action": "log_meal",
                    "meal_type": meal_type,
                    "nutrition": nutrition_analysis,
                    "date": date_logged.isoformat()
                }
            )
            
            # Get daily nutrition summary
            daily_summary = await self.get_daily_nutrition_summary(date_logged)
            
            return {
                "success": True,
                "meal_logged": nutrition_entry,
                "analysis": nutrition_analysis,
                "daily_summary": daily_summary
            }
            
        except Exception as e:
            print(f"Error logging meal: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_daily_nutrition_summary(self, target_date: date = None) -> Dict[str, Any]:
        """Get comprehensive nutrition summary for a specific date"""
        try:
            if not target_date:
                target_date = datetime.now().date()
            
            # Get all meals for the day
            query = """
                SELECT * FROM nutrition_logs
                WHERE user_id = $1 AND date = $2
                ORDER BY meal_type, created_at
            """
            
            meals = await self.db.fetch(query, self.user_id, target_date)
            meals_list = [dict(meal) for meal in meals]
            
            if not meals_list:
                return {
                    "date": target_date.isoformat(),
                    "meals": [],
                    "totals": {
                        "calories": 0,
                        "protein_g": 0,
                        "carbs_g": 0,
                        "fat_g": 0
                    },
                    "meal_breakdown": {},
                    "ai_insights": ["No meals logged for this day"]
                }
            
            # Calculate totals
            totals = {
                "calories": sum(meal.get("calories", 0) for meal in meals_list),
                "protein_g": sum(meal.get("protein_g", 0) for meal in meals_list),
                "carbs_g": sum(meal.get("carbs_g", 0) for meal in meals_list),
                "fat_g": sum(meal.get("fat_g", 0) for meal in meals_list)
            }
            
            # Group by meal type
            meal_breakdown = {}
            for meal in meals_list:
                meal_type = meal["meal_type"]
                if meal_type not in meal_breakdown:
                    meal_breakdown[meal_type] = {
                        "count": 0,
                        "calories": 0,
                        "foods": []
                    }
                meal_breakdown[meal_type]["count"] += 1
                meal_breakdown[meal_type]["calories"] += meal.get("calories", 0)
                meal_breakdown[meal_type]["foods"].extend(json.loads(meal.get("foods", "[]")))
            
            # Generate AI insights
            ai_insights = await self._generate_daily_insights(meals_list, totals)
            
            return {
                "date": target_date.isoformat(),
                "meals": meals_list,
                "totals": totals,
                "meal_breakdown": meal_breakdown,
                "ai_insights": ai_insights
            }
            
        except Exception as e:
            print(f"Error getting daily summary: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_nutrition_trends(self, days: int = 7) -> Dict[str, Any]:
        """Analyze nutrition trends over time"""
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days-1)
            
            query = """
                SELECT date, 
                       SUM(calories) as total_calories,
                       SUM(protein_g) as total_protein,
                       SUM(carbs_g) as total_carbs,
                       SUM(fat_g) as total_fat,
                       COUNT(*) as meal_count
                FROM nutrition_logs
                WHERE user_id = $1 AND date BETWEEN $2 AND $3
                GROUP BY date
                ORDER BY date
            """
            
            daily_totals = await self.db.fetch(query, self.user_id, start_date, end_date)
            trends_data = [dict(day) for day in daily_totals]
            
            if not trends_data:
                return {
                    "success": True,
                    "period": f"{start_date} to {end_date}",
                    "trends": [],
                    "averages": {},
                    "insights": ["No nutrition data available for this period"]
                }
            
            # Calculate averages
            total_days = len(trends_data)
            averages = {
                "calories": sum(day["total_calories"] or 0 for day in trends_data) / total_days,
                "protein_g": sum(day["total_protein"] or 0 for day in trends_data) / total_days,
                "carbs_g": sum(day["total_carbs"] or 0 for day in trends_data) / total_days,
                "fat_g": sum(day["total_fat"] or 0 for day in trends_data) / total_days,
                "meals_per_day": sum(day["meal_count"] for day in trends_data) / total_days
            }
            
            # Generate trend insights
            insights = await self._generate_trend_insights(trends_data, averages)
            
            return {
                "success": True,
                "period": f"{start_date} to {end_date}",
                "trends": trends_data,
                "averages": averages,
                "insights": insights
            }
            
        except Exception as e:
            print(f"Error analyzing trends: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_meal_suggestions(self, meal_type: MealType, preferences: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get AI-powered meal suggestions based on nutrition goals and preferences"""
        try:
            preferences = preferences or {}
            
            # Get user's recent nutrition patterns
            recent_meals = await self._get_recent_meals(days=7)
            
            # Get daily nutrition summary for context
            today_summary = await self.get_daily_nutrition_summary()
            
            # Generate personalized suggestions
            suggestions = await self._generate_meal_suggestions(
                meal_type, 
                preferences, 
                recent_meals, 
                today_summary
            )
            
            return {
                "success": True,
                "meal_type": meal_type,
                "suggestions": suggestions,
                "context": {
                    "todays_nutrition": today_summary.get("totals", {}),
                    "preferences": preferences
                }
            }
            
        except Exception as e:
            print(f"Error generating meal suggestions: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def analyze_nutrition_goals(self, goals: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze current nutrition against user goals"""
        try:
            # Default nutrition goals if none provided
            default_goals = {
                "daily_calories": 2000,
                "protein_g": 150,
                "carbs_g": 200,
                "fat_g": 65,
                "meals_per_day": 3
            }
            
            nutrition_goals = goals or default_goals
            
            # Get recent nutrition data (last 7 days)
            trends = await self.get_nutrition_trends(7)
            
            if not trends["success"] or not trends["trends"]:
                return {
                    "success": True,
                    "goals": nutrition_goals,
                    "progress": {},
                    "recommendations": ["Start logging meals to track progress toward your goals"]
                }
            
            averages = trends["averages"]
            
            # Calculate goal progress
            progress = {}
            for goal_key, goal_value in nutrition_goals.items():
                if goal_key in averages:
                    actual = averages[goal_key]
                    progress[goal_key] = {
                        "goal": goal_value,
                        "actual": round(actual, 1),
                        "percentage": round((actual / goal_value) * 100, 1) if goal_value > 0 else 0,
                        "status": self._get_goal_status(actual, goal_value)
                    }
            
            # Generate personalized recommendations
            recommendations = await self._generate_goal_recommendations(progress, trends["trends"])
            
            return {
                "success": True,
                "goals": nutrition_goals,
                "progress": progress,
                "period_analyzed": "Last 7 days",
                "recommendations": recommendations
            }
            
        except Exception as e:
            print(f"Error analyzing nutrition goals: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _get_goal_status(self, actual: float, goal: float) -> str:
        """Determine goal achievement status"""
        percentage = (actual / goal) * 100 if goal > 0 else 0
        
        if percentage >= 90 and percentage <= 110:
            return "on_track"
        elif percentage < 90:
            return "under_target"
        else:
            return "over_target"
    
    async def _analyze_meal_description(self, description: str, meal_type: str) -> Dict[str, Any]:
        """Use AI to analyze meal description and extract nutrition info"""
        try:
            prompt = f"""
            Analyze this {meal_type} meal description and provide nutrition information:
            
            "{description}"
            
            Please provide:
            1. List of foods with estimated portions
            2. Total estimated calories
            3. Macronutrients (protein, carbs, fat) in grams
            4. Any nutrition notes or observations
            
            Respond in JSON format with keys: parsed_foods, total_calories, protein_g, carbs_g, fat_g, notes
            """
            
            response = await self.llm_service.generate_response(prompt)
            
            try:
                analysis = json.loads(response)
                return analysis
            except json.JSONDecodeError:
                return self._get_fallback_nutrition_analysis(description, meal_type)
                
        except Exception as e:
            print(f"AI nutrition analysis failed: {e}")
            return self._get_fallback_nutrition_analysis(description, meal_type)
    
    async def _analyze_foods_list(self, foods: List[Dict[str, Any]], meal_type: str) -> Dict[str, Any]:
        """Analyze a structured list of foods"""
        try:
            # Simple analysis based on common food data
            total_calories = 0
            total_protein = 0
            total_carbs = 0
            total_fat = 0
            
            for food in foods:
                # Use provided nutrition data or estimate
                total_calories += food.get("calories", 100)  # Default estimate
                total_protein += food.get("protein_g", 5)
                total_carbs += food.get("carbs_g", 15)
                total_fat += food.get("fat_g", 3)
            
            return {
                "parsed_foods": foods,
                "total_calories": total_calories,
                "protein_g": total_protein,
                "carbs_g": total_carbs,
                "fat_g": total_fat,
                "notes": f"Analyzed {len(foods)} food items"
            }
            
        except Exception as e:
            print(f"Foods list analysis failed: {e}")
            return self._get_fallback_nutrition_analysis(str(foods), meal_type)
    
    def _get_fallback_nutrition_analysis(self, description: str, meal_type: str) -> Dict[str, Any]:
        """Fallback nutrition analysis when AI is unavailable"""
        # Simple heuristic based on meal type
        base_calories = {
            MealType.BREAKFAST: 400,
            MealType.LUNCH: 600,
            MealType.DINNER: 700,
            MealType.SNACK: 200
        }
        
        calories = base_calories.get(meal_type, 300)
        
        # Rough macronutrient distribution
        protein = calories * 0.15 / 4  # 15% protein
        carbs = calories * 0.50 / 4    # 50% carbs
        fat = calories * 0.35 / 9      # 35% fat
        
        return {
            "parsed_foods": [{"name": description, "estimated": True}],
            "total_calories": calories,
            "protein_g": round(protein, 1),
            "carbs_g": round(carbs, 1),
            "fat_g": round(fat, 1),
            "notes": "Estimated nutrition values - log specific foods for better accuracy"
        }
    
    async def _generate_daily_insights(self, meals: List[Dict], totals: Dict[str, float]) -> List[str]:
        """Generate AI-powered daily nutrition insights"""
        try:
            prompt = f"""
            Analyze this daily nutrition data and provide 2-3 concise insights:
            
            Total Nutrition:
            - Calories: {totals.get('calories', 0)}
            - Protein: {totals.get('protein_g', 0)}g
            - Carbs: {totals.get('carbs_g', 0)}g
            - Fat: {totals.get('fat_g', 0)}g
            
            Number of meals: {len(meals)}
            
            Focus on:
            1. Nutrition balance
            2. Meal timing/frequency
            3. Areas for improvement
            
            Return as JSON array of insight strings.
            """
            
            response = await self.llm_service.generate_response(prompt)
            
            try:
                insights = json.loads(response)
                return insights if isinstance(insights, list) else [response]
            except json.JSONDecodeError:
                return self._get_fallback_daily_insights(totals, len(meals))
                
        except Exception as e:
            print(f"AI insights generation failed: {e}")
            return self._get_fallback_daily_insights(totals, len(meals))
    
    def _get_fallback_daily_insights(self, totals: Dict[str, float], meal_count: int) -> List[str]:
        """Fallback insights when AI is unavailable"""
        insights = []
        
        calories = totals.get("calories", 0)
        protein = totals.get("protein_g", 0)
        
        if calories < 1200:
            insights.append("Consider adding more nutrient-dense foods to meet your energy needs")
        elif calories > 2500:
            insights.append("Monitor portion sizes to maintain a balanced caloric intake")
        
        if protein < 50:
            insights.append("Try to include more protein-rich foods like lean meats, fish, or legumes")
        
        if meal_count < 3:
            insights.append("Consider eating more regular meals throughout the day")
        
        if not insights:
            insights.append("Great job tracking your nutrition! Keep logging meals for better insights")
        
        return insights
    
    async def _generate_trend_insights(self, trends: List[Dict], averages: Dict[str, float]) -> List[str]:
        """Generate insights from nutrition trends"""
        try:
            if len(trends) < 3:
                return ["Log meals for a few more days to see meaningful trends"]
            
            # Simple trend analysis
            insights = []
            
            # Check calorie consistency
            calories = [day.get("total_calories", 0) for day in trends]
            max_cal = max(calories)
            min_cal = min(calories)
            
            if max_cal - min_cal > 800:
                insights.append("Your daily calories vary significantly - consider more consistent meal planning")
            
            # Check protein intake
            avg_protein = averages.get("protein_g", 0)
            if avg_protein < 80:
                insights.append("Consider increasing protein intake for better satiety and muscle support")
            
            # Check meal frequency
            avg_meals = averages.get("meals_per_day", 0)
            if avg_meals < 3:
                insights.append("Try eating more regular meals to maintain steady energy levels")
            
            return insights or ["Your nutrition patterns look consistent - keep up the good work!"]
            
        except Exception as e:
            print(f"Trend insights generation failed: {e}")
            return ["Continue tracking for personalized insights"]
    
    async def _generate_meal_suggestions(self, meal_type: MealType, preferences: Dict, recent_meals: List, today_summary: Dict) -> List[Dict[str, Any]]:
        """Generate AI-powered meal suggestions"""
        try:
            prompt = f"""
            Suggest 3 healthy {meal_type} options based on:
            
            Today's nutrition so far:
            - Calories: {today_summary.get('totals', {}).get('calories', 0)}
            - Protein: {today_summary.get('totals', {}).get('protein_g', 0)}g
            
            User preferences: {json.dumps(preferences)}
            
            Provide varied, nutritious suggestions with estimated calories and prep time.
            Return as JSON array with objects containing: name, description, estimated_calories, prep_time_minutes, ingredients
            """
            
            response = await self.llm_service.generate_response(prompt)
            
            try:
                suggestions = json.loads(response)
                return suggestions if isinstance(suggestions, list) else []
            except json.JSONDecodeError:
                return self._get_fallback_meal_suggestions(meal_type)
                
        except Exception as e:
            print(f"AI meal suggestions failed: {e}")
            return self._get_fallback_meal_suggestions(meal_type)
    
    def _get_fallback_meal_suggestions(self, meal_type: MealType) -> List[Dict[str, Any]]:
        """Fallback meal suggestions when AI is unavailable"""
        suggestions_map = {
            MealType.BREAKFAST: [
                {
                    "name": "Greek Yogurt Bowl",
                    "description": "Greek yogurt with berries and granola",
                    "estimated_calories": 300,
                    "prep_time_minutes": 5,
                    "ingredients": ["Greek yogurt", "mixed berries", "granola", "honey"]
                },
                {
                    "name": "Veggie Omelet",
                    "description": "2-egg omelet with spinach and cheese",
                    "estimated_calories": 350,
                    "prep_time_minutes": 10,
                    "ingredients": ["eggs", "spinach", "cheese", "bell peppers"]
                }
            ],
            MealType.LUNCH: [
                {
                    "name": "Quinoa Salad",
                    "description": "Quinoa with vegetables and grilled chicken",
                    "estimated_calories": 450,
                    "prep_time_minutes": 15,
                    "ingredients": ["quinoa", "chicken breast", "mixed vegetables", "olive oil"]
                }
            ],
            MealType.DINNER: [
                {
                    "name": "Baked Salmon",
                    "description": "Baked salmon with roasted vegetables",
                    "estimated_calories": 500,
                    "prep_time_minutes": 25,
                    "ingredients": ["salmon fillet", "broccoli", "sweet potato", "olive oil"]
                }
            ],
            MealType.SNACK: [
                {
                    "name": "Apple with Almonds",
                    "description": "Fresh apple slices with almond butter",
                    "estimated_calories": 200,
                    "prep_time_minutes": 2,
                    "ingredients": ["apple", "almond butter"]
                }
            ]
        }
        
        return suggestions_map.get(meal_type, [])
    
    async def _generate_goal_recommendations(self, progress: Dict, trends: List) -> List[str]:
        """Generate recommendations based on goal progress"""
        recommendations = []
        
        for goal, data in progress.items():
            status = data.get("status")
            
            if goal == "daily_calories":
                if status == "under_target":
                    recommendations.append("Consider adding healthy snacks or larger portions to meet calorie goals")
                elif status == "over_target":
                    recommendations.append("Focus on portion control and nutrient-dense, lower-calorie foods")
            
            elif goal == "protein_g":
                if status == "under_target":
                    recommendations.append("Include more protein sources like lean meats, fish, eggs, or plant-based options")
        
        if not recommendations:
            recommendations.append("You're doing great! Continue with your current nutrition approach")
        
        return recommendations
    
    async def _get_recent_meals(self, days: int = 7) -> List[Dict]:
        """Get recent meals for pattern analysis"""
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days-1)
            
            query = """
                SELECT * FROM nutrition_logs
                WHERE user_id = $1 AND date BETWEEN $2 AND $3
                ORDER BY date DESC, created_at DESC
                LIMIT 20
            """
            
            meals = await self.db.fetch(query, self.user_id, start_date, end_date)
            return [dict(meal) for meal in meals]
            
        except Exception as e:
            print(f"Error getting recent meals: {e}")
            return []
    
    async def _store_nutrition_log(self, entry: Dict[str, Any]):
        """Store nutrition log entry in database"""
        query = """
            INSERT INTO nutrition_logs (user_id, date, meal_type, foods, calories, protein_g, carbs_g, fat_g, notes)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        """
        
        await self.db.execute(
            query,
            self.user_id,
            entry["date"],
            entry["meal_type"],
            entry["foods"],
            entry["calories"],
            entry["protein_g"],
            entry["carbs_g"],
            entry["fat_g"],
            entry["notes"]
        )
    
    async def _store_nutrition_memory(self, content: str, context: Dict[str, Any]):
        """Store nutrition tracking memory for agent learning"""
        try:
            await self.db.store_memory(
                agent=self.agent_name,
                content=content,
                importance=0.5
            )
        except Exception as e:
            print(f"Failed to store nutrition memory: {e}")