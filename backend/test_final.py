#!/usr/bin/env python3
"""
Final test with correct project ID
"""

import asyncio
import asyncpg
from colorama import init, Fore, Style

init(autoreset=True)

async def test_connection(url, description):
    """Test a specific connection"""
    try:
        print(f"  {description}")
        conn = await asyncpg.connect(url, timeout=10)
        
        # Test basic query
        result = await conn.fetchval("SELECT current_database()")
        print(f"  {Fore.GREEN}✅ Connected to database: {result}{Style.RESET_ALL}")
        
        # Check pgvector
        has_vector = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
        )
        
        if has_vector:
            print(f"  {Fore.GREEN}✅ pgvector extension is installed{Style.RESET_ALL}")
        else:
            print(f"  {Fore.YELLOW}⚠️  Installing pgvector...{Style.RESET_ALL}")
            try:
                await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
                print(f"  {Fore.GREEN}✅ pgvector installed successfully{Style.RESET_ALL}")
            except Exception as e:
                print(f"  {Fore.YELLOW}Note: {e}{Style.RESET_ALL}")
        
        # Check tables
        tables = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        )
        print(f"  {Fore.GREEN}✅ Found {len(tables)} tables in database{Style.RESET_ALL}")
        
        await conn.close()
        return True, url
        
    except Exception as e:
        print(f"  {Fore.RED}❌ Error: {str(e)[:100]}{Style.RESET_ALL}")
        return False, None

async def main():
    project_id = "cgsmfhgzddnkpaeyvhyq"
    password = "BifeBluEBa1$"
    
    print(f"\n{Fore.CYAN}Testing Project: {project_id}{Style.RESET_ALL}")
    print(f"Password: {password}")
    print("=" * 60)
    
    # Connection strings to test
    connections = [
        # Direct connection
        (f"postgresql://postgres:{password}@db.{project_id}.supabase.co:5432/postgres",
         "Direct connection"),
        
        # São Paulo pooler
        (f"postgresql://postgres.{project_id}:{password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres",
         "São Paulo pooler (port 6543)"),
        
        (f"postgresql://postgres.{project_id}:{password}@aws-0-sa-east-1.pooler.supabase.com:5432/postgres",
         "São Paulo pooler (port 5432)"),
        
        # US West pooler (fallback)
        (f"postgresql://postgres.{project_id}:{password}@aws-0-us-west-1.pooler.supabase.com:6543/postgres",
         "US West pooler"),
    ]
    
    print(f"\n{Fore.YELLOW}Testing {len(connections)} connection methods...{Style.RESET_ALL}\n")
    
    for i, (url, desc) in enumerate(connections, 1):
        print(f"{Fore.CYAN}Test {i}:{Style.RESET_ALL}")
        success, working_url = await test_connection(url, desc)
        
        if success:
            print(f"\n{Fore.GREEN}🎉 SUCCESS! Database connection working!{Style.RESET_ALL}")
            
            # Update .env file
            print(f"\n{Fore.CYAN}Updating .env file...{Style.RESET_ALL}")
            
            supabase_url = f"https://{project_id}.supabase.co"
            
            with open('.env', 'r') as f:
                lines = f.readlines()
            
            updated = []
            for line in lines:
                if line.startswith('DATABASE_URL='):
                    updated.append(f'DATABASE_URL={working_url}\n')
                    print(f"  ✅ Updated DATABASE_URL")
                elif line.startswith('SUPABASE_URL='):
                    updated.append(f'SUPABASE_URL={supabase_url}\n')
                    print(f"  ✅ Updated SUPABASE_URL to: {supabase_url}")
                else:
                    updated.append(line)
            
            with open('.env', 'w') as f:
                f.writelines(updated)
            
            print(f"\n{Fore.GREEN}✅ Configuration updated successfully!{Style.RESET_ALL}")
            
            print(f"\n{Fore.YELLOW}⚠️  Don't forget to update SUPABASE_ANON_KEY!{Style.RESET_ALL}")
            print(f"Get it from: https://app.supabase.com/project/{project_id}/settings/api")
            print(f"Look for 'anon public' key")
            
            print(f"\n{Fore.CYAN}After updating the anon key, run:{Style.RESET_ALL}")
            print(f"python test_full_system.py")
            
            return
        print()
    
    print(f"\n{Fore.RED}❌ Could not connect to database{Style.RESET_ALL}")
    print(f"\n{Fore.YELLOW}Please verify in Supabase dashboard:{Style.RESET_ALL}")
    print(f"1. Project ID is: {project_id}")
    print(f"2. Password was reset to: {password}")
    print(f"3. Check the region in: https://app.supabase.com/project/{project_id}/settings/database")

if __name__ == "__main__":
    asyncio.run(main())