#!/usr/bin/env python3
"""
Test Life Coordinator with manually activated agents
"""

import asyncio
import sys
import os
sys.path.append('.')

from agents.life_coordinator import LifeCoordinatorAgent
from database.connection import DatabaseConnection
from memory.memory_manager import MemoryManagerV2

# Manually import and modify the dev_activations_storage
try:
    from api.unified_agents_router import dev_activations_storage
    print(f"📊 Current activations: {len(dev_activations_storage)}")
    for activation in dev_activations_storage:
        print(f"   - {activation}")
    
    # Check specifically for our test user
    test_user_id = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    user_activations = [a for a in dev_activations_storage if a.get('user_id') == test_user_id]
    print(f"📍 Activations for test user {test_user_id}: {len(user_activations)}")
    for activation in user_activations:
        print(f"   ✓ {activation}")
    
except ImportError:
    print("❌ Could not import dev_activations_storage")

async def test_with_activation():
    """Test Life Coordinator with manually activated agents"""
    print("🚀 Testing Life Coordinator with Activated Agents...")
    
    # Initialize dependencies
    db = DatabaseConnection()
    memory = MemoryManagerV2()
    
    try:
        await db.connect()
        print("✅ Database connected")
    except Exception as e:
        print(f"⚠️ Database connection failed: {e}, continuing...")
    
    # Initialize Life Coordinator
    test_user_id = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    coordinator = LifeCoordinatorAgent(
        database_client=db,
        memory_manager=memory,
        user_id=test_user_id
    )
    
    print(f"✅ Life Coordinator initialized")
    print(f"📊 System Context: {coordinator._system_context}")
    print(f"🤖 Real Agent Instances: {list(coordinator._sub_agents.keys())}")
    
    # Test fitness query with activated agent detection
    print("\n🧪 Test: Fitness Query")
    try:
        result = await coordinator.execute({
            "user_message": "I want to create a workout routine for strength training",
            "conversation_context": "User asking for fitness help",
            "user_id": test_user_id
        })
        print(f"✅ Response: {result.get('output', 'No output')[:300]}...")
        print(f"📈 Processing Mode: {result.get('processing_mode', 'Unknown')}")
        if result.get('tools_used'):
            print(f"🛠️ Tools Used: {result.get('tools_used')}")
        if result.get('agent_actions'):
            print(f"⚡ Agent Actions: {result.get('agent_actions')}")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎉 Testing complete!")
    
    # Cleanup
    try:
        await db.disconnect()
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_with_activation())