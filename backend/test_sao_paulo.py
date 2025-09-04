#!/usr/bin/env python3
"""
Test São Paulo region connection with URL encoding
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
            print(f"  {Fore.YELLOW}⚠️  pgvector not found - will install{Style.RESET_ALL}")
        return True, url_format
    except Exception as e:
        error_msg = str(e)
        print(f"  {Fore.RED}❌ {error_msg[:80]}{Style.RESET_ALL}")
        return False, None

async def main():
    raw_password = "BifeBluEBa1$"
    # URL encode the password to handle special characters
    encoded_password = quote_plus(raw_password)
    
    print(f"\n{Fore.CYAN}Testing São Paulo region connections{Style.RESET_ALL}")
    print(f"Password: {raw_password}")
    print(f"Encoded: {encoded_password}")
    print("=" * 60)
    
    # São Paulo region formats
    formats = [
        (f"postgresql://postgres.dizuhwkanbofrhrjbssd:{encoded_password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres",
         "São Paulo Pooler (port 6543) - URL encoded"),
        
        (f"postgresql://postgres.dizuhwkanbofrhrjbssd:{raw_password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres",
         "São Paulo Pooler (port 6543) - raw password"),
         
        (f"postgresql://postgres.dizuhwkanbofrhrjbssd:{encoded_password}@aws-0-sa-east-1.pooler.supabase.com:5432/postgres",
         "São Paulo Pooler (port 5432) - URL encoded"),
         
        (f"postgresql://postgres.dizuhwkanbofrhrjbssd:{encoded_password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?pgbouncer=true",
         "São Paulo Pooler with pgbouncer flag"),
    ]
    
    print(f"\n{Fore.YELLOW}Testing {len(formats)} connection formats...{Style.RESET_ALL}\n")
    
    for i, (fmt, desc) in enumerate(formats, 1):
        print(f"{Fore.CYAN}Format {i}:{Style.RESET_ALL}")
        success, working_url = await test_connection(fmt, desc)
        if success:
            print(f"\n{Fore.GREEN}🎉 SUCCESS! Found working connection!{Style.RESET_ALL}")
            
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
    
    print(f"\n{Fore.RED}❌ Connection still failing{Style.RESET_ALL}")
    print(f"\n{Fore.YELLOW}Please check your Supabase dashboard:{Style.RESET_ALL}")
    print(f"https://app.supabase.com/project/dizuhwkanbofrhrjbssd/settings/database")
    print("\nCopy the exact connection string from the 'URI' tab")

if __name__ == "__main__":
    asyncio.run(main())