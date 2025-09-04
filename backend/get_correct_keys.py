#!/usr/bin/env python3
"""
Get the correct API keys for the project
"""

from colorama import init, Fore, Style

init(autoreset=True)

project_id = "cgsmfhgzddnkpaeyvhyq"
password = "BifeBluEBa1$"

print(f"\n{Fore.CYAN}=== Correct Supabase Configuration for HunterOS ==={Style.RESET_ALL}")
print("=" * 60)

print(f"\n{Fore.GREEN}Project ID: {project_id}{Style.RESET_ALL}")

print(f"\n{Fore.YELLOW}You need to get these values from your Supabase dashboard:{Style.RESET_ALL}")

print(f"\n1. {Fore.CYAN}API Keys:{Style.RESET_ALL}")
print(f"   Go to: https://app.supabase.com/project/{project_id}/settings/api")
print(f"   - Copy the 'anon public' key for SUPABASE_ANON_KEY")
print(f"   - The URL should be: https://{project_id}.supabase.co")

print(f"\n2. {Fore.CYAN}Database Connection:{Style.RESET_ALL}")
print(f"   Go to: https://app.supabase.com/project/{project_id}/settings/database")
print(f"   - Look for the region (São Paulo = sa-east-1)")

print(f"\n{Fore.GREEN}Expected .env configuration:{Style.RESET_ALL}")
print("-" * 60)
print(f"SUPABASE_URL=https://{project_id}.supabase.co")
print(f"SUPABASE_ANON_KEY=[Get from API settings page]")
print(f"DATABASE_URL=postgresql://postgres:{password}@db.{project_id}.supabase.co:5432/postgres")
print(f"  OR (if using pooler):")
print(f"DATABASE_URL=postgresql://postgres.{project_id}:{password}@aws-0-sa-east-1.pooler.supabase.com:6543/postgres")

print(f"\n{Fore.YELLOW}Please go get the anon key from:{Style.RESET_ALL}")
print(f"{Fore.CYAN}https://app.supabase.com/project/{project_id}/settings/api{Style.RESET_ALL}")
print(f"\nLook for 'anon public' key and copy it.")