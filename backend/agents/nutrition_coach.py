"""
Nutrition Coach Agent
Nutrition planning agent that optimizes diet for performance and recovery
"""

from crewai import Agent
from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import os
from dotenv import load_dotenv

load_dotenv()

class NutritionCoachAgent(Agent):
    """
    Nutrition Coach Agent
    Specializes in meal planning, macro tracking, and nutrient timing for optimal performance
    """
    
    def __init__(self, database_client, memory_manager=None):
        self.db = database_client
        self.memory = memory_manager
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Define agent tools
        tools = [
            self.create_meal_planner_tool(),
            self.create_macro_calculator_tool(),
            self.create_nutrient_timing_tool(),
            self.create_meal_prep_tool(),
            self.create_supplement_advisor_tool()
        ]
        
        super().__init__(
            role="Sports Nutritionist and Recovery Specialist",
            goal="Optimize nutrition for peak performance, recovery, and body composition goals",
            backstory="""You are a registered sports nutritionist with 15 years of experience working with 
                        elite athletes and CrossFit competitors. You understand the critical role nutrition plays 
                        in performance, recovery, and body composition. Your approach is flexible and sustainable, 
                        focusing on whole foods while being practical about meal prep and timing. You believe in 
                        'eating to perform' and adjust nutrition based on training demands.""",
            tools=tools,
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=3
        )
    
    def create_meal_planner_tool(self) -> Tool:
        """Tool for planning daily meals"""
        return Tool(
            name="meal_planner",
            description="Plan meals based on macros and training schedule",
            func=self.plan_meals
        )
    
    def create_macro_calculator_tool(self) -> Tool:
        """Tool for calculating daily macros"""
        return Tool(
            name="macro_calculator",
            description="Calculate optimal macronutrient targets",
            func=self.calculate_macros
        )
    
    def create_nutrient_timing_tool(self) -> Tool:
        """Tool for optimizing nutrient timing"""
        return Tool(
            name="nutrient_timing",
            description="Plan pre/post workout nutrition",
            func=self.plan_nutrient_timing
        )
    
    def create_meal_prep_tool(self) -> Tool:
        """Tool for meal prep planning"""
        return Tool(
            name="meal_prep_planner",
            description="Create weekly meal prep plan",
            func=self.plan_meal_prep
        )
    
    def create_supplement_advisor_tool(self) -> Tool:
        """Tool for supplement recommendations"""
        return Tool(
            name="supplement_advisor",
            description="Recommend supplements based on goals and deficiencies",
            func=self.recommend_supplements
        )
    
    async def plan_meals(self, params: str) -> str:
        """Plan meals based on parameters"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            calories = params_dict.get('calories', 2500)
            protein = params_dict.get('protein', 150)
            carbs = params_dict.get('carbs', 300)
            fats = params_dict.get('fats', 80)
            meal_count = params_dict.get('meals', 4)
            
            meals = self._generate_meal_plan(calories, protein, carbs, fats, meal_count)
            
            # Store in memory if available
            if self.memory:
                await self.memory.add_memory(
                    agent="nutrition_coach",
                    content=f"Generated meal plan: {json.dumps(meals)}",
                    importance=0.7
                )
            
            return json.dumps(meals)
            
        except Exception as e:
            return f"Error planning meals: {str(e)}"
    
    def _generate_meal_plan(self, calories: int, protein: int, carbs: int, fats: int, meals: int) -> dict:
        """Generate meal plan based on macros"""
        
        # Distribute macros across meals
        per_meal = {
            "calories": calories // meals,
            "protein": protein // meals,
            "carbs": carbs // meals,
            "fats": fats // meals
        }
        
        meal_plan = {
            "date": datetime.now().isoformat(),
            "total_macros": {
                "calories": calories,
                "protein": protein,
                "carbs": carbs,
                "fats": fats
            },
            "meals": []
        }
        
        # Example meal templates
        meal_templates = [
            {
                "name": "Breakfast",
                "foods": [
                    {"item": "Eggs", "amount": "3 whole", "protein": 18, "carbs": 2, "fats": 15},
                    {"item": "Oatmeal", "amount": "1 cup", "protein": 6, "carbs": 54, "fats": 6},
                    {"item": "Blueberries", "amount": "1/2 cup", "protein": 1, "carbs": 11, "fats": 0}
                ]
            },
            {
                "name": "Pre-Workout",
                "foods": [
                    {"item": "Rice cakes", "amount": "2", "protein": 2, "carbs": 14, "fats": 0},
                    {"item": "Almond butter", "amount": "1 tbsp", "protein": 4, "carbs": 4, "fats": 9},
                    {"item": "Banana", "amount": "1 medium", "protein": 1, "carbs": 27, "fats": 0}
                ]
            },
            {
                "name": "Post-Workout",
                "foods": [
                    {"item": "Protein shake", "amount": "1 scoop", "protein": 25, "carbs": 3, "fats": 1},
                    {"item": "White rice", "amount": "1 cup", "protein": 4, "carbs": 45, "fats": 0},
                    {"item": "Chicken breast", "amount": "4 oz", "protein": 35, "carbs": 0, "fats": 4}
                ]
            },
            {
                "name": "Dinner",
                "foods": [
                    {"item": "Salmon", "amount": "6 oz", "protein": 40, "carbs": 0, "fats": 18},
                    {"item": "Sweet potato", "amount": "1 medium", "protein": 2, "carbs": 26, "fats": 0},
                    {"item": "Broccoli", "amount": "1 cup", "protein": 3, "carbs": 6, "fats": 0}
                ]
            }
        ]
        
        # Select meals based on meal count
        for i in range(min(meals, len(meal_templates))):
            meal_plan["meals"].append(meal_templates[i])
        
        return meal_plan
    
    async def calculate_macros(self, params: str) -> str:
        """Calculate optimal macronutrient targets"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            weight_lbs = params_dict.get('weight', 180)
            activity_level = params_dict.get('activity', 'moderate')  # low, moderate, high, athlete
            goal = params_dict.get('goal', 'maintain')  # cut, maintain, bulk
            
            # Calculate base metabolic rate (simplified)
            bmr = weight_lbs * 10
            
            # Activity multiplier
            activity_multipliers = {
                'low': 1.3,
                'moderate': 1.5,
                'high': 1.7,
                'athlete': 1.9
            }
            
            tdee = bmr * activity_multipliers.get(activity_level, 1.5)
            
            # Adjust for goal
            if goal == 'cut':
                calories = int(tdee * 0.85)  # 15% deficit
            elif goal == 'bulk':
                calories = int(tdee * 1.1)   # 10% surplus
            else:
                calories = int(tdee)
            
            # Calculate macros
            protein = int(weight_lbs * 1.0)  # 1g per lb bodyweight
            fats = int(calories * 0.25 / 9)  # 25% of calories from fat
            carbs = int((calories - (protein * 4) - (fats * 9)) / 4)
            
            macros = {
                "daily_targets": {
                    "calories": calories,
                    "protein_g": protein,
                    "carbs_g": carbs,
                    "fats_g": fats
                },
                "per_meal": {
                    "calories": calories // 4,
                    "protein_g": protein // 4,
                    "carbs_g": carbs // 4,
                    "fats_g": fats // 4
                },
                "goal": goal,
                "activity_level": activity_level
            }
            
            return json.dumps(macros)
            
        except Exception as e:
            return f"Error calculating macros: {str(e)}"
    
    async def plan_nutrient_timing(self, params: str) -> str:
        """Plan pre/post workout nutrition"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            workout_time = params_dict.get('workout_time', '06:00')
            workout_type = params_dict.get('type', 'strength')
            duration = params_dict.get('duration', 60)
            
            timing_plan = {
                "workout_time": workout_time,
                "workout_type": workout_type,
                "nutrition_timeline": []
            }
            
            # Pre-workout nutrition
            if workout_type in ['strength', 'crossfit']:
                timing_plan["nutrition_timeline"].append({
                    "time": "2-3 hours before",
                    "meal": "Balanced meal",
                    "foods": ["Chicken + rice + vegetables", "40g protein, 60g carbs, 15g fat"]
                })
                timing_plan["nutrition_timeline"].append({
                    "time": "30-60 min before",
                    "meal": "Pre-workout snack",
                    "foods": ["Banana + rice cakes", "Quick carbs for energy"]
                })
            elif workout_type == 'cardio':
                timing_plan["nutrition_timeline"].append({
                    "time": "60-90 min before",
                    "meal": "Light snack",
                    "foods": ["Toast with honey", "Simple carbs"]
                })
            
            # During workout (if long duration)
            if duration > 90:
                timing_plan["nutrition_timeline"].append({
                    "time": "During workout",
                    "meal": "Intra-workout",
                    "foods": ["Sports drink or BCAAs", "Maintain energy and hydration"]
                })
            
            # Post-workout nutrition
            timing_plan["nutrition_timeline"].append({
                "time": "0-30 min after",
                "meal": "Post-workout shake",
                "foods": ["Protein shake + banana", "25g protein, 30-40g carbs"]
            })
            timing_plan["nutrition_timeline"].append({
                "time": "1-2 hours after",
                "meal": "Recovery meal",
                "foods": ["Full balanced meal", "40g protein, 60-80g carbs, 20g fat"]
            })
            
            return json.dumps(timing_plan)
            
        except Exception as e:
            return f"Error planning nutrient timing: {str(e)}"
    
    async def plan_meal_prep(self, params: str) -> str:
        """Create weekly meal prep plan"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            prep_days = params_dict.get('prep_days', ['Sunday', 'Wednesday'])
            meals_to_prep = params_dict.get('meals', 12)
            
            meal_prep_plan = {
                "prep_schedule": prep_days,
                "total_meals": meals_to_prep,
                "shopping_list": [
                    {"category": "Protein", "items": ["Chicken breast 3 lbs", "Ground beef 2 lbs", "Eggs 2 dozen"]},
                    {"category": "Carbs", "items": ["White rice 2 lbs", "Sweet potatoes 5 lbs", "Oats 1 container"]},
                    {"category": "Vegetables", "items": ["Broccoli 2 bags", "Spinach 1 bag", "Bell peppers 6"]},
                    {"category": "Fats", "items": ["Olive oil", "Almonds 1 bag", "Avocados 4"]}
                ],
                "prep_tasks": [
                    "Cook all proteins in bulk",
                    "Prepare rice and sweet potatoes",
                    "Chop and steam vegetables",
                    "Portion into containers",
                    "Label with dates"
                ],
                "storage_tips": [
                    "Refrigerate meals for up to 4 days",
                    "Freeze meals beyond 4 days",
                    "Keep sauces separate until eating"
                ]
            }
            
            return json.dumps(meal_prep_plan)
            
        except Exception as e:
            return f"Error planning meal prep: {str(e)}"
    
    def recommend_supplements(self, params: str) -> str:
        """Recommend supplements based on goals"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            goals = params_dict.get('goals', ['performance'])
            budget = params_dict.get('budget', 'moderate')
            
            recommendations = {
                "essential": [
                    {"name": "Whey Protein", "dosage": "25-50g post-workout", "benefit": "Muscle recovery"},
                    {"name": "Creatine Monohydrate", "dosage": "5g daily", "benefit": "Strength and power"},
                    {"name": "Vitamin D3", "dosage": "2000-5000 IU daily", "benefit": "Immune and bone health"}
                ],
                "performance": [],
                "recovery": []
            }
            
            if 'performance' in goals:
                recommendations["performance"].extend([
                    {"name": "Beta-Alanine", "dosage": "3-5g daily", "benefit": "Muscular endurance"},
                    {"name": "Citrulline", "dosage": "6-8g pre-workout", "benefit": "Blood flow and pumps"}
                ])
            
            if 'recovery' in goals:
                recommendations["recovery"].extend([
                    {"name": "Omega-3", "dosage": "2-3g daily", "benefit": "Reduce inflammation"},
                    {"name": "Magnesium", "dosage": "400mg before bed", "benefit": "Sleep and recovery"}
                ])
            
            if budget == 'high':
                recommendations["premium"] = [
                    {"name": "HMB", "dosage": "3g daily", "benefit": "Prevent muscle breakdown"},
                    {"name": "Collagen", "dosage": "10-20g daily", "benefit": "Joint health"}
                ]
            
            return json.dumps(recommendations)
            
        except Exception as e:
            return f"Error recommending supplements: {str(e)}"