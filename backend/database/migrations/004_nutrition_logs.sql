-- Migration: Nutrition Logs Table
-- Description: Create table for nutrition tracking and meal logging

-- Table for storing nutrition entries/meals
CREATE TABLE IF NOT EXISTS nutrition_logs (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    date DATE NOT NULL DEFAULT CURRENT_DATE,
    meal_type TEXT NOT NULL DEFAULT 'snack',
    foods JSONB NOT NULL DEFAULT '[]',
    calories INTEGER DEFAULT 0,
    protein_g DECIMAL(6,2) DEFAULT 0,
    carbs_g DECIMAL(6,2) DEFAULT 0,
    fat_g DECIMAL(6,2) DEFAULT 0,
    fiber_g DECIMAL(6,2) DEFAULT 0,
    sodium_mg DECIMAL(8,2) DEFAULT 0,
    sugar_g DECIMAL(6,2) DEFAULT 0,
    notes TEXT,
    ai_analysis JSONB DEFAULT '{}',
    logged_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CHECK (meal_type IN ('breakfast', 'lunch', 'dinner', 'snack', 'other'))
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_nutrition_logs_user_date ON nutrition_logs(user_id, date);
CREATE INDEX IF NOT EXISTS idx_nutrition_logs_meal_type ON nutrition_logs(meal_type);
CREATE INDEX IF NOT EXISTS idx_nutrition_logs_logged_at ON nutrition_logs(logged_at);

-- Table for storing nutrition goals
CREATE TABLE IF NOT EXISTS nutrition_goals (
    user_id TEXT PRIMARY KEY,
    daily_calories INTEGER,
    protein_g DECIMAL(6,2),
    carbs_g DECIMAL(6,2), 
    fat_g DECIMAL(6,2),
    fiber_g DECIMAL(6,2),
    sodium_mg DECIMAL(8,2),
    sugar_g DECIMAL(6,2),
    water_liters DECIMAL(4,2) DEFAULT 2.0,
    activity_level TEXT DEFAULT 'moderate',
    dietary_preferences JSONB DEFAULT '{}',
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CHECK (activity_level IN ('sedentary', 'light', 'moderate', 'active', 'very_active'))
);

-- Table for storing nutrition insights
CREATE TABLE IF NOT EXISTS nutrition_insights (
    user_id TEXT PRIMARY KEY,
    weekly_trends JSONB NOT NULL DEFAULT '{}',
    monthly_summary JSONB NOT NULL DEFAULT '{}',
    goal_progress JSONB NOT NULL DEFAULT '{}',
    recommendations JSONB NOT NULL DEFAULT '[]',
    last_analysis_date DATE,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Index for nutrition insights
CREATE INDEX IF NOT EXISTS idx_nutrition_insights_updated ON nutrition_insights(updated_at);