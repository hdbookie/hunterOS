"""
Authentication module for HunterOS
Supabase Auth integration with JWT validation
"""

from typing import Optional, Dict, Any
from fastapi import HTTPException, Header
import os
import jwt
import asyncio
from supabase import create_client, Client
from dotenv import load_dotenv
import httpx
import json
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from database.models import User

load_dotenv()

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")

# Fallback for development
API_TOKEN = os.getenv("API_TOKEN", "development-token")

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
else:
    engine = None
    SessionLocal = None

class AuthService:
    def __init__(self):
        self.supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
        self.jwt_secret = SUPABASE_JWT_SECRET
        
    async def verify_jwt_token(self, token: str) -> Dict[str, Any]:
        """Verify Supabase JWT token"""
        try:
            # Decode JWT token without verification first to get kid
            unverified = jwt.decode(token, options={"verify_signature": False})
            
            # For Supabase, we can verify using the JWT secret
            if self.jwt_secret:
                decoded = jwt.decode(
                    token,
                    self.jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                    issuer=SUPABASE_URL
                )
                return decoded
            else:
                # If no JWT secret, fetch public keys and verify
                return await self._verify_with_jwks(token)
                
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"Token validation failed: {str(e)}")
    
    async def _verify_with_jwks(self, token: str) -> Dict[str, Any]:
        """Verify token using JWKS endpoint"""
        try:
            # Get JWKS from Supabase
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{SUPABASE_URL}/auth/v1/jwks",
                    headers={"apikey": SUPABASE_ANON_KEY}
                )
                jwks = response.json()
            
            # Get the signing key
            header = jwt.get_unverified_header(token)
            key = None
            for k in jwks['keys']:
                if k['kid'] == header['kid']:
                    key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(k))
                    break
            
            if not key:
                raise HTTPException(status_code=401, detail="Unable to find appropriate key")
            
            # Verify token
            decoded = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience="authenticated",
                issuer=SUPABASE_URL
            )
            return decoded
            
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"JWKS validation failed: {str(e)}")
    
    def get_user_id_from_token(self, decoded_token: Dict[str, Any]) -> str:
        """Extract user ID from decoded JWT token"""
        return decoded_token.get("sub") or decoded_token.get("user_id")

# Global auth service instance
auth_service = AuthService()

async def ensure_user_exists(user_id: str, email: str, token_data: Dict[str, Any]) -> None:
    """Ensure user exists in database, create if not"""
    if not SessionLocal:
        print("Warning: Database not configured, skipping user creation")
        return
        
    try:
        db = SessionLocal()
        
        # Check if user exists
        existing_user = db.query(User).filter(User.id == user_id).first()
        
        if not existing_user:
            print(f"Creating new user record for {user_id} ({email})")
            
            # Extract user metadata
            user_metadata = token_data.get("user_metadata", {})
            
            # Create new user
            new_user = User(
                id=user_id,
                email=email or "unknown@example.com",
                name=user_metadata.get("name", user_metadata.get("full_name")) or (email.split("@")[0] if email else f"user_{user_id[:8]}"),
                preferences={},
                settings={},
                timezone="UTC"
            )
            
            db.add(new_user)
            db.commit()
            print(f"Successfully created user record for {user_id}")
        else:
            print(f"User {user_id} already exists in database")
            
    except Exception as e:
        print(f"Error ensuring user exists: {e}")
        if 'db' in locals():
            db.rollback()
    finally:
        if 'db' in locals():
            db.close()

async def get_current_user(authorization: Optional[str] = Header(None)) -> str:
    """
    Extract and validate user ID from Supabase JWT token
    Falls back to development mode if no proper auth is provided
    """
    if not authorization:
        # For development, return test user ID
        if os.getenv("ENVIRONMENT", "development") == "development":
            return "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
        raise HTTPException(status_code=401, detail="Authorization header required")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    token = authorization.replace("Bearer ", "")
    
    # Check for development token first
    if token == API_TOKEN and os.getenv("ENVIRONMENT", "development") == "development":
        return "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    
    # In development mode, extract user ID from token without full verification
    if os.getenv("ENVIRONMENT", "development") == "development":
        try:
            # Decode without verification to get user ID
            unverified = jwt.decode(token, options={"verify_signature": False})
            user_id = unverified.get("sub") or unverified.get("user_id")
            email = unverified.get("email")
            
            if user_id:
                print(f"Development mode: Using user_id from token: {user_id}")
                
                # Skip database user creation in development mode to avoid schema issues
                # await ensure_user_exists(user_id, email, unverified)
                
                return user_id
        except Exception as e:
            print(f"Development mode: Failed to extract user_id from token: {e}")
    
    # Verify Supabase JWT token
    try:
        decoded_token = await auth_service.verify_jwt_token(token)
        user_id = auth_service.get_user_id_from_token(decoded_token)
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token: no user ID found")
        
        return user_id
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")

async def get_user_from_token(token: str) -> Dict[str, Any]:
    """Get user information from token"""
    decoded = await auth_service.verify_jwt_token(token)
    return {
        "id": auth_service.get_user_id_from_token(decoded),
        "email": decoded.get("email"),
        "user_metadata": decoded.get("user_metadata", {}),
        "app_metadata": decoded.get("app_metadata", {})
    }