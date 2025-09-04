"""
Database models for HunterOS
PostgreSQL + pgvector for agent configurations and user data
"""

from sqlalchemy import Column, String, Text, JSON, Boolean, DateTime, Float, Integer, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from datetime import datetime
import uuid

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    """User model for authentication and personalization"""
    __tablename__ = 'users'
    
    id = Column(String, primary_key=True)  # UUID from Supabase
    email = Column(String, nullable=False)
    name = Column(String, nullable=True)
    preferences = Column(JSON, nullable=True)
    settings = Column(JSON, nullable=True)
    timezone = Column(String, nullable=True)
    
    # Timestamps  
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)
    
    # Relationships
    agents = relationship("CustomAgent", back_populates="user", cascade="all, delete-orphan")
    crews = relationship("CustomCrew", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("AgentMemory", back_populates="user", cascade="all, delete-orphan")
    executions = relationship("AgentExecution", back_populates="user", cascade="all, delete-orphan")

class CustomAgent(Base):
    """User-created custom agent configurations"""
    __tablename__ = 'custom_agents'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    
    # Basic info
    name = Column(String, nullable=False)
    description = Column(Text)
    icon = Column(String, default="🤖")
    category = Column(String, default="general", index=True)
    
    # Agent personality
    role = Column(String, nullable=False)
    goal = Column(Text, nullable=False)
    backstory = Column(Text)
    personality = Column(JSON, default={})
    
    # Configuration
    config = Column(JSON, nullable=False)  # Full AgentConfig as JSON
    tools = Column(JSON, default=[])  # List of tool capabilities
    data_sources = Column(JSON, default=[])  # Data source configurations
    triggers = Column(JSON, default=[])  # Automation triggers
    memory_config = Column(JSON, default={})  # Memory settings
    
    # Sharing and visibility
    is_public = Column(Boolean, default=False, index=True)
    is_template = Column(Boolean, default=False, index=True)
    fork_count = Column(Integer, default=0)
    parent_id = Column(String, ForeignKey('custom_agents.id'), nullable=True)
    
    # Usage stats
    execution_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)
    avg_execution_time = Column(Float, default=0.0)
    last_executed = Column(DateTime)
    
    # Versioning
    version = Column(String, default="1.0.0")
    is_active = Column(Boolean, default=True, index=True)
    
    # Embeddings for semantic search
    embedding = Column(Vector(1536))  # For finding similar agents
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="agents")
    parent = relationship("CustomAgent", remote_side=[id])
    executions = relationship("AgentExecution", back_populates="agent", cascade="all, delete-orphan")
    memories = relationship("AgentMemory", back_populates="agent", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_agent_user_category', 'user_id', 'category'),
        Index('idx_agent_public_template', 'is_public', 'is_template'),
    )

class CustomCrew(Base):
    """User-created crew configurations"""
    __tablename__ = 'custom_crews'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    
    # Basic info
    name = Column(String, nullable=False)
    description = Column(Text)
    
    # Configuration
    config = Column(JSON, nullable=False)  # Full CrewConfig as JSON
    agent_ids = Column(JSON, default=[])  # List of agent IDs
    process_type = Column(String, default="sequential")
    task_flow = Column(JSON, default=[])
    triggers = Column(JSON, default=[])
    
    # Sharing
    is_public = Column(Boolean, default=False, index=True)
    is_template = Column(Boolean, default=False, index=True)
    
    # Usage stats
    execution_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)
    last_executed = Column(DateTime)
    
    # State
    is_active = Column(Boolean, default=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="crews")
    executions = relationship("CrewExecution", back_populates="crew", cascade="all, delete-orphan")

class AgentMemory(Base):
    """Memories stored by agents"""
    __tablename__ = 'agent_memories'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    agent_id = Column(String, ForeignKey('custom_agents.id'), nullable=False)
    
    # Memory content
    content = Column(Text, nullable=False)
    memory_type = Column(String, default="general")  # general, task, feedback, learning
    importance = Column(Float, default=0.5)
    
    # Embedding for semantic search
    embedding = Column(Vector(1536))
    
    # Memory metadata
    memory_metadata = Column(JSON, default={})
    source = Column(String)  # Where this memory came from
    
    # Decay and relevance
    access_count = Column(Integer, default=0)
    last_accessed = Column(DateTime)
    decay_rate = Column(Float, default=0.01)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="memories")
    agent = relationship("CustomAgent", back_populates="memories")
    
    # Indexes
    __table_args__ = (
        Index('idx_memory_user_agent', 'user_id', 'agent_id'),
        Index('idx_memory_type_importance', 'memory_type', 'importance'),
    )

