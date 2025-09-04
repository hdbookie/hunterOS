#!/usr/bin/env python3
"""
Get the correct connection string format from Supabase
"""

import os
from supabase import create_client
from dotenv import load_dotenv
from colorama import init, Fore, Style

init(autoreset=True)
load_dotenv()

# Try to infer the correct connection format
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_ANON_KEY")

print(f"{Fore.CYAN}Analyzing your Supabase configuration...{Style.RESET_ALL}")
print("=" * 60)

if url:
    # Extract project ref from URL
    import re
    match = re.search(r'https://([^.]+)\.supabase\.co', url)
    if match:
        project_ref = match.group(1)
        print(f"✅ Project Reference: {Fore.GREEN}{project_ref}{Style.RESET_ALL}")
        
        print(f"\n{Fore.CYAN}Based on your configuration, try these connection strings:{Style.RESET_ALL}")
        print("\n" + "=" * 60)
        
        password = "BifeBluEBa1$"
        
        print(f"\n{Fore.YELLOW}Option 1: Transaction Pooler (Recommended for serverless):{Style.RESET_ALL}")
        print(f"postgresql://postgres.{project_ref}:{password}@aws-0-us-west-1.pooler.supabase.com:6543/postgres?pgbouncer=true")
        
        print(f"\n{Fore.YELLOW}Option 2: Session Pooler:{Style.RESET_ALL}")
        print(f"postgresql://postgres.{project_ref}:{password}@aws-0-us-west-1.pooler.supabase.com:5432/postgres")
        
        print(f"\n{Fore.YELLOW}Option 3: Direct Connection (if you have a static IP):{Style.RESET_ALL}")
        print(f"postgresql://postgres:{password}@db.{project_ref}.supabase.co:5432/postgres")
        
        print(f"\n{Fore.CYAN}Since you're getting 'Tenant/user issue', let's try checking if it's a region issue.{Style.RESET_ALL}")
        print(f"\nYour Supabase dashboard URL is:")
        print(f"{Fore.GREEN}https://app.supabase.com/project/{project_ref}/settings/database{Style.RESET_ALL}")
        
        print(f"\n{Fore.YELLOW}In the dashboard, look for:{Style.RESET_ALL}")
        print("1. The 'Connection string' section")
        print("2. Click on the 'URI' tab")
        print("3. Copy the EXACT format shown there")
        print("4. Note the region in the pooler URL (might not be us-west-1)")
        
        # Test Supabase client
        print(f"\n{Fore.CYAN}Testing Supabase API connection...{Style.RESET_ALL}")
        try:
            supabase = create_client(url, key)
            result = supabase.table('users').select("*").limit(1).execute()
            print(f"{Fore.GREEN}✅ Supabase API is working correctly{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ API Error: {e}{Style.RESET_ALL}")