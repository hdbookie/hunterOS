-- Enhance tasks table for advanced task management
-- Add fields required by TaskManagementAgent

-- Add missing status values to check constraint
ALTER TABLE tasks DROP CONSTRAINT IF EXISTS tasks_status_check;
ALTER TABLE tasks ADD CONSTRAINT tasks_status_check 
CHECK (status IN ('pending', 'in_progress', 'completed', 'cancelled', 'on_hold'));

-- Add new columns for enhanced task management
ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS category TEXT DEFAULT 'personal' 
CHECK (category IN ('work', 'personal', 'health', 'learning', 'creative', 'maintenance', 'social', 'finance'));

ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS estimated_duration INTEGER DEFAULT 30;

ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS actual_duration INTEGER;

ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS difficulty_score INTEGER DEFAULT 5 
CHECK (difficulty_score >= 1 AND difficulty_score <= 10);

ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS energy_required TEXT DEFAULT 'medium' 
CHECK (energy_required IN ('low', 'medium', 'high'));

ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS ai_insights TEXT;

ALTER TABLE tasks 
ADD COLUMN IF NOT EXISTS notes TEXT;

-- Add readiness_scores table missing columns
ALTER TABLE readiness_scores 
ADD COLUMN IF NOT EXISTS overall_readiness DECIMAL(3,2) DEFAULT 0.7 
CHECK (overall_readiness >= 0 AND overall_readiness <= 1);

ALTER TABLE readiness_scores 
ADD COLUMN IF NOT EXISTS hrv_score DECIMAL(3,2) DEFAULT 0.7 
CHECK (hrv_score >= 0 AND hrv_score <= 1);

ALTER TABLE readiness_scores 
ADD COLUMN IF NOT EXISTS sleep_score DECIMAL(3,2) DEFAULT 0.7 
CHECK (sleep_score >= 0 AND sleep_score <= 1);

ALTER TABLE readiness_scores 
ADD COLUMN IF NOT EXISTS recorded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- Update indexes for better task queries
CREATE INDEX IF NOT EXISTS idx_tasks_user_category ON tasks(user_id, category);
CREATE INDEX IF NOT EXISTS idx_tasks_user_priority ON tasks(user_id, priority);
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tasks_status_created ON tasks(status, created_at);

-- Create index for readiness scores
CREATE INDEX IF NOT EXISTS idx_readiness_user_recorded ON readiness_scores(user_id, recorded_at DESC);