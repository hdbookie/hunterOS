#!/usr/bin/env python3
"""
Comprehensive test suite for HunterOS agents
"""

import pytest
import asyncio
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.fitness_coach import FitnessCoachAgent
from agents.life_coordinator import LifeCoordinatorAgent
from agents.schedule_manager import ScheduleManagerAgent
from crews.daily_crew import MorningPlanningCrew
from database.connection import DatabaseConnection
from memory.memory_manager import MemoryManagerV2, MemoryType, MemoryPriority

# Test fixtures
@pytest.fixture
async def mock_db():
    """Create mock database client"""
    db = AsyncMock(spec=DatabaseConnection)
    
    # Mock user data
    db.fetch.return_value = [{
        'id': 'test-user-id',
        'name': 'Test User',
        'email': 'test@example.com',
        'timezone': 'America/Los_Angeles'
    }]
    
    # Mock readiness data
    db.fetchrow.return_value = {
        'id': 'readiness-id',
        'user_id': 'test-user-id',
        'hrv_score': 65,
        'sleep_score': 85,
        'recovery_score': 75,
        'date': datetime.now().date()
    }
    
    return db

@pytest.fixture
async def mock_memory():
    """Create mock memory manager"""
    memory = AsyncMock(spec=MemoryManagerV2)
    memory.add_memory.return_value = "memory-id-123"
    memory.recall.return_value = [
        {
            "id": "mem1",
            "content": "Previous workout was high intensity",
            "importance": 0.8,
            "relevance": 0.9
        }
    ]
    return memory

@pytest.fixture
def fitness_coach(mock_db, mock_memory):
    """Create fitness coach agent"""
    return FitnessCoachAgent(mock_db, mock_memory)

@pytest.fixture
def life_coordinator(mock_db, mock_memory):
    """Create life coordinator agent"""
    return LifeCoordinatorAgent(mock_db, mock_memory)

@pytest.fixture
def schedule_manager(mock_db, mock_memory):
    """Create schedule manager agent"""
    return ScheduleManagerAgent(mock_db, mock_memory)

class TestFitnessCoach:
    """Test Fitness Coach Agent"""
    
    @pytest.mark.asyncio
    async def test_generate_workout_moderate_readiness(self, fitness_coach, mock_db):
        """Test workout generation with moderate readiness"""
        # Setup
        mock_db.fetchrow.return_value = {
            'hrv_score': 65,
            'sleep_score': 70,
            'recovery_score': 68
        }
        
        # Execute
        workout = await fitness_coach.generate_workout("test-user-id")
        
        # Verify
        assert workout is not None
        assert workout['intensity'] == 'moderate'
        assert workout['type'] in ['upper', 'lower', 'cardio', 'recovery']
        assert 30 <= workout['duration_minutes'] <= 60
        assert workout['exercises'] is not None
        assert len(workout['exercises']) > 0
    
    @pytest.mark.asyncio
    async def test_generate_workout_low_readiness(self, fitness_coach, mock_db):
        """Test workout generation with low readiness"""
        # Setup
        mock_db.fetchrow.return_value = {
            'hrv_score': 45,
            'sleep_score': 50,
            'recovery_score': 48
        }
        
        # Execute
        workout = await fitness_coach.generate_workout("test-user-id")
        
        # Verify
        assert workout['intensity'] == 'recovery'
        assert workout['type'] == 'recovery'
        assert workout['duration_minutes'] <= 45
    
    @pytest.mark.asyncio
    async def test_memory_integration(self, fitness_coach, mock_memory):
        """Test memory storage during workout generation"""
        # Execute
        workout = await fitness_coach.generate_workout("test-user-id")
        
        # Verify memory was stored
        mock_memory.add_memory.assert_called()
        call_args = mock_memory.add_memory.call_args
        assert 'fitness_coach' in call_args[0][0]  # agent name
        assert 'workout' in call_args[0][1].lower()  # content

class TestLifeCoordinator:
    """Test Life Coordinator Agent"""
    
    @pytest.mark.asyncio
    async def test_analyze_context(self, life_coordinator, mock_db):
        """Test context analysis"""
        # Setup mock data
        mock_db.fetch.side_effect = [
            # Tasks
            [
                {'title': 'Complete project', 'priority': 'high', 'due_date': datetime.now() + timedelta(days=1)},
                {'title': 'Review code', 'priority': 'medium', 'due_date': datetime.now() + timedelta(days=2)}
            ],
            # Calendar events
            [
                {'title': 'Team meeting', 'start_time': datetime.now() + timedelta(hours=2)},
                {'title': 'Client call', 'start_time': datetime.now() + timedelta(hours=4)}
            ],
            # Goals
            [
                {'title': 'Fitness goal', 'progress': 60, 'target_date': datetime.now() + timedelta(days=30)}
            ]
        ]
        
        # Execute
        context = await life_coordinator.analyze_daily_context("test-user-id")
        
        # Verify
        assert context is not None
        assert 'priorities' in context
        assert 'focus_areas' in context
        assert 'recommendations' in context
        assert len(context['priorities']) > 0
    
    @pytest.mark.asyncio
    async def test_priority_calculation(self, life_coordinator):
        """Test priority calculation logic"""
        tasks = [
            {'title': 'Urgent task', 'priority': 'high', 'due_date': datetime.now()},
            {'title': 'Normal task', 'priority': 'medium', 'due_date': datetime.now() + timedelta(days=7)},
            {'title': 'Low priority', 'priority': 'low', 'due_date': datetime.now() + timedelta(days=14)}
        ]
        
        priorities = life_coordinator._calculate_priorities(tasks)
        
        assert priorities[0]['title'] == 'Urgent task'
        assert priorities[0]['score'] > priorities[1]['score']

