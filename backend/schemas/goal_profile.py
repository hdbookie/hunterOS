"""
Goal Profile Schema
Pydantic models for user goal profiles and life coordination
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime

class FitnessGoals(BaseModel):
    """Fitness and health goals"""
    workout_frequency: Optional[str] = Field(None, description="How often to work out (e.g., '4-5 times per week')")
    workout_types: List[str] = Field(default_factory=list, description="Preferred workout types (CrossFit, weightlifting, etc.)")
    strength_targets: Dict[str, Any] = Field(default_factory=dict, description="Specific strength goals")
    cardio_goals: Dict[str, Any] = Field(default_factory=dict, description="Cardio and endurance goals")
    flexibility_goals: List[str] = Field(default_factory=list, description="Flexibility and mobility goals")
    current_fitness_level: Optional[str] = Field(None, description="Current fitness level assessment")

class WellnessGoals(BaseModel):
    """Wellness and mental health goals"""
    sleep_target: Optional[str] = Field(None, description="Sleep duration target (e.g., '7-8 hours')")
    sleep_schedule: Dict[str, Any] = Field(default_factory=dict, description="Preferred sleep/wake times")
    meditation_goals: Dict[str, Any] = Field(default_factory=dict, description="Meditation practice goals")
    stress_management: List[str] = Field(default_factory=list, description="Stress management techniques")
    mental_health_priorities: List[str] = Field(default_factory=list, description="Mental wellness priorities")

class ProductivityGoals(BaseModel):
    """Work and productivity goals"""
    work_schedule_preference: Optional[str] = Field(None, description="Preferred work schedule")
    focus_techniques: List[str] = Field(default_factory=list, description="Productivity techniques to use")
    time_management_goals: List[str] = Field(default_factory=list, description="Time management improvements")
    work_life_balance: Dict[str, Any] = Field(default_factory=dict, description="Work-life balance goals")
    career_objectives: List[str] = Field(default_factory=list, description="Career development goals")

class LearningGoals(BaseModel):
    """Learning and skill development goals"""
    skills_to_develop: List[str] = Field(default_factory=list, description="Skills to learn or improve")
    courses_interests: List[str] = Field(default_factory=list, description="Courses or subjects of interest")
    learning_style: Optional[str] = Field(None, description="Preferred learning style")
    time_commitment: Optional[str] = Field(None, description="Time available for learning")
    certifications_targets: List[str] = Field(default_factory=list, description="Certifications to pursue")

class NutritionGoals(BaseModel):
    """Nutrition and diet goals"""
    dietary_preferences: List[str] = Field(default_factory=list, description="Dietary preferences or restrictions")
    meal_planning: Dict[str, Any] = Field(default_factory=dict, description="Meal planning preferences")
    health_targets: Dict[str, Any] = Field(default_factory=dict, description="Health and nutrition targets")
    cooking_goals: List[str] = Field(default_factory=list, description="Cooking skills to develop")

class LifestyleGoals(BaseModel):
    """General lifestyle and personal goals"""
    social_goals: List[str] = Field(default_factory=list, description="Social and relationship goals")
    hobbies_interests: List[str] = Field(default_factory=list, description="Hobbies to pursue")
    travel_goals: List[str] = Field(default_factory=list, description="Travel and adventure goals")
    financial_goals: List[str] = Field(default_factory=list, description="Financial objectives")
    personal_growth: List[str] = Field(default_factory=list, description="Personal development goals")

class UserGoalProfileSchema(BaseModel):
    """Complete user goal profile schema"""
    
    # Goal categories
    fitness_goals: FitnessGoals = Field(default_factory=FitnessGoals)
    wellness_goals: WellnessGoals = Field(default_factory=WellnessGoals)
    productivity_goals: ProductivityGoals = Field(default_factory=ProductivityGoals)
    learning_goals: LearningGoals = Field(default_factory=LearningGoals)
    nutrition_goals: NutritionGoals = Field(default_factory=NutritionGoals)
    lifestyle_goals: LifestyleGoals = Field(default_factory=LifestyleGoals)
    
    # Overall priorities
    primary_focus: Optional[str] = Field(None, description="Current main priority area")
    core_values: List[str] = Field(default_factory=list, description="Core values and principles")
    life_vision: Optional[str] = Field(None, description="Long-term life vision statement")
    
    # Preferences and constraints
    preferences: Dict[str, Any] = Field(default_factory=dict, description="General preferences")
    constraints: Dict[str, Any] = Field(default_factory=dict, description="Time/resource constraints")
    
    # Tracking and progress
    current_challenges: List[str] = Field(default_factory=list, description="Current challenges")
    recent_wins: List[str] = Field(default_factory=list, description="Recent achievements")
    goal_status: Dict[str, Any] = Field(default_factory=dict, description="Progress on goals")
    
    # Personalization
    personality_type: Optional[str] = Field(None, description="Personality type")
    motivational_style: Optional[str] = Field(None, description="Preferred motivation style")
    communication_preference: Optional[str] = Field(None, description="Communication style preference")
    
    # Activity patterns
    active_hours: Dict[str, Any] = Field(default_factory=dict, description="Most active hours")
    workout_schedule: Dict[str, Any] = Field(default_factory=dict, description="Workout schedule")
    availability_patterns: Dict[str, Any] = Field(default_factory=dict, description="Regular commitments")

class UserGoalProfileUpdate(BaseModel):
    """Schema for updating user goal profile"""
    fitness_goals: Optional[FitnessGoals] = None
    wellness_goals: Optional[WellnessGoals] = None
    productivity_goals: Optional[ProductivityGoals] = None
    learning_goals: Optional[LearningGoals] = None
    nutrition_goals: Optional[NutritionGoals] = None
    lifestyle_goals: Optional[LifestyleGoals] = None
    
    primary_focus: Optional[str] = None
    core_values: Optional[List[str]] = None
    life_vision: Optional[str] = None
    
    preferences: Optional[Dict[str, Any]] = None
    constraints: Optional[Dict[str, Any]] = None
    
    current_challenges: Optional[List[str]] = None
    recent_wins: Optional[List[str]] = None
    goal_status: Optional[Dict[str, Any]] = None
    
    personality_type: Optional[str] = None
    motivational_style: Optional[str] = None
    communication_preference: Optional[str] = None

class GoalContextSummary(BaseModel):
    """Summary of user's goals for chat context"""
    primary_focus: Optional[str] = None
    key_goals: List[str] = Field(default_factory=list)
    current_challenges: List[str] = Field(default_factory=list)
    recent_wins: List[str] = Field(default_factory=list)
    communication_style: Optional[str] = None
    motivational_approach: Optional[str] = None