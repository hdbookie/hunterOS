"""
Agent Messaging Router
Provides direct messaging interfaces for specific agents
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from datetime import datetime

from agents.life_coordinator import LifeCoordinatorAgent
from memory.memory_manager import MemoryManagerV2
from database.connection import DatabaseConnection
from security.auth import get_current_user
from api.chat_router import chat_manager

router = APIRouter(prefix="/api/agents", tags=["Agent Messaging"])

@router.post("/life_coordinator/message")
async def send_message_to_life_coordinator(
    message_data: Dict[str, Any],
    user_id: str = Depends(get_current_user)
):
    """Send a direct message to the Life Coordinator Agent"""
    try:
        message = message_data.get("message", "")
        context = message_data.get("context", {})
        
        if not message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Use existing chat manager to process the message
        session = await chat_manager.get_or_create_session(user_id)
        orchestrator = session["orchestrator"]
        
        # Build enhanced task input with context
        task_input = {
            "user_message": message,
            "context": context,
            "user_id": user_id,
            "direct_message": True  # Flag to indicate this is a direct agent message
        }
        
        # Execute the Life Coordinator
        result = await orchestrator.execute(task_input)
        
        # Store interaction in session history
        interaction = {
            "role": "user",
            "content": message,
            "context": context,
            "timestamp": datetime.now().isoformat()
        }
        session["conversation_history"].append(interaction)
        
        assistant_response = {
            "role": "assistant",
            "content": result.get("response", result.get("output", "I'm having trouble processing that request.")),
            "timestamp": datetime.now().isoformat(),
            "agent_actions": result.get("agent_actions", []),
            "tools_used": result.get("tools_used", [])
        }
        session["conversation_history"].append(assistant_response)
        
        session["last_activity"] = datetime.now().isoformat()
        
        return {
            "success": True,
            "response": assistant_response["content"],
            "agent_actions": assistant_response["agent_actions"],
            "tools_used": assistant_response["tools_used"],
            "timestamp": assistant_response["timestamp"]
        }
        
    except Exception as e:
        print(f"Error sending message to Life Coordinator: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to process message: {str(e)}"
        )

@router.post("/schedule_manager/message")
async def send_message_to_schedule_manager(
    message_data: Dict[str, Any],
    user_id: str = Depends(get_current_user)
):
    """Send a direct message to the Schedule Manager Agent"""
    try:
        message = message_data.get("message", "")
        context = message_data.get("context", {})
        
        if not message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # For schedule-specific messages, route through Life Coordinator with schedule context
        enhanced_message = f"Schedule Management Request: {message}"
        enhanced_context = {
            **context,
            "agent_focus": "schedule_manager",
            "calendar_integration": True
        }
        
        # Use the Life Coordinator endpoint with enhanced context
        return await send_message_to_life_coordinator(
            {"message": enhanced_message, "context": enhanced_context},
            user_id
        )
        
    except Exception as e:
        print(f"Error sending message to Schedule Manager: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process schedule message: {str(e)}"
        )

@router.get("/life_coordinator/status")
async def get_life_coordinator_status(
    user_id: str = Depends(get_current_user)
):
    """Get the current status of the Life Coordinator for this user"""
    try:
        session = chat_manager.active_sessions.get(user_id)
        
        if not session:
            return {
                "active": False,
                "message": "No active Life Coordinator session"
            }
        
        orchestrator = session.get("orchestrator")
        
        return {
            "active": True,
            "session_created": session.get("created_at"),
            "last_activity": session.get("last_activity"),
            "conversation_length": len(session.get("conversation_history", [])),
            "available_tools": len(orchestrator.tools) if orchestrator and hasattr(orchestrator, 'tools') else 0
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))