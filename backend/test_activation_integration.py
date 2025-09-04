#!/usr/bin/env python3
"""
Test Life Coordinator integration with activated agents via HTTP API
"""

import asyncio
import sys
import os
import requests
import json
sys.path.append('.')

from agents.life_coordinator import LifeCoordinatorAgent
from database.connection import DatabaseConnection
from memory.memory_manager import MemoryManagerV2

async def test_activation_integration():
    """Test Life Coordinator integration with activated agents"""
    print("🚀 Testing Life Coordinator Integration with HTTP API...")
    
    # Constants
    test_user_id = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    base_url = "http://localhost:8000"
    
    # Step 1: Activate fitness coach via API
    print("\n📋 Step 1: Activating Fitness Coach")
    activation_response = requests.post(
        f"{base_url}/api/unified-agents/activate/fitness-coach",
        json={
            "priority": 5,
            "reason": "Integration test activation",
            "user_id": test_user_id
        }
    )
    
    if activation_response.status_code == 200:
        activation_data = activation_response.json()
        print(f"✅ Fitness Coach activated: {activation_data['message']}")
        print(f"   Activation ID: {activation_data['activation_id']}")
    else:
        print(f"❌ Failed to activate fitness coach: {activation_response.text}")
        return
    
    # Step 2: Verify activation via API
    print("\n📋 Step 2: Verifying Activation")
    my_agents_response = requests.get(
        f"{base_url}/api/unified-agents/my-agents",
        headers={"user_id": test_user_id}
    )
    
    if my_agents_response.status_code == 200:
        my_agents_data = my_agents_response.json()
        print(f"✅ Found {my_agents_data['total']} activated agents")
        for agent in my_agents_data['agents']:
            print(f"   - {agent['name']} ({agent['agent_id']})")
    else:
        print(f"❌ Failed to get activated agents: {my_agents_response.text}")
        return
    
    # Step 3: Test Life Coordinator via Chat API
    print("\n📋 Step 3: Testing Life Coordinator Chat")
    
    # Initialize dependencies
    db = DatabaseConnection()
    memory = MemoryManagerV2()
    
    try:
        await db.connect()
        print("✅ Database connected")
    except Exception as e:
        print(f"⚠️ Database connection failed: {e}, continuing...")
    
    # Test via Chat API
    chat_response = requests.post(
        f"{base_url}/chat/websocket-test",
        json={
            "message": "I want to create a workout routine for strength training",
            "user_id": test_user_id
        }
    )
    
    if chat_response.status_code == 200:
        chat_data = chat_response.json()
        print(f"✅ Chat Response: {chat_data.get('response', 'No response')[:200]}...")
        print(f"📈 Processing Mode: {chat_data.get('processing_mode', 'Unknown')}")
        if chat_data.get('activated_agents'):
            print(f"🤖 Detected Agents: {chat_data.get('activated_agents')}")
    else:
        print(f"❌ Chat API failed: {chat_response.text}")
    
    # Step 4: Test Direct Life Coordinator Instance
    print("\n📋 Step 4: Testing Direct Life Coordinator Instance")
    
    coordinator = LifeCoordinatorAgent(
        database_client=db,
        memory_manager=memory,
        user_id=test_user_id
    )
    
    print(f"✅ Life Coordinator initialized")
    print(f"📊 System Context: {coordinator._system_context}")
    print(f"🤖 Real Agent Instances: {list(coordinator._sub_agents.keys())}")
    
    # Test fitness query
    try:
        result = await coordinator.execute({
            "user_message": "I want to create a workout routine for strength training",
            "conversation_context": "User asking for fitness help",
            "user_id": test_user_id
        })
        print(f"✅ Direct Test Response: {result.get('output', 'No output')[:200]}...")
        print(f"📈 Processing Mode: {result.get('processing_mode', 'Unknown')}")
        if result.get('tools_used'):
            print(f"🛠️ Tools Used: {result.get('tools_used')}")
    except Exception as e:
        print(f"❌ Direct test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎉 Integration testing complete!")
    
    # Cleanup
    try:
        await db.disconnect()
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_activation_integration())