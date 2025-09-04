"""
Agent Configuration Schema
Defines the structure for user-created custom agents
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime

class AgentTriggerType(str, Enum):
    """Types of triggers that can activate an agent"""
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    EVENT = "event"
    WEBHOOK = "webhook"
    CONDITION = "condition"
    CHAIN = "chain"  # Triggered by another agent

class DataSourceType(str, Enum):
    """Types of data sources agents can access"""
    API = "api"
    DATABASE = "database"
    FILE = "file"
    USER_INPUT = "user_input"
    WEBHOOK = "webhook"
    MEMORY = "memory"
    AGENT_OUTPUT = "agent_output"

class ToolCapability(str, Enum):
    """Built-in tool capabilities agents can have"""
    WEB_SEARCH = "web_search"
    CALCULATION = "calculation"
    CODE_EXECUTION = "code_execution"
    FILE_OPERATIONS = "file_operations"
    API_CALLS = "api_calls"
    DATA_ANALYSIS = "data_analysis"
    IMAGE_GENERATION = "image_generation"
    MEMORY_ACCESS = "memory_access"
    NOTIFICATION = "notification"
    CALENDAR = "calendar"
    EMAIL = "email"
    DATABASE_QUERY = "database_query"

class AgentPersonality(BaseModel):
    """Defines the agent's personality and behavior style"""
    communication_style: str = Field(
        default="professional",
        description="How the agent communicates (professional, casual, friendly, etc.)"
    )
    expertise_level: str = Field(
        default="expert",
        description="Level of expertise (beginner, intermediate, expert, guru)"
    )
    creativity: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="How creative vs deterministic (0=purely logical, 1=highly creative)"
    )
    verbosity: str = Field(
        default="balanced",
        description="How much detail to provide (concise, balanced, detailed)"
    )
    proactivity: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="How proactive vs reactive (0=only responds, 1=very proactive)"
    )

class DataSource(BaseModel):
    """Configuration for a data source an agent can access"""
    id: str = Field(description="Unique identifier for this data source")
    name: str = Field(description="Human-readable name")
    type: DataSourceType
    config: Dict[str, Any] = Field(
        default={},
        description="Configuration specific to the data source type"
    )
    refresh_interval: Optional[int] = Field(
        default=None,
        description="How often to refresh data in seconds (null for on-demand)"
    )
    permissions: List[str] = Field(
        default=["read"],
        description="What operations are allowed (read, write, delete)"
    )

class AgentTrigger(BaseModel):
    """Configuration for when an agent should activate"""
    type: AgentTriggerType
    config: Dict[str, Any] = Field(
        default={},
        description="Trigger-specific configuration"
    )
    enabled: bool = Field(default=True)
    
class AgentMemoryConfig(BaseModel):
    """Configuration for agent memory and learning"""
    enabled: bool = Field(default=True)
    max_memories: int = Field(
        default=1000,
        description="Maximum number of memories to store"
    )
    memory_decay_days: int = Field(
        default=90,
        description="Days before memories start to decay"
    )
    shared_with_agents: List[str] = Field(
        default=[],
        description="IDs of other agents that can access these memories"
    )
    learn_from_feedback: bool = Field(default=True)
    learning_rate: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="How quickly the agent adapts to feedback"
    )

class AgentConfig(BaseModel):
    """Complete configuration for a custom agent"""
    # Basic Information
    id: str = Field(description="Unique identifier for this agent")
    name: str = Field(description="Display name for the agent")
    description: str = Field(description="What this agent does")
    icon: Optional[str] = Field(default="🤖", description="Icon or emoji for the agent")
    category: str = Field(
        default="general",
        description="Category for organization (health, finance, productivity, etc.)"
    )
    
    # Agent Personality & Behavior
    role: str = Field(
        description="The agent's role/title (e.g., 'Financial Advisor', 'Fitness Coach')"
    )
    goal: str = Field(
        description="The agent's primary goal or mission"
    )
    backstory: str = Field(
        description="Background story that shapes the agent's perspective"
    )
    personality: AgentPersonality = Field(default_factory=AgentPersonality)
    
    # Capabilities
    tools: List[ToolCapability] = Field(
        default=[],
        description="Built-in tools this agent can use"
    )
    custom_tools: List[Dict[str, Any]] = Field(
        default=[],
        description="Custom tools/functions specific to this agent"
    )
    data_sources: List[DataSource] = Field(
        default=[],
        description="Data sources this agent can access"
    )
    
    # Automation & Triggers
    triggers: List[AgentTrigger] = Field(
        default=[],
        description="When this agent should automatically activate"
    )
    can_delegate: bool = Field(
        default=False,
        description="Whether this agent can delegate tasks to other agents"
    )
    delegatable_to: List[str] = Field(
        default=[],
        description="IDs of agents this one can delegate to"
    )
    
    # Memory & Learning
    memory_config: AgentMemoryConfig = Field(default_factory=AgentMemoryConfig)
    
    # Constraints & Limits
    max_iterations: int = Field(
        default=5,
        description="Maximum iterations for complex tasks"
    )
    timeout_seconds: int = Field(
        default=300,
        description="Maximum execution time"
    )
    rate_limit: Optional[Dict[str, int]] = Field(
        default=None,
        description="Rate limiting (e.g., {'per_hour': 100})"
    )
    
    # User Preferences
    enabled: bool = Field(default=True)
    priority: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Priority when multiple agents could handle a task"
    )
    require_approval: bool = Field(
        default=False,
        description="Whether actions require user approval"
    )
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    version: str = Field(default="1.0.0")
    created_by: str = Field(description="User ID who created this agent")
    is_public: bool = Field(
        default=False,
        description="Whether this agent config can be shared"
    )
    tags: List[str] = Field(default=[], description="Tags for searching/filtering")

