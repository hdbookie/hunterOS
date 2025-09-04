"""
Task Management Agent
Advanced task planning and management with AI-powered prioritization and scheduling
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from enum import Enum
import json
import asyncio
from database.connection import DatabaseConnection
from services.llm_service import LLMService

class TaskPriority(str, Enum):
    URGENT = "urgent"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ON_HOLD = "on_hold"

class TaskCategory(str, Enum):
    WORK = "work"
    PERSONAL = "personal"
    HEALTH = "health"
    LEARNING = "learning"
    CREATIVE = "creative"
    MAINTENANCE = "maintenance"
    SOCIAL = "social"
    FINANCE = "finance"

class TaskManagementAgent:
    """
    AI-powered task management agent that helps users organize, prioritize,
    and complete their tasks efficiently.
    """
    
    def __init__(self, user_id: str, db: DatabaseConnection = None):
        self.user_id = user_id
        self.db = db or DatabaseConnection()
        self.llm_service = LLMService()
        self.agent_name = "TaskManagementAgent"
    
    async def create_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new task with AI-enhanced priority and time estimation"""
        try:
            # Extract and validate task data
            title = task_data.get("title", "").strip()
            description = task_data.get("description", "").strip()
            category = task_data.get("category", TaskCategory.PERSONAL)
            due_date = task_data.get("due_date")
            
            if not title:
                return {
                    "success": False,
                    "error": "Task title is required"
                }
            
            # AI-powered priority and time estimation
            ai_analysis = await self._analyze_task_with_ai(title, description, category, due_date)
            
            # Prepare task data for database
            task_insert_data = {
                "title": title,
                "description": description,
                "priority": task_data.get("priority") or ai_analysis.get("suggested_priority", TaskPriority.MEDIUM),
                "category": category,
                "due_date": due_date,
                "estimated_duration": ai_analysis.get("estimated_duration_minutes", 30),
                "status": TaskStatus.PENDING,
                "tags": task_data.get("tags", []),
                "ai_insights": ai_analysis.get("insights", ""),
                "difficulty_score": ai_analysis.get("difficulty_score", 5),
                "energy_required": ai_analysis.get("energy_required", "medium")
            }
            
            # Store in database
            await self.db.create_task(self.user_id, task_insert_data)
            
            # Store memory for learning
            await self._store_task_memory(
                f"Created task: {title}",
                {
                    "action": "create_task",
                    "category": category,
                    "priority": task_insert_data["priority"],
                    "ai_analysis": ai_analysis
                }
            )
            
            return {
                "success": True,
                "task": task_insert_data,
                "ai_insights": ai_analysis
            }
            
        except Exception as e:
            print(f"Error creating task: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def update_task(self, task_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing task"""
        try:
            # Build update query dynamically
            update_fields = []
            update_values = []
            param_index = 1
            
            allowed_fields = {
                "title", "description", "priority", "category", "due_date", 
                "status", "tags", "estimated_duration", "actual_duration",
                "completed_at", "notes"
            }
            
            for field, value in updates.items():
                if field in allowed_fields:
                    update_fields.append(f"{field} = ${param_index}")
                    update_values.append(value)
                    param_index += 1
            
            if not update_fields:
                return {"success": False, "error": "No valid fields to update"}
            
            # Add updated_at timestamp
            update_fields.append(f"updated_at = ${param_index}")
            update_values.append(datetime.now())
            param_index += 1
            
            # Add user_id and task_id for WHERE clause
            update_values.extend([self.user_id, task_id])
            
            query = f"""
                UPDATE tasks 
                SET {', '.join(update_fields)}
                WHERE user_id = ${param_index - 1} AND id = ${param_index}
                RETURNING *
            """
            
            result = await self.db.fetchrow(query, *update_values)
            
            if result:
                # Store memory for learning
                await self._store_task_memory(
                    f"Updated task: {result['title']}",
                    {
                        "action": "update_task",
                        "updates": updates,
                        "task_id": task_id
                    }
                )
                
                return {
                    "success": True,
                    "task": dict(result)
                }
            else:
                return {
                    "success": False,
                    "error": "Task not found"
                }
                
        except Exception as e:
            print(f"Error updating task: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def complete_task(self, task_id: str, completion_notes: str = None) -> Dict[str, Any]:
        """Mark a task as completed"""
        try:
            completion_data = {
                "status": TaskStatus.COMPLETED,
                "completed_at": datetime.now(),
                "notes": completion_notes
            }
            
            result = await self.update_task(task_id, completion_data)
            
            if result["success"]:
                # Generate completion insights
                task = result["task"]
                insights = await self._generate_completion_insights(task)
                
                return {
                    "success": True,
                    "task": task,
                    "completion_insights": insights
                }
            
            return result
            
        except Exception as e:
            print(f"Error completing task: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_tasks(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get tasks with optional filtering"""
        try:
            filters = filters or {}
            
            # Build query with filters
            where_conditions = ["user_id = $1"]
            query_params = [self.user_id]
            param_index = 2
            
            if filters.get("status"):
                where_conditions.append(f"status = ${param_index}")
                query_params.append(filters["status"])
                param_index += 1
            
            if filters.get("category"):
                where_conditions.append(f"category = ${param_index}")
                query_params.append(filters["category"])
                param_index += 1
            
            if filters.get("priority"):
                where_conditions.append(f"priority = ${param_index}")
                query_params.append(filters["priority"])
                param_index += 1
            
            if filters.get("due_before"):
                where_conditions.append(f"due_date <= ${param_index}")
                query_params.append(filters["due_before"])
                param_index += 1
            
            if filters.get("due_after"):
                where_conditions.append(f"due_date >= ${param_index}")
                query_params.append(filters["due_after"])
                param_index += 1
            
            query = f"""
                SELECT * FROM tasks
                WHERE {' AND '.join(where_conditions)}
                ORDER BY 
                    CASE priority
                        WHEN 'urgent' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'medium' THEN 3
                        WHEN 'low' THEN 4
                    END,
                    due_date ASC NULLS LAST,
                    created_at DESC
                LIMIT 100
            """
            
            tasks = await self.db.fetch(query, *query_params)
            
            return {
                "success": True,
                "tasks": [dict(task) for task in tasks],
                "count": len(tasks)
            }
            
        except Exception as e:
            print(f"Error getting tasks: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def delete_task(self, task_id: str) -> Dict[str, Any]:
        """Delete a task"""
        try:
            query = """
                DELETE FROM tasks
                WHERE user_id = $1 AND id = $2
                RETURNING title
            """
            
            result = await self.db.fetchrow(query, self.user_id, task_id)
            
            if result:
                await self._store_task_memory(
                    f"Deleted task: {result['title']}",
                    {
                        "action": "delete_task",
                        "task_id": task_id
                    }
                )
                
                return {
                    "success": True,
                    "message": f"Task '{result['title']}' deleted successfully"
                }
            else:
                return {
                    "success": False,
                    "error": "Task not found"
                }
                
        except Exception as e:
            print(f"Error deleting task: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_daily_agenda(self, date: str = None) -> Dict[str, Any]:
        """Get AI-curated daily task agenda"""
        try:
            target_date = datetime.fromisoformat(date) if date else datetime.now()
            
            # Get tasks due today and overdue
            tasks_result = await self.get_tasks({
                "status": TaskStatus.PENDING,
                "due_before": target_date + timedelta(days=1)
            })
            
            if not tasks_result["success"]:
                return tasks_result
            
            tasks = tasks_result["tasks"]
            
            # Get user context for personalization
            user_context = await self.db.get_user_context(self.user_id)
            
            # Generate AI-powered daily agenda
            agenda = await self._generate_daily_agenda(tasks, user_context, target_date)
            
            return {
                "success": True,
                "date": target_date.isoformat(),
                "agenda": agenda,
                "total_tasks": len(tasks)
            }
            
        except Exception as e:
            print(f"Error generating daily agenda: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_task_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Get task completion analytics and insights"""
        try:
            since_date = datetime.now() - timedelta(days=days)
            
            # Get all tasks in the period
            query = """
                SELECT 
                    status,
                    category,
                    priority,
                    completed_at,
                    created_at,
                    estimated_duration,
                    actual_duration,
                    difficulty_score
                FROM tasks
                WHERE user_id = $1 AND created_at >= $2
            """
            
            tasks = await self.db.fetch(query, self.user_id, since_date)
            
            if not tasks:
                return {
                    "success": True,
                    "analytics": {
                        "total_tasks": 0,
                        "completion_rate": 0,
                        "average_completion_time": 0,
                        "productivity_insights": ["No tasks found in the specified period"]
                    }
                }
            
            # Calculate analytics
            analytics = await self._calculate_task_analytics(tasks, days)
            
            # Generate AI insights
            ai_insights = await self._generate_productivity_insights(analytics, tasks)
            
            return {
                "success": True,
                "analytics": {
                    **analytics,
                    "ai_insights": ai_insights
                }
            }
            
        except Exception as e:
            print(f"Error getting task analytics: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def suggest_task_optimization(self, task_id: str = None) -> Dict[str, Any]:
        """Get AI suggestions for task optimization"""
        try:
            if task_id:
                # Optimize specific task
                task_query = """
                    SELECT * FROM tasks
                    WHERE user_id = $1 AND id = $2
                """
                task = await self.db.fetchrow(task_query, self.user_id, task_id)
                
                if not task:
                    return {"success": False, "error": "Task not found"}
                
                suggestions = await self._generate_task_optimization(dict(task))
            else:
                # General optimization suggestions
                tasks_result = await self.get_tasks({"status": TaskStatus.PENDING})
                if not tasks_result["success"]:
                    return tasks_result
                
                suggestions = await self._generate_general_optimization(tasks_result["tasks"])
            
            return {
                "success": True,
                "suggestions": suggestions
            }
            
        except Exception as e:
            print(f"Error generating task optimization: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _analyze_task_with_ai(self, title: str, description: str, category: str, due_date: str = None) -> Dict[str, Any]:
        """Use AI to analyze task and provide insights"""
        try:
            prompt = f"""
            Analyze this task and provide structured insights:
            
            Title: {title}
            Description: {description}
            Category: {category}
            Due Date: {due_date or 'Not specified'}
            
            Please provide:
            1. Suggested priority level (urgent/high/medium/low)
            2. Estimated duration in minutes
            3. Difficulty score (1-10)
            4. Energy level required (low/medium/high)
            5. Brief insights or recommendations
            
            Respond in JSON format with keys: suggested_priority, estimated_duration_minutes, difficulty_score, energy_required, insights
            """
            
            response = await self.llm_service.generate_response(prompt)
            
            try:
                analysis = json.loads(response)
                return analysis
            except json.JSONDecodeError:
                return self._get_fallback_task_analysis(title, description, category)
                
        except Exception as e:
            print(f"AI task analysis failed: {e}")
            return self._get_fallback_task_analysis(title, description, category)
    
    def _get_fallback_task_analysis(self, title: str, description: str, category: str) -> Dict[str, Any]:
        """Fallback analysis when AI is unavailable"""
        # Basic heuristics for task analysis
        priority = TaskPriority.MEDIUM
        duration = 30
        difficulty = 5
        energy = "medium"
        
        # Simple keyword-based analysis
        urgent_keywords = ["urgent", "asap", "immediately", "emergency", "critical"]
        high_keywords = ["important", "deadline", "meeting", "presentation"]
        
        text_to_analyze = f"{title} {description}".lower()
        
        if any(keyword in text_to_analyze for keyword in urgent_keywords):
            priority = TaskPriority.URGENT
            difficulty = 7
            energy = "high"
        elif any(keyword in text_to_analyze for keyword in high_keywords):
            priority = TaskPriority.HIGH
            difficulty = 6
        
        # Estimate duration based on description length and category
        if len(description) > 200:
            duration = 60
        elif category in ["work", "learning"]:
            duration = 45
        
        return {
            "suggested_priority": priority,
            "estimated_duration_minutes": duration,
            "difficulty_score": difficulty,
            "energy_required": energy,
            "insights": f"Task categorized as {category} with {priority} priority"
        }
    
    async def _generate_completion_insights(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Generate insights when a task is completed"""
        try:
            estimated = task.get("estimated_duration", 0)
            actual = task.get("actual_duration", 0)
            
            insights = {
                "time_accuracy": "accurate" if abs(estimated - actual) <= 15 else "needs_improvement",
                "completion_streak": await self._calculate_completion_streak(),
                "productivity_score": await self._calculate_current_productivity_score()
            }
            
            return insights
            
        except Exception as e:
            print(f"Error generating completion insights: {e}")
            return {"insights": "Task completed successfully"}
    
    async def _generate_daily_agenda(self, tasks: List[Dict], user_context: Dict, date: datetime) -> Dict[str, Any]:
        """Generate AI-powered daily agenda"""
        try:
            prompt = f"""
            Create a daily agenda for {date.strftime('%Y-%m-%d')} with these tasks:
            
            {json.dumps(tasks[:10], indent=2, default=str)}
            
            User timezone: {user_context.get('timezone', 'UTC')}
            
            Organize tasks by:
            1. Morning (high-energy tasks)
            2. Afternoon (moderate tasks)
            3. Evening (low-energy/admin tasks)
            
            Consider priority, estimated duration, and energy requirements.
            Respond in JSON format with keys: morning_tasks, afternoon_tasks, evening_tasks, recommendations
            """
            
            response = await self.llm_service.generate_response(prompt)
            
            try:
                agenda = json.loads(response)
                return agenda
            except json.JSONDecodeError:
                return self._get_fallback_agenda(tasks)
                
        except Exception as e:
            print(f"AI agenda generation failed: {e}")
            return self._get_fallback_agenda(tasks)
    
    def _get_fallback_agenda(self, tasks: List[Dict]) -> Dict[str, Any]:
        """Fallback agenda generation"""
        morning_tasks = []
        afternoon_tasks = []
        evening_tasks = []
        
        for task in tasks:
            priority = task.get("priority", "medium")
            energy = task.get("energy_required", "medium")
            
            if priority == "urgent" or energy == "high":
                morning_tasks.append(task)
            elif priority == "high" or energy == "medium":
                afternoon_tasks.append(task)
            else:
                evening_tasks.append(task)
        
        return {
            "morning_tasks": morning_tasks[:5],
            "afternoon_tasks": afternoon_tasks[:5],
            "evening_tasks": evening_tasks[:3],
            "recommendations": ["Start with high-priority tasks when energy is highest"]
        }
    
    async def _calculate_task_analytics(self, tasks: List, days: int) -> Dict[str, Any]:
        """Calculate task completion analytics"""
        total_tasks = len(tasks)
        completed_tasks = [t for t in tasks if t["status"] == TaskStatus.COMPLETED]
        
        completion_rate = len(completed_tasks) / total_tasks if total_tasks > 0 else 0
        
        # Calculate average completion time
        completion_times = []
        for task in completed_tasks:
            if task["created_at"] and task["completed_at"]:
                delta = task["completed_at"] - task["created_at"]
                completion_times.append(delta.total_seconds() / 3600)  # hours
        
        avg_completion_time = sum(completion_times) / len(completion_times) if completion_times else 0
        
        # Category breakdown
        category_stats = {}
        for task in tasks:
            category = task["category"]
            if category not in category_stats:
                category_stats[category] = {"total": 0, "completed": 0}
            category_stats[category]["total"] += 1
            if task["status"] == TaskStatus.COMPLETED:
                category_stats[category]["completed"] += 1
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": len(completed_tasks),
            "completion_rate": round(completion_rate * 100, 1),
            "average_completion_time_hours": round(avg_completion_time, 2),
            "category_breakdown": category_stats,
            "period_days": days
        }
    
    async def _generate_productivity_insights(self, analytics: Dict, tasks: List) -> List[str]:
        """Generate AI-powered productivity insights"""
        try:
            prompt = f"""
            Based on these task analytics, provide 3-5 actionable productivity insights:
            
            {json.dumps(analytics, indent=2)}
            
            Focus on:
            1. Completion patterns
            2. Time management
            3. Priority effectiveness
            4. Category performance
            
            Return as JSON array of insight strings.
            """
            
            response = await self.llm_service.generate_response(prompt)
            
            try:
                insights = json.loads(response)
                return insights if isinstance(insights, list) else [response]
            except json.JSONDecodeError:
                return self._get_fallback_insights(analytics)
                
        except Exception as e:
            print(f"AI insights generation failed: {e}")
            return self._get_fallback_insights(analytics)
    
    def _get_fallback_insights(self, analytics: Dict) -> List[str]:
        """Fallback productivity insights"""
        insights = []
        
        completion_rate = analytics.get("completion_rate", 0)
        if completion_rate > 80:
            insights.append("Excellent task completion rate! Keep up the great work.")
        elif completion_rate < 50:
            insights.append("Consider breaking down large tasks into smaller, manageable ones.")
        
        if analytics.get("average_completion_time_hours", 0) > 48:
            insights.append("Tasks are taking longer than expected. Try time-boxing your work.")
        
        insights.append("Review your daily agenda each morning to stay focused on priorities.")
        
        return insights
    
    async def _generate_task_optimization(self, task: Dict) -> Dict[str, Any]:
        """Generate optimization suggestions for a specific task"""
        # Implementation for specific task optimization
        return {
            "suggestions": [
                "Consider breaking this task into smaller subtasks",
                "Schedule this during your peak energy hours",
                "Set a timer to maintain focus"
            ]
        }
    
    async def _generate_general_optimization(self, tasks: List[Dict]) -> Dict[str, Any]:
        """Generate general optimization suggestions"""
        # Implementation for general optimization
        return {
            "suggestions": [
                "Group similar tasks together for better efficiency",
                "Use the 2-minute rule for quick tasks",
                "Review and update task priorities weekly"
            ]
        }
    
    async def _calculate_completion_streak(self) -> int:
        """Calculate current task completion streak"""
        # Simple implementation - count consecutive days with completed tasks
        return 5  # Placeholder
    
    async def _calculate_current_productivity_score(self) -> float:
        """Calculate current productivity score"""
        # Simple implementation based on recent completion rate
        return 0.75  # Placeholder
    
    async def _store_task_memory(self, content: str, context: Dict[str, Any]):
        """Store task management memory for agent learning"""
        try:
            await self.db.store_memory(
                agent=self.agent_name,
                content=content,
                importance=0.6
            )
        except Exception as e:
            print(f"Failed to store task memory: {e}")