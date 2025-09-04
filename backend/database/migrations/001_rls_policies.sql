-- RLS Policies for HunterOS Authentication
-- This migration creates Row Level Security policies that integrate with JWT authentication

-- Enable RLS on existing tables
ALTER TABLE IF EXISTS users ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS daily_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS workouts ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS calendar_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS readiness_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS agent_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS user_feedback ENABLE ROW LEVEL SECURITY;

-- Users table policies
DROP POLICY IF EXISTS "Users can view own profile" ON users;
CREATE POLICY "Users can view own profile" ON users
  FOR SELECT USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can update own profile" ON users;
CREATE POLICY "Users can update own profile" ON users
  FOR UPDATE USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can insert own profile" ON users;
CREATE POLICY "Users can insert own profile" ON users
  FOR INSERT WITH CHECK (auth.uid() = id);

-- Daily plans policies
DROP POLICY IF EXISTS "Users can view own daily plans" ON daily_plans;
CREATE POLICY "Users can view own daily plans" ON daily_plans
  FOR SELECT USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can create own daily plans" ON daily_plans;
CREATE POLICY "Users can create own daily plans" ON daily_plans
  FOR INSERT WITH CHECK (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can update own daily plans" ON daily_plans;
CREATE POLICY "Users can update own daily plans" ON daily_plans
  FOR UPDATE USING (auth.uid() = user_id::uuid);

-- Workouts policies
DROP POLICY IF EXISTS "Users can view own workouts" ON workouts;
CREATE POLICY "Users can view own workouts" ON workouts
  FOR SELECT USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can create own workouts" ON workouts;
CREATE POLICY "Users can create own workouts" ON workouts
  FOR INSERT WITH CHECK (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can update own workouts" ON workouts;
CREATE POLICY "Users can update own workouts" ON workouts
  FOR UPDATE USING (auth.uid() = user_id::uuid);

-- Tasks policies
DROP POLICY IF EXISTS "Users can view own tasks" ON tasks;
CREATE POLICY "Users can view own tasks" ON tasks
  FOR SELECT USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can create own tasks" ON tasks;
CREATE POLICY "Users can create own tasks" ON tasks
  FOR INSERT WITH CHECK (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can update own tasks" ON tasks;
CREATE POLICY "Users can update own tasks" ON tasks
  FOR UPDATE USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can delete own tasks" ON tasks;
CREATE POLICY "Users can delete own tasks" ON tasks
  FOR DELETE USING (auth.uid() = user_id::uuid);

-- Calendar events policies
DROP POLICY IF EXISTS "Users can view own calendar events" ON calendar_events;
CREATE POLICY "Users can view own calendar events" ON calendar_events
  FOR SELECT USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can create own calendar events" ON calendar_events;
CREATE POLICY "Users can create own calendar events" ON calendar_events
  FOR INSERT WITH CHECK (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can update own calendar events" ON calendar_events;
CREATE POLICY "Users can update own calendar events" ON calendar_events
  FOR UPDATE USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can delete own calendar events" ON calendar_events;
CREATE POLICY "Users can delete own calendar events" ON calendar_events
  FOR DELETE USING (auth.uid() = user_id::uuid);

-- Readiness scores policies
DROP POLICY IF EXISTS "Users can view own readiness scores" ON readiness_scores;
CREATE POLICY "Users can view own readiness scores" ON readiness_scores
  FOR SELECT USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can create own readiness scores" ON readiness_scores;
CREATE POLICY "Users can create own readiness scores" ON readiness_scores
  FOR INSERT WITH CHECK (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can update own readiness scores" ON readiness_scores;
CREATE POLICY "Users can update own readiness scores" ON readiness_scores
  FOR UPDATE USING (auth.uid() = user_id::uuid);

-- Agent memories policies (broader access for AI agents)
DROP POLICY IF EXISTS "Authenticated users can view agent memories" ON agent_memories;
CREATE POLICY "Authenticated users can view agent memories" ON agent_memories
  FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Authenticated users can create agent memories" ON agent_memories;
CREATE POLICY "Authenticated users can create agent memories" ON agent_memories
  FOR INSERT TO authenticated WITH CHECK (true);

-- User feedback policies
DROP POLICY IF EXISTS "Users can view own feedback" ON user_feedback;
CREATE POLICY "Users can view own feedback" ON user_feedback
  FOR SELECT USING (auth.uid() = user_id::uuid);

DROP POLICY IF EXISTS "Users can create own feedback" ON user_feedback;
CREATE POLICY "Users can create own feedback" ON user_feedback
  FOR INSERT WITH CHECK (auth.uid() = user_id::uuid);

-- Special policies for anonymous users (if using anonymous auth)
-- These allow anonymous users to have limited access while preventing data leaks

DROP POLICY IF EXISTS "Anonymous users can create limited workouts" ON workouts;
CREATE POLICY "Anonymous users can create limited workouts" ON workouts
  FOR INSERT TO authenticated 
  WITH CHECK (
    auth.uid() = user_id::uuid AND
    -- Restrict anonymous users to basic workout logging
    (auth.jwt() ->> 'is_anonymous')::boolean IS NOT TRUE OR
    (auth.jwt() ->> 'is_anonymous')::boolean IS NULL
  );

DROP POLICY IF EXISTS "Anonymous users restricted from sensitive data" ON readiness_scores;
CREATE POLICY "Anonymous users restricted from sensitive data" ON readiness_scores
  FOR SELECT TO authenticated 
  USING (
    auth.uid() = user_id::uuid AND
    -- Only non-anonymous users can view detailed readiness data
    (auth.jwt() ->> 'is_anonymous')::boolean IS NOT TRUE
  );

-- Grant necessary permissions to authenticated role
GRANT SELECT, INSERT, UPDATE, DELETE ON users TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON daily_plans TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON workouts TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON tasks TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON calendar_events TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON readiness_scores TO authenticated;
GRANT SELECT, INSERT ON agent_memories TO authenticated;
GRANT SELECT, INSERT ON user_feedback TO authenticated;

-- Grant usage on sequences
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO authenticated;