class CrewConfig(BaseModel):
    """Configuration for a crew of agents working together"""
    id: str = Field(description="Unique identifier for this crew")
    name: str = Field(description="Display name for the crew")
    description: str = Field(description="What this crew accomplishes")
    
    # Agents in the crew
    agents: List[str] = Field(
        description="IDs of agents in this crew"
    )
    
    # Workflow configuration
    process_type: str = Field(
        default="sequential",
        description="How agents work (sequential, parallel, hierarchical)"
    )
    manager_agent: Optional[str] = Field(
        default=None,
        description="ID of the manager agent (for hierarchical process)"
    )
    
    # Task flow
    task_flow: List[Dict[str, Any]] = Field(
        default=[],
        description="Defines how tasks flow between agents"
    )
    
    # Triggers and automation
    triggers: List[AgentTrigger] = Field(default=[])
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: str = Field(description="User ID who created this crew")
    enabled: bool = Field(default=True)

# Example agent configurations
EXAMPLE_CONFIGS = {
    "investment_advisor": {
        "id": "inv-advisor-001",
        "name": "Warren",
        "description": "Personal investment advisor for portfolio management",
        "role": "Senior Investment Advisor",
        "goal": "Maximize long-term wealth while managing risk appropriately",
        "backstory": "20 years experience managing portfolios for high-net-worth individuals. Believes in value investing and diversification.",
        "personality": {
            "communication_style": "professional",
            "expertise_level": "expert",
            "creativity": 0.3,
            "verbosity": "detailed",
            "proactivity": 0.8
        },
        "tools": ["web_search", "calculation", "data_analysis", "api_calls"],
        "data_sources": [
            {
                "id": "yahoo-finance",
                "name": "Yahoo Finance API",
                "type": "api",
                "config": {
                    "endpoint": "https://api.yahoofinance.com",
                    "symbols": ["AAPL", "GOOGL", "MSFT"]
                },
                "refresh_interval": 300,
                "permissions": ["read"]
            }
        ],
        "triggers": [
            {
                "type": "scheduled",
                "config": {
                    "cron": "0 9 * * MON",
                    "message": "Weekly portfolio review"
                }
            },
            {
                "type": "condition",
                "config": {
                    "condition": "portfolio_loss > 5%",
                    "message": "Portfolio alert"
                }
            }
        ]
    },
    "recipe_creator": {
        "id": "recipe-chef-001",
        "name": "Chef Julia",
        "description": "Creates personalized recipes based on ingredients and dietary preferences",
        "role": "Master Chef and Nutritionist",
        "goal": "Create delicious, healthy recipes tailored to your preferences and available ingredients",
        "backstory": "Trained at Le Cordon Bleu with a passion for making gourmet cooking accessible. Specializes in fusion cuisine and dietary adaptations.",
        "personality": {
            "communication_style": "friendly",
            "expertise_level": "expert",
            "creativity": 0.9,
            "verbosity": "balanced",
            "proactivity": 0.6
        },
        "tools": ["web_search", "image_generation", "database_query"],
        "data_sources": [
            {
                "id": "pantry-inventory",
                "name": "My Pantry",
                "type": "database",
                "config": {
                    "table": "pantry_items"
                },
                "permissions": ["read", "write"]
            },
            {
                "id": "dietary-prefs",
                "name": "Dietary Preferences",
                "type": "user_input",
                "config": {
                    "fields": ["allergies", "diet_type", "cuisine_preferences"]
                }
            }
        ]
    }
}