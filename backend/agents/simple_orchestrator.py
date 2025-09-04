"""
Simple Orchestrator Agent for Chat Interface
Minimal working version for testing the chat interface
"""

from langchain_openai import ChatOpenAI
from typing import Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

class SimpleOrchestratorAgent:
    """Simple orchestrator agent for chat interface testing"""
    
    def __init__(self, database_client=None, memory_manager=None):
        self._db = database_client
        self._memory = memory_manager
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.7,
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a conversation task"""
        try:
            user_message = task.get("user_message", task.get("user_request", task.get("message", "")))
            conversation_context = task.get("conversation_context", "")
            goal_context = task.get("goal_context", {})
            
            # Build goal-aware system prompt
            system_prompt = self._build_goal_aware_prompt(goal_context)
            
            # Create messages with context
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            # Add conversation context if available
            if conversation_context:
                messages.append({
                    "role": "system", 
                    "content": f"Recent conversation context:\n{conversation_context}"
                })
            
            # Add user message
            messages.append({
                "role": "user",
                "content": user_message
            })
            
            # Get response from LLM
            response = await self.llm.ainvoke(messages)
            
            return {
                "success": True,
                "response": response.content,
                "timestamp": datetime.now().isoformat(),
                "agent_actions": [
                    {
                        "tool": "life_coordinator",
                        "output": "Analyzed request and provided personalized life coordination advice"
                    }
                ],
                "tools_used": ["life_coordinator"]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error processing your message. Please try again."
            }
    
    def _build_goal_aware_prompt(self, goal_context: Dict[str, Any]) -> str:
        """Build a goal-aware system prompt based on user's goals and preferences"""
        
        base_prompt = """You are Hunter's Life Coordinator, an intelligent assistant designed to help optimize his life across all dimensions. You provide personalized advice, coordinate activities, and help maintain focus on what matters most."""
        
        # Add goal context if available
        if not goal_context:
            return base_prompt
        
        goal_sections = []
        
        # Primary focus
        if goal_context.get("primary_focus"):
            goal_sections.append(f"PRIMARY FOCUS: {goal_context['primary_focus']}")
        
        # Key goals
        if goal_context.get("key_goals"):
            goals_text = "\n".join([f"- {goal}" for goal in goal_context["key_goals"]])
            goal_sections.append(f"KEY GOALS:\n{goals_text}")
        
        # Current challenges
        if goal_context.get("current_challenges"):
            challenges_text = "\n".join([f"- {challenge}" for challenge in goal_context["current_challenges"]])
            goal_sections.append(f"CURRENT CHALLENGES:\n{challenges_text}")
        
        # Recent wins (for positive reinforcement)
        if goal_context.get("recent_wins"):
            wins_text = "\n".join([f"- {win}" for win in goal_context["recent_wins"]])
            goal_sections.append(f"RECENT WINS:\n{wins_text}")
        
        # Communication and motivational preferences
        preferences = []
        if goal_context.get("communication_style"):
            preferences.append(f"Communication style: {goal_context['communication_style']}")
        if goal_context.get("motivational_approach"):
            preferences.append(f"Motivation style: {goal_context['motivational_approach']}")
        
        if preferences:
            goal_sections.append(f"PREFERENCES: {', '.join(preferences)}")
        
        # Build enhanced prompt
        if goal_sections:
            enhanced_prompt = f"""{base_prompt}

USER CONTEXT:
{chr(10).join(goal_sections)}

Given this context, provide advice and responses that:
1. Align with Hunter's primary focus and key goals
2. Account for current challenges and build on recent wins  
3. Match his preferred communication and motivational style
4. Help coordinate activities that move him toward his objectives
5. Maintain a holistic view of his life goals across all dimensions

Always keep Hunter's goals in mind when responding and look for opportunities to reinforce positive progress while addressing challenges constructively."""
        else:
            enhanced_prompt = base_prompt
        
        return enhanced_prompt