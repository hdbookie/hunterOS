-- Migration: Calendar Tables
-- Description: Create tables for Google Calendar sync and habit analysis

-- Table for storing user calendar tokens
CREATE TABLE IF NOT EXISTS user_calendar_tokens (
    user_id TEXT PRIMARY KEY,
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    expires_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Table for storing calendar events
CREATE TABLE IF NOT EXISTS user_calendar_events (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    summary TEXT,
    description TEXT,
    start_time TEXT,
    end_time TEXT,
    location TEXT,
    attendees JSONB,
    created_at TEXT,
    updated_at TEXT,
    recurrence JSONB,
    status TEXT,
    synced_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, event_id)
);

-- Table for storing calendar insights
CREATE TABLE IF NOT EXISTS user_calendar_insights (
    user_id TEXT PRIMARY KEY,
    meeting_patterns JSONB NOT NULL DEFAULT '{}',
    time_preferences JSONB NOT NULL DEFAULT '{}',
    productivity_windows JSONB NOT NULL DEFAULT '{}',
    habit_insights JSONB NOT NULL DEFAULT '{}',
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_calendar_events_user_id ON user_calendar_events(user_id);
CREATE INDEX IF NOT EXISTS idx_calendar_events_start_time ON user_calendar_events(start_time);
CREATE INDEX IF NOT EXISTS idx_calendar_insights_updated ON user_calendar_insights(updated_at);