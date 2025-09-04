#!/usr/bin/env python3
"""
Quick database connection test
Usage: python quick_db_test.py "your_password"
"""

import asyncio
import asyncpg
import sys
from colorama import init, Fore, Style

init(autoreset=True)

async def test_connection(password):
    """Test database connection with given password"""
    # Try pooler connection with port 5432 (standard PostgreSQL port)
    db_url = f"postgresql://postgres.dizuhwkanbofrhrjbssd:{password}@aws-0-us-west-1.pooler.supabase.com:5432/postgres"
    
    try:
        print(f"Testing connection with provided password...")
        conn = await asyncpg.connect(db_url, timeout=10)
        
        # Test query
        result = await conn.fetchval("SELECT current_database()")
        print(f"{Fore.GREEN}✅ SUCCESS! Connected to database: {result}{Style.RESET_ALL}")
        
        # Check pgvector
        has_vector = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
        )
        
        if has_vector:
            print(f"{Fore.GREEN}✅ pgvector extension is installed{Style.RESET_ALL}")
        else:
            print(f"{Fore.YELLOW}⚠️  pgvector not found - installing...{Style.RESET_ALL}")
            try:
                await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
                print(f"{Fore.GREEN}✅ pgvector extension installed{Style.RESET_ALL}")
            except Exception as e:
                print(f"{Fore.YELLOW}⚠️  Could not install pgvector: {e}{Style.RESET_ALL}")
        
        await conn.close()
        
        # Update .env file
        print(f"\n{Fore.CYAN}Updating .env file...{Style.RESET_ALL}")
        with open('.env', 'r') as f:
            lines = f.readlines()
        
        with open('.env', 'w') as f:
            for line in lines:
                if line.startswith('DATABASE_URL='):
                    f.write(f'DATABASE_URL={db_url}\n')
                else:
                    f.write(line)
        
        print(f"{Fore.GREEN}✅ .env file updated successfully!{Style.RESET_ALL}")
        return True
        
    except asyncpg.exceptions.InvalidPasswordError:
        print(f"{Fore.RED}❌ Invalid password{Style.RESET_ALL}")
        return False
    except Exception as e:
        print(f"{Fore.RED}❌ Connection failed: {str(e)}{Style.RESET_ALL}")
        return False

async def main():
    if len(sys.argv) < 2:
        print(f"{Fore.YELLOW}Usage: python quick_db_test.py \"your_password\"{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Or try: python quick_db_test.py test{Style.RESET_ALL}")
        sys.exit(1)
    
    password = sys.argv[1]
    success = await test_connection(password)
    
    if success:
        print(f"\n{Fore.GREEN}🎉 Database configured successfully!{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Now run: python test_full_system.py{Style.RESET_ALL}")
    else:
        print(f"\n{Fore.YELLOW}Try your other password or reset it in Supabase Dashboard{Style.RESET_ALL}")

if __name__ == "__main__":
    asyncio.run(main())