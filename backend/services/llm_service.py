"""
LLM Service for HunterOS
Integrates with Claude, OpenAI, and other AI providers
"""

import os
import asyncio
from typing import Dict, List, Any, Optional, AsyncGenerator
from enum import Enum
import json
from dotenv import load_dotenv
import httpx
from openai import AsyncOpenAI
import anthropic

load_dotenv()

class LLMProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"

class LLMService:
    def __init__(self):
        # Initialize clients
        self.openai_client = None
        self.anthropic_client = None
        
        # OpenAI setup
        if os.getenv("OPENAI_API_KEY"):
            self.openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Anthropic setup
        if os.getenv("ANTHROPIC_API_KEY"):
            self.anthropic_client = anthropic.AsyncAnthropic(
                api_key=os.getenv("ANTHROPIC_API_KEY")
            )
        
        # Default provider
        self.default_provider = LLMProvider.ANTHROPIC if self.anthropic_client else LLMProvider.OPENAI
        
    async def generate_completion(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        provider: Optional[LLMProvider] = None,
        max_tokens: int = 1500,
        temperature: float = 0.7,
        stream: bool = False
    ) -> str:
        """Generate text completion using specified provider"""
        provider = provider or self.default_provider
        
        if provider == LLMProvider.ANTHROPIC and self.anthropic_client:
            return await self._anthropic_completion(
                prompt, system_prompt, max_tokens, temperature, stream
            )
        elif provider == LLMProvider.OPENAI and self.openai_client:
            return await self._openai_completion(
                prompt, system_prompt, max_tokens, temperature, stream
            )
        else:
            raise ValueError(f"Provider {provider} not available or not configured")
    
    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        provider: Optional[LLMProvider] = None,
        max_tokens: int = 1500,
        temperature: float = 0.7
    ) -> AsyncGenerator[str, None]:
        """Generate streaming completion"""
        provider = provider or self.default_provider
        
        if provider == LLMProvider.ANTHROPIC and self.anthropic_client:
            async for chunk in self._anthropic_stream(
                prompt, system_prompt, max_tokens, temperature
            ):
                yield chunk
        elif provider == LLMProvider.OPENAI and self.openai_client:
            async for chunk in self._openai_stream(
                prompt, system_prompt, max_tokens, temperature
            ):
                yield chunk
        else:
            raise ValueError(f"Provider {provider} not available or not configured")
    
    async def _anthropic_completion(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        stream: bool
    ) -> str:
        """Generate completion using Anthropic Claude"""
        messages = [{"role": "user", "content": prompt}]
        
        response = await self.anthropic_client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt or "You are a helpful AI assistant.",
            messages=messages
        )
        
        return response.content[0].text
    
    async def _anthropic_stream(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float
    ) -> AsyncGenerator[str, None]:
        """Stream completion using Anthropic Claude"""
        messages = [{"role": "user", "content": prompt}]
        
        async with self.anthropic_client.messages.stream(
            model="claude-3-haiku-20240307",
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt or "You are a helpful AI assistant.",
            messages=messages
        ) as stream:
            async for text in stream.text_stream:
                yield text
    
    async def _openai_completion(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        stream: bool
    ) -> str:
        """Generate completion using OpenAI GPT"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await self.openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )
        
        return response.choices[0].message.content
    
    async def _openai_stream(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float
    ) -> AsyncGenerator[str, None]:
        """Stream completion using OpenAI GPT"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        stream = await self.openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    async def generate_embeddings(
        self,
        texts: List[str],
        provider: Optional[LLMProvider] = None
    ) -> List[List[float]]:
        """Generate embeddings for texts"""
        provider = provider or self.default_provider
        
        if provider == LLMProvider.OPENAI and self.openai_client:
            return await self._openai_embeddings(texts)
        elif provider == LLMProvider.ANTHROPIC:
            # Anthropic doesn't have embeddings API, use OpenAI as fallback
            if self.openai_client:
                return await self._openai_embeddings(texts)
            else:
                raise ValueError("No embeddings provider available")
        else:
            raise ValueError(f"Provider {provider} not available for embeddings")
    
    async def _openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using OpenAI"""
        response = await self.openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=texts
        )
        
        return [embedding.embedding for embedding in response.data]
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text"""
        prompt = f"""
        Analyze the sentiment of the following text and provide a JSON response with:
        - sentiment: positive/negative/neutral
        - confidence: 0-1
        - emotions: list of detected emotions
        - reasoning: brief explanation
        
        Text: {text}
        """
        
        response = await self.generate_completion(
            prompt,
            system_prompt="You are an expert at sentiment analysis. Always respond with valid JSON."
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "sentiment": "neutral",
                "confidence": 0.5,
                "emotions": [],
                "reasoning": "Failed to parse sentiment analysis"
            }
    
    async def extract_tasks(self, text: str) -> List[Dict[str, Any]]:
        """Extract actionable tasks from text"""
        prompt = f"""
        Extract actionable tasks from the following text. Return a JSON array where each task has:
        - task: the task description
        - priority: high/medium/low
        - due_date: estimated date or null
        - category: work/personal/health/etc
        
        Text: {text}
        """
        
        response = await self.generate_completion(
            prompt,
            system_prompt="You are an expert at extracting actionable tasks from text. Always respond with valid JSON."
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return []
    
    async def generate_workout_plan(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate personalized workout plan"""
        prompt = f"""
        Generate a personalized workout plan based on this context:
        {json.dumps(context, indent=2)}
        
        Return JSON with:
        - type: workout type
        - duration_minutes: estimated duration
        - exercises: array of exercises with sets/reps
        - intensity: 1-10 scale
        - notes: any special instructions
        - rpe: expected rate of perceived exertion
        """
        
        response = await self.generate_completion(
            prompt,
            system_prompt="You are a certified personal trainer and exercise physiologist. Create safe, effective workouts.",
            temperature=0.8
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "type": "rest",
                "duration_minutes": 30,
                "exercises": [],
                "intensity": 3,
                "notes": "Rest and recovery recommended",
                "rpe": 3
            }
    
    async def generate_daily_plan(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate daily plan based on user context"""
        prompt = f"""
        Generate a comprehensive daily plan based on this user context:
        {json.dumps(context, indent=2)}
        
        Return JSON with:
        - priorities: top 3-5 priorities for the day
        - schedule: time-blocked schedule
        - focus_areas: key areas to focus on
        - recommendations: actionable recommendations
        - time_blocks: structured time blocks with activities
        """
        
        response = await self.generate_completion(
            prompt,
            system_prompt="You are an expert life coach and productivity consultant. Create practical, achievable daily plans.",
            temperature=0.7
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "priorities": ["Review daily goals", "Focus on key project", "Maintain health routines"],
                "schedule": {},
                "focus_areas": ["productivity", "health", "relationships"],
                "recommendations": ["Start with most important task", "Take regular breaks"],
                "time_blocks": []
            }
    
    def is_available(self, provider: LLMProvider) -> bool:
        """Check if provider is available"""
        if provider == LLMProvider.OPENAI:
            return self.openai_client is not None
        elif provider == LLMProvider.ANTHROPIC:
            return self.anthropic_client is not None
        return False
    
    def get_available_providers(self) -> List[LLMProvider]:
        """Get list of available providers"""
        providers = []
        if self.openai_client:
            providers.append(LLMProvider.OPENAI)
        if self.anthropic_client:
            providers.append(LLMProvider.ANTHROPIC)
        return providers