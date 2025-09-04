#!/usr/bin/env python3
"""
Test all possible database connection formats
"""

import asyncio
import asyncpg
from colorama import init, Fore, Style

init(autoreset=True)

async def test_connection(url_format, password):
    """Test a specific connection format"""
    try:
        print(f"  Testing: {url_format[:50]}...")
        conn = await asyncpg.connect(url_format, timeout=10)
        result = await conn.fetchval("SELECT current_database()")
        await conn.close()
        print(f"  {Fore.GREEN}✅ SUCCESS! Connected to: {result}{Style.RESET_ALL}")
        return True, url_format
    except Exception as e:
        error_msg = str(e)
        if "password authentication failed" in error_msg.lower():
            print(f"  {Fore.RED}❌ Wrong password{Style.RESET_ALL}")
        elif "tenant" in error_msg.lower():
            print(f"  {Fore.YELLOW}❌ Tenant/user issue{Style.RESET_ALL}")
        else:
            print(f"  {Fore.RED}❌ {error_msg[:60]}{Style.RESET_ALL}")
        return False, None

async def main():
    password = "BifeBluEBa1$"
    
    print(f"\n{Fore.CYAN}Testing password: {password}{Style.RESET_ALL}")
    print("=" * 60)
    
    # All possible connection formats
    formats = [
        # São Paulo region pooler connections
        f"postgresql://postgres.dizuhwkanbofrhrjbssd:{password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres",
        f"postgresql://postgres.dizuhwkanbofrhrjbssd:{password}@aws-0-sa-east-1.pooler.supabase.com:5432/postgres",
        
        # São Paulo with pgbouncer flag
        f"postgresql://postgres.dizuhwkanbofrhrjbssd:{password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?pgbouncer=true",
        
        # Direct connections
        f"postgresql://postgres:{password}@db.dizuhwkanbofrhrjbssd.supabase.co:5432/postgres",
        f"postgresql://postgres:{password}@db.dizuhwkanbofrhrjbssd.supabase.co:6543/postgres",
        
        # Try US West as fallback
        f"postgresql://postgres.dizuhwkanbofrhrjbssd:{password}@aws-0-us-west-1.pooler.supabase.com:6543/postgres",
        
        # With explicit sslmode
        f"postgresql://postgres:{password}@db.dizuhwkanbofrhrjbssd.supabase.co:5432/postgres?sslmode=require",
        f"postgresql://postgres.dizuhwkanbofrhrjbssd:{password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?sslmode=require",
    ]
    
    print(f"\n{Fore.YELLOW}Testing {len(formats)} connection formats...{Style.RESET_ALL}\n")
    
    for i, fmt in enumerate(formats, 1):
        print(f"{Fore.CYAN}Format {i}:{Style.RESET_ALL}")
        success, working_url = await test_connection(fmt, password)
        if success:
            print(f"\n{Fore.GREEN}🎉 SUCCESS! Found working connection!{Style.RESET_ALL}")
            print(f"\n{Fore.CYAN}Working DATABASE_URL:{Style.RESET_ALL}")
            print(working_url)
            
            # Update .env
            print(f"\n{Fore.CYAN}Updating .env file...{Style.RESET_ALL}")
            with open('.env', 'r') as f:
                lines = f.readlines()
            
            with open('.env', 'w') as f:
                for line in lines:
                    if line.startswith('DATABASE_URL='):
                        f.write(f'DATABASE_URL={working_url}\n')
                    else:
                        f.write(line)
            
            print(f"{Fore.GREEN}✅ .env updated!{Style.RESET_ALL}")
            print(f"\n{Fore.CYAN}Now run: python test_full_system.py{Style.RESET_ALL}")
            return
        print()
    
    print(f"\n{Fore.RED}❌ None of the formats worked with password: {password}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}The password might be incorrect or needs to be reset.{Style.RESET_ALL}")

if __name__ == "__main__":
    asyncio.run(main())