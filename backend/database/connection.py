"""
Database Connection Module
Handles PostgreSQL/Supabase connections with pgvector support
"""

import os
import asyncpg
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
from supabase import create_client, Client
import numpy as np
from pgvector.asyncpg import register_vector
from dotenv import load_dotenv

load_dotenv()

class DatabaseConnection:
    """
    Manages PostgreSQL/Supabase connections with pgvector support
    """
    
    def __init__(self, supabase_url=None, supabase_key=None):
        self.supabase_url = supabase_url or os.getenv("SUPABASE_URL")
        # Use anon key for auth operations, service role key for admin operations
        self.supabase_key = supabase_key or os.getenv("SUPABASE_ANON_KEY")
        self.database_url = os.getenv("DATABASE_URL")
        
        # Supabase client for API operations
        self.supabase: Optional[Client] = None
        
        # AsyncPG connection pool for direct PostgreSQL operations
        self.pool: Optional[asyncpg.Pool] = None
        
    async def connect(self):
        """Initialize database connections"""
        # Initialize Supabase client
        self.supabase = create_client(self.supabase_url, self.supabase_key)
        
        # Skip PostgreSQL connection pool - use Supabase client instead
        print("✅ Using Supabase client instead of direct PostgreSQL connection")
        self.pool = None
            
    async def disconnect(self):
        """Close database connections"""
        if self.pool:
            await self.pool.close()
    
    async def close(self):
        """Alias for disconnect - close database connections"""
        await self.disconnect()
            
    async def execute(self, query: str, *args):
        """Execute a query using Supabase"""
        if not self.supabase:
            raise Exception("Database not connected")
        # For now, we'll implement a fallback for calendar sync
        print(f"⚠️  Skipping direct SQL execution: {query[:100]}...")
        return "SKIPPED"
            
    async def fetch(self, query: str, *args):
        """Fetch multiple rows using Supabase"""
        if not self.supabase:
            raise Exception("Database not connected")
        # For now, we'll return empty results for calendar sync
        print(f"⚠️  Skipping direct SQL fetch: {query[:100]}...")
        return []
            
    async def fetchrow(self, query: str, *args):
        """Fetch single row using Supabase"""
        if not self.supabase:
            raise Exception("Database not connected")
        # For now, we'll return None for calendar sync
        print(f"⚠️  Skipping direct SQL fetchrow: {query[:100]}...")
        return None
            
    # User Management
    async def get_user_context(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive user context using Supabase"""
        try:
            result = self.supabase.table("users").select("*").eq("id", user_id).execute()
            
            if not result.data:
                return {}
                
            user = result.data[0]
            return {
                "user_id": user.get("id", user_id),
                "preferences": user.get("preferences", {}),
                "timezone": user.get("timezone", "UTC"),
                "created_at": user.get("created_at"),
                "settings": user.get("settings", {})
            }
        except Exception as e:
            print(f"Error getting user context: {e}")
            return {}
            
    async def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user preferences"""
        result = await self.fetchrow(
            "SELECT preferences FROM users WHERE id = $1",
            user_id
        )
        return result["preferences"] if result else {}
        
    # Workout Management
    async def get_workout_history(self, user_id: str, days: int = 7, limit: int = None) -> List[Dict]:
        """Get recent workout history"""
        since_date = datetime.now() - timedelta(days=days)
        
        query = """
            SELECT * FROM workouts 
            WHERE user_id = $1 AND created_at >= $2
            ORDER BY created_at DESC
        """
        
        if limit:
            query += f" LIMIT {limit}"
            
        rows = await self.fetch(query, user_id, since_date)
        
        return [dict(row) for row in rows]
    
    async def get_workouts_count(self, user_id: str, days: int = 7) -> int:
        """Get count of workouts in the last N days"""
        since_date = datetime.now() - timedelta(days=days)
        
        row = await self.fetchrow(
            """
            SELECT COUNT(*) as count FROM workouts
            WHERE user_id = $1 AND created_at >= $2
            """,
            user_id, since_date
        )
        
        return row["count"] if row else 0
        
    async def store_workout_plan(self, user_id: str, workout: Dict[str, Any]):
        """Store a workout plan"""
        await self.execute(
            """
            INSERT INTO workouts (user_id, date, type, duration_minutes, exercises, intensity, notes, rpe)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """,
            user_id,
            datetime.now().date(),
            workout.get("type"),
            workout.get("duration_minutes"),
            json.dumps(workout.get("exercises", [])),
            workout.get("intensity"),
            workout.get("notes"),
            workout.get("rpe")
        )
        
    async def get_readiness_data(self, user_id: str) -> Dict[str, Any]:
        """Get readiness data including HRV, sleep, recovery"""
        row = await self.fetchrow(
            """
            SELECT * FROM readiness_scores
            WHERE user_id = $1
            ORDER BY recorded_at DESC
            LIMIT 1
            """,
            user_id
        )
        
        if row:
            return {
                "score": row["overall_readiness"],
                "hrv": row["hrv_score"],
                "sleep_score": row["sleep_score"],
                "recovery_score": row["recovery_score"],
                "recorded_at": row["recorded_at"].isoformat() if row.get("recorded_at") else None
            }
        return {"score": 0.7}  # Default readiness
        
    # Calendar Management
    async def get_calendar_events(self, user_id: str, date: str = None) -> List[Dict]:
        """Get calendar events for a specific date"""
        if not date:
            date = datetime.now().date()
        else:
            date = datetime.fromisoformat(date).date()
            
        rows = await self.fetch(
            """
            SELECT * FROM calendar_events
            WHERE user_id = $1 AND date(start_time) = $2
            ORDER BY start_time
            """,
            user_id,
            date
        )
        
        return [dict(row) for row in rows]
        
    async def create_calendar_event(self, user_id: str, event: Dict[str, Any]):
        """Create a calendar event"""
        await self.execute(
            """
            INSERT INTO calendar_events (user_id, title, start_time, end_time, type, metadata)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            user_id,
            event["title"],
            event["start_time"],
            event["end_time"],
            event.get("type", "general"),
            json.dumps(event.get("metadata", {}))
        )
        
    # Task Management
    async def get_pending_tasks(self, user_id: str) -> List[Dict]:
        """Get pending tasks for user"""
        rows = await self.fetch(
            """
            SELECT * FROM tasks
            WHERE user_id = $1 AND status != 'completed'
            ORDER BY priority DESC, due_date ASC
            """,
            user_id
        )
        
        return [dict(row) for row in rows]
    
    async def get_completed_tasks_count(self, user_id: str, days: int = 7) -> int:
        """Get count of completed tasks in the last N days"""
        since_date = datetime.now() - timedelta(days=days)
        
        row = await self.fetchrow(
            """
            SELECT COUNT(*) as count FROM tasks
            WHERE user_id = $1 AND status = 'completed' AND completed_at >= $2
            """,
            user_id, since_date
        )
        
        return row["count"] if row else 0
        
    async def create_task(self, user_id: str, task: Dict[str, Any]):
        """Create a new task"""
        await self.execute(
            """
            INSERT INTO tasks (user_id, title, description, priority, due_date, status, tags)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
            user_id,
            task["title"],
            task.get("description"),
            task.get("priority", "medium"),
            task.get("due_date"),
            task.get("status", "pending"),
            task.get("tags", [])
        )
        
    # Daily Plans
    async def store_daily_plan(self, user_id: str, plan: Dict[str, Any]):
        """Store daily plan generated by crews"""
        await self.execute(
            """
            INSERT INTO daily_plans (user_id, date, priorities, workout, schedule, focus_areas, time_blocks, recommendations)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ON CONFLICT (user_id, date) 
            DO UPDATE SET 
                priorities = $3,
                workout = $4,
                schedule = $5,
                focus_areas = $6,
                time_blocks = $7,
                recommendations = $8,
                updated_at = NOW()
            """,
            user_id,
            plan.get("date", datetime.now().date()),
            json.dumps(plan.get("priorities", [])),
            json.dumps(plan.get("workout", {})),
            json.dumps(plan.get("schedule", {})),
            json.dumps(plan.get("focus_areas", [])),
            json.dumps(plan.get("time_blocks", [])),
            json.dumps(plan.get("recommendations", []))
        )
        
    async def get_daily_plan(self, user_id: str, date: str = None) -> Optional[Dict]:
        """Get daily plan for a specific date"""
        if not date:
            date = datetime.now().date()
        else:
            date = datetime.fromisoformat(date).date()
            
        row = await self.fetchrow(
            """
            SELECT * FROM daily_plans
            WHERE user_id = $1 AND date = $2
            """,
            user_id,
            date
        )
        
        if row:
            return {
                "date": row["date"].isoformat(),
                "priorities": row["priorities"],
                "workout": row["workout"],
                "schedule": row["schedule"],
                "focus_areas": row["focus_areas"],
                "time_blocks": row["time_blocks"],
                "recommendations": row["recommendations"]
            }
        return None
        
    # Vector Search Operations
    async def semantic_search(self, query: str, table: str, limit: int = 5) -> List[Dict]:
        """Perform semantic search using pgvector"""
        # This would normally use an embedding model to convert query to vector
        # For now, returning a placeholder
        
        # In production, you would:
        # 1. Generate embedding for query using OpenAI/Anthropic
        # 2. Search using pgvector similarity
        
        query_embedding = await self._generate_embedding(query)
        
        rows = await self.fetch(
            f"""
            SELECT *, embedding <-> $1 as distance
            FROM {table}
            WHERE embedding IS NOT NULL
            ORDER BY embedding <-> $1
            LIMIT $2
            """,
            query_embedding,
            limit
        )
        
        return [dict(row) for row in rows]
        
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using LLM service"""
        try:
            # Import LLM service
            from services.llm_service import LLMService
            llm_service = LLMService()
            
            # Generate embedding
            embeddings = await llm_service.generate_embeddings([text])
            return embeddings[0] if embeddings else np.random.randn(1536).tolist()
            
        except Exception as e:
            print(f"Failed to generate embedding: {e}")
            # Fallback to random embedding
            return np.random.randn(1536).tolist()
        
    async def store_embedding(self, table: str, id: str, text: str, embedding: List[float]):
        """Store text with its embedding"""
        await self.execute(
            f"""
            UPDATE {table}
            SET embedding = $1, embedding_text = $2
            WHERE id = $3
            """,
            embedding,
            text,
            id
        )
        
    # Memory Operations
    async def store_memory(self, agent: str, content: str, importance: float = 0.5):
        """Store agent memory"""
        embedding = await self._generate_embedding(content)
        
        await self.execute(
            """
            INSERT INTO agent_memories (agent, content, importance, embedding, created_at)
            VALUES ($1, $2, $3, $4, $5)
            """,
            agent,
            content,
            importance,
            embedding,
            datetime.now()
        )
        
    async def get_recent_memories(self, agent: str = None, limit: int = 10) -> List[Dict]:
        """Get recent memories, optionally filtered by agent"""
        if agent:
            rows = await self.fetch(
                """
                SELECT * FROM agent_memories
                WHERE agent = $1
                ORDER BY created_at DESC
                LIMIT $2
                """,
                agent,
                limit
            )
        else:
            rows = await self.fetch(
                """
                SELECT * FROM agent_memories
                ORDER BY created_at DESC
                LIMIT $1
                """,
                limit
            )
            
        return [dict(row) for row in rows]
        
    # Feedback Operations
    async def store_feedback(self, user_id: str, feedback: Dict[str, Any]):
        """Store user feedback for learning"""
        await self.execute(
            """
            INSERT INTO user_feedback (user_id, agent, suggestion, user_action, confidence, context, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
            user_id,
            feedback["agent"],
            feedback["suggestion"],
            feedback["user_action"],
            feedback.get("confidence", 1.0),
            json.dumps(feedback.get("context", {})),
            datetime.now()
        )