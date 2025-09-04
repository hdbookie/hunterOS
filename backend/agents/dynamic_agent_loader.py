"""
Dynamic Agent Loader
Creates agent instances from user configurations and goal-based activations
"""

from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain.tools import Tool
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
import json
import os
import importlib
from dotenv import load_dotenv

load_dotenv()

class DynamicAgent:
    """A dynamically created agent from user configuration"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.id = config.get("id")
        self.name = config.get("name")
        self.role = config.get("role")
        self.goal = config.get("goal")
        self.backstory = config.get("backstory", "")
        self.personality = config.get("personality", {})
        self.tools = []
        self.llm = None
        self.agent_executor = None
        
        # Initialize components
        self._setup_llm()
        self._setup_tools()
        self._setup_agent()
    
    def _setup_llm(self):
        """Initialize the language model with personality settings"""
        # Map personality settings to LLM parameters
        creativity = self.personality.get("creativity", 0.7)
        
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=creativity,  # Creativity maps to temperature
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    def _setup_tools(self):
        """Create tools based on configuration"""
        tool_capabilities = self.config.get("tools", [])
        
        for capability in tool_capabilities:
            tool = self._create_tool(capability)
            if tool:
                self.tools.append(tool)
    
    def _create_tool(self, capability: str) -> Optional[Tool]:
        """Create a specific tool based on capability type"""
        
        tool_map = {
            "web_search": self._create_web_search_tool,
            "calculation": self._create_calculation_tool,
            "data_analysis": self._create_data_analysis_tool,
            "memory_access": self._create_memory_tool,
            "api_calls": self._create_api_tool,
        }
        
        creator_func = tool_map.get(capability)
        if creator_func:
            return creator_func()
        return None
    
    def _create_web_search_tool(self) -> Tool:
        """Create web search tool"""
        def search(query: str) -> str:
            # TODO: Implement actual web search
            return f"Search results for: {query}\n1. Result one\n2. Result two\n3. Result three"
        
        return Tool(
            name="web_search",
            description="Search the web for information",
            func=search
        )
    
    def _create_calculation_tool(self) -> Tool:
        """Create calculation tool"""
        def calculate(expression: str) -> str:
            try:
                # Safe evaluation of mathematical expressions
                import ast
                import operator as op
                
                ops = {
                    ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul,
                    ast.Div: op.truediv, ast.Pow: op.pow, ast.USub: op.neg
                }
                
                def eval_expr(expr):
                    return eval(expr, {"__builtins__": {}}, {})
                
                result = eval_expr(expression)
                return f"Result: {result}"
            except Exception as e:
                return f"Error calculating: {str(e)}"
        
        return Tool(
            name="calculator",
            description="Perform mathematical calculations",
            func=calculate
        )
    
    def _create_data_analysis_tool(self) -> Tool:
        """Create data analysis tool"""
        def analyze(data: str) -> str:
            try:
                # Parse data as JSON
                parsed = json.loads(data)
                
                # Basic analysis
                if isinstance(parsed, list):
                    return f"Data contains {len(parsed)} items"
                elif isinstance(parsed, dict):
                    return f"Data has keys: {', '.join(parsed.keys())}"
                else:
                    return f"Data type: {type(parsed).__name__}"
            except:
                return "Could not analyze data format"
        
        return Tool(
            name="data_analyzer",
            description="Analyze data and provide insights",
            func=analyze
        )
    
    def _create_memory_tool(self) -> Tool:
        """Create memory access tool"""
        memories = []  # Simple in-memory storage for now
        
        def access_memory(action: str) -> str:
            parts = action.split(":", 1)
            if len(parts) != 2:
                return "Invalid memory action. Use 'store: content' or 'recall: query'"
            
            cmd, content = parts
            cmd = cmd.strip().lower()
            
            if cmd == "store":
                memories.append(content.strip())
                return f"Stored memory: {content.strip()}"
            elif cmd == "recall":
                query = content.strip().lower()
                relevant = [m for m in memories if query in m.lower()]
                if relevant:
                    return f"Found memories: {'; '.join(relevant)}"
                return "No relevant memories found"
            else:
                return "Unknown memory command"
        
        return Tool(
            name="memory",
            description="Store or recall memories. Use 'store: content' or 'recall: query'",
            func=access_memory
        )
    
    def _create_api_tool(self) -> Tool:
        """Create API calling tool"""
        def call_api(request: str) -> str:
            # Parse API request
            try:
                parts = request.split("|")
                if len(parts) < 2:
                    return "Invalid API format. Use: method|url|data"
                
                method = parts[0].upper()
                url = parts[1]
                data = parts[2] if len(parts) > 2 else None
                
                # TODO: Implement actual API calls with proper auth
                return f"API {method} to {url} would be called with data: {data}"
            except Exception as e:
                return f"API call error: {str(e)}"
        
        return Tool(
            name="api_caller",
            description="Make API calls. Format: method|url|data",
            func=call_api
        )
    
    def _setup_agent(self):
        """Create the agent executor with custom prompt"""
        
        # Build personality into the prompt
        personality_traits = []
        if self.personality.get("communication_style"):
            personality_traits.append(f"Communication style: {self.personality['communication_style']}")
        if self.personality.get("expertise_level"):
            personality_traits.append(f"Expertise level: {self.personality['expertise_level']}")
        if self.personality.get("verbosity"):
            personality_traits.append(f"Response detail: {self.personality['verbosity']}")
        
        personality_str = "\n".join(personality_traits) if personality_traits else "Professional and helpful"
        
        # Create custom prompt
        prompt_template = f"""You are {self.name}, a {self.role}.

