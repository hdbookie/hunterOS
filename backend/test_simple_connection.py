#!/usr/bin/env python3
"""
Simple connection test - copy the exact connection string from Supabase
"""

import asyncio
import asyncpg
from colorama import init, Fore, Style

init(autoreset=True)

async def test_exact_string():
    """Test with exact connection string from Supabase"""
    
    print(f"\n{Fore.CYAN}=== Simple Database Connection Test ==={Style.RESET_ALL}")
    print("=" * 60)
    
    # Copy the EXACT connection string from Supabase dashboard
    # Go to: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/database
    # Click on the "URI" tab and copy the connection string
    
    connection_string = input(f"\n{Fore.YELLOW}Paste the complete connection string from Supabase URI tab:{Style.RESET_ALL}\n")
    
    if not connection_string or connection_string == "":
        print(f"{Fore.RED}No connection string provided{Style.RESET_ALL}")
        return
    
    try:
        print(f"\n{Fore.CYAN}Testing connection...{Style.RESET_ALL}")
        conn = await asyncpg.connect(connection_string, timeout=10)
        
        # Test basic query
        db_name = await conn.fetchval("SELECT current_database()")
        print(f"{Fore.GREEN}✅ Connected to database: {db_name}{Style.RESET_ALL}")
        
        # Check tables
        tables = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        )
        print(f"{Fore.GREEN}✅ Found {len(tables)} tables{Style.RESET_ALL}")
        
        # Check pgvector
        has_vector = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
        )
        
        if has_vector:
            print(f"{Fore.GREEN}✅ pgvector extension is installed{Style.RESET_ALL}")
        else:
            print(f"{Fore.YELLOW}⚠️  pgvector not installed, installing...{Style.RESET_ALL}")
            try:
                await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
                print(f"{Fore.GREEN}✅ pgvector installed successfully{Style.RESET_ALL}")
            except Exception as e:
                print(f"{Fore.YELLOW}Note: {e}{Style.RESET_ALL}")
        
        await conn.close()
        
        # Update .env file
        print(f"\n{Fore.CYAN}Updating .env file...{Style.RESET_ALL}")
        
        with open('.env', 'r') as f:
            lines = f.readlines()
        
        updated = []
        for line in lines:
            if line.startswith('DATABASE_URL='):
                updated.append(f'DATABASE_URL={connection_string}\n')
                print(f"✅ Updated DATABASE_URL")
            else:
                updated.append(line)
        
        with open('.env', 'w') as f:
            f.writelines(updated)
        
        print(f"\n{Fore.GREEN}🎉 SUCCESS! Database configured!{Style.RESET_ALL}")
        print(f"\n{Fore.YELLOW}Next steps:{Style.RESET_ALL}")
        print(f"1. Get the anon key from: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api")
        print(f"2. Update SUPABASE_ANON_KEY in .env")
        print(f"3. Run: python test_full_system.py")
        
    except Exception as e:
        print(f"\n{Fore.RED}❌ Connection failed:{Style.RESET_ALL}")
        print(f"{str(e)}")
        print(f"\n{Fore.YELLOW}Please check:{Style.RESET_ALL}")
        print(f"1. You copied the complete connection string from the URI tab")
        print(f"2. The password in the string is correct")
        print(f"3. The project is active in Supabase")

if __name__ == "__main__":
    asyncio.run(test_exact_string())