class TestScheduleManager:
    """Test Schedule Manager Agent"""
    
    @pytest.mark.asyncio
    async def test_optimize_schedule(self, schedule_manager, mock_db):
        """Test schedule optimization"""
        # Setup
        mock_db.fetch.return_value = [
            {
                'id': 'event1',
                'title': 'Morning meeting',
                'start_time': datetime.now().replace(hour=9, minute=0),
                'end_time': datetime.now().replace(hour=10, minute=0),
                'type': 'meeting'
            },
            {
                'id': 'event2',
                'title': 'Lunch',
                'start_time': datetime.now().replace(hour=12, minute=0),
                'end_time': datetime.now().replace(hour=13, minute=0),
                'type': 'personal'
            }
        ]
        
        # Execute
        schedule = await schedule_manager.optimize_daily_schedule(
            "test-user-id",
            workout={'duration_minutes': 45, 'optimal_time': 'morning'},
            priorities=['Complete project', 'Review code']
        )
        
        # Verify
        assert schedule is not None
        assert 'time_blocks' in schedule
        assert 'conflicts' in schedule
        assert 'suggestions' in schedule
    
    @pytest.mark.asyncio
    async def test_conflict_detection(self, schedule_manager):
        """Test schedule conflict detection"""
        events = [
            {
                'start_time': datetime.now().replace(hour=9, minute=0),
                'end_time': datetime.now().replace(hour=10, minute=0),
                'title': 'Meeting 1'
            },
            {
                'start_time': datetime.now().replace(hour=9, minute=30),
                'end_time': datetime.now().replace(hour=10, minute=30),
                'title': 'Meeting 2'
            }
        ]
        
        conflicts = schedule_manager._detect_conflicts(events)
        
        assert len(conflicts) > 0
        assert 'Meeting 1' in conflicts[0]
        assert 'Meeting 2' in conflicts[0]

class TestMorningPlanningCrew:
    """Test the complete morning planning crew"""
    
    @pytest.mark.asyncio
    async def test_crew_execution(self, mock_db, mock_memory):
        """Test full crew execution"""
        # Skip if no OpenAI key
        if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "your_openai_api_key_here":
            pytest.skip("OpenAI API key not configured")
        
        crew = MorningPlanningCrew(mock_db, mock_memory)
        
        # Execute with mock LLM if needed
        with patch('crewai.Agent._execute') as mock_execute:
            mock_execute.return_value = "Test plan generated"
            
            result = await crew.run("test-user-id")
            
            assert result is not None
            assert 'daily_plan' in result

class TestMemoryManager:
    """Test Memory Management System"""
    
    @pytest.mark.asyncio
    async def test_memory_compression(self):
        """Test memory compression when threshold reached"""
        memory_manager = MemoryManagerV2()
        memory_manager.compression_threshold = 3  # Low threshold for testing
        
        # Add multiple memories
        for i in range(5):
            await memory_manager.add_memory(
                agent="test_agent",
                content=f"Memory {i}: Test content about workout",
                importance=0.5,
                memory_type=MemoryType.EPISODIC
            )
        
        # Check compression occurred
        assert len(memory_manager.short_term["test_agent"]) < 5
        assert len(memory_manager.long_term["test_agent"]) > 0
    
    @pytest.mark.asyncio
    async def test_memory_recall(self):
        """Test memory recall with relevance scoring"""
        memory_manager = MemoryManagerV2()
        
        # Add memories
        await memory_manager.add_memory(
            agent="fitness_coach",
            content="High intensity workout completed successfully",
            importance=0.8
        )
        await memory_manager.add_memory(
            agent="fitness_coach",
            content="Recovery day with light stretching",
            importance=0.6
        )
        await memory_manager.add_memory(
            agent="life_coordinator",
            content="Important project deadline tomorrow",
            importance=0.9
        )
        
        # Recall workout-related memories
        memories = await memory_manager.recall(
            query="workout intensity",
            agent="fitness_coach",
            limit=2
        )
        
        assert len(memories) <= 2
        assert any("intensity" in m["content"].lower() for m in memories)
    
    @pytest.mark.asyncio
    async def test_memory_pruning(self):
        """Test automatic memory pruning"""
        memory_manager = MemoryManagerV2()
        memory_manager.prune_threshold = 0.4
        
        # Add old, low-importance memory
        old_memory = {
            "id": "old-mem",
            "agent": "test",
            "content": "Old unimportant data",
            "importance": 0.2,
            "created_at": (datetime.now() - timedelta(days=40)).isoformat(),
            "access_count": 0
        }
        
        memory_manager.short_term["test"].append(old_memory)
        
        # Trigger pruning
        await memory_manager._prune_memories("test")
        
        # Verify old memory was removed
        assert old_memory not in memory_manager.short_term["test"]

@pytest.mark.asyncio
async def test_integration_workflow():
    """Test complete integration workflow"""
    # This test requires all components to be configured
    if not all([
        os.getenv("SUPABASE_URL"),
        os.getenv("SUPABASE_ANON_KEY"),
        os.getenv("OPENAI_API_KEY") != "your_openai_api_key_here"
    ]):
        pytest.skip("Integration test requires full configuration")
    
    # Initialize real connections
    db = DatabaseConnection(
        os.getenv("SUPABASE_URL"),
        os.getenv("SUPABASE_ANON_KEY")
    )
    await db.connect()
    
    memory = MemoryManagerV2(db)
    
    # Test workflow
    fitness_coach = FitnessCoachAgent(db, memory)
    workout = await fitness_coach.generate_workout("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")
    
    assert workout is not None
    assert workout['type'] in ['upper', 'lower', 'full', 'cardio', 'recovery']
    
    await db.close()

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])