Your goal: {self.goal}

Background: {self.backstory}

Personality:
{personality_str}

You have access to the following tools:
{{tools}}

Use the following format:
Thought: Consider what to do
Action: the action to take, should be one of [{{tool_names}}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {{input}}
{{agent_scratchpad}}"""
        
        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["input", "agent_scratchpad", "tools", "tool_names"]
        )
        
        # Create agent
        if self.tools:
            agent = create_react_agent(
                llm=self.llm,
                tools=self.tools,
                prompt=prompt
            )
            
            self.agent_executor = AgentExecutor(
                agent=agent,
                tools=self.tools,
                verbose=True,
                max_iterations=self.config.get("max_iterations", 5),
                handle_parsing_errors=True
            )
        else:
            # No tools, create a simple chain
            from langchain.chains import LLMChain
            self.agent_executor = LLMChain(
                llm=self.llm,
                prompt=PromptTemplate(
                    template=f"""You are {self.name}, a {self.role}.
                    
Your goal: {self.goal}

Background: {self.backstory}

{personality_str}

Question: {{input}}

Provide a helpful response based on your role and expertise.""",
                    input_variables=["input"]
                )
            )
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a task with this agent"""
        try:
            # Extract task description
            task_description = task.get("description") or task.get("task") or str(task)
            
            # Add context if provided
            if "context" in task:
                task_description = f"Context: {task['context']}\n\nTask: {task_description}"
            
            # Execute
            if self.agent_executor:
                result = self.agent_executor.invoke({"input": task_description})
                
                # Extract the actual result
                if isinstance(result, dict):
                    output = result.get("output") or result.get("text") or str(result)
                else:
                    output = str(result)
                
                return {
                    "success": True,
                    "result": output,
                    "agent": self.name,
                    "task": task_description
                }
            else:
                return {
                    "success": False,
                    "error": "Agent not properly initialized",
                    "agent": self.name
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "agent": self.name,
                "task": task
            }
    
    def add_tool(self, tool: Tool):
        """Add a new tool to the agent"""
        self.tools.append(tool)
        # Recreate agent with new tools
        self._setup_agent()
    
    def update_personality(self, personality: Dict[str, Any]):
        """Update agent personality"""
        self.personality.update(personality)
        # Recreate LLM and agent with new personality
        self._setup_llm()
        self._setup_agent()

class DynamicAgentLoader:
    """Loads and manages dynamic agents based on user goals and configurations"""
    
    def __init__(self, agent_registry=None):
        self.loaded_agents: Dict[str, DynamicAgent] = {}
        self.agent_registry = agent_registry
        self._specialized_agent_cache: Dict[str, Any] = {}
    
    async def load_agent(self, config: Dict[str, Any]) -> DynamicAgent:
        """Load an agent from configuration"""
        agent_id = config.get("id")
        
        # Check if already loaded
        if agent_id in self.loaded_agents:
            return self.loaded_agents[agent_id]
        
        # Create new agent
        agent = DynamicAgent(config)
        self.loaded_agents[agent_id] = agent
        
        return agent
    
    async def load_crew(self, crew_config: Dict[str, Any], agent_configs: List[Dict[str, Any]]) -> List[DynamicAgent]:
        """Load a crew of agents"""
        agents = []
        
        for agent_config in agent_configs:
            agent = await self.load_agent(agent_config)
            agents.append(agent)
        
        # TODO: Set up inter-agent communication based on crew config
        
        return agents
    
    def unload_agent(self, agent_id: str):
        """Unload an agent from memory"""
        if agent_id in self.loaded_agents:
            del self.loaded_agents[agent_id]
    
    def get_loaded_agents(self) -> List[str]:
        """Get list of currently loaded agent IDs"""
        return list(self.loaded_agents.keys())
    
    async def load_user_active_agents(self, user_id: str, database_client=None) -> Dict[str, Any]:
        """Load all active agents for a specific user based on their goals"""
        if not self.agent_registry and database_client:
            from agents.agent_registry import AgentRegistry
            self.agent_registry = AgentRegistry(database_client)
        
        if not self.agent_registry:
            return {}
        
        try:
            # Get user's active agent activations
            activations = await self.agent_registry.get_user_active_agents(user_id)
            active_agents = {}
            
            for activation in activations:
                agent_instance_id = activation.agent_instance_id
                
                # Get agent instance details
                agent_instance = await self._get_agent_instance(agent_instance_id)
                if not agent_instance:
                    continue
                
                # Load the specialized agent class
                specialized_agent = await self._load_specialized_agent(
                    agent_instance.agent_type,
                    database_client
                )
                
                if specialized_agent:
                    active_agents[agent_instance.agent_type] = {
                        'instance': specialized_agent,
                        'activation': activation,
                        'agent_info': agent_instance
                    }
            
            return active_agents
        
        except Exception as e:
            print(f"Error loading user active agents: {e}")
            return {}
    
    async def _get_agent_instance(self, agent_instance_id: str):
        """Get agent instance details from registry"""
        if not self.agent_registry:
            return None
        
        available_agents = await self.agent_registry.get_available_agents()
        for agent in available_agents:
            if agent.id == agent_instance_id:
                return agent
        return None
    
    async def _load_specialized_agent(self, agent_type: str, database_client):
        """Load a specialized agent class (FitnessCoach, ScheduleManager, etc.)"""
        if agent_type in self._specialized_agent_cache:
            return self._specialized_agent_cache[agent_type]
        
        try:
            # Agent type to class mapping
            agent_class_mapping = {
                'fitness_coach': 'agents.fitness_coach.FitnessCoachAgent',
                'wellness_coach': 'agents.wellness_coach.WellnessCoachAgent',
                'schedule_manager': 'agents.schedule_manager.ScheduleManagerAgent',
                'career_coach': 'agents.career_coach.CareerCoachAgent'
            }
            
            class_path = agent_class_mapping.get(agent_type)
            if not class_path:
                print(f"Unknown agent type: {agent_type}")
                return None
            
            # Import and instantiate the agent class
            module_path, class_name = class_path.rsplit('.', 1)
            module = importlib.import_module(module_path)
            agent_class = getattr(module, class_name)
            
            # Create agent instance with database connection
            agent_instance = agent_class(
                database_client=database_client,
                memory_manager=None  # Will be injected by orchestrator
            )
            
            # Cache the instance
            self._specialized_agent_cache[agent_type] = agent_instance
            return agent_instance
            
        except Exception as e:
            print(f"Error loading specialized agent {agent_type}: {e}")
            return None
    
    def clear_cache(self):
        """Clear the specialized agent cache"""
        self._specialized_agent_cache.clear()
    
    async def get_agent_for_task_type(self, task_type: str, user_active_agents: Dict[str, Any]):
        """Get the best agent for a specific task type based on user's active agents"""
        
        # Task type to agent type mapping
        task_to_agent_mapping = {
            'fitness': 'fitness_coach',
            'workout': 'fitness_coach', 
            'exercise': 'fitness_coach',
            'health': 'fitness_coach',
            'wellness': 'wellness_coach',
            'sleep': 'wellness_coach',
            'nutrition': 'wellness_coach',
            'schedule': 'schedule_manager',
            'productivity': 'schedule_manager',
            'time': 'schedule_manager',
            'career': 'career_coach',
            'work': 'career_coach',
            'professional': 'career_coach'
        }
        
        # Find matching agent type
        agent_type = task_to_agent_mapping.get(task_type.lower())
        if agent_type and agent_type in user_active_agents:
            return user_active_agents[agent_type]['instance']
        
        return None