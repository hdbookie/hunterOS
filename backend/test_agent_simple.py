#!/usr/bin/env python3
"""
Simple agent test
"""

import asyncio
from agents.fitness_coach_v2 import FitnessCoachAgent
from database.connection import DatabaseConnection
from memory.memory_manager import MemoryManagerV2 as MemoryManager
from colorama import init, Fore, Style

init(autoreset=True)

async def test_agent():
    print(f"\n{Fore.CYAN}Testing Agent Creation{Style.RESET_ALL}")
    print("=" * 60)
    
    try:
        # Create database connection
        db = DatabaseConnection()
        await db.connect()
        print(f"{Fore.GREEN}✅ Database connected{Style.RESET_ALL}")
        
        # Create memory manager
        memory = MemoryManager(db)
        print(f"{Fore.GREEN}✅ Memory manager created{Style.RESET_ALL}")
        
        # Create agent
        print(f"{Fore.YELLOW}Creating fitness coach agent...{Style.RESET_ALL}")
        fitness_coach = FitnessCoachAgent(db, memory)
        print(f"{Fore.GREEN}✅ Agent created successfully!{Style.RESET_ALL}")
        
        # Test a simple task
        print(f"\n{Fore.YELLOW}Testing agent task...{Style.RESET_ALL}")
        result = fitness_coach.execute("Generate a simple morning workout")
        print(f"{Fore.GREEN}✅ Agent executed task{Style.RESET_ALL}")
        print(f"Result: {result[:200]}..." if len(str(result)) > 200 else f"Result: {result}")
        
        await db.close()
        
    except Exception as e:
        print(f"{Fore.RED}❌ Error: {e}{Style.RESET_ALL}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_agent())