class AgentExecution(Base):
    """Execution history for agents"""
    __tablename__ = 'agent_executions'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    agent_id = Column(String, ForeignKey('custom_agents.id'), nullable=False)
    
    # Execution details
    task = Column(JSON, nullable=False)  # What was requested
    result = Column(JSON)  # What was produced
    status = Column(String, nullable=False)  # pending, running, success, failed
    error_message = Column(Text)
    
    # Performance metrics
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    execution_time_ms = Column(Integer)
    tokens_used = Column(Integer, default=0)
    
    # User feedback
    user_rating = Column(Integer)  # 1-5 stars
    user_feedback = Column(Text)
    
    # Trigger info
    trigger_type = Column(String)  # manual, scheduled, event, etc.
    trigger_data = Column(JSON)
    
    # Relationships
    user = relationship("User", back_populates="executions")
    agent = relationship("CustomAgent", back_populates="executions")
    
    # Indexes
    __table_args__ = (
        Index('idx_execution_user_agent', 'user_id', 'agent_id'),
        Index('idx_execution_status_time', 'status', 'start_time'),
    )

class CrewExecution(Base):
    """Execution history for crews"""
    __tablename__ = 'crew_executions'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    crew_id = Column(String, ForeignKey('custom_crews.id'), nullable=False)
    
    # Execution details
    task = Column(JSON, nullable=False)
    result = Column(JSON)
    status = Column(String, nullable=False)
    
    # Agent execution chain
    agent_sequence = Column(JSON, default=[])  # Order of agent executions
    agent_results = Column(JSON, default={})  # Results from each agent
    
    # Performance
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    total_execution_time_ms = Column(Integer)
    total_tokens_used = Column(Integer, default=0)
    
    # Relationships
    crew = relationship("CustomCrew", back_populates="executions")

class DataConnection(Base):
    """User's data source connections"""
    __tablename__ = 'data_connections'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    
    # Connection info
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)  # api, database, webhook, etc.
    config = Column(JSON, nullable=False)  # Encrypted connection details
    
    # Status
    is_active = Column(Boolean, default=True)
    last_verified = Column(DateTime)
    status = Column(String, default="active")
    
    # Usage
    used_by_agents = Column(JSON, default=[])  # Agent IDs using this
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class UserGoalProfile(Base):
    """User's personal goals and objectives for life coordination"""
    __tablename__ = 'user_goal_profiles'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    
    # Goal categories and details
    fitness_goals = Column(JSON, default={})  # workout frequency, strength targets, etc.
    wellness_goals = Column(JSON, default={})  # sleep, meditation, stress management
    productivity_goals = Column(JSON, default={})  # work habits, time management
    learning_goals = Column(JSON, default={})  # skills to develop, courses to take
    nutrition_goals = Column(JSON, default={})  # diet preferences, health targets
    lifestyle_goals = Column(JSON, default={})  # general life improvements
    
    # Overall priorities and values
    primary_focus = Column(String)  # Current main priority area
    core_values = Column(JSON, default=[])  # List of important values
    life_vision = Column(Text)  # Long-term life vision statement
    
    # Preferences and constraints
    preferences = Column(JSON, default={})  # Scheduling prefs, communication style, etc.
    constraints = Column(JSON, default={})  # Time limitations, physical constraints, etc.
    
    # Goal tracking
    current_challenges = Column(JSON, default=[])  # What user is struggling with
    recent_wins = Column(JSON, default=[])  # Recent achievements
    goal_status = Column(JSON, default={})  # Progress on specific goals
    
    # Context and personalization
    personality_type = Column(String)  # MBTI, Big 5, or custom
    motivational_style = Column(String)  # How user likes to be motivated
    communication_preference = Column(String)  # Formal, casual, encouraging, etc.
    
    # Activity patterns (learned from interactions)
    active_hours = Column(JSON, default={})  # When user is most active
    workout_schedule = Column(JSON, default={})  # Preferred workout times/types
    availability_patterns = Column(JSON, default={})  # Regular commitments
    
    # Embedding for semantic search of goals
    goal_embedding = Column(Vector(1536))
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_goal_review = Column(DateTime)
    
    # Relationships
    user = relationship("User", backref="goal_profile")
    
    # Indexes
    __table_args__ = (
        Index('idx_goal_user_focus', 'user_id', 'primary_focus'),
        Index('idx_goal_updated', 'updated_at'),
    )

class AgentTemplate(Base):
    """Community-shared agent templates"""
    __tablename__ = 'agent_templates'
    
    id = Column(String, primary_key=True, default=generate_uuid)
    created_by = Column(String, ForeignKey('users.id'), nullable=False)
    
    # Template info
    name = Column(String, nullable=False, index=True)
    description = Column(Text)
    category = Column(String, index=True)
    tags = Column(JSON, default=[])
    
    # Configuration
    config = Column(JSON, nullable=False)
    
    # Stats
    fork_count = Column(Integer, default=0)
    star_count = Column(Integer, default=0)
    avg_rating = Column(Float, default=0.0)
    
    # Moderation
    is_verified = Column(Boolean, default=False)
    is_featured = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Embedding for discovery
    embedding = Column(Vector(1536))