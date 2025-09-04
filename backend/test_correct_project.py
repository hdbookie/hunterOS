#!/usr/bin/env python3
"""
Test with the correct project reference from dashboard
"""

import asyncio
import asyncpg
from urllib.parse import quote_plus
from colorama import init, Fore, Style

init(autoreset=True)

async def test_connection(url_format, description):
    """Test a specific connection format"""
    try:
        print(f"  {description}")
        print(f"  Testing...")
        conn = await asyncpg.connect(url_format, timeout=10)
        result = await conn.fetchval("SELECT current_database()")
        
        # Check pgvector
        has_vector = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
        )
        
        await conn.close()
        print(f"  {Fore.GREEN}✅ SUCCESS! Connected to: {result}{Style.RESET_ALL}")
        if has_vector:
            print(f"  {Fore.GREEN}✅ pgvector is installed{Style.RESET_ALL}")
        else:
            print(f"  {Fore.YELLOW}⚠️  pgvector not found - installing...{Style.RESET_ALL}")
            # Try to install pgvector
            conn = await asyncpg.connect(url_format, timeout=10)
            try:
                await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
                print(f"  {Fore.GREEN}✅ pgvector installed!{Style.RESET_ALL}")
            except Exception as e:
                print(f"  {Fore.YELLOW}Could not install pgvector: {e}{Style.RESET_ALL}")
            await conn.close()
        return True, url_format
    except Exception as e:
        error_msg = str(e)
        print(f"  {Fore.RED}❌ {error_msg[:80]}{Style.RESET_ALL}")
        return False, None

async def main():
    password = "BifeBluEBa1$"
    encoded_password = quote_plus(password)
    
    print(f"\n{Fore.CYAN}Testing with correct project reference: cgsmfhgzddnkpaeyvhyq{Style.RESET_ALL}")
    print(f"Password: {password}")
    print("=" * 60)
    
    # Test formats for the correct project
    formats = [
        # Direct connection (as shown in dashboard)
        (f"postgresql://postgres:{password}@db.cgsmfhgzddnkpaeyvhyq.supabase.co:5432/postgres",
         "Direct connection (from dashboard)"),
        
        # São Paulo pooler with correct project ref
        (f"postgresql://postgres.cgsmfhgzddnkpaeyvhyq:{password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres",
         "São Paulo Pooler"),
         
        # US West pooler as fallback
        (f"postgresql://postgres.cgsmfhgzddnkpaeyvhyq:{password}@aws-0-us-west-1.pooler.supabase.com:6543/postgres",
         "US West Pooler"),
    ]
    
    print(f"\n{Fore.YELLOW}Testing connections...{Style.RESET_ALL}\n")
    
    for i, (fmt, desc) in enumerate(formats, 1):
        print(f"{Fore.CYAN}Test {i}:{Style.RESET_ALL}")
        success, working_url = await test_connection(fmt, desc)
        if success:
            print(f"\n{Fore.GREEN}🎉 SUCCESS! Found working connection!{Style.RESET_ALL}")
            
            # Update .env with correct Supabase URL too
            print(f"\n{Fore.CYAN}Updating .env file with correct configuration...{Style.RESET_ALL}")
            
            # We need to update the Supabase URL as well
            correct_supabase_url = "https://cgsmfhgzddnkpaeyvhyq.supabase.co"
            
            with open('.env', 'r') as f:
                lines = f.readlines()
            
            with open('.env', 'w') as f:
                for line in lines:
                    if line.startswith('DATABASE_URL='):
                        f.write(f'DATABASE_URL={working_url}\n')
                    elif line.startswith('SUPABASE_URL='):
                        f.write(f'SUPABASE_URL={correct_supabase_url}\n')
                        print(f"  Updated SUPABASE_URL to: {correct_supabase_url}")
                    else:
                        f.write(line)
            
            print(f"{Fore.GREEN}✅ .env updated with correct project configuration!{Style.RESET_ALL}")
            
            # Note about the key
            print(f"\n{Fore.YELLOW}⚠️  Important: You may also need to update SUPABASE_ANON_KEY{Style.RESET_ALL}")
            print(f"Get it from: https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api")
            
            print(f"\n{Fore.CYAN}Now run: python test_full_system.py{Style.RESET_ALL}")
            return
        print()
    
    print(f"\n{Fore.RED}❌ Still not connecting{Style.RESET_ALL}")
    print(f"\n{Fore.YELLOW}Please verify:{Style.RESET_ALL}")
    print(f"1. The password is exactly: {password}")
    print(f"2. You're looking at the right project")
    print(f"3. The password has been saved in Supabase")

if __name__ == "__main__":
    asyncio.run(main())