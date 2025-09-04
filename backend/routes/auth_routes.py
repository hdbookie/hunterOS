"""
Authentication API Routes
FastAPI routes for user authentication via Supabase
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, validator
from typing import Dict, Optional
import os
from supabase import create_client, Client
from dotenv import load_dotenv
import logging
from security.auth import get_current_user

load_dotenv()

router = APIRouter(prefix="/api/auth", tags=["authentication"])

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase client
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_ANON_KEY")
supabase: Client = create_client(supabase_url, supabase_key)

# Pydantic models
class SignUpRequest(BaseModel):
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None

class SignInRequest(BaseModel):
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    password: str

class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: str
    email: str
    expires_in: int

@router.post("/signup", response_model=Dict)
async def signup(request: SignUpRequest):
    """Register a new user with Supabase Auth"""
    try:
        # Development bypass - if in development environment, create mock user
        if os.getenv("ENVIRONMENT") == "development":
            import uuid
            import jwt
            from datetime import datetime, timedelta
            
            user_id = str(uuid.uuid4())
            
            # Create a mock JWT token for development
            payload = {
                "sub": user_id,
                "email": request.email,
                "exp": datetime.utcnow() + timedelta(hours=24)
            }
            access_token = jwt.encode(payload, "dev-secret", algorithm="HS256")
            refresh_token = jwt.encode({**payload, "exp": datetime.utcnow() + timedelta(days=7)}, "dev-secret", algorithm="HS256")
            
            logger.info(f"Development signup successful: {request.email}")
            
            return {
                "user": {
                    "id": user_id,
                    "email": request.email,
                    "email_confirmed_at": datetime.utcnow().isoformat(),
                    "user_metadata": {"full_name": request.full_name} if request.full_name else {}
                },
                "session": {
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "expires_at": int((datetime.utcnow() + timedelta(hours=24)).timestamp())
                }
            }
        
        # Prepare user metadata
        user_metadata = {}
        if request.full_name:
            user_metadata["full_name"] = request.full_name
        
        # Sign up user with Supabase
        response = supabase.auth.sign_up({
            "email": request.email,
            "password": request.password,
            "options": {
                "data": user_metadata
            }
        })
        
        if response.user is None:
            raise HTTPException(
                status_code=400, 
                detail="Sign up failed. Please check your email and password."
            )
        
        logger.info(f"User signed up successfully: {request.email}")
        
        return {
            "user": {
                "id": response.user.id,
                "email": response.user.email,
                "user_metadata": response.user.user_metadata or {}
            },
            "session": {
                "access_token": response.session.access_token if response.session else None,
                "refresh_token": response.session.refresh_token if response.session else None,
                "expires_at": response.session.expires_at if response.session else None
            } if response.session else None
        }
        
    except Exception as e:
        logger.error(f"Sign up error: {str(e)}")
        
        # Handle specific Supabase errors
        error_message = str(e)
        if "User already registered" in error_message:
            raise HTTPException(status_code=400, detail="An account with this email already exists")
        elif "Password should be at least" in error_message:
            raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
        elif "Invalid email" in error_message:
            raise HTTPException(status_code=400, detail="Please enter a valid email address")
        else:
            raise HTTPException(status_code=400, detail=f"Sign up failed: {error_message}")

@router.post("/signin", response_model=Dict)
async def signin(request: SignInRequest):
    """Sign in user with Supabase Auth"""
    try:
        # Sign in with Supabase
        response = supabase.auth.sign_in_with_password({
            "email": request.email,
            "password": request.password
        })
        
        if response.user is None or response.session is None:
            raise HTTPException(
                status_code=401, 
                detail="Invalid email or password"
            )
        
        logger.info(f"User signed in successfully: {request.email}")
        
        return {
            "user": {
                "id": response.user.id,
                "email": response.user.email,
                "user_metadata": response.user.user_metadata or {}
            },
            "session": {
                "access_token": response.session.access_token,
                "refresh_token": response.session.refresh_token,
                "expires_at": response.session.expires_at
            }
        }
        
    except Exception as e:
        logger.error(f"Sign in error: {str(e)}")
        
        # Handle specific Supabase errors
        error_message = str(e)
        if "Invalid login credentials" in error_message:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        elif "Email not confirmed" in error_message:
            raise HTTPException(status_code=400, detail="Please check your email and verify your account")
        else:
            raise HTTPException(status_code=401, detail=f"Sign in failed: {error_message}")

@router.post("/refresh")
async def refresh_token(refresh_token: str):
    """Refresh access token using refresh token"""
    try:
        response = supabase.auth.refresh_session(refresh_token)
        
        if response.session is None:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        
        return {
            "status": "success",
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "expires_in": response.session.expires_in
        }
        
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(status_code=401, detail="Failed to refresh token")

@router.post("/signout")
async def signout():
    """Sign out user"""
    try:
        supabase.auth.sign_out()
        return {"status": "success", "message": "Signed out successfully"}
        
    except Exception as e:
        logger.error(f"Sign out error: {str(e)}")
        raise HTTPException(status_code=500, detail="Sign out failed")

@router.get("/me")
async def get_current_user_info(user_id: str = Depends(get_current_user)):
    """Get current user information"""
    try:
        # Get user from Supabase
        user = supabase.auth.get_user()
        
        if user.user is None:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "user_id": user.user.id,
            "email": user.user.email,
            "user_metadata": user.user.user_metadata,
            "created_at": user.user.created_at,
            "updated_at": user.user.updated_at
        }
        
    except Exception as e:
        logger.error(f"Get user info error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get user information")

