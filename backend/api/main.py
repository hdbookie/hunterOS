"""
HunterOS Backend API
Main FastAPI application with WebSocket support for real-time agent updates
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import json

from dotenv import load_dotenv
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from prometheus_client import make_asgi_app

# Load environment variables
load_dotenv()

# Import our modules
from database.connection import DatabaseConnection
from security.auth import get_current_user, get_user_from_token, auth_service
from monitoring.metrics import setup_metrics
from crews.simple_daily_crew import SimpleDailyCrew
from crews.workout_crew import WorkoutCrew
from memory.memory_manager import MemoryManagerV2
from api.agents_router import router as agents_router
from api.unified_agents_router import router as unified_agents_router
from api.agents_tab_router import router as agents_tab_router
from api.chat_router import router as chat_router
from api.goal_router import router as goal_router
from api.calendar_router import router as calendar_router
from api.agent_messaging_router import router as agent_messaging_router
from routes.task_routes import router as task_router
from routes.nutrition_routes import router as nutrition_router
from routes.auth_routes import router as auth_router

# Initialize Sentry for error tracking
if os.getenv("SENTRY_DSN"):
    sentry_sdk.init(
        dsn=os.getenv("SENTRY_DSN"),
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
        environment=os.getenv("ENVIRONMENT", "development")
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    # Startup
    print("🚀 Starting HunterOS Backend...")
    app.state.db = DatabaseConnection()
    
    # Try to connect to database, but don't fail if it doesn't work
    try:
        await app.state.db.connect()
        print("✅ Database connection established")
    except Exception as e:
        print(f"⚠️ Database connection failed: {e}")
        print("Continuing without direct database connection (using Supabase client only)")
    
    app.state.memory = MemoryManagerV2()
    app.state.connections = {}
    setup_metrics()
    yield
    # Shutdown
    print("🛑 Shutting down HunterOS Backend...")
    try:
        await app.state.db.disconnect()
    except:
        pass
    for ws in app.state.connections.values():
        await ws.close()

# Create FastAPI app
app = FastAPI(
    title="HunterOS API",
    description="Intelligent Life Assistant System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Include routers
app.include_router(auth_router)
app.include_router(agents_router)
app.include_router(unified_agents_router)
app.include_router(agents_tab_router)
app.include_router(chat_router)
app.include_router(goal_router)
app.include_router(calendar_router)
app.include_router(agent_messaging_router)
app.include_router(task_router)
app.include_router(nutrition_router)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        await self.send_personal_message(
            {"type": "connection", "status": "connected", "timestamp": datetime.now().isoformat()},
            user_id
        )

    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]

    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            await self.active_connections[user_id].send_json(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections.values():
            await connection.send_json(message)

manager = ConnectionManager()

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "HunterOS API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health"
    }

# Authentication endpoints
@app.post("/api/auth/signup")
async def signup(user_data: dict):
    """User registration endpoint"""
    try:
        # Use Supabase client to create user
        result = app.state.db.supabase.auth.sign_up({
            "email": user_data["email"],
            "password": user_data["password"],
            "options": {
                "data": user_data.get("metadata", {})
            }
        })
        
        if result.user:
            return {
                "user": {
                    "id": result.user.id,
                    "email": result.user.email,
                    "created_at": result.user.created_at
                },
                "session": {
                    "access_token": result.session.access_token if result.session else None,
                    "refresh_token": result.session.refresh_token if result.session else None
                }
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to create user")
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/auth/signin")
async def signin(credentials: dict):
    """User login endpoint"""
    try:
        result = app.state.db.supabase.auth.sign_in_with_password({
            "email": credentials["email"],
            "password": credentials["password"]
        })
        
        if result.user and result.session:
            return {
                "user": {
                    "id": result.user.id,
                    "email": result.user.email,
                    "user_metadata": result.user.user_metadata
                },
                "session": {
                    "access_token": result.session.access_token,
                    "refresh_token": result.session.refresh_token,
                    "expires_at": result.session.expires_at
                }
            }
        else:
            raise HTTPException(status_code=401, detail="Invalid credentials")
            
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/api/auth/google-signin")
async def google_signin(google_data: dict):
    """Google OAuth signin endpoint"""
    try:
        id_token = google_data.get("id_token")
        if not id_token:
            raise HTTPException(status_code=400, detail="ID token required")
        
        print(f"Attempting Google sign-in with ID token: {id_token[:50]}...")
        
        # Debug: Decode the ID token to see its contents
        import jwt
        import json
        try:
            decoded = jwt.decode(id_token, options={"verify_signature": False})
            print(f"📋 ID Token contents:")
            print(f"  - aud (client_id): {decoded.get('aud')}")
            print(f"  - iss (issuer): {decoded.get('iss')}")
            print(f"  - email: {decoded.get('email')}")
            print(f"  - nonce: {decoded.get('nonce')}")
        except Exception as decode_error:
            print(f"⚠️ Failed to decode ID token: {decode_error}")
        
        # Use Supabase to verify Google ID token
        print(f"🔑 Using Supabase URL: {app.state.db.supabase_url}")
        print(f"🔑 Using API Key (first 20 chars): {app.state.db.supabase_key[:20]}...")
        
        try:
            result = app.state.db.supabase.auth.sign_in_with_id_token({
                "provider": "google",
                "token": id_token
            })
            print(f"✅ Supabase result: {result}")
        except Exception as supabase_error:
            print(f"❌ Supabase error details: {supabase_error}")
            print(f"❌ Error type: {type(supabase_error)}")
            if hasattr(supabase_error, 'response'):
                print(f"❌ Response status: {getattr(supabase_error.response, 'status_code', 'N/A')}")
                print(f"❌ Response text: {getattr(supabase_error.response, 'text', 'N/A')}")
            raise supabase_error
        
        if result.user and result.session:
            return {
                "user": {
                    "id": result.user.id,
                    "email": result.user.email,
                    "user_metadata": result.user.user_metadata
                },
                "session": {
                    "access_token": result.session.access_token,
                    "refresh_token": result.session.refresh_token,
                    "expires_at": result.session.expires_at
                }
            }
        else:
            raise HTTPException(status_code=401, detail="Google authentication failed - no user or session returned")
            
    except Exception as e:
        print(f"Google sign-in error: {e}")
        if "401" in str(e):
            raise HTTPException(
                status_code=401, 
                detail="Google OAuth not configured in Supabase. Please set up Google OAuth provider in your Supabase dashboard."
            )
        raise HTTPException(status_code=401, detail=f"Google authentication failed: {str(e)}")

@app.post("/api/auth/refresh")
async def refresh_token(refresh_data: dict):
    """Refresh access token endpoint"""
    try:
        result = app.state.db.supabase.auth.refresh_session(refresh_data["refresh_token"])
        
        if result.session:
            return {
                "session": {
                    "access_token": result.session.access_token,
                    "refresh_token": result.session.refresh_token,
                    "expires_at": result.session.expires_at
                }
            }
        else:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
            
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/api/auth/signout")
async def signout(user_id: str = Depends(get_current_user)):
    """User logout endpoint"""
    try:
        app.state.db.supabase.auth.sign_out()
        return {"message": "Signed out successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/auth/user")
async def get_user_profile(user_id: str = Depends(get_current_user)):
    """Get current user profile"""
    try:
        # Get user from Supabase auth
        user_response = app.state.db.supabase.auth.get_user()
        
        if user_response.user:
            return {
                "id": user_response.user.id,
                "email": user_response.user.email,
                "user_metadata": user_response.user.user_metadata or {},
                "created_at": user_response.user.created_at,
                "updated_at": user_response.user.updated_at
            }
        else:
            # Fallback to basic user info if Supabase call fails
            return {
                "id": user_id,
                "email": "unknown@email.com",
                "user_metadata": {}
            }
    except Exception as e:
        # Fallback response to prevent 500 errors
        return {
            "id": user_id,
            "email": "unknown@email.com", 
            "user_metadata": {}
        }

# Daily planning crew endpoint
@app.post("/api/crews/daily-planning")
async def run_daily_planning(user_id: str = Depends(get_current_user)):
    """Execute daily planning crew for user"""
    try:
        # Initialize simplified crew with user context
        crew = SimpleDailyCrew(
            user_id=user_id,
            database_client=app.state.db,
            memory_manager=app.state.memory
        )
        
        # Get user context - fallback if database is unavailable
        try:
            user_context = await app.state.db.get_user_context(user_id)
        except Exception as e:
            print(f"Database unavailable, using fallback user context: {e}")
            user_context = {
                "preferences": {},
                "goals": [],
                "settings": {}
            }
        
        # Execute crew with timeout
        try:
            result = await asyncio.wait_for(
                crew.kickoff({
                    "date": datetime.now().date().isoformat(),
                    "user_context": user_context,
                    "user_id": user_id
                }),
                timeout=8.0  # 8 second timeout
            )
        except asyncio.TimeoutError:
            # Return fallback result if crew times out
            result = {
                "success": False,
                "message": "Daily planning temporarily unavailable",
                "fallback": True,
                "tasks": [],
                "priorities": [],
                "focus_areas": []
            }
        
        # Store result in memory (skip if memory manager unavailable)
        try:
            await app.state.memory.add_memory(
                agent="daily_crew",
                content=f"Daily plan generated: {json.dumps(result)}",
                importance=0.8
            )
        except Exception as e:
            print(f"Memory storage failed, continuing: {e}")
        
        # Send real-time update (skip if WebSocket unavailable)
        try:
            await manager.send_personal_message({
                "type": "crew_result",
                "crew": "daily_planning",
                "result": result,
                "timestamp": datetime.now().isoformat()
            }, user_id)
        except Exception as e:
            print(f"WebSocket message failed, continuing: {e}")
        
        return JSONResponse(content=result)
        
    except Exception as e:
        sentry_sdk.capture_exception(e)
        raise HTTPException(status_code=500, detail=str(e))

# Workout planning endpoint
@app.post("/api/crews/workout-planning")
async def run_workout_planning(
    readiness_score: Optional[float] = None,
    user_id: str = Depends(get_current_user)
):
    """Generate workout plan based on readiness"""
    try:
        crew = WorkoutCrew(user_id)
        
        # Get workout history
        history = await app.state.db.get_workout_history(user_id, limit=7)
        
        result = await crew.kickoff({
            "user_id": user_id,
            "readiness_score": readiness_score or 0.7,
            "recent_workouts": history,
            "date": datetime.now().date().isoformat()
        })
        
        # Store workout plan
        await app.state.db.store_workout_plan(user_id, result)
        
        return JSONResponse(content=result)
        
    except Exception as e:
        sentry_sdk.capture_exception(e)
        raise HTTPException(status_code=500, detail=str(e))

# Agent execution endpoint
@app.post("/api/agents/{agent_name}/execute")
async def execute_agent(
    agent_name: str,
    task: dict,
    user_id: str = Depends(get_current_user)
):
    """Execute a specific agent with given task"""
    try:
        # Import agent dynamically
        agent_module = __import__(f"agents.{agent_name}", fromlist=[agent_name])
        agent_class = getattr(agent_module, f"{agent_name.title()}Agent")
        
        # Initialize and execute agent
        agent = agent_class(app.state.db)
        result = await agent.execute(task)
        
        # Store in memory
        await app.state.memory.add_memory(
            agent=agent_name,
            content=f"Task executed: {json.dumps(task)} Result: {json.dumps(result)}",
            importance=0.6
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        sentry_sdk.capture_exception(e)
        raise HTTPException(status_code=500, detail=str(e))

# Memory search endpoint
@app.get("/api/memory/search")
async def search_memory(
    query: str,
    limit: int = 5,
    user_id: str = Depends(get_current_user)
):
    """Search agent memories using semantic search"""
    try:
        results = await app.state.memory.semantic_search(query, limit=limit)
        return JSONResponse(content={"results": results})
    except Exception as e:
        sentry_sdk.capture_exception(e)
        raise HTTPException(status_code=500, detail=str(e))

# Feedback endpoint
@app.post("/api/feedback")
async def submit_feedback(
    feedback: dict,
    user_id: str = Depends(get_current_user)
):
    """Submit user feedback for agent learning"""
    try:
        from ..feedback.feedback_loop import FeedbackLoopV2
        feedback_loop = FeedbackLoopV2()
        
        await feedback_loop.capture_weighted_override(
            agent=feedback["agent"],
            suggestion=feedback["suggestion"],
            user_action=feedback["user_action"],
            confidence=feedback.get("confidence", 1.0),
            context_importance=feedback.get("importance", 0.5)
        )
        
        return JSONResponse(content={"status": "feedback_received"})
        
    except Exception as e:
        sentry_sdk.capture_exception(e)
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket endpoint for real-time updates
@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket connection for real-time agent updates"""
    await manager.connect(websocket, user_id)
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_json()
            
            # Handle different message types
            if data["type"] == "ping":
                await manager.send_personal_message(
                    {"type": "pong", "timestamp": datetime.now().isoformat()},
                    user_id
                )
            elif data["type"] == "agent_request":
                # Process agent request asynchronously
                asyncio.create_task(process_agent_request(data, user_id))
            
    except WebSocketDisconnect:
        manager.disconnect(user_id)
        print(f"User {user_id} disconnected")
    except Exception as e:
        sentry_sdk.capture_exception(e)
        manager.disconnect(user_id)

async def process_agent_request(data: dict, user_id: str):
    """Process agent request and send updates via WebSocket"""
    try:
        # Send processing status
        await manager.send_personal_message({
            "type": "status",
            "status": "processing",
            "request_id": data.get("request_id")
        }, user_id)
        
        # Execute agent task
        # ... agent execution logic ...
        
        # Send completion status
        await manager.send_personal_message({
            "type": "status",
            "status": "completed",
            "request_id": data.get("request_id"),
            "result": "..."
        }, user_id)
        
    except Exception as e:
        await manager.send_personal_message({
            "type": "error",
            "error": str(e),
            "request_id": data.get("request_id")
        }, user_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True if os.getenv("DEBUG") == "True" else False
    )