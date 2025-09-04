"""
Life Coordinator Agent
Master orchestrator that balances all aspects of life and coordinates other agents
Enhanced with hybrid query classification, dynamic agent integration, and calendar awareness
"""

from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
import os
import re
import asyncio
from dotenv import load_dotenv

load_dotenv()

# Import active agent storage for dynamic integration
# Import real agent instances for delegation
from agents.fitness_coach import FitnessCoachAgent
from agents.career_coach import CareerCoachAgent
from agents.schedule_manager import ScheduleManagerAgent
try:
    from api.unified_agents_router import dev_activations_storage
except ImportError:
    dev_activations_storage = []

# Import database connection for calendar access
from database.connection import DatabaseConnection

class LifeCoordinatorAgent:
    """
    Life Coordinator Agent - The COO of your personal life
    Orchestrates and prioritizes all life aspects for optimal balance
    """
    
    def __init__(self, database_client=None, memory_manager=None, user_id=None):
        # Store as private attributes to avoid Pydantic validation
        self._db = database_client
        self._memory = memory_manager
        self._user_id = user_id
        self._sub_agents = {}  # Store sub-agents for delegation
        
        # Initialize with dynamic agent discovery
        self._system_context = self._get_dynamic_system_context()
        
        # Initialize LLM with higher reasoning capability
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,  # Lower temperature for more consistent responses
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Initialize conversational LLM for direct responses
        self.conversational_llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.7,  # Higher temperature for natural conversation
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Define coordinator tools
        self.tools = [
            self.create_priority_calculator_tool(),
            self.create_context_analyzer_tool(),
            self.create_conflict_resolver_tool(),
            self.create_goal_tracker_tool(),
            self.create_energy_optimizer_tool(),
            self.create_system_status_tool(),
            self.create_request_analyzer_tool(),
            self.create_pattern_suggestions_tool(),
            self.create_calendar_context_tool(),
            self.create_schedule_optimization_tool(),
            self.create_calendar_event_tool(),
            self.create_schedule_coordination_tool()
        ]
        
        # Initialize real agent instances for activated agents  
        self._initialize_real_agents()
        
        # Setup conversation agent for natural language interaction
        self.conversation_agent = self._setup_conversation_agent()
    
    def _get_dynamic_system_context(self) -> Dict[str, Any]:
        """Get current system context with dynamic agent discovery"""
        try:
            activated_agents = []
            available_delegation_tools = []
            
            # Get activated agents for this user from storage
            if self._user_id:
                # Re-import to get fresh activations
                try:
                    from api.unified_agents_router import dev_activations_storage
                    user_activations = [
                        activation for activation in dev_activations_storage
                        if activation.get('user_id') == self._user_id and activation.get('is_active', False)
                    ]
                    print(f"🔍 Life Coordinator: Found {len(user_activations)} activations for user {self._user_id}")
                    print(f"🔍 Raw storage contents: {[a.get('agent_id', 'no-id') + ' for ' + a.get('user_id', 'no-user') for a in dev_activations_storage]}")
                    
                    for activation in user_activations:
                        agent_id = activation['agent_id']
                        agent_data = {
                            "agent_id": agent_id,
                            "name": activation.get('agent_name', agent_id),
                            "activated_at": activation.get('activated_at'),
                            "priority": activation.get('priority', 5)
                        }
                        activated_agents.append(agent_data)  # Store agent data objects
                        available_delegation_tools.append(agent_id)
                        print(f"   ✓ {activation['agent_name']} ({agent_id}) - activated at {activation['activated_at']}")
                        
                except ImportError as ie:
                    print(f"⚠️ Life Coordinator: Could not import dev_activations_storage: {ie}")
                except Exception as storage_error:
                    print(f"⚠️ Life Coordinator: Error accessing dev_activations_storage: {storage_error}")
            
            print(f"🎯 Life Coordinator: Returning context with {len(activated_agents)} activated agents: {[a['agent_id'] for a in activated_agents]}")
            
            return {
                "available_agents": ["fitness_coach", "crossfit_coach", "career_coach", "schedule_manager"],
                "activated_agents": activated_agents,
                "delegation_tools": available_delegation_tools,
                "user_goals": [],
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"❌ Error getting dynamic system context: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to static context
            return {
                "available_agents": ["fitness_coach", "crossfit_coach", "career_coach", "schedule_manager"],
                "activated_agents": [],
                "delegation_tools": [],
                "user_goals": [],
                "last_updated": datetime.now().isoformat()
            }
    
    def classify_query_type(self, user_message: str) -> Dict[str, Any]:
        """Classify user query to determine processing approach"""
        user_lower = user_message.lower().strip()
        
        # Direct response patterns - simple questions that don't need tools
        direct_response_patterns = [
            # Greetings and simple interactions
            r'\b(hi|hello|hey|good morning|good afternoon|good evening)\b',
            r'\b(how are you|what\'s up|how\'s it going)\b',
            r'^(thanks|thank you|ok|okay|yes|no|sure)$',
            
            # Simple status queries
            r'\b(is .+ working|agent working|system working)\b',
            r'^(status|what can you do|help me|what do you know)$',
            r'\b(how many|tell me about|what is)\b',
            
            # Simple confirmations
            r'^(that\'s right|correct|exactly|perfect)$'
        ]
        
        # Tool-required patterns - need coordination tools
        tool_required_patterns = [
            r'\b(priority|prioritize|organize|plan my day|schedule)\b',
            r'\b(conflict|resolve|competing|balance)\b',
            r'\b(goal|track|progress|achieve)\b',
            r'\b(energy|optimize|when should|best time)\b',
            r'\b(analyze|context|situation|current)\b',
            r'\b(calendar|free time|busy|available|meetings)\b',
            r'\b(plan.*(today|tomorrow|week)|schedule.*(time|event))\b'
        ]
        
        # Delegation patterns - need to hand off to specialists
        delegation_patterns = [
            r'\b(workout|exercise|fitness|training|gym|muscle)\b',
            r'\b(crossfit|wod|metcon|box|rx|olympic)\b', 
            r'\b(career|job|work|interview|resume|linkedin)\b',
            r'\b(schedule|calendar|appointment|meeting|time)\b'
        ]
        
        # Check patterns with error handling
        try:
            for pattern in direct_response_patterns:
                try:
                    if re.search(pattern, user_lower):
                        return {
                            "type": "direct_response",
                            "confidence": 0.9,
                            "reasoning": "Simple query that can be answered directly"
                        }
                except re.error as e:
                    print(f"Regex error in direct_response pattern '{pattern}': {e}")
                    continue
            
            for pattern in delegation_patterns:
                try:
                    if re.search(pattern, user_lower):
                        return {
                            "type": "delegation_needed",
                            "confidence": 0.8,
                            "reasoning": "Query requires specialist agent expertise"
                        }
                except re.error as e:
                    print(f"Regex error in delegation pattern '{pattern}': {e}")
                    continue
            
            for pattern in tool_required_patterns:
                try:
                    if re.search(pattern, user_lower):
                        return {
                            "type": "tool_required",
                            "confidence": 0.7,
                            "reasoning": "Query requires coordination tools"
                        }
                except re.error as e:
                    print(f"Regex error in tool_required pattern '{pattern}': {e}")
                    continue
                    
        except Exception as e:
            print(f"General error in pattern matching: {e}")
        
        # Default to tool required for complex queries
        if len(user_message.split()) > 10:
            return {
                "type": "tool_required",
                "confidence": 0.6,
                "reasoning": "Complex query likely needs tools"
            }
        
        # Simple default
        return {
            "type": "direct_response",
            "confidence": 0.5,
            "reasoning": "Default to conversational response"
        }
    
    def _initialize_real_agents(self):
        """Initialize real agent instances based on activated agents"""
        # Agent class mapping
        agent_classes = {
            "fitness-coach": FitnessCoachAgent,
            "career-coach": CareerCoachAgent,
            "schedule-manager": ScheduleManagerAgent
        }
        
        # Check for activated agents and initialize real instances
        try:
            for agent_info in self._system_context.get("activated_agents", []):
                agent_id = agent_info.get("agent_id") or agent_info.get("name", "").lower().replace(" ", "-")
                
                if agent_id in agent_classes:
                    print(f"🤖 Life Coordinator: Initializing real {agent_id} agent")
                    try:
                        # Initialize the real agent instance
                        agent_instance = agent_classes[agent_id](
                            database_client=self._db,
                            memory_manager=self._memory
                        )
                        
                        # Store the real agent instance
                        self._sub_agents[agent_id] = agent_instance
                        print(f"✅ Life Coordinator: Successfully initialized {agent_id}")
                        
                    except Exception as e:
                        print(f"❌ Failed to initialize {agent_id}: {e}")
                else:
                    print(f"⚠️ No real agent class found for: {agent_id}")
                    
        except Exception as e:
            print(f"Error initializing real agents: {e}")
    
    def _setup_conversation_agent(self):
        """Setup the conversation agent executor"""
        
        # Get dynamic delegation tools
        delegation_tools = self._get_dynamic_delegation_tools()
        
        # Create conversation prompt template with enhanced formatting and examples
        conversation_prompt = PromptTemplate.from_template("""You are a Personal Life Chief Operating Officer - an intelligent life coordinator that helps users manage all aspects of their life.

CURRENT SYSTEM STATUS:
- Activated Agents: {activated_agents_info}
- Available Tools: {available_tools_info}

USER REQUEST: {user_message}

CONTEXT: {conversation_context}

RESPONSE STRATEGY:
1. DIRECT ANSWERS: For simple questions, greetings, or status checks - respond directly without using tools
2. SMART SUGGESTIONS: For vague requests or new interactions - use pattern_suggestions tool to recommend relevant agents
3. COORDINATION TOOLS: For planning, prioritizing, goal tracking, or analysis - use built-in tools
4. AGENT DELEGATION: For specialist expertise (fitness, career, etc.) - delegate to activated agents

PROACTIVE ASSISTANCE:
- If user request is general or unclear, use pattern_suggestions to offer intelligent agent recommendations
- Consider time of day, calendar context, and user patterns when suggesting agents
- Use pattern_suggestions when user seems unsure about what they need help with

DELEGATION ROUTING:
- Fitness/Workout/Exercise → fitness-coach (if activated)
- CrossFit/WOD/Olympic lifts → crossfit-coach (if activated)  
- Career/Job/Professional → career-coach (if activated)
- Schedule/Calendar/Time Management → Use schedule_coordinator for advanced scheduling, or schedule_optimization for quick optimization
- Calendar Events → Use calendar_event_creator to create new events
- General/Unclear requests → Use pattern_suggestions to offer intelligent recommendations

CRITICAL FORMATTING REQUIREMENTS:
You MUST follow this exact format for ALL responses:

1. Start with: "Thought: [your reasoning about what to do]"
2. Then either:
   - If using a tool: "Action: tool_name" followed by "Action Input: {{key: value}}"
   - If no tool needed: Skip to "Final Answer: [your response]"

EXAMPLES:

Example 1 - Direct Answer:
Thought: User is greeting me, this is a simple conversational response that doesn't need tools.
Final Answer: Hello! I'm here to help coordinate your life and work with your activated agents. How can I assist you today?

Example 2 - Using Tool:
Thought: User wants to prioritize their tasks, I should use the priority calculator tool.
Action: priority_calculator
Action Input: {{"tasks": ["finish report", "gym workout", "grocery shopping"], "context": "work deadline tomorrow"}}

Example 3 - Agent Delegation:
Thought: User is asking about workout routines, I should delegate to the fitness-coach agent since it's activated.
Action: fitness-coach_delegate
Action Input: {{"query": "create a strength training routine for beginners"}}

Example 4 - Pattern Suggestions:
Thought: User's request is vague and they seem unsure what they need help with. I should use pattern suggestions to offer intelligent recommendations.
Action: pattern_suggestions
Action Input: {{"context": "user asking for general help and productivity tips"}}

Example 5 - Schedule Coordination:
Thought: User is asking about schedule management and time blocking. I should use the schedule coordinator to provide advanced scheduling assistance.
Action: schedule_coordinator
Action Input: {{"request": "I need help organizing my calendar and setting up time blocks for deep work"}}

NEVER deviate from this format. Always include "Thought:" first, then either Action/Action Input or Final Answer.

Available tools: {tools}
Tool names: {tool_names}

{agent_scratchpad}""")
        
        # Combine all tools
        all_tools = self.tools + delegation_tools
        
        # Create agent
        self.conversation_agent = create_react_agent(
            llm=self.llm,
            tools=all_tools,
            prompt=conversation_prompt
        )
        
        # Create executor with enhanced error handling
        self.agent_executor = AgentExecutor(
            agent=self.conversation_agent,
            tools=all_tools,
            verbose=False,  # Reduce noise in logs
            max_iterations=5,  # Reduced for efficiency and fewer parsing chances
            handle_parsing_errors="Check your output and make sure it conforms to the format. Use 'Thought:' to start reasoning, then 'Action:' and 'Action Input:' for tools, or 'Final Answer:' for direct responses.",
            return_intermediate_steps=True,
            early_stopping_method="generate",  # Stop early when possible
            max_execution_time=30  # 30 second timeout for safety
        )
        
    def _get_dynamic_delegation_tools(self) -> List[Tool]:
        """Get delegation tools based on currently activated agents"""
        delegation_tools = []
        
        try:
            # Refresh system context to get latest activations
            self._system_context = self._get_dynamic_system_context()
            
            # Create delegation tools for each activated agent
            for agent_info in self._system_context.get("activated_agents", []):
                agent_id = agent_info["agent_id"]
                agent_name = agent_info["name"]
                
                # Check if we have a real agent instance for this agent
                if agent_id in self._sub_agents:
                    # Use real agent instance
                    agent_instance = self._sub_agents[agent_id]
                    
                    # Create real delegation function
                    def create_real_delegation_function(agent_id, agent_instance):
                        def delegate_to_real_agent(query: str) -> str:
                            import asyncio
                            try:
                                # Create a simple sync wrapper for the async agent
                                loop = asyncio.new_event_loop()
                                asyncio.set_event_loop(loop)
                                result = loop.run_until_complete(
                                    self._delegate_to_agent(agent_instance, query)
                                )
                                return f"✅ {agent_id} completed: {result}"
                            except Exception as e:
                                return f"❌ {agent_id} error: {str(e)[:100]}"
                            finally:
                                loop.close()
                        return delegate_to_real_agent
                    
                    delegation_function = create_real_delegation_function(agent_id, agent_instance)
                    
                else:
                    # Fallback to dummy function if no real agent
                    def create_delegation_function(agent_id, agent_name):
                        def delegate_to_agent(query: str) -> str:
                            return f"[DELEGATED] {agent_name}: {query} (Note: Real agent not available)"
                        return delegate_to_agent
                    
                    delegation_function = create_delegation_function(agent_id, agent_name)
                
                # Create delegation tool with enhanced descriptions
                delegation_descriptions = {
                    "fitness-coach": f"Delegate fitness, workout, exercise, and training tasks to the {agent_name} specialist. Use when user asks about workouts, exercises, fitness plans, or physical training.",
                    "career-coach": f"Delegate career development, professional growth, resume, interview, and job-related tasks to the {agent_name} specialist.",
                    "schedule-manager": f"Delegate scheduling, calendar management, time optimization, and productivity tasks to the {agent_name} specialist."
                }
                
                description = delegation_descriptions.get(agent_id, f"Delegate tasks to {agent_name} specialist. Use when user asks about {agent_id.replace('-', ' ')} related topics.")
                
                delegation_tool = Tool(
                    name=f"{agent_id}_delegate",
                    description=description,
                    func=delegation_function
                )
                
                delegation_tools.append(delegation_tool)
                
        except Exception as e:
            print(f"Error creating delegation tools: {e}")
        
        return delegation_tools
    
    def add_delegation_tool(self, agent_name: str, agent_instance):
        """Add a sub-agent for delegation"""
        self._sub_agents[agent_name] = agent_instance
        
        # Create delegation tool with proper closure and enhanced descriptions
        def create_delegate_func(agent):
            def delegate_wrapper(task_description: str) -> str:
                # Since Tool doesn't support async, we'll use sync wrapper
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # If we're in an async context, create a task
                        future = asyncio.ensure_future(self._delegate_to_agent(agent, task_description))
                        return "Task delegated - processing..."
                    else:
                        return asyncio.run(self._delegate_to_agent(agent, task_description))
                except Exception as e:
                    return f"Delegation error: {str(e)}"
            return delegate_wrapper
        
        # Enhanced descriptions based on agent type
        agent_descriptions = {
            "fitness_coach": "Delegate fitness, workout, and exercise-related tasks to the Fitness Coach specialist.",
            "crossfit_coach": "Delegate CrossFit, high-intensity training, and Olympic lifting tasks to the CrossFit Coach specialist.", 
            "career_coach": "Delegate career development, professional growth, resume, and interview tasks to the Career Coach specialist.",
            "schedule_manager": "Delegate scheduling, calendar management, and time optimization tasks to the Schedule Manager specialist."
        }
        
        description = agent_descriptions.get(agent_name, f"Delegate tasks to the {agent_name} specialist. Use this when user asks about {agent_name.replace('_', ' ')} related topics.")
        
        delegation_tool = Tool(
            name=f"{agent_name}_delegate",
            description=description,
            func=create_delegate_func(agent_instance)
        )
        
        # Add to tools list
        self.tools.append(delegation_tool)
        
        # Update system context
        if agent_name not in self._system_context["activated_agents"]:
            self._system_context["activated_agents"].append(agent_name)
        
        print(f"🤖 Life Coordinator: Added {agent_name} delegation capability")
        
        # Refresh conversation agent
        self._setup_conversation_agent()
    
    def _get_delegation_tools(self) -> List[Tool]:
        """Get all delegation tools"""
        delegation_tools = []
        
        for agent_name, agent_instance in self._sub_agents.items():
            # Create delegation tool with proper closure
            def create_delegate_func(agent):
                def delegate_wrapper(task_description: str) -> str:
                    import asyncio
                    try:
                        loop = asyncio.get_event_loop()
                        if loop.is_running():
                            future = asyncio.ensure_future(self._delegate_to_agent(agent, task_description))
                            return "Task delegated - processing..."
                        else:
                            return asyncio.run(self._delegate_to_agent(agent, task_description))
                    except Exception as e:
                        return f"Delegation error: {str(e)}"
                return delegate_wrapper
            
            delegation_tool = Tool(
                name=f"{agent_name}_delegate",
                description=f"Delegate tasks to the {agent_name} specialist. Use this when user asks about {agent_name.replace('_', ' ')} related topics.",
                func=create_delegate_func(agent_instance)
            )
            delegation_tools.append(delegation_tool)
        
        return delegation_tools
    
    async def _delegate_to_agent(self, agent, task_description: str) -> str:
        """Delegate a task to a specific agent"""
        try:
            # Convert task to proper format
            if isinstance(task_description, str):
                task = {"description": task_description, "user_request": task_description}
            else:
                task = task_description
            
            # Execute the agent
            result = await agent.execute(task)
            
            # Store delegation in memory
            if self._memory:
                await self._memory.add_memory(
                    agent="life_coordinator",
                    content=f"Delegated to {agent.__class__.__name__}: {task_description}. Result: {str(result)[:200]}",
                    importance=0.6,
                    metadata={"type": "delegation", "delegated_agent": agent.__class__.__name__}
                )
            
            return json.dumps(result) if isinstance(result, dict) else str(result)
            
        except Exception as e:
            return f"Error delegating to agent: {str(e)}"
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a conversation task using hybrid processing approach"""
        try:
            user_message = task.get("user_message", "")
            conversation_context = task.get("conversation_context", "")
            user_id = task.get("user_id", self._user_id)
            
            # Always refresh system context to pick up latest activations
            old_user_id = self._user_id
            if user_id and user_id != self._user_id:
                self._user_id = user_id
            
            # Refresh system context (either for new user or to pick up fresh activations)
            self._system_context = self._get_dynamic_system_context()
            
            # Re-initialize agents if user changed
            if old_user_id != self._user_id:
                self._initialize_real_agents()
            
            # Classify the query type
            query_classification = self.classify_query_type(user_message)
            query_type = query_classification["type"]
            
            print(f"🧠 Life Coordinator: Query classified as '{query_type}' (confidence: {query_classification['confidence']})")
            
            # Handle based on classification
            if query_type == "direct_response":
                return await self._handle_direct_response(user_message, conversation_context, user_id)
            elif query_type == "delegation_needed":
                return await self._handle_delegation_request(user_message, conversation_context, user_id)
            else:  # tool_required or fallback
                return await self._handle_with_tools(user_message, conversation_context, user_id)
                
        except Exception as e:
            print(f"Error in Life Coordinator execute: {e}")
            return {
                "output": f"I encountered an error while processing your request. Please try rephrasing your question.",
                "error": str(e),
                "success": False,
                "processing_mode": "error_fallback"
            }
    
    async def _handle_direct_response(self, user_message: str, context: str, user_id: str) -> Dict[str, Any]:
        """Handle simple queries with direct conversational responses"""
        try:
            # Get current system info
            system_info = self._format_system_info_for_conversation()
            
            # Create prompt for direct conversation
            conversation_prompt = f"""You are a Personal Life Chief Operating Officer - an intelligent and helpful assistant.

Current System Status:
{system_info}

Context: {context}
User: {user_message}

Respond naturally and helpfully. Keep it conversational but informative. If asked about system status, agents, or capabilities, use the system information above."""
            
            # Get response from conversational LLM
            response = await self.conversational_llm.ainvoke([{"role": "user", "content": conversation_prompt}])
            output = response.content
            
            # Store in memory
            if self._memory and user_id:
                await self._memory.add_memory(
                    agent="life_coordinator",
                    content=f"Direct conversation: {user_message} → {output}",
                    importance=0.6,
                    metadata={"type": "direct_conversation", "user_id": user_id}
                )
            
            return {
                "output": output,
                "tools_used": [],
                "processing_mode": "direct_response",
                "success": True
            }
            
        except Exception as e:
            return {
                "output": "I'm here to help! Could you please rephrase your question?",
                "error": str(e),
                "success": False,
                "processing_mode": "direct_response_fallback"
            }
    
    async def _handle_delegation_request(self, user_message: str, context: str, user_id: str) -> Dict[str, Any]:
        """Handle requests that should be delegated to specialist agents"""
        try:
            activated_agents = self._system_context.get("activated_agents", [])
            
            if not activated_agents:
                return {
                    "output": "I can help with that, but I notice you don't have any specialist agents activated. You can discover and activate agents from the Agents tab to get specialized expertise for fitness, career, and other areas.",
                    "tools_used": [],
                    "processing_mode": "delegation_no_agents",
                    "success": True
                }
            
            # For now, return delegation info - this will be enhanced with real delegation
            agent_list = ", ".join([agent["name"] for agent in activated_agents])
            
            return {
                "output": f"I can help route this to your activated specialists: {agent_list}. Let me coordinate the best approach for your request: '{user_message}'",
                "tools_used": ["delegation_router"],
                "processing_mode": "delegation_ready",
                "success": True,
                "available_specialists": activated_agents
            }
            
        except Exception as e:
            return await self._handle_with_tools(user_message, context, user_id)  # Fallback to tools
    
    async def _handle_with_tools(self, user_message: str, context: str, user_id: str) -> Dict[str, Any]:
        """Handle complex queries that require coordination tools"""
        try:
            # Refresh tools and system context
            self._system_context = self._get_dynamic_system_context()
            
            # Prepare agent input with enhanced context
            system_info = self._format_system_info_for_agent()
            
            agent_input = {
                "user_message": user_message,
                "conversation_context": context,
                "activated_agents_info": system_info["activated_agents"],
                "available_tools_info": system_info["available_tools"]
            }
            
            # Execute with timeout and enhanced error handling
            try:
                result = self.agent_executor.invoke(agent_input)
                output = result.get("output", "I processed your request but didn't get a clear result.")
                
                # Extract tool usage
                intermediate_steps = result.get("intermediate_steps", [])
                tools_used = []
                agent_actions = []
                
                for step in intermediate_steps:
                    if len(step) >= 2:
                        action, observation = step[0], step[1]
                        if hasattr(action, 'tool'):
                            tools_used.append(action.tool)
                            agent_actions.append({
                                "tool": action.tool,
                                "input": str(action.tool_input)[:100],
                                "output": str(observation)[:150]
                            })
                
                # Store in memory
                if self._memory and user_id:
                    await self._memory.add_memory(
                        agent="life_coordinator",
                        content=f"Tool-based response: {user_message} → {output[:200]}",
                        importance=0.7,
                        metadata={"type": "tool_response", "tools_used": tools_used, "user_id": user_id}
                    )
                
                return {
                    "output": output,
                    "tools_used": tools_used,
                    "agent_actions": agent_actions,
                    "processing_mode": "tools_used",
                    "success": True
                }
                
            except Exception as tool_error:
                error_msg = str(tool_error).lower()
                print(f"Tool execution failed: {tool_error}")
                
                # Check if it's a parsing error and provide specific fallback
                if any(phrase in error_msg for phrase in ["could not parse", "invalid format", "missing 'action'", "missing 'thought'"]):
                    print("Detected parsing error - falling back to direct response mode")
                    fallback_response = await self._handle_direct_response(user_message, context, user_id)
                    fallback_response["processing_note"] = "Switched to direct response due to parsing error"
                    return fallback_response
                else:
                    # For other errors, still fallback but note the issue
                    fallback_response = await self._handle_direct_response(user_message, context, user_id)
                    fallback_response["processing_note"] = f"Tool error occurred: {str(tool_error)[:100]}"
                    return fallback_response
                
        except Exception as e:
            return {
                "output": "I'm having trouble processing that request right now. Could you try asking in a different way?",
                "error": str(e),
                "success": False,
                "processing_mode": "tools_fallback"
            }
    
    def _format_system_info_for_conversation(self) -> str:
        """Format system information for conversational responses"""
        activated_agents = self._system_context.get("activated_agents", [])
        
        if not activated_agents:
            return "No specialist agents are currently activated. I have built-in coordination capabilities for planning, priorities, goals, and general life management."
        
        agent_names = [agent["name"] for agent in activated_agents]
        return f"Active specialists: {', '.join(agent_names)}. Plus built-in coordination tools for planning and life management."
    
    def _format_system_info_for_agent(self) -> Dict[str, str]:
        """Format system information for ReAct agent context"""
        activated_agents = self._system_context.get("activated_agents", [])
        
        if not activated_agents:
            activated_info = "No specialist agents currently activated"
        else:
            # Handle both string IDs and dict objects
            agent_names = []
            for agent in activated_agents:
                if isinstance(agent, str):
                    agent_names.append(agent.replace('_', ' ').title())
                elif isinstance(agent, dict):
                    agent_names.append(agent.get('name', agent.get('agent_id', 'Unknown')))
                else:
                    agent_names.append(str(agent))
            activated_info = ", ".join(agent_names)
        
        tools_info = "Priority Calculator, Context Analyzer, Goal Tracker, Energy Optimizer, Conflict Resolver"
        
        return {
            "activated_agents": activated_info,
            "available_tools": tools_info
        }
    
    def create_priority_calculator_tool(self) -> Tool:
        """Tool for calculating and ranking priorities"""
        return Tool(
            name="priority_calculator",
            description="Calculate priority scores for tasks and activities based on urgency, importance, and impact",
            func=self.calculate_priorities
        )
    
    def create_context_analyzer_tool(self) -> Tool:
        """Tool for analyzing current life context"""
        return Tool(
            name="context_analyzer",
            description="Analyze current life context including commitments, energy, and constraints",
            func=self.analyze_context
        )
    
    def create_conflict_resolver_tool(self) -> Tool:
        """Tool for resolving scheduling and priority conflicts"""
        return Tool(
            name="conflict_resolver",
            description="Resolve conflicts between competing priorities and time constraints",
            func=self.resolve_conflicts
        )
    
    def create_goal_tracker_tool(self) -> Tool:
        """Tool for tracking progress toward goals"""
        return Tool(
            name="goal_tracker",
            description="Track progress toward short and long-term goals",
            func=self.track_goals
        )
    
    def create_energy_optimizer_tool(self) -> Tool:
        """Tool for optimizing activities based on energy patterns"""
        return Tool(
            name="energy_optimizer",
            description="Optimize task scheduling based on energy levels and patterns",
            func=self.optimize_energy
        )
    
    def create_system_status_tool(self) -> Tool:
        """Tool for checking system status and available capabilities"""
        return Tool(
            name="system_status",
            description="Check current system status including activated agents and available capabilities",
            func=self.get_system_status
        )
    
    def create_request_analyzer_tool(self) -> Tool:
        """Create intelligent request analyzer for smart delegation routing"""
        return Tool(
            name="request_analyzer", 
            description="Analyze user requests to determine optimal delegation strategy, categorize intent, and identify required expertise. Use this before delegating to understand the best approach.",
            func=self.analyze_user_request
        )
    
    async def analyze_user_request(self, request_text: str) -> str:
        """Analyze user request to determine optimal delegation strategy"""
        try:
            # Define expertise areas and keywords
            expertise_mapping = {
                "fitness_coach": {
                    "primary_keywords": ["workout", "exercise", "fitness", "training", "gym", "strength", "cardio", "muscle", "weight loss", "diet", "nutrition"],
                    "secondary_keywords": ["health", "body", "physical", "calories", "protein", "recovery", "flexibility"]
                },
                "crossfit_coach": {
                    "primary_keywords": ["crossfit", "wod", "metcon", "amrap", "emom", "tabata", "box", "rx", "scaled"],
                    "secondary_keywords": ["olympic lifts", "kettlebell", "pull-up", "burpee", "deadlift", "squat", "clean", "jerk", "snatch"]
                },
                "career_coach": {
                    "primary_keywords": ["career", "job", "work", "interview", "resume", "linkedin", "salary", "promotion", "professional"],
                    "secondary_keywords": ["skills", "networking", "leadership", "management", "development", "goals", "opportunity"]
                },
                "schedule_manager": {
                    "primary_keywords": ["schedule", "calendar", "appointment", "time", "meeting", "deadline", "plan", "organize"],
                    "secondary_keywords": ["priority", "productivity", "efficiency", "timeline", "availability", "booking"]
                }
            }
            
            request_lower = request_text.lower()
            analysis_results = {}
            
            # Analyze each expertise area
            for agent_type, keywords in expertise_mapping.items():
                primary_matches = sum(1 for keyword in keywords["primary_keywords"] if keyword in request_lower)
                secondary_matches = sum(1 for keyword in keywords["secondary_keywords"] if keyword in request_lower)
                
                # Calculate confidence score (0-1)
                primary_weight = 0.8
                secondary_weight = 0.4
                max_primary = len(keywords["primary_keywords"])
                max_secondary = len(keywords["secondary_keywords"])
                
                confidence = (
                    (primary_matches / max_primary * primary_weight) +
                    (secondary_matches / max_secondary * secondary_weight)
                ) / (primary_weight + secondary_weight)
                
                analysis_results[agent_type] = {
                    "confidence": round(confidence, 3),
                    "primary_matches": primary_matches,
                    "secondary_matches": secondary_matches,
                    "keywords_found": [kw for kw in keywords["primary_keywords"] + keywords["secondary_keywords"] if kw in request_lower]
                }
            
            # Determine best routing strategy
            best_match = max(analysis_results.items(), key=lambda x: x[1]["confidence"])
            best_agent, best_score = best_match[0], best_match[1]["confidence"]
            
            # Context clues for better routing
            context_clues = []
            if "help" in request_lower or "advice" in request_lower:
                context_clues.append("advisory_request")
            if "plan" in request_lower or "strategy" in request_lower:
                context_clues.append("planning_request")
            if any(word in request_lower for word in ["urgent", "asap", "immediately", "now"]):
                context_clues.append("urgent_request")
            
            result = {
                "recommended_agent": best_agent if best_score > 0.1 else "life_coordinator",
                "confidence": best_score,
                "analysis": analysis_results,
                "context_clues": context_clues,
                "routing_strategy": "direct" if best_score > 0.3 else "coordinator_first",
                "reasoning": f"Best match: {best_agent} with {best_score:.1%} confidence. Keywords found: {', '.join(best_score and analysis_results[best_agent]['keywords_found'][:3] or [])}"
            }
            
            return json.dumps(result)
            
        except Exception as e:
            return f"Error analyzing request: {str(e)}"
    
    def create_pattern_suggestions_tool(self) -> Tool:
        """Create pattern-based agent suggestions tool"""
        
        def suggest_agents(context: str) -> str:
            """Suggest relevant agents based on user patterns and current context"""
            
            # Get user's current calendar context
            try:
                calendar_context = self.get_calendar_context()
            except:
                calendar_context = {}
            
            # Pattern-based suggestions
            suggestions = []
            context_lower = context.lower()
            
            # Time-sensitive suggestions
            from datetime import datetime
            current_hour = datetime.now().hour
            current_day = datetime.now().strftime("%A")
            
            # Morning suggestions (6-10 AM)
            if 6 <= current_hour < 10:
                suggestions.append({
                    "agent": "fitness_coach",
                    "reason": "Morning is optimal for exercise and setting fitness goals",
                    "confidence": 0.8,
                    "priority": "high"
                })
                suggestions.append({
                    "agent": "schedule_manager", 
                    "reason": "Start the day by reviewing schedule and priorities",
                    "confidence": 0.9,
                    "priority": "high"
                })
            
            # Work hours suggestions (9 AM - 5 PM on weekdays)
            elif 9 <= current_hour < 17 and current_day not in ["Saturday", "Sunday"]:
                suggestions.append({
                    "agent": "career_coach",
                    "reason": "Work hours are ideal for professional development tasks",
                    "confidence": 0.7,
                    "priority": "medium"
                })
                if "meeting" in context_lower or "schedule" in context_lower:
                    suggestions.append({
                        "agent": "schedule_manager",
                        "reason": "Calendar management needed during work hours",
                        "confidence": 0.9,
                        "priority": "high"
                    })
            
            # Evening suggestions (5-9 PM)
            elif 17 <= current_hour < 21:
                suggestions.append({
                    "agent": "fitness_coach",
                    "reason": "Evening workout or fitness planning opportunity",
                    "confidence": 0.6,
                    "priority": "medium"
                })
                suggestions.append({
                    "agent": "schedule_manager",
                    "reason": "Review today's accomplishments and plan tomorrow",
                    "confidence": 0.8,
                    "priority": "medium"
                })
            
            # Context-based suggestions (keyword analysis)
            fitness_keywords = ['workout', 'exercise', 'gym', 'fitness', 'health', 'training', 'run', 'lift', 'cardio', 'strength']
            career_keywords = ['work', 'job', 'career', 'professional', 'interview', 'resume', 'linkedin', 'salary', 'promotion']
            schedule_keywords = ['time', 'schedule', 'calendar', 'meeting', 'appointment', 'plan', 'organize', 'deadline']
            crossfit_keywords = ['crossfit', 'wod', 'metcon', 'amrap', 'emom', 'box', 'rx', 'olympic', 'kettlebell']
            
            if any(keyword in context_lower for keyword in fitness_keywords):
                suggestions.append({
                    "agent": "fitness_coach",
                    "reason": "Fitness-related keywords detected in context",
                    "confidence": 0.95,
                    "priority": "high"
                })
            
            if any(keyword in context_lower for keyword in crossfit_keywords):
                suggestions.append({
                    "agent": "crossfit_coach",
                    "reason": "CrossFit-specific keywords detected in context", 
                    "confidence": 0.95,
                    "priority": "high"
                })
            
            if any(keyword in context_lower for keyword in career_keywords):
                suggestions.append({
                    "agent": "career_coach", 
                    "reason": "Career-related keywords detected in context",
                    "confidence": 0.95,
                    "priority": "high"
                })
            
            if any(keyword in context_lower for keyword in schedule_keywords):
                suggestions.append({
                    "agent": "schedule_manager",
                    "reason": "Scheduling-related keywords detected in context",
                    "confidence": 0.95,
                    "priority": "high"
                })
            
            # Calendar-based suggestions
            if calendar_context and isinstance(calendar_context, dict):
                if "upcoming_events" in calendar_context and calendar_context["upcoming_events"]:
                    upcoming_count = len(calendar_context["upcoming_events"])
                    if upcoming_count > 3:
                        suggestions.append({
                            "agent": "schedule_manager",
                            "reason": f"You have {upcoming_count} upcoming events - schedule optimization recommended",
                            "confidence": 0.85,
                            "priority": "medium"
                        })
                
                if "busy_periods" in calendar_context and calendar_context["busy_periods"]:
                    suggestions.append({
                        "agent": "schedule_manager",
                        "reason": "Busy periods detected - time management assistance available",
                        "confidence": 0.8,
                        "priority": "medium"
                    })
            
            # Historical pattern suggestions (based on activated agents)
            activated_agents = self._system_context.get("activated_agents", [])
            if activated_agents:
                for agent in activated_agents:
                    if agent not in [s["agent"] for s in suggestions]:
                        suggestions.append({
                            "agent": agent,
                            "reason": f"Previously activated agent - might be relevant again",
                            "confidence": 0.4,
                            "priority": "low"
                        })
            
            # Remove duplicates and sort by confidence
            unique_suggestions = {}
            for suggestion in suggestions:
                agent = suggestion["agent"]
                if agent not in unique_suggestions or suggestion["confidence"] > unique_suggestions[agent]["confidence"]:
                    unique_suggestions[agent] = suggestion
            
            # Sort by priority and confidence
            priority_order = {"high": 3, "medium": 2, "low": 1}
            sorted_suggestions = sorted(
                unique_suggestions.values(), 
                key=lambda x: (priority_order[x["priority"]], x["confidence"]), 
                reverse=True
            )
            
            if not sorted_suggestions:
                return "No specific agent recommendations at this time. I can help with general coordination and task management."
            
            result = "🤖 **Smart Agent Recommendations:**\n\n"
            
            # Show top 3 suggestions with detailed reasoning
            for i, suggestion in enumerate(sorted_suggestions[:3], 1):
                confidence_emoji = "🔥" if suggestion["confidence"] > 0.9 else "✨" if suggestion["confidence"] > 0.7 else "💡"
                priority_emoji = "🚨" if suggestion["priority"] == "high" else "⚡" if suggestion["priority"] == "medium" else "💭"
                
                agent_name = suggestion['agent'].replace('_', ' ').title()
                result += f"{i}. {confidence_emoji} {priority_emoji} **{agent_name}**\n"
                result += f"   📋 Reason: {suggestion['reason']}\n"
                result += f"   🎯 Confidence: {suggestion['confidence']:.0%} | Priority: {suggestion['priority'].title()}\n\n"
            
            # Show additional available agents if any
            if len(sorted_suggestions) > 3:
                result += f"💡 **Also available:** {', '.join([s['agent'].replace('_', ' ').title() for s in sorted_suggestions[3:]])}\n\n"
            
            result += "💬 **How to activate:** Just mention the agent you'd like help from, and I'll connect you!"
            
            return result
        
        return Tool(
            name="pattern_suggestions",
            description="Suggest relevant specialist agents based on current context, user patterns, time of day, and calendar situation. Use this to proactively recommend the best agents for the user's current needs.",
            func=suggest_agents
        )
    
    async def calculate_priorities(self, params: str) -> str:
        """Calculate priorities using Eisenhower Matrix and custom scoring"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            tasks = params_dict.get('tasks', [])
            goals = params_dict.get('goals', [])
            constraints = params_dict.get('constraints', {})
            
            prioritized_tasks = []
            
            for task in tasks:
                # Calculate priority score
                urgency = task.get('urgency', 5) / 10
                importance = task.get('importance', 5) / 10
                goal_alignment = self._calculate_goal_alignment(task, goals)
                energy_required = task.get('energy_required', 5) / 10
                
                # Weighted priority score
                priority_score = (
                    importance * 0.4 +
                    urgency * 0.3 +
                    goal_alignment * 0.2 +
                    (1 - energy_required) * 0.1
                )
                
                # Categorize using Eisenhower Matrix
                if urgency > 0.7 and importance > 0.7:
                    category = "do_first"
                elif urgency <= 0.7 and importance > 0.7:
                    category = "schedule"
                elif urgency > 0.7 and importance <= 0.7:
                    category = "delegate"
                else:
                    category = "eliminate"
                
                prioritized_tasks.append({
                    "task": task.get('name', 'Unknown'),
                    "priority_score": round(priority_score, 2),
                    "category": category,
                    "urgency": round(urgency, 2),
                    "importance": round(importance, 2),
                    "reasoning": self._generate_priority_reasoning(
                        task, priority_score, category
                    )
                })
            
            # Sort by priority score
            prioritized_tasks.sort(key=lambda x: x['priority_score'], reverse=True)
            
            result = {
                "priorities": prioritized_tasks[:10],  # Top 10 priorities
                "focus_areas": self._identify_focus_areas(prioritized_tasks),
                "recommendations": self._generate_priority_recommendations(prioritized_tasks)
            }
            
            return json.dumps(result)
            
        except Exception as e:
            return f"Error calculating priorities: {str(e)}"
    
    def _calculate_goal_alignment(self, task: dict, goals: list) -> float:
        """Calculate how well a task aligns with goals"""
        if not goals:
            return 0.5
        
        alignment_scores = []
        for goal in goals:
            # Simple keyword matching for now
            task_str = json.dumps(task).lower()
            goal_str = json.dumps(goal).lower()
            
            matches = sum(1 for word in goal_str.split() if word in task_str)
            alignment_scores.append(min(matches / 5, 1.0))
        
        return max(alignment_scores) if alignment_scores else 0.5
    
    def _generate_priority_reasoning(self, task: dict, score: float, category: str) -> str:
        """Generate reasoning for priority assignment"""
        reasons = []
        
        if score > 0.8:
            reasons.append("Critical priority requiring immediate attention")
        elif score > 0.6:
            reasons.append("Important task that should be addressed today")
        elif score > 0.4:
            reasons.append("Moderate priority that can be scheduled")
        else:
            reasons.append("Low priority that can be deferred or delegated")
        
        if category == "do_first":
            reasons.append("Both urgent and important - handle immediately")
        elif category == "schedule":
            reasons.append("Important but not urgent - schedule for focused time")
        elif category == "delegate":
            reasons.append("Urgent but less important - consider delegation")
        else:
            reasons.append("Neither urgent nor important - consider elimination")
        
        return ". ".join(reasons)
    
    def _identify_focus_areas(self, prioritized_tasks: list) -> list:
        """Identify key focus areas from priorities"""
        focus_areas = {}
        
        for task in prioritized_tasks[:10]:
            category = task.get('category', 'other')
            if category not in focus_areas:
                focus_areas[category] = []
            focus_areas[category].append(task['task'])
        
        return [
            {
                "area": category,
                "tasks": tasks[:3],  # Top 3 per category
                "time_allocation": self._suggest_time_allocation(category)
            }
            for category, tasks in focus_areas.items()
        ]
    
    def _suggest_time_allocation(self, category: str) -> str:
        """Suggest time allocation for category"""
        allocations = {
            "do_first": "2-3 hours (morning)",
            "schedule": "1-2 hours (afternoon)",
            "delegate": "30 minutes (coordination)",
            "eliminate": "0 minutes (skip or delete)"
        }
        return allocations.get(category, "flexible")
    
    def _generate_priority_recommendations(self, prioritized_tasks: list) -> list:
        """Generate recommendations based on priorities"""
        recommendations = []
        
        # Check for overload
        high_priority_count = sum(1 for t in prioritized_tasks if t['priority_score'] > 0.7)
        if high_priority_count > 5:
            recommendations.append("⚠️ Too many high-priority items - consider delegation or rescheduling")
        
        # Check balance
        categories = [t['category'] for t in prioritized_tasks[:10]]
        if categories.count('do_first') > 5:
            recommendations.append("🔥 Many urgent items - review if truly urgent or poor planning")
        
        if categories.count('eliminate') > 3:
            recommendations.append("🗑️ Several low-value tasks - consider removing from your list")
        
        # General recommendations
        recommendations.append("🎯 Focus on top 3 priorities before moving to others")
        recommendations.append("⏰ Block time for 'schedule' category items")
        
        return recommendations
    
    async def analyze_context(self, params: str) -> str:
        """Analyze current life context"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            context_analysis = {
                "current_state": {
                    "energy_level": params_dict.get('energy', 7) / 10,
                    "stress_level": params_dict.get('stress', 5) / 10,
                    "available_hours": params_dict.get('available_hours', 8),
                    "commitments": params_dict.get('commitments', []),
                    "constraints": params_dict.get('constraints', {})
                },
                "patterns": {
                    "best_focus_time": self._identify_focus_time(params_dict),
                    "energy_peaks": self._identify_energy_peaks(params_dict),
                    "typical_distractions": params_dict.get('distractions', [])
                },
                "recommendations": []
            }
            
            # Generate context-based recommendations
            if context_analysis['current_state']['stress_level'] > 0.7:
                context_analysis['recommendations'].append(
                    "High stress detected - include stress management activities"
                )
            
            if context_analysis['current_state']['energy_level'] < 0.5:
                context_analysis['recommendations'].append(
                    "Low energy - prioritize essential tasks and recovery"
                )
            
            if context_analysis['current_state']['available_hours'] < 4:
                context_analysis['recommendations'].append(
                    "Limited time - focus on highest impact activities only"
                )
            
            return json.dumps(context_analysis)
            
        except Exception as e:
            return f"Error analyzing context: {str(e)}"
    
    def _identify_focus_time(self, params: dict) -> str:
        """Identify best focus time based on patterns"""
        # Simple heuristic for now
        if params.get('morning_person', True):
            return "9:00 AM - 12:00 PM"
        else:
            return "2:00 PM - 5:00 PM"
    
    def _identify_energy_peaks(self, params: dict) -> list:
        """Identify energy peak times"""
        if params.get('morning_person', True):
            return ["9:00 AM", "11:00 AM", "3:00 PM"]
        else:
            return ["11:00 AM", "2:00 PM", "4:00 PM"]
    
    async def resolve_conflicts(self, params: str) -> str:
        """Resolve conflicts between competing priorities"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            conflicts = params_dict.get('conflicts', [])
            
            resolutions = []
            
            for conflict in conflicts:
                resolution = {
                    "conflict": conflict.get('description', ''),
                    "option_1": conflict.get('option_1', {}),
                    "option_2": conflict.get('option_2', {}),
                    "resolution": self._resolve_single_conflict(conflict),
                    "reasoning": self._generate_conflict_reasoning(conflict)
                }
                resolutions.append(resolution)
            
            return json.dumps({"resolutions": resolutions})
            
        except Exception as e:
            return f"Error resolving conflicts: {str(e)}"
    
    def _resolve_single_conflict(self, conflict: dict) -> dict:
        """Resolve a single conflict"""
        option_1 = conflict.get('option_1', {})
        option_2 = conflict.get('option_2', {})
        
        # Compare importance and urgency
        score_1 = option_1.get('importance', 5) + option_1.get('urgency', 5)
        score_2 = option_2.get('importance', 5) + option_2.get('urgency', 5)
        
        if score_1 > score_2:
            return {
                "choice": "option_1",
                "action": option_1.get('name', 'Option 1'),
                "defer": option_2.get('name', 'Option 2')
            }
        else:
            return {
                "choice": "option_2",
                "action": option_2.get('name', 'Option 2'),
                "defer": option_1.get('name', 'Option 1')
            }
    
    def _generate_conflict_reasoning(self, conflict: dict) -> str:
        """Generate reasoning for conflict resolution"""
        return "Decision based on combined importance and urgency scores, with consideration for long-term impact"
    
    async def track_goals(self, params: str) -> str:
        """Track progress toward goals"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            goals = params_dict.get('goals', [])
            
            goal_tracking = []
            
            for goal in goals:
                tracking = {
                    "goal": goal.get('name', ''),
                    "target": goal.get('target', ''),
                    "current": goal.get('current', 0),
                    "progress": self._calculate_progress(goal),
                    "on_track": self._is_on_track(goal),
                    "next_actions": self._suggest_next_actions(goal)
                }
                goal_tracking.append(tracking)
            
            summary = {
                "goals": goal_tracking,
                "overall_progress": self._calculate_overall_progress(goal_tracking),
                "recommendations": self._generate_goal_recommendations(goal_tracking)
            }
            
            return json.dumps(summary)
            
        except Exception as e:
            return f"Error tracking goals: {str(e)}"
    
    def _calculate_progress(self, goal: dict) -> float:
        """Calculate progress percentage"""
        current = goal.get('current', 0)
        target = goal.get('target', 100)
        
        if target == 0:
            return 0
        
        return min(round((current / target) * 100, 1), 100)
    
    def _is_on_track(self, goal: dict) -> bool:
        """Check if goal is on track"""
        progress = self._calculate_progress(goal)
        days_elapsed = goal.get('days_elapsed', 1)
        total_days = goal.get('total_days', 30)
        
        expected_progress = (days_elapsed / total_days) * 100
        
        return progress >= (expected_progress * 0.9)  # 90% of expected
    
    def _suggest_next_actions(self, goal: dict) -> list:
        """Suggest next actions for goal"""
        if not self._is_on_track(goal):
            return ["Increase daily effort", "Review and adjust approach", "Set mini-milestones"]
        else:
            return ["Maintain current pace", "Celebrate progress", "Plan next milestone"]
    
    def _calculate_overall_progress(self, goal_tracking: list) -> float:
        """Calculate overall progress across all goals"""
        if not goal_tracking:
            return 0
        
        total_progress = sum(g['progress'] for g in goal_tracking)
        return round(total_progress / len(goal_tracking), 1)
    
    def _generate_goal_recommendations(self, goal_tracking: list) -> list:
        """Generate recommendations for goal achievement"""
        recommendations = []
        
        # Check for lagging goals
        lagging = [g for g in goal_tracking if not g['on_track']]
        if lagging:
            recommendations.append(f"📊 {len(lagging)} goals need attention")
        
        # Check overall progress
        overall = self._calculate_overall_progress(goal_tracking)
        if overall < 50:
            recommendations.append("🎯 Consider focusing on fewer goals for better progress")
        elif overall > 80:
            recommendations.append("🌟 Excellent progress! Consider setting stretch goals")
        
        return recommendations
    
    async def optimize_energy(self, params: str) -> str:
        """Optimize task scheduling based on energy patterns"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            tasks = params_dict.get('tasks', [])
            energy_pattern = params_dict.get('energy_pattern', 'normal')
            
            # Categorize tasks by energy requirement
            high_energy_tasks = [t for t in tasks if t.get('energy_required', 5) > 7]
            medium_energy_tasks = [t for t in tasks if 4 <= t.get('energy_required', 5) <= 7]
            low_energy_tasks = [t for t in tasks if t.get('energy_required', 5) < 4]
            
            # Create optimized schedule based on energy pattern
            if energy_pattern == 'morning':
                schedule = {
                    "9:00-11:00": high_energy_tasks[:2],
                    "11:00-13:00": medium_energy_tasks[:2],
                    "14:00-16:00": low_energy_tasks,
                    "16:00-17:00": ["Recovery/Admin tasks"]
                }
            elif energy_pattern == 'evening':
                schedule = {
                    "9:00-11:00": low_energy_tasks,
                    "11:00-13:00": medium_energy_tasks[:2],
                    "14:00-16:00": high_energy_tasks[:2],
                    "16:00-17:00": medium_energy_tasks[2:]
                }
            else:  # balanced
                schedule = {
                    "9:00-10:30": high_energy_tasks[:1],
                    "10:30-12:00": medium_energy_tasks[:2],
                    "14:00-15:30": high_energy_tasks[1:2],
                    "15:30-17:00": low_energy_tasks
                }
            
            optimization = {
                "optimized_schedule": schedule,
                "energy_alignment": self._calculate_energy_alignment(schedule, energy_pattern),
                "productivity_estimate": self._estimate_productivity(schedule),
                "recommendations": [
                    "Take breaks between high-energy tasks",
                    "Stay hydrated during focus blocks",
                    "Use low-energy periods for routine tasks"
                ]
            }
            
            return json.dumps(optimization)
            
        except Exception as e:
            return f"Error optimizing energy: {str(e)}"
    
    def _calculate_energy_alignment(self, schedule: dict, pattern: str) -> float:
        """Calculate how well schedule aligns with energy pattern"""
        # Simplified calculation
        if pattern == 'morning' and '9:00-11:00' in schedule:
            return 0.9 if schedule['9:00-11:00'] else 0.5
        elif pattern == 'evening' and '14:00-16:00' in schedule:
            return 0.9 if schedule['14:00-16:00'] else 0.5
        return 0.7
    
    def _estimate_productivity(self, schedule: dict) -> str:
        """Estimate productivity level"""
        task_count = sum(len(tasks) if isinstance(tasks, list) else 1 
                        for tasks in schedule.values())
        
        if task_count > 10:
            return "High - ambitious but achievable"
        elif task_count > 5:
            return "Moderate - balanced and sustainable"
        else:
            return "Conservative - focused on essentials"
    
    def get_system_status(self, params: str = "") -> str:
        """Get current system status and capabilities"""
        try:
            # Refresh system context to get latest activations
            self._system_context = self._get_dynamic_system_context()
            
            activated_agents = self._system_context.get("activated_agents", [])
            delegation_tools = self._system_context.get("delegation_tools", [])
            
            status = {
                "orchestrator": {
                    "name": "Life Coordinator",
                    "role": "Personal Life Chief Operating Officer", 
                    "status": "active",
                    "processing_modes": [
                        "direct_response",
                        "tool_coordination", 
                        "agent_delegation"
                    ],
                    "capabilities": [
                        "priority_calculation",
                        "context_analysis",
                        "conflict_resolution", 
                        "goal_tracking",
                        "energy_optimization",
                        "intelligent_routing",
                        "dynamic_agent_integration"
                    ]
                },
                "activated_specialists": [
                    {
                        "name": agent["name"],
                        "id": agent["agent_id"],
                        "type": agent["type"],
                        "activated_at": agent["activated_at"]
                    } for agent in activated_agents
                ],
                "available_system_agents": [
                    "fitness-coach",
                    "crossfit-coach", 
                    "career-coach",
                    "schedule-manager"
                ],
                "delegation_tools_active": len(delegation_tools),
                "coordination_tools": [
                    "priority_calculator",
                    "context_analyzer",
                    "conflict_resolver",
                    "goal_tracker", 
                    "energy_optimizer",
                    "system_status",
                    "request_analyzer",
                    "calendar_context",
                    "schedule_optimizer",
                    "calendar_event_creator"
                ],
                "system_health": "operational",
                "last_updated": self._system_context.get("last_updated"),
                "recommendations": []
            }
            
            # Add intelligent recommendations
            if len(activated_agents) == 0:
                status["recommendations"].append("💡 No specialist agents activated. Visit the Agents tab to activate specialists for fitness, career, and other areas.")
            elif len(activated_agents) == 1:
                status["recommendations"].append(f"🎯 One specialist activated: {activated_agents[0]['name']}. Consider activating complementary specialists.")
            elif len(activated_agents) >= 3:
                status["recommendations"].append(f"🚀 {len(activated_agents)} specialists active - full coordination capabilities available!")
            
            # Check for potential integrations
            available_count = len(status["available_system_agents"]) - len(activated_agents)
            if available_count > 0:
                status["recommendations"].append(f"📈 {available_count} additional specialists available for activation.")
                
            # Add processing efficiency note
            status["recommendations"].append("⚡ Using hybrid processing for optimal response speed and accuracy.")
            
            return json.dumps(status, indent=2)
            
        except Exception as e:
            return f"Error getting system status: {str(e)}"
    
    def create_calendar_context_tool(self) -> Tool:
        """Create tool for accessing calendar context and insights"""
        return Tool(
            name="calendar_context",
            description="Get current calendar context, upcoming events, free time slots, and productivity insights to inform planning decisions.",
            func=self.get_calendar_context
        )
    
    def create_schedule_optimization_tool(self) -> Tool:
        """Create tool for optimizing schedule based on calendar and preferences"""
        return Tool(
            name="schedule_optimizer", 
            description="Analyze calendar patterns and suggest optimal scheduling recommendations based on productivity windows, meeting patterns, and available time slots.",
            func=self.optimize_schedule_suggestions
        )
    
    async def get_calendar_context(self, query_params: str = "") -> str:
        """Get calendar context for intelligent planning"""
        try:
            if not self._user_id:
                return "Calendar context unavailable - user not identified"
            
            db = DatabaseConnection()
            await db.connect()
            
            # Get upcoming events (next 7 days)
            upcoming_events = await db.fetch('''
                SELECT * FROM user_calendar_events 
                WHERE user_id = $1 
                AND start_time IS NOT NULL
                AND start_time >= NOW()
                AND start_time <= NOW() + INTERVAL '7 days'
                ORDER BY start_time
                LIMIT 20
            ''', self._user_id)
            
            # Get recent calendar insights
            insights_result = await db.fetchrow('''
                SELECT * FROM user_calendar_insights 
                WHERE user_id = $1 
                ORDER BY updated_at DESC 
                LIMIT 1
            ''', self._user_id)
            
            await db.disconnect()
            
            # Process calendar data
            context = {
                "current_time": datetime.now().isoformat(),
                "upcoming_events_count": len(upcoming_events),
                "calendar_insights": {},
                "schedule_summary": {}
            }
            
            # Add upcoming events summary
            if upcoming_events:
                today_events = [e for e in upcoming_events if e['start_time'].date() == datetime.now().date()]
                tomorrow_events = [e for e in upcoming_events if e['start_time'].date() == (datetime.now() + timedelta(days=1)).date()]
                
                context["schedule_summary"] = {
                    "today_events": len(today_events),
                    "tomorrow_events": len(tomorrow_events),
                    "week_events": len(upcoming_events),
                    "next_event": {
                        "summary": upcoming_events[0]['summary'],
                        "start_time": upcoming_events[0]['start_time'].isoformat(),
                        "time_until": str(upcoming_events[0]['start_time'] - datetime.now())
                    } if upcoming_events else None
                }
            
            # Add calendar insights if available
            if insights_result:
                context["calendar_insights"] = {
                    "meeting_patterns": json.loads(insights_result.get('meeting_patterns', '{}')),
                    "time_preferences": json.loads(insights_result.get('time_preferences', '{}')),
                    "productivity_windows": json.loads(insights_result.get('productivity_windows', '{}')),
                    "last_analyzed": insights_result.get('updated_at').isoformat() if insights_result.get('updated_at') else None
                }
            
            return json.dumps(context, default=str)
            
        except Exception as e:
            return f"Error accessing calendar context: {str(e)}"
    
    async def optimize_schedule_suggestions(self, context_params: str = "") -> str:
        """Generate intelligent scheduling suggestions based on calendar patterns"""
        try:
            if not self._user_id:
                return "Schedule optimization unavailable - user not identified"
            
            db = DatabaseConnection()
            await db.connect()
            
            # Get calendar insights
            insights_result = await db.fetchrow('''
                SELECT * FROM user_calendar_insights 
                WHERE user_id = $1 
                ORDER BY updated_at DESC 
                LIMIT 1
            ''', self._user_id)
            
            # Get today's events
            today_events = await db.fetch('''
                SELECT * FROM user_calendar_events 
                WHERE user_id = $1 
                AND start_time::date = CURRENT_DATE
                ORDER BY start_time
            ''', self._user_id)
            
            await db.disconnect()
            
            suggestions = {
                "optimal_focus_times": [],
                "meeting_recommendations": [],
                "energy_optimization": [],
                "schedule_gaps": [],
                "productivity_insights": []
            }
            
            if insights_result:
                productivity_windows = json.loads(insights_result.get('productivity_windows', '{}'))
                meeting_patterns = json.loads(insights_result.get('meeting_patterns', '{}'))
                time_preferences = json.loads(insights_result.get('time_preferences', '{}'))
                
                # Generate focus time recommendations
                if productivity_windows.get('productivity_windows'):
                    for window in productivity_windows['productivity_windows']:
                        suggestions["optimal_focus_times"].append({
                            "time_slot": f"{window['start_hour']:02d}:00-{window['end_hour']:02d}:00",
                            "duration_hours": window['duration_hours'],
                            "recommendation": "Ideal for deep work and important tasks"
                        })
                
                # Meeting optimization
                if meeting_patterns.get('busiest_day'):
                    suggestions["meeting_recommendations"].append(
                        f"Consider moving meetings from {meeting_patterns['busiest_day']} to distribute workload"
                    )
                
                if meeting_patterns.get('back_to_back_count', 0) > 2:
                    suggestions["meeting_recommendations"].append(
                        "Add 5-10 minute buffers between meetings to reduce context switching"
                    )
                
                # Energy optimization
                preferred_time = time_preferences.get('preferred_time_slot')
                if preferred_time == 'morning':
                    suggestions["energy_optimization"].append(
                        "Schedule creative and important work in the morning (9-12 PM)"
                    )
                elif preferred_time == 'afternoon':
                    suggestions["energy_optimization"].append(
                        "Use afternoons for your most important work, mornings for routine tasks"
                    )
                
            # Analyze today's schedule for gaps
            if today_events:
                # Find gaps in schedule
                for i, event in enumerate(today_events[:-1]):
                    current_end = event['end_time'] or event['start_time'] + timedelta(hours=1)
                    next_start = today_events[i+1]['start_time']
                    
                    gap_duration = (next_start - current_end).total_seconds() / 60
                    
                    if gap_duration >= 30:  # 30+ minute gaps
                        suggestions["schedule_gaps"].append({
                            "time": f"{current_end.strftime('%H:%M')}-{next_start.strftime('%H:%M')}",
                            "duration_minutes": int(gap_duration),
                            "suggestion": "Available for focused work or short tasks"
                        })
            
            # General productivity insights
            current_hour = datetime.now().hour
            if 9 <= current_hour < 12:
                suggestions["productivity_insights"].append("Morning peak energy - ideal time for challenging work")
            elif 14 <= current_hour < 16:
                suggestions["productivity_insights"].append("Afternoon focus window - good for collaborative work")
            elif current_hour >= 18:
                suggestions["productivity_insights"].append("Evening wind-down - consider lighter tasks or planning tomorrow")
            
            return json.dumps(suggestions, default=str, indent=2)
            
        except Exception as e:
            return f"Error generating schedule suggestions: {str(e)}"
    
    def create_calendar_event_tool(self) -> Tool:
        """Create tool for creating calendar events from recommendations"""
        return Tool(
            name="calendar_event_creator",
            description="Create calendar events based on planning recommendations. Provide JSON with: summary, description, start_time (ISO format), end_time (ISO format), location (optional).",
            func=self.create_calendar_event
        )
    
    async def create_calendar_event(self, event_params: str) -> str:
        """Create a calendar event from agent recommendations"""
        try:
            if not self._user_id:
                return "Calendar event creation unavailable - user not identified"
            
            # Parse event parameters
            try:
                event_data = json.loads(event_params) if isinstance(event_params, str) else event_params
            except json.JSONDecodeError:
                return "Error: Invalid JSON format for event parameters"
            
            # Validate required fields
            required_fields = ['summary', 'start_time', 'end_time']
            missing_fields = [field for field in required_fields if field not in event_data]
            if missing_fields:
                return f"Error: Missing required fields: {', '.join(missing_fields)}"
            
            # Import requests for API call
            import requests
            
            # Make API call to calendar endpoint
            api_url = "http://localhost:8000/api/calendar/create-event"
            
            # Prepare payload
            payload = {
                "summary": event_data.get("summary"),
                "description": event_data.get("description", ""),
                "start_time": event_data.get("start_time"),
                "end_time": event_data.get("end_time"),
                "location": event_data.get("location"),
                "source_agent": "Life Coordinator"
            }
            
            # For now, we'll create the event directly in the database since we don't have auth headers
            db = DatabaseConnection()
            await db.connect()
            
            # Validate datetime inputs
            try:
                start_dt = datetime.fromisoformat(event_data['start_time'].replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(event_data['end_time'].replace('Z', '+00:00'))
            except ValueError as e:
                await db.disconnect()
                return f"Error: Invalid datetime format - {str(e)}"
            
            if end_dt <= start_dt:
                await db.disconnect()
                return "Error: End time must be after start time"
            
            # Check for conflicts
            conflicts = await db.fetch('''
                SELECT event_id, summary, start_time, end_time 
                FROM user_calendar_events
                WHERE user_id = $1
                AND start_time::date = $2::date
                AND (
                    (start_time <= $2 AND end_time > $2) OR
                    (start_time < $3 AND end_time >= $3) OR
                    (start_time >= $2 AND end_time <= $3)
                )
            ''', self._user_id, start_dt, end_dt)
            
            # Generate unique event ID
            event_id = f"coord_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Insert event into database
            await db.execute('''
                INSERT INTO user_calendar_events (
                    user_id, event_id, summary, description, start_time, 
                    end_time, location, created_at, updated_at, status, synced_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            ''', 
                self._user_id, 
                event_id,
                event_data['summary'],
                f"[Created by Life Coordinator] {event_data.get('description', '')}",
                start_dt,
                end_dt,
                event_data.get('location'),
                datetime.utcnow(),
                datetime.utcnow(),
                'confirmed',
                datetime.utcnow()
            )
            
            await db.disconnect()
            
            # Format response
            result = {
                "status": "success",
                "event_id": event_id,
                "message": f"Calendar event '{event_data['summary']}' created successfully",
                "event_details": {
                    "summary": event_data['summary'],
                    "start_time": event_data['start_time'],
                    "end_time": event_data['end_time'],
                    "duration_minutes": int((end_dt - start_dt).total_seconds() / 60),
                    "location": event_data.get('location', 'Not specified')
                }
            }
            
            # Add conflict warnings if any
            if conflicts:
                result["warnings"] = {
                    "conflicts_detected": len(conflicts),
                    "message": f"Note: This event may overlap with {len(conflicts)} existing event(s)",
                    "conflicting_events": [conflict['summary'] for conflict in conflicts]
                }
            
            return json.dumps(result, default=str)
            
        except Exception as e:
            return f"Error creating calendar event: {str(e)}"
    
    def create_schedule_coordination_tool(self) -> Tool:
        """Create schedule coordination tool that interfaces with ScheduleManagerAgent"""
        
        def coordinate_schedule(request: str) -> str:
            """Coordinate schedule management requests with the ScheduleManagerAgent"""
            
            # Check if ScheduleManagerAgent is available
            schedule_agent = self._sub_agents.get("schedule-manager")
            
            if not schedule_agent:
                return """🗓️ **Schedule Management Available!**

The ScheduleManagerAgent isn't currently activated, but I can help you get started:

**Available Schedule Services:**
• Calendar optimization and time blocking
• Meeting conflict resolution  
• Buffer time management
• Productivity window analysis
• Deep work scheduling
• Travel time calculations

**To activate Schedule Manager:** Just say "I need help with my schedule" or "activate schedule manager"

**Or try these schedule coordination features:**
• `schedule_optimization` - Optimize your current calendar
• `calendar_context` - Get detailed calendar analysis
• `calendar_event_creator` - Create new scheduled events
• `pattern_suggestions` - Get time-based agent recommendations

How would you like to optimize your schedule?"""
            
            # If ScheduleManagerAgent is available, analyze the request and route appropriately
            try:
                # Analyze the schedule request
                schedule_patterns = {
                    'time_blocking': ['time block', 'focus time', 'deep work', 'block calendar'],
                    'conflict_resolution': ['conflict', 'overlap', 'double book', 'reschedule'],
                    'meeting_optimization': ['meeting', 'call', 'appointment', 'conference'],
                    'calendar_analysis': ['analyze', 'review', 'optimize', 'calendar insights'],
                    'buffer_management': ['buffer', 'travel time', 'transition', 'gap'],
                    'productivity_planning': ['productive', 'efficiency', 'peak hours', 'energy']
                }
                
                request_lower = request.lower()
                detected_patterns = []
                
                for pattern_type, keywords in schedule_patterns.items():
                    if any(keyword in request_lower for keyword in keywords):
                        detected_patterns.append(pattern_type)
                
                # Get current calendar context
                calendar_context = self.get_calendar_context()
                
                # Format the request for the ScheduleManagerAgent
                formatted_request = {
                    "user_request": request,
                    "detected_patterns": detected_patterns,
                    "calendar_context": calendar_context,
                    "current_time": datetime.now().isoformat(),
                    "coordination_mode": True
                }
                
                # Create structured response based on schedule management capabilities
                response = f"""🗓️ **Schedule Management Analysis**

**Request:** {request}
**Detected Focus Areas:** {', '.join(detected_patterns) if detected_patterns else 'General scheduling'}

**ScheduleManagerAgent Services:**
• **Time Blocking:** Optimize focus periods and minimize interruptions
• **Conflict Detection:** Identify and resolve scheduling conflicts  
• **Meeting Optimization:** Smart meeting scheduling and buffer management
• **Calendar Analysis:** Deep insights into your time patterns
• **Productivity Planning:** Align schedule with your energy levels

**Current Calendar Status:**
{self._format_calendar_summary(calendar_context)}

**Recommendations:**
Based on your request, I suggest using the ScheduleManagerAgent for advanced scheduling optimization. The agent can provide detailed time management strategies tailored to your specific needs.

**Next Steps:**
1. Activate specialized schedule management tools
2. Get detailed calendar optimization recommendations  
3. Implement time blocking strategies
4. Set up automated conflict detection

Would you like me to activate the ScheduleManagerAgent for advanced scheduling assistance?"""

                return response
                
            except Exception as e:
                return f"Error coordinating schedule request: {str(e)}"
        
        return Tool(
            name="schedule_coordinator",
            description="Coordinate complex schedule management requests with the ScheduleManagerAgent. Use for time blocking, conflict resolution, meeting optimization, and calendar analysis.",
            func=coordinate_schedule
        )
    
    def _format_calendar_summary(self, calendar_context: dict) -> str:
        """Format calendar context for display"""
        if not calendar_context:
            return "• No calendar data available"
            
        summary_parts = []
        
        if "upcoming_events" in calendar_context:
            upcoming_count = len(calendar_context["upcoming_events"])
            summary_parts.append(f"• {upcoming_count} upcoming events")
        
        if "busy_periods" in calendar_context:
            busy_count = len(calendar_context["busy_periods"])  
            summary_parts.append(f"• {busy_count} busy periods detected")
        
        if "free_time_windows" in calendar_context:
            free_windows = len(calendar_context["free_time_windows"])
            summary_parts.append(f"• {free_windows} available time slots")
        
        if "insights" in calendar_context:
            insights = calendar_context["insights"]
            if isinstance(insights, dict):
                productivity_score = insights.get("productivity_score", "N/A")
                summary_parts.append(f"• Productivity score: {productivity_score}")
        
        return "\n".join(summary_parts) if summary_parts else "• Calendar analysis in progress"