#!/usr/bin/env python3
"""
Test Supabase database connection with different passwords
"""

import asyncio
import asyncpg
import sys
from colorama import init, Fore, Style

init(autoreset=True)

async def test_connection(password):
    """Test database connection with given password"""
    # Construct the database URL
    db_url = f"postgresql://postgres:{password}@db.cgsmfhgzddnkpaeyvhyq.supabase.co:5432/postgres"
    
    try:
        print(f"  Testing connection...")
        
        # Try to connect
        conn = await asyncpg.connect(db_url, timeout=10)
        
        # Test basic query
        result = await conn.fetchval("SELECT version()")
        print(f"  {Fore.GREEN}✅ Connection successful!{Style.RESET_ALL}")
        print(f"  PostgreSQL version: {result[:30]}...")
        
        # Check for pgvector extension
        has_vector = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
        )
        
        if has_vector:
            print(f"  {Fore.GREEN}✅ pgvector extension is installed{Style.RESET_ALL}")
        else:
            print(f"  {Fore.YELLOW}⚠️  pgvector extension not found - you may need to enable it{Style.RESET_ALL}")
        
        await conn.close()
        return True, password
        
    except asyncpg.exceptions.InvalidPasswordError:
        print(f"  {Fore.RED}❌ Invalid password{Style.RESET_ALL}")
        return False, None
    except asyncpg.exceptions.ConnectionDoesNotExistError:
        print(f"  {Fore.RED}❌ Connection failed - check project reference{Style.RESET_ALL}")
        return False, None
    except Exception as e:
        print(f"  {Fore.RED}❌ Error: {str(e)}{Style.RESET_ALL}")
        return False, None

async def main():
    """Main test function"""
    print(f"\n{Fore.CYAN}🔐 Supabase Database Password Tester{Style.RESET_ALL}")
    print("=" * 50)
    
    print(f"\n{Fore.YELLOW}Please enter your passwords to test:{Style.RESET_ALL}")
    print("(Press Enter after each password, type 'done' when finished)")
    
    passwords = []
    while True:
        try:
            pwd = input(f"Password {len(passwords)+1}: ")
            if pwd.lower() == 'done' or pwd == '':
                break
            passwords.append(pwd)
            if len(passwords) >= 2:  # Since you mentioned 1-2 passwords
                print("Testing with provided passwords...")
                break
        except KeyboardInterrupt:
            print("\nCancelled")
            sys.exit(0)
    
    if not passwords:
        print(f"{Fore.RED}No passwords provided{Style.RESET_ALL}")
        return
    
    print(f"\n{Fore.CYAN}Testing {len(passwords)} password(s)...{Style.RESET_ALL}")
    print("=" * 50)
    
    for i, pwd in enumerate(passwords, 1):
        print(f"\n{Fore.CYAN}Test {i}:{Style.RESET_ALL}")
        success, working_pwd = await test_connection(pwd)
        
        if success:
            print(f"\n{Fore.GREEN}🎉 Success! Password {i} works!{Style.RESET_ALL}")
            print(f"\n{Fore.CYAN}Update your .env file with:{Style.RESET_ALL}")
            print(f"DATABASE_URL=postgresql://postgres:{working_pwd}@db.cgsmfhgzddnkpaeyvhyq.supabase.co:5432/postgres")
            
            # Ask if user wants to automatically update .env
            response = input(f"\n{Fore.YELLOW}Would you like to automatically update .env? (y/n): {Style.RESET_ALL}")
            if response.lower() == 'y':
                with open('.env', 'r') as f:
                    lines = f.readlines()
                
                with open('.env', 'w') as f:
                    for line in lines:
                        if line.startswith('DATABASE_URL='):
                            f.write(f'DATABASE_URL=postgresql://postgres:{working_pwd}@db.cgsmfhgzddnkpaeyvhyq.supabase.co:5432/postgres\n')
                        else:
                            f.write(line)
                
                print(f"{Fore.GREEN}✅ .env file updated successfully!{Style.RESET_ALL}")
                print(f"\n{Fore.CYAN}Now run: python test_full_system.py{Style.RESET_ALL}")
            return
    
    print(f"\n{Fore.RED}❌ None of the passwords worked{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}You may need to reset your password in Supabase Dashboard:{Style.RESET_ALL}")
    print("1. Go to https://app.supabase.com/projects")
    print("2. Select your project")
    print("3. Go to Settings → Database")
    print("4. Click 'Reset Database Password'")

if __name__ == "__main__":
    asyncio.run(main())