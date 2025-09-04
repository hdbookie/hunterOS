"""
Chat Router for Orchestrator Agent
Handles natural language conversations with the LifeCoordinatorAgent
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Depends
from typing import Dict, Any, List
import json
import asyncio
from datetime import datetime
import os

from agents.life_coordinator import LifeCoordinatorAgent
from agents.fitness_coach import FitnessCoachAgent
from agents.schedule_manager import ScheduleManagerAgent
from agents.dynamic_agent_loader import DynamicAgentLoader
from agents.agent_registry import AgentRegistry
from memory.memory_manager import MemoryManagerV2
from database.connection import DatabaseConnection
from security.auth import get_current_user
from api.goal_router import goal_manager

router = APIRouter(prefix="/api/chat", tags=["Chat Interface"])

class MockMemoryManager:
    """Mock memory manager for development mode"""
    
    async def add_memory(self, agent: str, content: str, importance: float, metadata: Dict[str, Any]):
        """Mock memory addition - just log it"""
        print(f"Mock memory - Agent: {agent}, Content: {content[:100]}...")
    
    async def recall(self, query: str, agent: str, limit: int = 5):
        """Mock memory recall - return empty list"""
        return []
    
    async def get_context_summary(self, agent: str):
        """Mock context summary"""
        return {"summary": "Mock memory context"}

class ChatManager:
    """Manages chat sessions and agent instances"""
    
    def __init__(self):
        self.active_sessions: Dict[str, Dict] = {}
        self.db_client = None
        self.memory_manager = None
        self.agent_registry = None
        self.agent_loader = None
    
    async def initialize(self):
        """Initialize database and memory manager"""
        try:
            self.db_client = DatabaseConnection()
            await self.db_client.connect()
            self.memory_manager = MemoryManagerV2(
                database_client=self.db_client,
                cache_client=None  # TODO: Add Redis client
            )
            self.agent_registry = AgentRegistry(self.db_client)
            self.agent_loader = DynamicAgentLoader(self.agent_registry)
        except Exception as e:
            print(f"Chat manager initialization error: {e}")
            # Development mode fallback - create mock memory manager
            if os.getenv("ENVIRONMENT", "development") == "development":
                self.memory_manager = MockMemoryManager()
                print("Using mock memory manager for development mode")
    
    async def get_or_create_session(self, user_id: str) -> Dict:
        """Get existing session or create new one"""
        if user_id not in self.active_sessions:
            # Create life coordinator agent as the main orchestrator with user context
            orchestrator = LifeCoordinatorAgent(
                database_client=self.db_client,
                memory_manager=self.memory_manager,
                user_id=user_id  # Pass user_id for dynamic integration
            )
            
            # Setup sub-agent delegation
            await self._setup_delegation_tools(orchestrator, user_id)
            
            self.active_sessions[user_id] = {
                "orchestrator": orchestrator,
                "conversation_history": [],
                "created_at": datetime.now().isoformat(),
                "last_activity": datetime.now().isoformat()
            }
        
        return self.active_sessions[user_id]
    
    async def _setup_delegation_tools(self, orchestrator, user_id: str):
        """Setup sub-agent delegation tools based on user's active goals"""
        try:
            # Load user's active agents based on their goals
            active_agents = await self.agent_loader.load_user_active_agents(user_id, self.db_client)
            
            # Get unified system agent discovery for enhanced system awareness
            available_agents = await self._get_available_agents(user_id)
            activated_agent_types = []
            
            # Add each active agent as a delegation tool to the orchestrator
            for agent_type, agent_data in active_agents.items():
                agent_instance = agent_data['instance']
                agent_info = agent_data['agent_info']
                
                # Inject memory manager into the agent
                if hasattr(agent_instance, '_memory'):
                    agent_instance._memory = self.memory_manager
                
                # Add as delegation tool with enhanced metadata from unified system
                if hasattr(orchestrator, 'add_delegation_tool'):
                    orchestrator.add_delegation_tool(agent_type, agent_instance)
                
                activated_agent_types.append(agent_type)
                print(f"✅ Added {agent_info.name} ({agent_type}) as delegation tool for user {user_id}")
            
            # Update orchestrator's system context with unified discovery data
            if hasattr(orchestrator, '_system_context'):
                orchestrator._system_context.update({
                    "available_agents": [agent['type'] for agent in available_agents] if available_agents else ["fitness_coach", "crossfit_coach", "career_coach", "schedule_manager"],
                    "activated_agents": activated_agent_types,
                    "discovery_source": "unified_system" if available_agents else "fallback"
                })
                print(f"🔄 Updated orchestrator system context - Available: {len(orchestrator._system_context['available_agents'])}, Activated: {len(activated_agent_types)}")
            
            # Store active agents and discovery data in session for easy access
            return {
                "active_agents": active_agents,
                "available_agents": available_agents,
                "activated_types": activated_agent_types
            }
            
        except Exception as e:
            print(f"Error setting up delegation tools for user {user_id}: {e}")
            # In development mode, skip complex agent loading to avoid tool initialization errors
            print("Development mode: Skipping sub-agent delegation setup due to database/tool issues")
            return {}
    
    async def _get_available_agents(self, user_id: str) -> List[Dict[str, Any]]:
        """Get available agents from unified system for orchestrator awareness"""
        try:
            # Development mode fallback with hardcoded system agents
            if os.getenv("ENVIRONMENT", "development") == "development":
                return [
                    {
                        "id": "fitness-coach",
                        "type": "fitness_coach", 
                        "name": "Fitness Coach",
                        "description": "Your personal fitness and workout advisor",
                        "category": "health",
                        "icon": "💪",
                        "is_custom": False,
                        "is_active": True
                    },
                    {
                        "id": "crossfit-coach",
                        "type": "crossfit_coach",
                        "name": "CrossFit Coach", 
                        "description": "High-intensity CrossFit training specialist",
                        "category": "health",
                        "icon": "🏋️‍♂️",
                        "is_custom": False,
                        "is_active": True
                    },
                    {
                        "id": "career-coach",
                        "type": "career_coach",
                        "name": "Career Coach",
                        "description": "Professional development and career guidance",
                        "category": "career", 
                        "icon": "📈",
                        "is_custom": False,
                        "is_active": True
                    },
                    {
                        "id": "schedule-manager",
                        "type": "schedule_manager",
                        "name": "Schedule Manager",
                        "description": "Calendar management and time optimization",
                        "category": "productivity",
                        "icon": "📅", 
                        "is_custom": False,
                        "is_active": True
                    }
                ]
            
            # Production mode - query unified system discovery endpoint
            if not self.db_client:
                return []
                
            conn = await self.db_client.get_connection()
            query = """
                SELECT 
                    id, agent_type, name, description, category, icon,
                    is_custom, created_by, goal_categories, priority
                FROM agent_instances 
                WHERE is_active = true
                ORDER BY priority DESC, created_at DESC
            """
            
            rows = await conn.fetch(query)
            
            agents = []
            for row in rows:
                agents.append({
                    "id": str(row['id']),
                    "type": row['agent_type'],
                    "name": row['name'],
                    "description": row['description'],
                    "category": row['category'],
                    "icon": row['icon'],
                    "is_custom": row['is_custom'],
                    "created_by": str(row['created_by']) if row['created_by'] else None,
                    "goal_categories": row['goal_categories'] or [],
                    "priority": row['priority'],
                    "is_active": True
                })
            
            return agents
            
        except Exception as e:
            print(f"Error getting available agents: {e}")
            # Return fallback system agents if discovery fails
            return [
                {"type": "fitness_coach", "name": "Fitness Coach", "category": "health"},
                {"type": "crossfit_coach", "name": "CrossFit Coach", "category": "health"}, 
                {"type": "career_coach", "name": "Career Coach", "category": "career"},
                {"type": "schedule_manager", "name": "Schedule Manager", "category": "productivity"}
            ]
    
    async def refresh_agent_discovery(self, user_id: str):
        """Refresh agent discovery and update orchestrator system context"""
        try:
            if user_id not in self.active_sessions:
                print(f"No active session for user {user_id}")
                return False
                
            session = self.active_sessions[user_id]
            orchestrator = session.get("orchestrator")
            
            if not orchestrator:
                print(f"No orchestrator found for user {user_id}")
                return False
            
            # Re-setup delegation tools with fresh discovery
            delegation_data = await self._setup_delegation_tools(orchestrator, user_id)
            
            # Update session with fresh data
            session["delegation_data"] = delegation_data
            session["last_discovery_refresh"] = datetime.now().isoformat()
            
            print(f"🔄 Refreshed agent discovery for user {user_id}")
            return True
            
        except Exception as e:
            print(f"Error refreshing agent discovery for user {user_id}: {e}")
            return False
    
    async def process_message(self, user_id: str, message: str) -> Dict[str, Any]:
        """Process user message and generate orchestrator response"""
        try:
            session = await self.get_or_create_session(user_id)
            orchestrator = session["orchestrator"]
            
            # Add user message to conversation history
            user_msg = {
                "role": "user",
                "content": message,
                "timestamp": datetime.now().isoformat()
            }
            session["conversation_history"].append(user_msg)
            
            # Store in memory for context
            await self.memory_manager.add_memory(
                agent="orchestrator",
                content=f"User: {message}",
                importance=0.7,
                metadata={"user_id": user_id, "type": "user_input"}
            )
            
            # Get recent conversation context with goals
            context = await self._build_conversation_context(user_id)
            
            # Get user goals for context
            goal_context = await goal_manager.get_goal_context_summary(user_id)
            
            # Process with orchestrator
            task_input = {
                "user_message": message,
                "conversation_context": context,
                "goal_context": goal_context.dict() if goal_context else {},
                "user_id": user_id
            }
            
            # Execute orchestrator
            result = await orchestrator.execute(task_input)
            
            # Add orchestrator response to history
            assistant_msg = {
                "role": "assistant", 
                "content": result.get("response", result.get("output", "I'm having trouble processing that request.")),
                "timestamp": datetime.now().isoformat(),
                "agent_actions": result.get("agent_actions", []),
                "tools_used": result.get("tools_used", [])
            }
            session["conversation_history"].append(assistant_msg)
            
            # Store orchestrator response in memory
            await self.memory_manager.add_memory(
                agent="orchestrator",
                content=f"Assistant: {assistant_msg['content']}",
                importance=0.8,
                metadata={
                    "user_id": user_id, 
                    "type": "assistant_response",
                    "tools_used": assistant_msg["tools_used"]
                }
            )
            
            session["last_activity"] = datetime.now().isoformat()
            
            return {
                "success": True,
                "response": assistant_msg["content"],
                "agent_actions": assistant_msg["agent_actions"],
                "tools_used": assistant_msg["tools_used"],
                "conversation_id": user_id
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error processing your message. Please try again."
            }
    
    async def _build_conversation_context(self, user_id: str, limit: int = 10) -> str:
        """Build conversation context from recent messages and memories"""
        try:
            # Get recent conversation history
            session = self.active_sessions.get(user_id, {})
            recent_messages = session.get("conversation_history", [])[-limit:]
            
            # Get relevant memories
            if recent_messages:
                last_message = recent_messages[-1]["content"]
                relevant_memories = await self.memory_manager.recall(
                    query=last_message,
                    agent="orchestrator",
                    limit=5
                )
            else:
                relevant_memories = []
            
            # Build context string
            context_parts = []
            
            if relevant_memories:
                context_parts.append("Relevant past context:")
                for memory in relevant_memories:
                    context_parts.append(f"- {memory['content'][:200]}")
                context_parts.append("")
            
            if recent_messages:
                context_parts.append("Recent conversation:")
                for msg in recent_messages:
                    role = "You" if msg["role"] == "assistant" else "User"
                    context_parts.append(f"{role}: {msg['content']}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            print(f"Context building error: {e}")
            return ""

# Global chat manager instance
chat_manager = ChatManager()

@router.on_event("startup")
async def startup_event():
    """Initialize chat manager on startup"""
    await chat_manager.initialize()

@router.post("/message")
async def send_message(
    message_data: Dict[str, Any],
    user_id: str = Depends(get_current_user)
):
    """Send message to orchestrator via REST API"""
    try:
        message = message_data.get("message", "")
        if not message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        result = await chat_manager.process_message(user_id, message)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def extract_websocket_user_id(websocket: WebSocket, fallback_user_id: str) -> str:
    """Extract user ID from WebSocket auth token or fall back to URL parameter"""
    try:
        headers = dict(websocket.headers)
        if 'authorization' in headers:
            token = headers['authorization'].replace('Bearer ', '')
            try:
                from security.auth import get_user_from_token
                user_data = await get_user_from_token(token)
                token_user_id = user_data.get('user_id') if user_data else None
                if token_user_id:
                    print(f"🔐 WebSocket using token user ID: {token_user_id}")
                    return token_user_id
            except Exception as token_error:
                print(f"⚠️ Token extraction failed: {token_error}")
        
        # WORKAROUND: If using hardcoded 'user123', try to find the real authenticated user
        if fallback_user_id == "user123":
            try:
                from api.unified_agents_router import persistent_activations
                all_activations = persistent_activations.get_all()
                if all_activations:
                    # Find the most recent activation and use that user ID
                    latest_activation = sorted(all_activations, key=lambda x: x.get('activated_at', ''), reverse=True)[0]
                    real_user_id = latest_activation.get('user_id')
                    if real_user_id and real_user_id != fallback_user_id:
                        print(f"🔄 WebSocket mapping user123 to authenticated user: {real_user_id}")
                        return real_user_id
            except Exception as mapping_error:
                print(f"⚠️ User ID mapping failed: {mapping_error}")
        
        print(f"📡 WebSocket using URL user ID: {fallback_user_id}")
        return fallback_user_id
    except Exception as auth_error:
        print(f"⚠️ Auth processing error: {auth_error}")
        return fallback_user_id

@router.websocket("/ws/{user_id}")
async def chat_websocket(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time chat"""
    await websocket.accept()
    
    # Extract the actual user ID from token if possible
    actual_user_id = await extract_websocket_user_id(websocket, user_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            message = message_data.get("message", "")
            if not message.strip():
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "error": "Message cannot be empty"
                }))
                continue
            
            # Send typing indicator
            await websocket.send_text(json.dumps({
                "type": "typing",
                "status": "processing"
            }))
            
            # Process message
            result = await chat_manager.process_message(actual_user_id, message)
            
            # Send response
            response = {
                "type": "message",
                "success": result["success"],
                "response": result["response"],
                "timestamp": datetime.now().isoformat()
            }
            
            if result["success"]:
                response["agent_actions"] = result.get("agent_actions", [])
                response["tools_used"] = result.get("tools_used", [])
            else:
                response["error"] = result.get("error", "Unknown error")
            
            await websocket.send_text(json.dumps(response))
            
    except WebSocketDisconnect:
        print(f"Client {actual_user_id} disconnected from chat")
    except Exception as e:
        print(f"WebSocket error for {actual_user_id}: {e}")
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "error": "Connection error occurred"
            }))
        except:
            pass

@router.get("/history")
async def get_conversation_history(
    limit: int = 50,
    user_id: str = Depends(get_current_user)
):
    """Get conversation history for user"""
    try:
        session = chat_manager.active_sessions.get(user_id, {})
        history = session.get("conversation_history", [])
        
        return {
            "success": True,
            "history": history[-limit:],
            "total_messages": len(history)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/history")
async def clear_conversation_history(
    user_id: str = Depends(get_current_user)
):
    """Clear conversation history for user"""
    try:
        if user_id in chat_manager.active_sessions:
            chat_manager.active_sessions[user_id]["conversation_history"] = []
        
        return {
            "success": True,
            "message": "Conversation history cleared"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/memory/context")
async def get_memory_context(
    user_id: str = Depends(get_current_user)
):
    """Get memory context summary"""
    try:
        if not chat_manager.memory_manager:
            raise HTTPException(status_code=503, detail="Memory manager not available")
        
        context = await chat_manager.memory_manager.get_context_summary(agent="orchestrator")
        return {
            "success": True,
            "context": context
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/agents/refresh")
async def refresh_agent_discovery(
    user_id: str = Depends(get_current_user)
):
    """Refresh agent discovery and update orchestrator system awareness"""
    try:
        success = await chat_manager.refresh_agent_discovery(user_id)
        
        if success:
            return {
                "success": True,
                "message": "Agent discovery refreshed successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to refresh agent discovery"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents/available")
async def get_available_agents(
    user_id: str = Depends(get_current_user)
):
    """Get available agents from unified discovery system"""
    try:
        available_agents = await chat_manager._get_available_agents(user_id)
        
        # Get current session data to show activated vs available
        session = chat_manager.active_sessions.get(user_id, {})
        delegation_data = session.get("delegation_data", {})
        activated_types = delegation_data.get("activated_types", [])
        
        return {
            "success": True,
            "available_agents": available_agents,
            "activated_agents": activated_types,
            "total_available": len(available_agents),
            "total_activated": len(activated_types),
            "discovery_source": delegation_data.get("discovery_source", "unknown")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))