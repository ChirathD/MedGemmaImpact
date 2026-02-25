#!/usr/bin/env python3
"""Run from anywhere: checks where .env is loaded from and if SUPABASE_SERVICE_ROLE_KEY is set."""
import os

# Same as app.py: MedGemma root = parent of webapp
_medgemma = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
cwd = os.getcwd()

print("MedGemma root (where app looks first):", _medgemma)
print("Current working directory:             ", cwd)
print()

env_in_root = os.path.join(_medgemma, ".env")
env_in_cwd = os.path.join(cwd, ".env")

print("File", env_in_root, "exists:", os.path.isfile(env_in_root))
print("File", env_in_cwd, "exists:", os.path.isfile(env_in_cwd))
print()

try:
    from dotenv import load_dotenv
    load_dotenv(env_in_root)
    load_dotenv(env_in_cwd)
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    print("SUPABASE_SERVICE_ROLE_KEY set:", bool(key))
    if key:
        print("Key length:", len(key))
except ImportError:
    print("python-dotenv not installed. Run: pip install python-dotenv")
