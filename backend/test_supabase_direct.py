#!/usr/bin/env python3
"""
Test Supabase connection using the client library
"""

from supabase import create_client
import os
from dotenv import load_dotenv
from colorama import init, Fore, Style

init(autoreset=True)
load_dotenv()

def test_supabase():
    """Test Supabase connection"""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY")
    
    print(f"{Fore.CYAN}Testing Supabase connection...{Style.RESET_ALL}")
    print(f"URL: {url}")
    
    try:
        # Create client
        supabase = create_client(url, key)
        
        # Try to query a table (it might be empty but should not error if connection works)
        result = supabase.table('users').select("*").limit(1).execute()
        print(f"{Fore.GREEN}✅ Supabase client connection successful!{Style.RESET_ALL}")
        
        # Get the database host from the URL
        if "dizuhwkanbofrhrjbssd" in url:
            print(f"\n{Fore.CYAN}Your project reference is: dizuhwkanbofrhrjbssd{Style.RESET_ALL}")
            print(f"\n{Fore.YELLOW}Try these DATABASE_URL formats in order:{Style.RESET_ALL}")
            print("\n1. Direct connection (preferred):")
            print(f"   postgresql://postgres:YOUR_PASSWORD@db.dizuhwkanbofrhrjbssd.supabase.co:5432/postgres")
            print("\n2. Pooler connection (if direct doesn't work):")
            print(f"   postgresql://postgres.dizuhwkanbofrhrjbssd:YOUR_PASSWORD@aws-0-us-west-1.pooler.supabase.com:6543/postgres")
            print("\n3. Alternative pooler format:")
            print(f"   postgresql://postgres.dizuhwkanbofrhrjbssd:YOUR_PASSWORD@aws-0-us-west-1.pooler.supabase.com:5432/postgres")
            
            print(f"\n{Fore.CYAN}To get your database password:{Style.RESET_ALL}")
            print("1. Go to https://app.supabase.com/project/dizuhwkanbofrhrjbssd/settings/database")
            print("2. Look for 'Database Password' section")
            print("3. You can reset it there if needed")
            
        return True
        
    except Exception as e:
        print(f"{Fore.RED}❌ Error: {str(e)}{Style.RESET_ALL}")
        return False

if __name__ == "__main__":
    test_supabase()