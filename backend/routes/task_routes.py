"""
Task Management API Routes
FastAPI routes for the TaskManagementAgent
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from agents.task_management_agent import TaskManagementAgent, TaskPriority, TaskStatus, TaskCategory
from database.connection import DatabaseConnection
from security.auth import get_current_user

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

# Pydantic models for request/response
class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[TaskCategory] = TaskCategory.PERSONAL
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    tags: Optional[List[str]] = []
    estimated_duration: Optional[int] = Field(None, ge=1, le=1440)

class UpdateTaskRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[TaskCategory] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[datetime] = None
    tags: Optional[List[str]] = None
    estimated_duration: Optional[int] = Field(None, ge=1, le=1440)
    actual_duration: Optional[int] = Field(None, ge=1, le=1440)
    notes: Optional[str] = Field(None, max_length=500)

class CompleteTaskRequest(BaseModel):
    completion_notes: Optional[str] = Field(None, max_length=500)
    actual_duration: Optional[int] = Field(None, ge=1, le=1440)

class TaskFilters(BaseModel):
    status: Optional[TaskStatus] = None
    category: Optional[TaskCategory] = None
    priority: Optional[TaskPriority] = None
    due_before: Optional[datetime] = None
    due_after: Optional[datetime] = None

# Dependency to get database connection
async def get_db():
    db = DatabaseConnection()
    try:
        await db.connect()
        yield db
    finally:
        await db.close()

@router.post("/create")
async def create_task(
    request: CreateTaskRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Create a new task with AI-powered analysis"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        task_data = {
            "title": request.title,
            "description": request.description,
            "category": request.category,
            "priority": request.priority,
            "due_date": request.due_date,
            "tags": request.tags,
            "estimated_duration": request.estimated_duration
        }
        
        result = await agent.create_task(task_data)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Task created successfully",
                "task": result["task"],
                "ai_insights": result.get("ai_insights", {})
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create task: {str(e)}")

@router.get("/list")
async def get_tasks(
    status: Optional[TaskStatus] = None,
    category: Optional[TaskCategory] = None,
    priority: Optional[TaskPriority] = None,
    due_before: Optional[datetime] = None,
    due_after: Optional[datetime] = None,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get user's tasks with optional filtering"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        filters = {}
        if status:
            filters["status"] = status
        if category:
            filters["category"] = category
        if priority:
            filters["priority"] = priority
        if due_before:
            filters["due_before"] = due_before
        if due_after:
            filters["due_after"] = due_after
        
        result = await agent.get_tasks(filters)
        
        if result["success"]:
            return {
                "success": True,
                "tasks": result["tasks"],
                "count": result["count"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get tasks: {str(e)}")

@router.put("/{task_id}")
async def update_task(
    task_id: str,
    request: UpdateTaskRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Update an existing task"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        # Only include non-None fields in updates
        updates = {}
        if request.title is not None:
            updates["title"] = request.title
        if request.description is not None:
            updates["description"] = request.description
        if request.category is not None:
            updates["category"] = request.category
        if request.priority is not None:
            updates["priority"] = request.priority
        if request.status is not None:
            updates["status"] = request.status
        if request.due_date is not None:
            updates["due_date"] = request.due_date
        if request.tags is not None:
            updates["tags"] = request.tags
        if request.estimated_duration is not None:
            updates["estimated_duration"] = request.estimated_duration
        if request.actual_duration is not None:
            updates["actual_duration"] = request.actual_duration
        if request.notes is not None:
            updates["notes"] = request.notes
        
        result = await agent.update_task(task_id, updates)
        
        if result["success"]:
            return {
                "success": True,
                "message": "Task updated successfully",
                "task": result["task"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update task: {str(e)}")

@router.post("/{task_id}/complete")
async def complete_task(
    task_id: str,
    request: CompleteTaskRequest,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Mark a task as completed"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        # Update task with completion data
        updates = {
            "status": TaskStatus.COMPLETED,
            "completed_at": datetime.now()
        }
        
        if request.completion_notes:
            updates["notes"] = request.completion_notes
        if request.actual_duration:
            updates["actual_duration"] = request.actual_duration
        
        result = await agent.update_task(task_id, updates)
        
        if result["success"]:
            # Generate completion insights
            completion_result = await agent.complete_task(task_id, request.completion_notes)
            
            return {
                "success": True,
                "message": "Task completed successfully",
                "task": result["task"],
                "insights": completion_result.get("completion_insights", {})
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to complete task: {str(e)}")

@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Delete a task"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        result = await agent.delete_task(task_id)
        
        if result["success"]:
            return {
                "success": True,
                "message": result["message"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete task: {str(e)}")

@router.get("/agenda")
async def get_daily_agenda(
    date: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get AI-curated daily task agenda"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        result = await agent.get_daily_agenda(date)
        
        if result["success"]:
            return {
                "success": True,
                "agenda": result["agenda"],
                "date": result["date"],
                "total_tasks": result["total_tasks"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get daily agenda: {str(e)}")

@router.get("/analytics")
async def get_task_analytics(
    days: int = 30,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get task completion analytics and insights"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        result = await agent.get_task_analytics(days)
        
        if result["success"]:
            return {
                "success": True,
                "analytics": result["analytics"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@router.get("/optimize")
async def suggest_optimization(
    task_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get AI suggestions for task optimization"""
    try:
        agent = TaskManagementAgent(current_user["sub"], db)
        
        result = await agent.suggest_task_optimization(task_id)
        
        if result["success"]:
            return {
                "success": True,
                "suggestions": result["suggestions"]
            }
        else:
            raise HTTPException(status_code=400, detail=result["error"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get optimization suggestions: {str(e)}")

@router.get("/pending")
async def get_pending_tasks(
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get all pending tasks for the user"""
    try:
        result = await db.get_pending_tasks(current_user["sub"])
        
        return {
            "success": True,
            "tasks": result,
            "count": len(result)
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get pending tasks: {str(e)}")

@router.get("/stats")
async def get_task_stats(
    current_user: dict = Depends(get_current_user),
    db: DatabaseConnection = Depends(get_db)
):
    """Get basic task statistics"""
    try:
        # Get completed tasks count (last 7 days)
        completed_count = await db.get_completed_tasks_count(current_user["sub"], 7)
        
        # Get all pending tasks
        pending_tasks = await db.get_pending_tasks(current_user["sub"])
        
        # Count by priority
        priority_counts = {"urgent": 0, "high": 0, "medium": 0, "low": 0}
        for task in pending_tasks:
            priority = task.get("priority", "medium")
            if priority in priority_counts:
                priority_counts[priority] += 1
        
        return {
            "success": True,
            "stats": {
                "completed_this_week": completed_count,
                "pending_total": len(pending_tasks),
                "pending_by_priority": priority_counts
            }
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get task stats: {str(e)}")