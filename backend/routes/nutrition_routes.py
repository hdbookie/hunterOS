"""
Nutrition API Routes
FastAPI routes for the NutritionAgent
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime, date, timedelta
from agents.nutrition_agent import NutritionAgent, MealType
from database.connection import DatabaseConnection
from security.auth import get_current_user

router = APIRouter(prefix="/api/nutrition", tags=["nutrition"])

# Pydantic models for request/response
class LogMealRequest(BaseModel):
    meal_type: MealType = MealType.SNACK
    foods_description: Optional[str] = Field(None, max_length=500)
    foods: Optional[List[Dict[str, Any]]] = None
    date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=200)

class MealSuggestionRequest(BaseModel):
    meal_type: MealType
    preferences: Optional[Dict[str, Any]] = None

class NutritionGoalsRequest(BaseModel):
    daily_calories: Optional[int] = Field(None, ge=800, le=4000)
    protein_g: Optional[float] = Field(None, ge=0, le=300)
    carbs_g: Optional[float] = Field(None, ge=0, le=500)
    fat_g: Optional[float] = Field(None, ge=0, le=200)
    meals_per_day: Optional[int] = Field(None, ge=1, le=6)

# Dependency to get database connection
async def get_db():
    db = DatabaseConnection()
    try:
        await db.connect()
        yield db
    finally:
        await db.close()

@router.post("/meals/log")
async def log_meal(
    request: LogMealRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Log a meal with AI-powered nutrition analysis"""
    try:
        agent = NutritionAgent(current_user["sub"], db)
        
        meal_data = {
            "meal_type": request.meal_type,
            "foods_description": request.foods_description,
            "foods": request.foods,
            "date": request.date or datetime.now().date(),
            "notes": request.notes
        }
        
        result = await agent.log_meal(meal_data)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Meal logged successfully",
                "meal": result["meal_logged"],
                "analysis": result["analysis"],
                "daily_summary": result["daily_summary"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log meal: {str(e)}")

@router.get("/summary")
async def get_daily_summary(
    date: Optional[date] = None,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get daily nutrition summary"""
    try:
        agent = NutritionAgent(current_user["sub"], db)
        
        target_date = date or datetime.now().date()
        result = await agent.get_daily_nutrition_summary(target_date)
        
        return {
            "success": True,
            "summary": result
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get daily summary: {str(e)}")

@router.get("/trends")
async def get_nutrition_trends(
    days: int = 7,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get nutrition trends analysis"""
    try:
        if days < 1 or days > 90:
            raise HTTPException(status_code=400, detail="Days must be between 1 and 90")
        
        agent = NutritionAgent(current_user["sub"], db)
        result = await agent.get_nutrition_trends(days)
        
        if result["success"]:
            return {
                "success": True,
                "trends": result
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get nutrition trends: {str(e)}")

@router.post("/suggestions")
async def get_meal_suggestions(
    request: MealSuggestionRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get AI-powered meal suggestions"""
    try:
        agent = NutritionAgent(current_user["sub"], db)
        
        result = await agent.get_meal_suggestions(
            meal_type=request.meal_type,
            preferences=request.preferences or {}
        )
        
        if result["success"]:
            return {
                "success": True,
                "suggestions": result["suggestions"],
                "context": result["context"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get meal suggestions: {str(e)}")

@router.post("/goals/analyze")
async def analyze_nutrition_goals(
    request: NutritionGoalsRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Analyze nutrition progress against goals"""
    try:
        agent = NutritionAgent(current_user["sub"], db)
        
        # Convert request to goals dict, excluding None values
        goals = {}
        if request.daily_calories is not None:
            goals["daily_calories"] = request.daily_calories
        if request.protein_g is not None:
            goals["protein_g"] = request.protein_g
        if request.carbs_g is not None:
            goals["carbs_g"] = request.carbs_g
        if request.fat_g is not None:
            goals["fat_g"] = request.fat_g
        if request.meals_per_day is not None:
            goals["meals_per_day"] = request.meals_per_day
        
        result = await agent.analyze_nutrition_goals(goals if goals else None)
        
        if result["success"]:
            return {
                "success": True,
                "analysis": result
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze nutrition goals: {str(e)}")

@router.get("/goals/analyze")
async def analyze_default_nutrition_goals(
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Analyze nutrition progress against default goals"""
    try:
        agent = NutritionAgent(current_user["sub"], db)
        
        result = await agent.analyze_nutrition_goals()
        
        if result["success"]:
            return {
                "success": True,
                "analysis": result
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze nutrition goals: {str(e)}")

@router.get("/meals")
async def get_meals(
    date: Optional[date] = None,
    days: Optional[int] = None,
    meal_type: Optional[MealType] = None,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get meals with optional filtering"""
    try:
        if days and (days < 1 or days > 30):
            raise HTTPException(status_code=400, detail="Days must be between 1 and 30")
        
        # Build query based on parameters
        where_conditions = ["user_id = $1"]
        query_params = [current_user["sub"]]
        param_index = 2
        
        if date:
            where_conditions.append(f"date = ${param_index}")
            query_params.append(date)
            param_index += 1
        elif days:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days-1)
            where_conditions.append(f"date BETWEEN ${param_index} AND ${param_index + 1}")
            query_params.extend([start_date, end_date])
            param_index += 2
        
        if meal_type:
            where_conditions.append(f"meal_type = ${param_index}")
            query_params.append(meal_type)
            param_index += 1
        
        query = f"""
            SELECT * FROM nutrition_logs
            WHERE {' AND '.join(where_conditions)}
            ORDER BY date DESC, created_at DESC
            LIMIT 50
        """
        
        meals = await db.fetch(query, *query_params)
        
        return {
            "success": True,
            "meals": [dict(meal) for meal in meals],
            "count": len(meals)
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get meals: {str(e)}")

@router.delete("/meals/{meal_id}")
async def delete_meal(
    meal_id: str,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Delete a logged meal"""
    try:
        query = """
            DELETE FROM nutrition_logs
            WHERE id = $1 AND user_id = $2
            RETURNING *
        """
        
        result = await db.fetchrow(query, meal_id, current_user["sub"])
        
        if result:
            return {
                "success": True,
                "message": "Meal deleted successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Meal not found")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete meal: {str(e)}")

@router.get("/stats")
async def get_nutrition_stats(
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get basic nutrition statistics"""
    try:
        # Get stats for last 7 days
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=6)
        
        query = """
            SELECT 
                COUNT(*) as total_meals,
                COUNT(DISTINCT date) as days_logged,
                AVG(calories) as avg_calories_per_meal,
                SUM(calories) as total_calories,
                AVG(protein_g) as avg_protein,
                AVG(carbs_g) as avg_carbs,
                AVG(fat_g) as avg_fat
            FROM nutrition_logs
            WHERE user_id = $1 AND date BETWEEN $2 AND $3
        """
        
        stats_result = await db.fetchrow(query, current_user["sub"], start_date, end_date)
        
        # Get meal type distribution
        meal_type_query = """
            SELECT meal_type, COUNT(*) as count
            FROM nutrition_logs
            WHERE user_id = $1 AND date BETWEEN $2 AND $3
            GROUP BY meal_type
        """
        
        meal_types = await db.fetch(meal_type_query, current_user["sub"], start_date, end_date)
        meal_type_counts = {meal["meal_type"]: meal["count"] for meal in meal_types}
        
        return {
            "success": True,
            "period": f"{start_date} to {end_date}",
            "stats": {
                "total_meals": stats_result["total_meals"] or 0,
                "days_logged": stats_result["days_logged"] or 0,
                "avg_calories_per_meal": round(stats_result["avg_calories_per_meal"] or 0, 1),
                "total_calories": stats_result["total_calories"] or 0,
                "avg_protein": round(stats_result["avg_protein"] or 0, 1),
                "avg_carbs": round(stats_result["avg_carbs"] or 0, 1),
                "avg_fat": round(stats_result["avg_fat"] or 0, 1),
                "meal_type_distribution": meal_type_counts
            }
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get nutrition stats: {str(e)}")

class QuickLogRequest(BaseModel):
    meal_description: str = Field(..., min_length=1, max_length=200)
    meal_type: MealType = MealType.SNACK

@router.post("/quick-log")
async def quick_log_meal(
    request: QuickLogRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Quick meal logging with just a description"""
    try:
        agent = NutritionAgent(current_user["sub"], db)
        
        meal_data = {
            "meal_type": request.meal_type,
            "foods_description": request.meal_description,
            "date": datetime.now().date()
        }
        
        result = await agent.log_meal(meal_data)
        
        if result["success"]:
            return {
                "success": True,
                "message": f"{meal_type.title()} logged successfully",
                "analysis": result["analysis"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log meal: {str(e)}")