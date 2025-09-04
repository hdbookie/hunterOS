#!/usr/bin/env python3
"""
Test Supabase client connection
"""

import os
from supabase import create_client
from colorama import init, Fore, Style

init(autoreset=True)

def test_supabase_client():
    """Test Supabase client with current configuration"""
    
    print(f"\n{Fore.CYAN}=== Testing Supabase Client Connection ==={Style.RESET_ALL}")
    print("=" * 60)
    
    # Load from .env
    from dotenv import load_dotenv
    load_dotenv()
    
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY")
    
    print(f"\nURL: {supabase_url}")
    print(f"Key: {supabase_key[:20]}...")
    
    try:
        # Create client
        client = create_client(supabase_url, supabase_key)
        
        # Try to fetch from a table (even if empty)
        result = client.table("users").select("*").limit(1).execute()
        
        print(f"\n{Fore.GREEN}✅ Supabase client connected successfully!{Style.RESET_ALL}")
        print(f"Response: {result}")
        
    except Exception as e:
        error_str = str(e)
        if "Invalid API key" in error_str:
            print(f"\n{Fore.RED}❌ Invalid API key{Style.RESET_ALL}")
            print(f"\n{Fore.YELLOW}The SUPABASE_ANON_KEY is for the wrong project.{Style.RESET_ALL}")
            print(f"You need to get the correct key from:")
            print(f"{Fore.CYAN}https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api{Style.RESET_ALL}")
            print(f"Look for the 'anon public' key")
        else:
            print(f"\n{Fore.RED}❌ Error: {error_str}{Style.RESET_ALL}")

if __name__ == "__main__":
    test_supabase_client()