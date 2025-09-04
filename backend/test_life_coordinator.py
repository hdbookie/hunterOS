#!/usr/bin/env python3
"""
Test the integrated Life Coordinator system
"""

import asyncio
import sys
import os
sys.path.append('.')

from agents.life_coordinator import LifeCoordinatorAgent
from database.connection import DatabaseConnection
from memory.memory_manager import MemoryManagerV2

async def test_life_coordinator():
    """Test the complete Life Coordinator system"""
    print("🚀 Testing Life Coordinator Integration...")
    
    # Initialize dependencies
    db = DatabaseConnection()
    memory = MemoryManagerV2()
    
    try:
        await db.connect()
        print("✅ Database connected")
    except Exception as e:
        print(f"⚠️ Database connection failed: {e}, continuing...")
    
    # Initialize Life Coordinator with test user
    test_user_id = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    coordinator = LifeCoordinatorAgent(
        database_client=db,
        memory_manager=memory,
        user_id=test_user_id
    )
    
    print(f"✅ Life Coordinator initialized with user: {test_user_id}")
    print(f"📊 System Context: {len(coordinator._system_context.get('activated_agents', []))} activated agents")
    print(f"🤖 Real Agent Instances: {list(coordinator._sub_agents.keys())}")
    
    # Test 1: Simple greeting (should use direct response)
    print("\n🧪 Test 1: Simple Greeting")
    try:
        result = await coordinator.execute({
            "user_message": "Hello! How are you?",
            "conversation_context": "Starting conversation",
            "user_id": test_user_id
        })
        print(f"✅ Response: {result.get('output', 'No output')}")
        print(f"📈 Processing Mode: {result.get('processing_mode', 'Unknown')}")
    except Exception as e:
        print(f"❌ Test 1 failed: {e}")
    
    # Test 2: Fitness query (should delegate to fitness coach if available)
    print("\n🧪 Test 2: Fitness Query")
    try:
        result = await coordinator.execute({
            "user_message": "I want to create a workout routine for strength training",
            "conversation_context": "User asking for fitness help",
            "user_id": test_user_id
        })
        print(f"✅ Response: {result.get('output', 'No output')[:200]}...")
        print(f"📈 Processing Mode: {result.get('processing_mode', 'Unknown')}")
        if result.get('tools_used'):
            print(f"🛠️ Tools Used: {result.get('tools_used')}")
    except Exception as e:
        print(f"❌ Test 2 failed: {e}")
    
    # Test 3: Priority query (should use coordination tools)
    print("\n🧪 Test 3: Priority/Planning Query")
    try:
        result = await coordinator.execute({
            "user_message": "Help me prioritize my tasks for today - I have a meeting, workout, and coding work",
            "conversation_context": "User needs task prioritization",
            "user_id": test_user_id
        })
        print(f"✅ Response: {result.get('output', 'No output')[:200]}...")
        print(f"📈 Processing Mode: {result.get('processing_mode', 'Unknown')}")
        if result.get('tools_used'):
            print(f"🛠️ Tools Used: {result.get('tools_used')}")
    except Exception as e:
        print(f"❌ Test 3 failed: {e}")
    
    print("\n🎉 Testing complete!")
    
    # Cleanup
    try:
        await db.disconnect()
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_life_coordinator())