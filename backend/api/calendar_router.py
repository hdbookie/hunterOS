from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import asyncio
from database.connection import DatabaseConnection
from security.auth import get_current_user
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/calendar", tags=["calendar"])

# Dependency to get database connection
async def get_db():
    db = DatabaseConnection()
    try:
        await db.connect()
        yield db
    finally:
        await db.disconnect()

class CalendarTokenSync(BaseModel):
    token: str

class CalendarEvent(BaseModel):
    id: str
    summary: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    attendees: Optional[List[str]] = None
    created: Optional[str] = None
    updated: Optional[str] = None
    recurrence: Optional[List[str]] = None
    status: Optional[str] = None

class CalendarEventsSync(BaseModel):
    events: List[CalendarEvent]

@router.post("/sync-token")
async def sync_calendar_token(
    token_data: CalendarTokenSync,
    user_id: str = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Store user's Google Calendar access token for server-side operations"""
    try:
        # For now, just log the token sync - we'll implement proper token storage later
        logger.info(f"Calendar token received for user {user_id}, length: {len(token_data.token)}")
        
        return {"status": "success", "message": "Calendar token synced"}
        
    except Exception as e:
        logger.error(f"Failed to sync calendar token: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sync-events")
async def sync_calendar_events(
    events_data: CalendarEventsSync,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Sync calendar events using Supabase"""
    try:
        if not db.supabase:
            raise HTTPException(status_code=500, detail="Database connection not available")
        
        # Clear existing events for user
        db.supabase.table("calendar_events").delete().eq("user_id", user_id).execute()
        
        # Insert new events using the existing calendar_events table structure
        events_to_insert = []
        for event in events_data.events:
            # Parse start and end times
            start_time = None
            end_time = None
            if event.start_time:
                try:
                    start_time = datetime.fromisoformat(event.start_time.replace('Z', '+00:00')).isoformat()
                except:
                    start_time = event.start_time
            if event.end_time:
                try:
                    end_time = datetime.fromisoformat(event.end_time.replace('Z', '+00:00')).isoformat()
                except:
                    end_time = event.end_time
            
            event_data = {
                "user_id": user_id,
                "title": event.summary or "Untitled Event",
                "description": event.description,
                "start_time": start_time,
                "end_time": end_time,
                "location": event.location,
                "type": "google_calendar",
                "metadata": {
                    "google_event_id": event.id,
                    "attendees": event.attendees,
                    "recurrence": event.recurrence,
                    "status": event.status,
                    "created": event.created,
                    "updated": event.updated
                }
            }
            events_to_insert.append(event_data)
        
        # Insert all events
        if events_to_insert:
            db.supabase.table("calendar_events").insert(events_to_insert).execute()
        
        logger.info(f"Synced {len(events_data.events)} calendar events for user {user_id}")
        return {
            "status": "success", 
            "message": f"Synced {len(events_data.events)} calendar events",
            "events_count": len(events_data.events)
        }
        
    except Exception as e:
        logger.error(f"Failed to sync calendar events: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/habits-analysis")
async def get_calendar_habits_analysis(
    user_id: str = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get calendar-based habit analysis"""
    try:
        # Get recent calendar insights
        result = await db.fetchrow('''
                SELECT * FROM user_calendar_insights 
                WHERE user_id = $1 
                ORDER BY updated_at DESC 
                LIMIT 1
        ''', user_id)
        
        if not result:
            return {"status": "no_data", "message": "No calendar insights available"}
        
        insights = {
            "meeting_patterns": json.loads(result.get('meeting_patterns', '{}')),
            "time_preferences": json.loads(result.get('time_preferences', '{}')),
            "productivity_windows": json.loads(result.get('productivity_windows', '{}')),
            "habit_insights": json.loads(result.get('habit_insights', '{}')),
            "last_updated": result.get('updated_at').isoformat() if result.get('updated_at') else None
        }
        
        return {"status": "success", "insights": insights}
            
    except Exception as e:
        logger.error(f"Failed to get calendar habits analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/events")
async def get_calendar_events(
    days: int = 7,
    user_id: str = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get upcoming calendar events"""
    try:
        # Calculate date range
        start_date = datetime.utcnow() - timedelta(days=1)  # Include yesterday
        end_date = datetime.utcnow() + timedelta(days=days)
        
        events = await db.fetch('''
            SELECT * FROM user_calendar_events
            WHERE user_id = $1 
            AND start_time IS NOT NULL
            AND start_time >= $2
            AND start_time <= $3
            ORDER BY start_time ASC
            LIMIT 50
        ''', user_id, start_date.isoformat(), end_date.isoformat())
        
        return {
            "status": "success",
            "events": [dict(event) for event in events],
            "count": len(events)
        }
        
    except Exception as e:
        logger.error(f"Failed to get calendar events: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/trigger-sync")
async def trigger_calendar_sync(
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user)
):
    """Trigger background sync and analysis of calendar data"""
    try:
        # Add background task to analyze habits
        background_tasks.add_task(analyze_calendar_habits, user_id)
        
        logger.info(f"Calendar sync triggered for user {user_id}")
        return {
            "status": "success",
            "message": "Calendar sync and analysis initiated"
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger calendar sync: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

class CalendarEventCreate(BaseModel):
    summary: str = Field(..., description="Event title/summary")
    description: Optional[str] = None
    start_time: str = Field(..., description="Start time in ISO format")
    end_time: str = Field(..., description="End time in ISO format")
    location: Optional[str] = None
    all_day: bool = False
    reminder_minutes: Optional[int] = 15
    source_agent: Optional[str] = Field(None, description="Which agent created this event")

@router.post("/create-event")
async def create_calendar_event(
    event_data: CalendarEventCreate,
    user_id: str = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Create a calendar event from agent recommendations"""
    try:
        # Validate date/time inputs
        try:
            start_dt = datetime.fromisoformat(event_data.start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(event_data.end_time.replace('Z', '+00:00'))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid datetime format: {str(e)}")
        
        # Validate that end time is after start time
        if end_dt <= start_dt:
            raise HTTPException(status_code=400, detail="End time must be after start time")
        
        # Check for conflicts with existing events
        conflicts = await db.fetch('''
            SELECT event_id, summary, start_time, end_time 
            FROM user_calendar_events
            WHERE user_id = $1
            AND start_time::date = $2::date
            AND (
                (start_time <= $2 AND end_time > $2) OR
                (start_time < $3 AND end_time >= $3) OR
                (start_time >= $2 AND end_time <= $3)
            )
        ''', user_id, start_dt, end_dt)
        
        # Store event in local database
        event_id = f"agent_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        await db.execute('''
            INSERT INTO user_calendar_events (
                user_id, event_id, summary, description, start_time, 
                end_time, location, created_at, updated_at, status, synced_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
        ''', 
            user_id, 
            event_id,
            event_data.summary,
            f"[Created by {event_data.source_agent or 'AI Assistant'}] {event_data.description or ''}",
            start_dt,
            end_dt,
            event_data.location,
            datetime.utcnow(),
            datetime.utcnow(),
            'confirmed',
            datetime.utcnow()
        )
        
        # TODO: Integrate with Google Calendar API to create actual calendar event
        # This would require the user's calendar token and Google Calendar API calls
        
        result = {
            "status": "success",
            "event_id": event_id,
            "message": f"Event '{event_data.summary}' created successfully",
            "event_details": {
                "summary": event_data.summary,
                "start_time": event_data.start_time,
                "end_time": event_data.end_time,
                "duration_minutes": int((end_dt - start_dt).total_seconds() / 60),
                "location": event_data.location,
                "source_agent": event_data.source_agent
            }
        }
        
        # Add conflict warnings if any
        if conflicts:
            result["warnings"] = {
                "conflicts": len(conflicts),
                "message": f"This event may conflict with {len(conflicts)} existing event(s)",
                "conflicting_events": [
                    {
                        "summary": conflict['summary'],
                        "time": f"{conflict['start_time'].strftime('%H:%M')}-{conflict['end_time'].strftime('%H:%M')}"
                    } for conflict in conflicts
                ]
            }
        
        logger.info(f"Calendar event created by {event_data.source_agent or 'agent'} for user {user_id}: {event_data.summary}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create calendar event: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def analyze_calendar_habits(user_id: str):
    """Background task to analyze calendar habits and patterns"""
    try:
        db = DatabaseConnection()
        await db.connect()
        
        # Get recent calendar events (last 30 days)
        events = await db.fetch('''
                SELECT * FROM user_calendar_events 
                WHERE user_id = $1 
                AND start_time IS NOT NULL
                AND start_time >= $2
                ORDER BY start_time
        ''', user_id, (datetime.utcnow() - timedelta(days=30)).isoformat())
        
        if not events:
            logger.info(f"No calendar events found for habit analysis for user {user_id}")
            await db.disconnect()
            return
        
        # Analyze patterns
        meeting_patterns = analyze_meeting_patterns(events)
        time_preferences = analyze_time_preferences(events)
        productivity_windows = analyze_productivity_windows(events)
        habit_insights = generate_habit_insights(events, meeting_patterns, time_preferences)
        
        # Store insights
        await db.execute('''
                INSERT INTO user_calendar_insights (
                    user_id, meeting_patterns, time_preferences, 
                    productivity_windows, habit_insights, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (user_id) 
                DO UPDATE SET 
                    meeting_patterns = EXCLUDED.meeting_patterns,
                    time_preferences = EXCLUDED.time_preferences,
                    productivity_windows = EXCLUDED.productivity_windows,
                    habit_insights = EXCLUDED.habit_insights,
                    updated_at = EXCLUDED.updated_at
        ''', 
            user_id,
            json.dumps(meeting_patterns),
            json.dumps(time_preferences),
            json.dumps(productivity_windows),
            json.dumps(habit_insights),
            datetime.utcnow()
        )
        
        await db.disconnect()
        
        # Update goal context with calendar insights would go here
        # Note: GoalManager integration would need to be implemented
            
        logger.info(f"Calendar habit analysis completed for user {user_id}")
        
    except Exception as e:
        logger.error(f"Failed to analyze calendar habits: {str(e)}")

def analyze_meeting_patterns(events) -> Dict[str, Any]:
    """Analyze meeting frequency and patterns"""
    meeting_events = []
    for event in events:
        # Check if it's a meeting (has attendees or contains meeting keywords)
        attendees = json.loads(event.get('attendees', '[]') or '[]')
        summary = (event.get('summary') or '').lower()
        
        if attendees or any(keyword in summary for keyword in ['meeting', 'call', 'sync', 'standup', 'review']):
            meeting_events.append(event)
    
    if not meeting_events:
        return {"total_meetings": 0, "average_per_week": 0}
    
    # Analyze by day of week
    day_counts = {}
    hour_counts = {}
    total_duration = 0
    
    for event in meeting_events:
        if event.get('start_time'):
            try:
                start_dt = datetime.fromisoformat(event['start_time'].replace('Z', '+00:00'))
                day_name = start_dt.strftime('%A')
                hour = start_dt.hour
                
                day_counts[day_name] = day_counts.get(day_name, 0) + 1
                hour_counts[hour] = hour_counts.get(hour, 0) + 1
                
                # Calculate duration if end time available
                if event.get('end_time'):
                    end_dt = datetime.fromisoformat(event['end_time'].replace('Z', '+00:00'))
                    duration_minutes = (end_dt - start_dt).total_seconds() / 60
                    total_duration += duration_minutes
                    
            except Exception as e:
                continue
    
    busiest_day = max(day_counts.items(), key=lambda x: x[1])[0] if day_counts else None
    busiest_hour = max(hour_counts.items(), key=lambda x: x[1])[0] if hour_counts else None
    avg_duration = total_duration / len(meeting_events) if meeting_events else 0
    
    return {
        "total_meetings": len(meeting_events),
        "average_per_week": len(meeting_events) / 4.3,  # Rough weekly average
        "busiest_day": busiest_day,
        "busiest_hour": busiest_hour,
        "average_duration_minutes": round(avg_duration, 1),
        "day_distribution": day_counts,
        "hour_distribution": hour_counts
    }

def analyze_time_preferences(events) -> Dict[str, Any]:
    """Analyze when user typically schedules events"""
    time_slots = {"morning": 0, "afternoon": 0, "evening": 0}
    
    for event in events:
        if event.get('start_time'):
            try:
                start_dt = datetime.fromisoformat(event['start_time'].replace('Z', '+00:00'))
                hour = start_dt.hour
                
                if 6 <= hour < 12:
                    time_slots["morning"] += 1
                elif 12 <= hour < 18:
                    time_slots["afternoon"] += 1
                else:
                    time_slots["evening"] += 1
                    
            except Exception:
                continue
    
    total = sum(time_slots.values())
    preferences = {}
    if total > 0:
        for slot, count in time_slots.items():
            preferences[slot] = {
                "count": count,
                "percentage": round((count / total) * 100, 1)
            }
    
    preferred_time = max(preferences.items(), key=lambda x: x[1]["count"])[0] if preferences else None
    
    return {
        "preferred_time_slot": preferred_time,
        "time_distribution": preferences,
        "total_events": total
    }

def analyze_productivity_windows(events) -> Dict[str, Any]:
    """Identify potential productivity windows based on calendar gaps"""
    # This is a simplified analysis - in practice you'd want more sophisticated logic
    busy_hours = set()
    
    for event in events:
        if event.get('start_time') and event.get('end_time'):
            try:
                start_dt = datetime.fromisoformat(event['start_time'].replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(event['end_time'].replace('Z', '+00:00'))
                
                # Mark hours as busy
                current_hour = start_dt.hour
                while current_hour <= end_dt.hour:
                    busy_hours.add(current_hour)
                    current_hour += 1
                    
            except Exception:
                continue
    
    # Identify potential free windows (working hours)
    working_hours = list(range(8, 18))  # 8 AM to 6 PM
    free_hours = [h for h in working_hours if h not in busy_hours]
    
    # Group consecutive free hours into windows
    windows = []
    if free_hours:
        current_window = [free_hours[0]]
        for hour in free_hours[1:]:
            if hour == current_window[-1] + 1:
                current_window.append(hour)
            else:
                if len(current_window) >= 2:  # At least 2 hours
                    windows.append({
                        "start_hour": current_window[0],
                        "end_hour": current_window[-1] + 1,
                        "duration_hours": len(current_window)
                    })
                current_window = [hour]
        
        # Don't forget the last window
        if len(current_window) >= 2:
            windows.append({
                "start_hour": current_window[0],
                "end_hour": current_window[-1] + 1,
                "duration_hours": len(current_window)
            })
    
    return {
        "free_hours": sorted(free_hours),
        "productivity_windows": windows,
        "busy_hours": sorted(list(busy_hours))
    }

def generate_habit_insights(events, meeting_patterns, time_preferences) -> Dict[str, Any]:
    """Generate actionable insights about user habits"""
    insights = []
    
    # Meeting load insights
    if meeting_patterns["total_meetings"] > 20:
        insights.append({
            "category": "meeting_load",
            "insight": "High meeting load detected",
            "suggestion": "Consider blocking focus time or evaluating meeting necessity",
            "impact": "time_management"
        })
    
    # Time preference insights
    if time_preferences.get("preferred_time_slot") == "morning":
        insights.append({
            "category": "energy_optimization",
            "insight": "Morning person detected",
            "suggestion": "Schedule important work and creative tasks in the morning",
            "impact": "productivity"
        })
    elif time_preferences.get("preferred_time_slot") == "afternoon":
        insights.append({
            "category": "energy_optimization",
            "insight": "Afternoon preference detected",
            "suggestion": "Use mornings for routine tasks, afternoons for important work",
            "impact": "productivity"
        })
    
    # Meeting patterns insights
    if meeting_patterns.get("busiest_day"):
        insights.append({
            "category": "schedule_optimization",
            "insight": f"Most meetings on {meeting_patterns['busiest_day']}",
            "suggestion": f"Consider moving some meetings from {meeting_patterns['busiest_day']} to lighter days",
            "impact": "balance"
        })
    
    return {
        "insights": insights,
        "habit_score": calculate_habit_score(events, meeting_patterns, time_preferences),
        "recommendations": generate_recommendations(insights)
    }

def calculate_habit_score(events, meeting_patterns, time_preferences) -> Dict[str, float]:
    """Calculate various habit health scores"""
    scores = {
        "time_management": 5.0,  # Base score
        "work_life_balance": 5.0,
        "productivity_potential": 5.0
    }
    
    # Adjust based on meeting load
    meetings_per_day = meeting_patterns.get("average_per_week", 0) / 7
    if meetings_per_day > 3:
        scores["time_management"] -= 1.0
        scores["productivity_potential"] -= 0.5
    
    # Adjust based on time distribution
    if time_preferences.get("time_distribution", {}).get("evening", {}).get("percentage", 0) > 30:
        scores["work_life_balance"] -= 1.0
    
    # Normalize scores (0-10 scale)
    for key in scores:
        scores[key] = max(0.0, min(10.0, scores[key]))
    
    return scores

def generate_recommendations(insights) -> List[str]:
    """Generate actionable recommendations"""
    recommendations = []
    
    categories = [insight["category"] for insight in insights]
    
    if "meeting_load" in categories:
        recommendations.append("Consider implementing 'No Meeting' blocks in your calendar")
        recommendations.append("Review recurring meetings and eliminate unnecessary ones")
    
    if "energy_optimization" in categories:
        recommendations.append("Align your most important tasks with your peak energy hours")
        recommendations.append("Use your natural energy patterns for better productivity")
    
    if "schedule_optimization" in categories:
        recommendations.append("Redistribute meetings more evenly across the week")
        recommendations.append("Block time for deep work during your optimal hours")
    
    return recommendations[:3]  # Return top 3 recommendations